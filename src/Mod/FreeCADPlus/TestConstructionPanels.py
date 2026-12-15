# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native acceptance for opt-in construction and sketch task adapters."""
import os,unittest
from unittest.mock import patch
import FreeCAD as App,FreeCADGui as Gui,Part
from PySide6 import QtCore,QtWidgets,QtTest
from freecad_plus import document,editing,panel,planes,plane_task,sketch_task,sketch_placement,modeling,projection_task,intersection_task,projections,intersections,sketch_pattern_linked as linked,sketch_pattern as pattern


class TestConstructionPanels(unittest.TestCase):
    def setUp(self):
        if 'PLUS_TEST_DIR' not in os.environ:self.skipTest('Requires an isolated native GUI profile')
        self.before=set(App.listDocuments());self.task=None
        Gui.activateWorkbench('PartDesignWorkbench');Gui.Selection.clearSelection()
        self.doc=document.new_document('ConstructionAcceptance');root=document.validate(self.doc);self.owner=root.Definitions[0];self.occ=root.Group[0]
        self.source=self.owner.newObject('Part::Feature','Source');self.source.Shape=Part.makeBox(20,15,10,App.Vector(0,0,-5))
        self.xy=next(o for o in self.owner.Origin.OriginFeatures if o.Role=='XY_Plane')
        self.sketch=sketch_placement.save(self.doc,[(self.xy,'')]);self.sketch.addGeometry(Part.LineSegment(App.Vector(5,3,0),App.Vector(9,3,0)),False)
        self.doc.recompute();editing.edit((self.occ,));panel.show_panel().activate_assembly(self.owner,(self.occ,))
        Gui.getMainWindow().showNormal();Gui.getMainWindow().resize(1500,1100);self.settle()
    def settle(self):Gui.updateGui();QtTest.QTest.qWait(160)
    def tearDown(self):
        for module in (plane_task,sketch_task,projection_task,intersection_task):
            if module._active:module._active.reject()
        if Gui.activeDocument() and Gui.activeDocument().getInEdit():Gui.activeDocument().resetEdit()
        Gui.Control.closeDialog()
        for name in set(App.listDocuments())-self.before:App.closeDocument(name)
        self.settle()
    def enter(self):
        if not Gui.activeDocument().getInEdit():modeling._enter_editor(self.doc,self.owner,(self.occ,),self.sketch)
        self.settle()
    def messages(self,t):return '' if t.closed else '\n'.join([t.status.text()]+[s.status.text() for s in t.shared.errors.sections.values()])
    def ready(self,t):self.settle();t.render(force=True);self.assertTrue(t.valid,self.messages(t))
    def pattern_task(self,circular=False):
        self.enter();Gui.runCommand('Sketcher_Translate');self.settle()
        t=Gui.getMainWindow().findChild(QtWidgets.QWidget,'SketchPatternPanel');self.assertIsNotNone(t)
        t.pick(0,0)
        if circular:t.mode.setCurrentIndex(1);t.activate_pick(t.center);t.pick(-1,1)
        else:t.activate_pick(t.d1.reference);t.pick(-1,0)
        t.sync();self.ready(t);return t

    def test_plane_preview_formula_apply_edit_and_undo(self):
        t=plane_task.show();t.choose('XY Plane');self.ready(t)
        self.assertLess(t.input_shape(t.refs[0]).BoundBox.DiagonalLength,100)
        state=(self.source.Shape.copy(),self.source.ViewObject.ShapeColor,self.source.ViewObject.DisplayMode,self.doc.UndoCount)
        editor=t.shared.editors[t.offset];editor.formula.setPlainText('0.5 in');self.assertTrue(editor.commit());t.numeric_left();self.ready(t)
        self.assertAlmostEqual(t.preview_offset,12.7);self.assertEqual(self.doc.UndoCount,state[3])
        self.assertTrue(t.apply(),self.messages(t));feature=t.result;identity=feature.ID
        self.assertAlmostEqual(feature.Offset.Value,12.7);self.assertFalse(t.refs);self.assertFalse(t.backend.input_count)
        before=len(self.doc.Objects);self.assertTrue(t.accept());self.assertEqual(len(self.doc.Objects),before)
        t=plane_task.show(feature);t.offset.setValue(9);t.numeric_left();self.ready(t);t.reject();self.assertAlmostEqual(feature.Offset.Value,12.7)
        t=plane_task.show(feature);t.offset.setValue(9);t.numeric_left();self.assertTrue(t.accept(),self.messages(t));self.assertEqual(feature.ID,identity)
        self.doc.undo();self.doc.recompute();self.assertAlmostEqual(feature.Offset.Value,12.7)
        self.assertEqual((self.source.ViewObject.ShapeColor,self.source.ViewObject.DisplayMode),state[1:3])

    def test_keyboard_plane_done_commits_offset(self):
        t=plane_task.show();t.choose('XY Plane');self.ready(t)
        Gui.getMainWindow().activateWindow();QtWidgets.QApplication.setActiveWindow(Gui.getMainWindow())
        editor=t.shared.editors[t.offset];editor.formula.setPlainText('9 mm')
        editor.formula.setFocus();self.settle()
        QtTest.QTest.keyClick(editor.formula,QtCore.Qt.Key_Return);self.settle()
        self.assertTrue(t.closed);self.assertAlmostEqual(t.result.Offset.Value,9)

    def test_plane_selection_modes_failure_and_cache(self):
        t=plane_task.show();t.addSelection(self.doc.Name,self.source.Name,'Face6');self.ready(t)
        self.assertGreater(t.backend.input_count,0);revisions=t.revisions
        t.names.field.setFocus();self.settle();self.assertEqual(t.revisions,revisions)
        t.display.setCurrentIndex(1);self.settle();self.assertEqual(t.revisions,revisions);self.assertTrue(t.valid)
        t.visible.setChecked(False);self.settle();self.assertGreater(t.backend.input_count,0)
        from freecad_plus.selection_list import pick_intent
        with pick_intent(True):t.addSelection(self.doc.Name,self.source.Name,'Face6')
        self.assertFalse(t.refs)
        t.choose('XY Plane');t.visible.setChecked(True);self.ready(t)
        with patch.object(planes,'save',side_effect=ValueError('injected save failure')):self.assertFalse(t.apply())
        self.assertTrue(t.refs);self.assertIn('injected save failure',self.messages(t));self.assertGreater(t.backend.input_count,0)
        t.automatic.setChecked(False);t.offset.setValue(7);t.numeric_left();self.settle();self.assertTrue(t.preview_controller.pending)
        t.render(force=True);self.assertEqual(t.preview_offset,7)
        t.reject();self.assertTrue(t.shared.scheduler.closed)

    def test_sketch_apply_stays_open_done_enters_native_drawing(self):
        t=sketch_task.show();t.choose('XY Plane');self.ready(t)
        self.assertTrue(t.apply(),self.messages(t));created=t.result
        self.assertFalse(t.closed);self.assertIsNone(Gui.activeDocument().getInEdit())
        t.reject();self.assertIsNotNone(self.doc.getObject(created.Name))
        t=sketch_task.show();t.choose('XY Plane');self.ready(t);t.completion.done.click();self.settle()
        self.assertTrue(t.closed);self.assertEqual(Gui.activeDocument().getInEdit().Object,t.result)
        Gui.activeDocument().resetEdit();self.settle()

    def test_sketch_edit_keeps_geometry_identity_and_cancel(self):
        identity=self.sketch.ID;geometry=self.sketch.Geometry[0].toShape();undo=self.doc.UndoCount
        t=sketch_task.show(self.sketch);t.offset.setValue(4);t.numeric_left();self.ready(t);t.reject()
        self.assertEqual(self.doc.UndoCount,undo);self.assertEqual(self.sketch.SketchPlaneOffset.Value,0)
        t=sketch_task.show(self.sketch);t.offset.setValue(4);t.numeric_left();self.assertTrue(t.accept(),self.messages(t))
        self.assertEqual(self.sketch.ID,identity);self.assertAlmostEqual(self.sketch.Geometry[0].toShape().Length,geometry.Length)
        self.assertEqual(self.sketch.SketchPlaneOffset.Value,4);self.assertIsNone(Gui.activeDocument().getInEdit())

    def test_projection_native_parity_failure_apply_and_edit(self):
        self.enter();Gui.runCommand('Sketcher_Projection');self.settle();t=projection_task._active
        t.addSelection(self.doc.Name,self.source.Name,'Edge9');self.ready(t)
        expected=t.preview_controller.geometry.result.copy();before=len(self.sketch.ExternalGeo)
        self.assertEqual(len(self.sketch.ExternalGeo),before);self.assertGreater(t.backend.input_count,0)
        t.visible.setChecked(False);self.settle();self.assertGreater(t.backend.input_count,0)
        with patch.object(projections,'save',side_effect=ValueError('injected projection failure')):self.assertFalse(t.apply())
        self.assertTrue(t.refs);self.assertEqual(len(self.sketch.ExternalGeo),before)
        self.assertTrue(t.apply(),self.messages(t));self.assertFalse(t.refs);group=t.result
        indices=[i for i,tag,ref in self.sketch.externalGeometryInfo() if tag in projections.records(self.sketch)[group]['members']]
        actual=Part.makeCompound([pattern.geometry(self.sketch,i).toShape() for i in indices])
        self.assertAlmostEqual(actual.Length,expected.Length);t.accept();self.assertIsNotNone(Gui.activeDocument().getInEdit())
        t=projection_task.show(group);self.ready(t);t.clear_rows();t.reject();self.assertIn(group,projections.records(self.sketch))

    def test_intersection_geometry_modes_apply_cancel(self):
        self.enter();t=intersection_task.show();t.addSelection(self.doc.Name,self.source.Name,'');self.ready(t)
        expected=Part.makeCompound(intersections.section(self.owner,self.sketch,t.refs))
        self.assertAlmostEqual(t.preview_controller.geometry.result.Length,expected.Length)
        t.display.setCurrentIndex(1);self.settle();self.assertTrue(t.valid);self.assertGreater(t.backend.input_count,0)
        self.assertTrue(t.apply(),self.messages(t));count=len(self.sketch.ExternalGeo);t.reject()
        self.assertEqual(len(self.sketch.ExternalGeo),count);self.assertIsNotNone(Gui.activeDocument().getInEdit())

    def test_native_reference_preselection_and_failed_preview(self):
        self.enter()
        for command,module,sub in (('Sketcher_Projection',projection_task,'Edge9'),('Sketcher_Intersection',intersection_task,'')):
            Gui.Selection.clearSelection();Gui.Selection.addSelection(self.source,sub);self.settle()
            Gui.runCommand(command);self.settle();t=module._active;self.ready(t)
            self.assertTrue(t.refs);self.assertFalse(Gui.Selection.getSelectionEx())
            before=len(self.sketch.ExternalGeo)
            with patch.object(t,'evaluate_preview',side_effect=ValueError('injected preview failure')):t.render(force=True)
            self.assertFalse(t.valid);self.assertGreater(t.backend.input_count,0);self.assertEqual(len(self.sketch.ExternalGeo),before)
            self.assertIn('injected preview failure',self.messages(t));self.ready(t)
            self.assertTrue(t.apply(),self.messages(t));self.assertFalse(t.refs);self.assertFalse(t.backend.input_count)
            self.assertFalse(Gui.Selection.getSelectionEx());self.assertTrue(t.accept());self.settle()
            self.assertIsNone(module._active);self.assertTrue(t.shared.controller.closed)

    def test_linear_pattern_defaults_follow_each_untouched_direction(self):
        self.enter()
        camera = Gui.activeDocument().activeView().getCameraNode()
        camera.height.setValue(40)
        t = self.pattern_task()
        t.layout_mode.setCurrentIndex(1)
        t.activate_pick(t.d2.reference)
        t.pick(-2, 0)
        self.ready(t)
        self.assertEqual([d.value.value() for d in (t.d1, t.d2)], [2.5, 2.5])
        self.assertEqual((t.angular.value.value(), t.radial.value.value()), (45, 20))
        camera.height.setValue(1000)
        t.d2.count.setValue(3)
        self.assertEqual(t.d2.value.value(), 5)
        t.d2.spacing.setCurrentIndex(1)
        self.assertEqual(t.d2.value.value(), 10)
        editor = t.shared.editors[t.d1.value]
        editor.formula.setPlainText('5 mm / 2')
        self.assertTrue(editor.commit())
        t.d1.count.setValue(7)
        self.assertEqual(t.d1.value.value(), 2.5)
        self.assertEqual(editor.formula.toPlainText(), '5 mm / 2')
        self.ready(t)
        self.assertTrue(t.apply_pattern(), self.messages(t))
        self.assertEqual(self.sketch.GeometryCount, 21)
        self.assertEqual(t.d1.value.value(), 2.5)
        t.finish_pattern()
        self.settle()

    def test_patterns_shared_formulas_modes_apply_no_duplicate(self):
        for circular in (False,True):
            t=self.pattern_task(circular);count=self.sketch.GeometryCount
            self.assertGreater(t.backend.input_count,0);self.assertTrue(t.shared.handles)
            t.display.setCurrentIndex(1);self.settle();self.assertTrue(t.valid)
            t.visible.setChecked(False);self.settle();self.assertGreater(t.backend.input_count,0)
            self.assertTrue(t.apply_pattern(),self.messages(t));after=self.sketch.GeometryCount;self.assertGreater(after,count)
            self.assertFalse(t.geometry_ids());t.finish_pattern();self.settle();self.assertEqual(self.sketch.GeometryCount,after)
            self.assertIsNotNone(Gui.activeDocument().getInEdit());Gui.activeDocument().resetEdit();self.settle()

    def test_pattern_invalid_formula_and_reset_failure_are_atomic(self):
        t=self.pattern_task();count=self.sketch.GeometryCount
        editor=t.shared.editors[t.d1.value];editor.formula.setPlainText('bad +');self.assertFalse(editor.commit())
        self.assertFalse(t.apply_pattern());self.assertEqual(self.sketch.GeometryCount,count);self.assertTrue(t.geometry_ids())
        editor.formula.setPlainText('12 mm');self.assertTrue(editor.commit());t.sync();self.ready(t)
        reset=t.reset_after_apply
        with patch.object(t,'reset_after_apply',side_effect=ValueError('injected reset failure')):self.assertFalse(t.apply_pattern())
        after=self.sketch.GeometryCount;self.assertGreater(after,count)
        self.assertTrue(t.shared.controller.needs_reset);self.assertTrue(t.apply_pattern());self.assertEqual(self.sketch.GeometryCount,after)
        t.finish_pattern();self.settle()

    def test_preview_handles_only_change_drafts(self):
        t=plane_task.show();t.choose('XY Plane');self.ready(t);before=self.doc.UndoCount
        self.assertEqual(len(t.shared.handles),1);t.shared.handles[0].binding.drag(3);self.ready(t)
        self.assertEqual(t.offset.value(),3);self.assertEqual(self.doc.UndoCount,before);t.reject()
        t=self.pattern_task();before=self.sketch.GeometryCount
        t.shared.handles[0].binding.drag(17);self.ready(t);self.assertEqual(t.d1.value.value(),17)
        t.d1.extent.setCurrentIndex(1);self.ready(t);self.assertEqual(len(t.shared.handles),2)
        t.shared.handles[1].binding.drag(9);self.ready(t);self.assertEqual(t.d1.value2.value(),9)
        self.assertEqual(t.d1.value.value(),17)
        self.assertEqual(self.sketch.GeometryCount,before);t.shared.controller.cancel();self.settle()

    def test_native_collectors_focus_delete_and_document_cleanup(self):
        for module in (plane_task,sketch_task):
            t=module.show();t.choose('XY Plane');self.ready(t);t.frame.header.setChecked(True);self.settle()
            QtTest.QTest.mouseClick(t.origin_ref,QtCore.Qt.LeftButton);self.assertEqual(t.pick_target,'origin')
            Gui.Selection.addSelection(self.source,'Vertex1');self.settle();self.assertTrue(t.origin_refs)
            QtTest.QTest.mouseClick(t.axis_ref.viewport(),QtCore.Qt.LeftButton);self.assertEqual(t.pick_target,'axis')
            Gui.Selection.addSelection(self.source,'Edge1');self.settle();self.assertTrue(t.axis_refs)
            origin=list(t.origin_refs);Gui.Selection.clearSelection();self.assertEqual(t.origin_refs,origin)
            t.axis_ref.setCurrentRow(0);QtTest.QTest.keyClick(t.axis_ref,QtCore.Qt.Key_Delete);self.assertFalse(t.axis_refs)
            t.shared.pickers['origin'].clear_button.click();self.assertFalse(t.origin_refs)
            self.ready(t);t.reject();self.assertTrue(t.shared.preview.closed)
        t=plane_task.show();t.choose('XY Plane');self.ready(t);App.closeDocument(self.doc.Name);self.settle()
        self.assertTrue(t.closed);self.assertTrue(t.shared.scheduler.closed)

    def test_pattern_edit_escape_radial_and_partial_preview(self):
        t=self.pattern_task();t.layout_mode.setCurrentIndex(1);t.sync();self.settle();t.render(force=True)
        self.assertFalse(t.valid);self.assertTrue(t.preview_controller.geometry.overlay.Edges)
        t.activate_pick(t.d2.reference);t.pick(-2,0);self.ready(t);self.assertEqual(len(t.shared.handles),2)
        t.shared.controller.cancel();self.settle()
        t=self.pattern_task(True);t.layout_mode.setCurrentIndex(1);t.activate_pick(t.radial.reference);t.pick(0,1);self.ready(t)
        self.assertTrue(t.shared.handles);t.shared.handles[0].binding.drag(8);self.ready(t)
        self.assertEqual(t.radial.value.value(),8)
        before=self.sketch.GeometryCount;QtTest.QTest.keyClick(t.items,QtCore.Qt.Key_Escape);self.settle()
        self.assertTrue(t.closed);self.assertEqual(self.sketch.GeometryCount,before)

    def test_pattern_group_edit_cancel_apply_and_undo(self):
        def open_group(group):
            self.settle();rows=Gui.getMainWindow().findChild(QtWidgets.QListWidget,'listWidgetConstraints')
            candidates=[rows.item(i) for i in range(rows.count()) if rows.item(i).data(QtCore.Qt.UserRole+1)==group]
            row=candidates[0] if candidates else next(rows.item(i) for i in range(rows.count()) if not rows.item(i).isHidden() and rows.item(i).text().startswith('Pattern'))
            rows.itemActivated.emit(row);self.settle()
        t=self.pattern_task();options=t.options();t.shared.controller.cancel();self.settle()
        for linked_mode in (False,True):
            if linked_mode:
                linked.save(self.sketch,[0],options);group=next(iter(linked.records(self.sketch)))
            else:
                pattern.apply(self.sketch,[0],options,True)
                group=next(c.PatternGroup for c in self.sketch.Constraints if c.PatternGroup)
            count=self.sketch.GeometryCount;undo=self.doc.UndoCount
            open_group(group)
            t=Gui.getMainWindow().findChild(QtWidgets.QWidget,'SketchPatternPanel');self.ready(t)
            self.assertEqual(t.edit_group,group);t.d1.count.setValue(7);self.ready(t)
            self.assertEqual(len(t.preview_controller.geometry.result.Edges),6)
            self.assertEqual(self.sketch.GeometryCount,count);t.shared.controller.cancel();self.settle()
            self.assertEqual(self.doc.UndoCount,undo)
            open_group(group)
            t=Gui.getMainWindow().findChild(QtWidgets.QWidget,'SketchPatternPanel');t.d1.count.setValue(7);self.ready(t)
            self.assertTrue(t.apply_pattern(),self.messages(t));self.assertGreater(self.sketch.GeometryCount,count)
            t.finish_pattern();self.settle();self.doc.undo();self.doc.recompute();self.settle()
            self.assertEqual(self.sketch.GeometryCount,count)
