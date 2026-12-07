# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native acceptance of shared main-modeling panels, using isolated documents."""
import os
import tempfile
import unittest


@unittest.skipUnless(os.environ.get('FREECADPLUS_TASK_PANEL_GUI_TESTS')=='1','Requires isolated native GUI')
class ModelingPanelTests(unittest.TestCase):
    kinds=('Revolve','Loft','Sweep','Helix')

    def setUp(self):
        global App,Gui,Part,QtCore,QtWidgets,QtTest,document,editing,panel,planes
        import FreeCAD as App,FreeCADGui as Gui,Part
        from PySide6 import QtCore,QtWidgets,QtTest
        from freecad_plus import document,editing,panel,planes,ui_modes
        Gui.activateWorkbench('PartDesignWorkbench');ui_modes.apply_modes();self.task=None;self.docs=[]

    def settle(self):Gui.updateGui();QtTest.QTest.qWait(100)

    def fixture(self,kind):
        if self.task and not self.task.closed:self.task.reject()
        from freecad_plus import revolve_task,loft_task,sweep_task,helix_task
        self.module={'Revolve':revolve_task,'Loft':loft_task,'Sweep':sweep_task,'Helix':helix_task}[kind]
        self.doc=document.new_document('Shared'+kind);self.docs.append(self.doc.Name)
        self.root=document.validate(self.doc);self.owner=self.root.Definitions[0];self.refs=[];self.links={}
        def circle(name,r,z=0):
            s=self.owner.newObject('Sketcher::SketchObject',name);s.Placement.Base.z=z
            s.addGeometry(Part.Circle(App.Vector(),App.Vector(0,0,1),r),False);self.refs.append((s,''));return s
        if kind=='Loft':
            for name,r,z in (('Lower',6,0),('Middle',4,10),('Upper',7,20)):circle(name,r,z)
        elif kind=='Sweep':
            circle('Section',3);path=self.owner.newObject('Part::Feature','Path')
            path.Shape=Part.makePolygon([App.Vector(),App.Vector(0,0,10),App.Vector(5,0,20)])
            self.links={'path:0':(path,'')}
        else:
            s=circle('Profile',1);s.delGeometry(0)
            s.addGeometry(Part.Circle(App.Vector(8,0,0),App.Vector(0,0,1),1),False)
            s.Placement.Rotation=App.Rotation(App.Vector(1,0,0),90)
        self.doc.recompute();occ=self.root.Group[0];editing.edit((occ,));panel.show_panel().activate_assembly(self.owner,(occ,))
        Gui.Selection.clearSelection();self.settle()

    def open(self,kind,feature=None):
        self.fixture(kind)
        self.task=self.module.show()
        self.task.ready=False;self.task.refs=list(self.refs);self.task.links=dict(self.links)
        if kind=='Revolve':self.task.end1['length'].setValue(210);self.task.values[self.task.end1['length']]=210
        self.task.ready=True;self.task.refresh_fields();self.task.changed();self.task.render();self.settle()
        return self.task

    def tearDown(self):
        if self.task and not self.task.closed:self.task.reject()
        if Gui.Control.activeDialog():Gui.Control.closeDialog()
        for name in self.docs:
            if name in App.listDocuments():App.closeDocument(name)
        self.settle()

    def test_four_panels_preserve_evaluator_and_fields(self):
        from freecad_plus.task_panel.modeling import ModelingPanel
        for kind in self.kinds:
            with self.subTest(kind=kind):
                task=self.open(kind);self.assertIsInstance(task,ModelingPanel)
                expected,_,_=task.engine.evaluate(self.owner,task.refs,task.links,task.settings(),task.feature)
                self.assertTrue(task.valid,task.status.text());self.assertTrue(task.result_shape.isValid())
                self.assertAlmostEqual(expected.Volume,task.result_shape.Volume,places=7)
                self.assertAlmostEqual(expected.Area,task.result_shape.Area,places=7)
                self.assertEqual(len(expected.Faces),len(task.result_shape.Faces))
                self.assertEqual(task.completion.done.text(),'Done');self.assertEqual(task.getStandardButtons(),QtWidgets.QDialogButtonBox.NoButton)
                self.assertGreaterEqual(task.backend.input_count,len(task.refs))

    def test_focus_preview_modes_cache_and_manual(self):
        for kind in self.kinds:
            with self.subTest(kind=kind):
                task=self.open(kind);count=task.revisions
                task.focus_changed(task.profiles,task.names.field);self.settle();self.assertEqual(task.revisions,count)
                task.display.setCurrentIndex(1);self.settle();self.assertEqual(task.revisions,count);self.assertTrue(task.showing_result)
                task.visible.setChecked(False);self.settle();self.assertIsNotNone(task.profile_highlight)
                task.visible.setChecked(True);self.settle();self.assertEqual(task.revisions,count)
                task.automatic.setChecked(False);task.refine.setChecked(not task.refine.isChecked());self.settle()
                self.assertTrue(task.preview_controller.pending);self.assertIsNone(task.result_shape)
                task.refresh_button.click();self.assertEqual(task.revisions,count+1)

    def test_failure_retains_inputs_and_has_no_final_fallback(self):
        for kind in self.kinds:
            with self.subTest(kind=kind):
                task=self.open(kind);task.display.setCurrentIndex(1)
                if kind=='Loft':task.refs=task.refs[:1]
                elif kind=='Sweep':task.links={}
                else:task.axis.setCurrentText('Selected axis / line');task.links={}
                task.refresh_fields();task.changed();task.render();self.settle()
                self.assertFalse(task.valid);self.assertIsNone(task.result_shape);self.assertIsNotNone(task.profile_highlight)
                self.assertFalse(task.controller.apply());self.assertTrue(task.refs)
                self.assertTrue(any(section.status.error for section in task.sections.values()))

    def test_apply_repeat_cancel_undo_redo_and_names(self):
        for kind in self.kinds:
            with self.subTest(kind=kind):
                task=self.open(kind);refs=list(task.refs);links=dict(task.links)
                task.names.field.setText(kind+' first');self.assertTrue(task.controller.apply(),str(task.controller.issues));first=task.result;first_name=first.Name
                self.assertFalse(task.closed);self.assertEqual(task.refs,[]);self.assertEqual(task.links,{})
                self.assertEqual(first.Label,kind+' first');self.assertEqual(task.backend.input_count,0)
                task.refs=refs;task.links=links;task.refresh_fields();task.changed();task.render()
                task.names.field.setText(kind+' second');self.assertTrue(task.controller.apply(),str(task.controller.issues));second_name=task.result.Name
                self.assertNotEqual(first_name,second_name);self.assertTrue(task.controller.cancel())
                self.doc.undo();self.doc.recompute();self.assertIsNone(self.doc.getObject(second_name));self.assertIsNotNone(self.doc.getObject(first_name))
                self.doc.redo();self.doc.recompute();self.assertIsNotNone(self.doc.getObject(second_name))

    def test_done_after_apply_does_not_duplicate(self):
        for kind in self.kinds:
            task=self.open(kind);self.assertTrue(task.controller.apply(),str(task.controller.issues));count=len(self.doc.Objects)
            self.assertTrue(task.controller.done());self.assertEqual(len(self.doc.Objects),count)

    def test_in_place_edit_cancel_and_reopen(self):
        for kind in self.kinds:
            with self.subTest(kind=kind):
                task=self.open(kind);self.assertTrue(task.accept(),str(task.controller.issues));feature=task.result
                name=feature.Name;identity=feature.ID;volume=feature.Shape.Volume
                task=self.task=self.module.show(feature);task.render();self.settle();task.names.field.setText('Discarded name');self.assertTrue(task.reject())
                self.assertEqual(feature.ID,identity);self.assertAlmostEqual(feature.Shape.Volume,volume);self.assertNotEqual(feature.Label,'Discarded name')
                task=self.task=self.module.show(feature);task.render();task.names.field.setText('Edited '+kind)
                self.assertTrue(task.accept(),str(task.controller.issues));self.assertEqual(task.result.ID,identity);self.assertEqual(task.result.Name,name)
                with tempfile.TemporaryDirectory() as folder:
                    self.doc.saveAs(os.path.join(folder,kind+'.cadprt'));filename=self.doc.FileName;docname=self.doc.Name;App.closeDocument(docname)
                    reopened=App.openDocument(filename);self.docs.append(reopened.Name);reopened.recompute();restored=reopened.getObject(name)
                    self.assertTrue(restored.Shape.isValid());self.assertAlmostEqual(restored.Shape.Volume,volume);self.assertEqual(restored.Label,'Edited '+kind)
                    App.closeDocument(reopened.Name)

    def test_ordered_sections_and_sweep_path_collectors(self):
        from freecad_plus.selection_list import pick_intent
        task=self.open('Loft');original=list(task.refs);task.profiles.setCurrentRow(0);task.move_section(1)
        self.assertEqual(task.refs,[original[1],original[0],original[2]])
        with pick_intent(True):task.addSelection(self.doc.Name,original[0][0].Name,'')
        self.assertNotIn(original[0],task.refs)
        task.remove_profile();self.assertEqual(len(task.refs),2)  # Loft retains at least two profile rows.
        task.select_curves(False);self.assertEqual(task.profile_rows[task.profiles.currentRow()]['curves'],[])
        task=self.open('Sweep');path=task.links['path:0'][0];task.activate_picker('path')
        with pick_intent(True):task.addSelection(self.doc.Name,path.Name,'Edge1')
        from freecad_plus import sweep
        self.assertEqual(sweep.path_references(task.links),[(path,'Edge2')])
        with pick_intent(False):task.addSelection(self.doc.Name,path.Name,'Edge1')
        self.assertEqual(len(sweep.path_references(task.links)),2)
        task.collectors['path'].selectAll();task.pickers['path'].remove_selected();self.assertEqual(sweep.path_references(task.links),[])
        task.orientation.setCurrentText('Auxiliary');task.activate_picker('auxiliary')
        with pick_intent(False):task.addSelection(self.doc.Name,path.Name,'')
        self.assertEqual(sweep.path_references(task.links,'auxiliary'),[(path,'')]);task.pickers['auxiliary'].clear()
        self.assertEqual(sweep.path_references(task.links,'auxiliary'),[])

    def test_formula_errors_units_and_locked_handles(self):
        for kind in ('Revolve','Helix'):
            task=self.open(kind);field=task.end1['length'] if kind=='Revolve' else task.dimensions['height'];editor=task.editors[field]
            editor.formula.setPlainText('1 +');editor.changed();self.assertFalse(task.controller.apply());self.assertTrue(task.refs)
            self.assertTrue(task.sections[task.field_section(field)].status.error)
            editor.formula.setPlainText('90 deg' if kind=='Revolve' else '1 in');self.assertTrue(editor.commit());task.render()
            self.assertAlmostEqual(task.values[field],90 if kind=='Revolve' else 25.4)
            editor.formula.setPlainText('2 * 45 deg' if kind=='Revolve' else '2 * 10 mm');editor.changed()
            self.assertFalse(task.handle_editable(field))

    def test_handles_write_drafts_and_scale(self):
        from pivy import coin
        task=self.open('Revolve');self.assertEqual(len(task.backend.handles),1);field=task.end1['length'];count=len(self.doc.Objects);before=task.values[field]
        h=task.backend.handles[0];h.start();h.dragger.rotation=coin.SbRotation(coin.SbVec3f(0,0,1),.2);h.move();h.finish();self.settle()
        self.assertAlmostEqual(task.values[field],before+__import__('math').degrees(.2),places=4);self.assertEqual(len(self.doc.Objects),count)
        task=self.open('Helix');task.definition.setCurrentText('Pitch + turns');task.render();field=task.dimensions['pitch'];before=task.values[field]
        h=task.backend.handles[0];h.start();h.dragger.translation=(6,0,0);h.move();h.finish();self.settle()
        self.assertAlmostEqual(task.values[field],before+2)

    def test_document_close_cleanup_and_source_appearance(self):
        for kind in self.kinds:
            task=self.open(kind);profile=task.refs[0][0];profile.ViewObject.LineColor=(.2,.4,.6);self.settle()
            task.changed();task.render();self.assertAlmostEqual(profile.ViewObject.LineColor[1],.4,places=6)
            App.closeDocument(self.doc.Name);self.settle();self.assertTrue(task.closed);self.assertTrue(task.resources.closed)
            self.assertFalse(task.backend.handles);self.assertIsNone(task.backend.geometry)

    def viewport_drag(self,kind):
        import math
        from PySide6 import QtGui
        task=self.open(kind);win=Gui.getMainWindow();win.showNormal();win.resize(1450,1000);win.show()
        view=task.view;view.setAnimationEnabled(False)
        view.viewTop() if kind=='Revolve' else view.viewAxonometric()
        QtTest.QTest.qWait(600);view.fitAll();QtTest.QTest.qWait(600)
        widget=view.graphicsView().viewport();handle=task.backend.handles[0];count=len(self.doc.Objects)
        from pivy import coin
        from pathlib import Path
        bounds={}
        for key,node in [('scene',task.scene),('geometry',task.backend.geometry),('handle',handle.node)]:
            action=coin.SoGetBoundingBoxAction(coin.SbViewportRegion(*view.getSize()));action.apply(node);bounds[key]=(tuple(action.getBoundingBox().getMin()),tuple(action.getBoundingBox().getMax()))
        (Path(os.environ['PLUS_TEST_DIR'])/(kind+'-bounds.txt')).write_text(str(bounds)+'\n'+view.getCamera())
        if kind=='Revolve':
            field=task.end1['length'];center,axis,radial=handle.position()
            points=[center+App.Rotation(axis,angle).multVec(radial)*handle.radius for angle in (0,4,8,12,16,20)]
        else:
            field=task.dimensions['height'];point,axis=handle.position();handle.resize_visual()
            tip=3.5*handle.visual_scales[0].scaleFactor.getValue()[0]
            points=[point+axis*(tip+i) for i in range(6)]
        before=task.values[field]
        def screen(point):
            from TestOperationHandles import viewport_point
            return viewport_point(view,point)
        positions=[screen(point) for point in points];self.assertTrue(widget.rect().contains(positions[0]))
        win.raise_();win.activateWindow();widget.setFocus();QtGui.QCursor.setPos(widget.mapToGlobal(positions[0]));self.settle()
        hover=QtGui.QMouseEvent(QtCore.QEvent.MouseMove,QtCore.QPointF(positions[0]),QtCore.QPointF(widget.mapToGlobal(positions[0])),
                               QtCore.Qt.NoButton,QtCore.Qt.NoButton,QtCore.Qt.NoModifier)
        QtWidgets.QApplication.sendEvent(widget,hover);self.settle()
        QtTest.QTest.mousePress(widget,QtCore.Qt.LeftButton,QtCore.Qt.NoModifier,positions[0]);self.settle()
        try:
            if not handle.dragging:
                from pathlib import Path
                out=Path(os.environ['PLUS_TEST_DIR'])
                win.grab().save(str(out/(kind+'-handle.png')))
                view.saveImage(str(out/(kind+'-view.png')),900,800,'White')
                (out/(kind+'-handle.txt')).write_text(str(dict(closed=handle.closed,current=handle in task.backend.handles,pick=task.pick,point=str(positions[0]),widget=str(widget.size()),size=str(view.getSize()),position=str(handle.position()))))
            self.assertTrue(handle.dragging, f'Handle capture failed: closed={handle.closed}, current={handle in task.backend.handles}, pick={task.pick}, point={positions[0]}, viewport={widget.size()}')
            for position in positions[1:]:
                event=QtGui.QMouseEvent(QtCore.QEvent.MouseMove,QtCore.QPointF(position),QtCore.QPointF(widget.mapToGlobal(position)),
                                       QtCore.Qt.NoButton,QtCore.Qt.LeftButton,QtCore.Qt.NoModifier)
                QtWidgets.QApplication.sendEvent(widget,event);QtTest.QTest.qWait(20)
        finally:QtTest.QTest.mouseRelease(widget,QtCore.Qt.LeftButton,QtCore.Qt.NoModifier,positions[-1])
        self.settle();self.assertGreater(task.values[field],before+3);self.assertEqual(len(self.doc.Objects),count)

    def test_actual_revolve_viewport_handle(self):self.viewport_drag('Revolve')
    def test_actual_helix_viewport_handle(self):self.viewport_drag('Helix')

    def test_hidden_add_target_and_invalid_tool_overlay(self):
        for kind in self.kinds:
            with self.subTest(kind=kind):
                task=self.open(kind);task.ready=False
                body=self.owner.newObject('PartDesign::Body','Body');target=body.newObject('PartDesign::Feature','Target')
                target.Shape=Part.makeBox(8,25,4,App.Vector(-.5,-12,-2));self.doc.recompute()
                body.Visibility=False;target.Visibility=False;original=(body.Visibility,target.Visibility,target.ViewObject.Transparency,target.ViewObject.DisplayMode)
                task.modes['Add'].setChecked(True);task.links['target']=(target,'');task.automatic_target=None
                task.ready=True;task.refresh_fields();task.changed();task.render();self.settle()
                self.assertTrue(task.valid,str(task.preview_controller.error));self.assertIsNotNone(task.backend.geometry)
                self.assertEqual((body.Visibility,target.Visibility,target.ViewObject.Transparency,target.ViewObject.DisplayMode),original)
                task.modes['Subtract'].setChecked(True);task.changed();task.render();self.assertTrue(task.valid,task.status.text())
                expected,_,_=task.engine.evaluate(self.owner,task.refs,task.links,task.settings(),None)
                self.assertAlmostEqual(task.result_shape.Volume,expected.Volume)
                target.Placement.Base=App.Vector(100,0,0);self.doc.recompute();task.changed();task.render()
                self.assertFalse(task.valid);self.assertIsNotNone(task.tool_shape);self.assertIsNotNone(task.profile_highlight)
                task.display.setCurrentIndex(1);self.settle();self.assertIsNone(task.result_shape);self.assertFalse(task.completion.apply.isEnabled())
                task.reject();self.assertEqual((body.Visibility,target.Visibility,target.ViewObject.Transparency,target.ViewObject.DisplayMode),original)
