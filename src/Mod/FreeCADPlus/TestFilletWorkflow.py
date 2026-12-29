# SPDX-License-Identifier: LGPL-2.1-or-later
"""Regression for consuming task picks and explicit Plus Fillet edges."""
import unittest
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore, QtGui, QtTest, QtWidgets
from freecad_plus import curve_selection, document, extrusion, modeling, selection_toolbar
from TestFeatureCenteredModeling import TestFeatureCenteredModeling
from TestComponentModeling import accept_task, messages


class TestFilletWorkflow(unittest.TestCase):
    def setUp(self):
        TestFeatureCenteredModeling.setUp(self)
        Gui.activateWorkbench('PartDesignWorkbench')
        self.task = None
        self.intent = curve_selection.intent()
        curve_selection.apply(True)
        self.sketch = modeling.new_sketch(self.doc)
        points = [App.Vector(0,0,0), App.Vector(20,0,0), App.Vector(20,12,0), App.Vector(0,12,0)]
        for i in range(4):
            self.sketch.addGeometry(Part.LineSegment(points[i], points[(i+1)%4]), False)
        self.doc.recompute()
        self.solid = extrusion.save(self.doc, [(self.sketch,'')], {}, dict(extrusion.DEFAULTS,length=10))
        self.body = self.solid.getParentGeoFeatureGroup()

    def tearDown(self):
        if self.task and not self.task.closed:self.task.reject()
        curve_selection._controller.end_pick()
        QtTest.QTest.keyRelease(Gui.getMainWindow(),QtCore.Qt.Key_Shift)
        selection_toolbar.preferences().SetString('CurveIntent', self.intent)
        if Gui.activeDocument() and Gui.activeDocument().getInEdit():
            Gui.activeDocument().resetEdit();self.doc.abortTransaction()
        TestFeatureCenteredModeling.tearDown(self)

    def enter(self, target=None, sub='', command='PartDesign_Fillet'):
        Gui.Selection.clearSelection()
        if target:Gui.Selection.addSelection(target, sub)
        with messages() as errors:Gui.runCommand(command)
        self.assertFalse(errors, errors)
        QtTest.QTest.qWait(100)
        from freecad_plus import extrude_task,dressup_task
        self.task = extrude_task._active if isinstance(extrude_task._active,dressup_task.DressUpTask) else None
        if self.task:
            self.items=self.task.profiles;self.feature=None;self.button=None
            return self.task.links['target'][0]
        self.feature = Gui.activeDocument().getInEdit().Object
        self.button = Gui.getMainWindow().findChild(QtWidgets.QToolButton,'buttonRefSel')
        self.items = Gui.getMainWindow().findChild(QtWidgets.QListWidget,'listWidgetReferences')
        return self.feature

    def refs(self):return [Part.splitSubname(sub)[2] for _,sub in self.task.refs] if self.task else list(self.feature.Base[1])
    def source(self):return self.task.links['target'][0] if self.task else self.feature.Base[0]
    def all_edges(self):return self.task.all_edges.isChecked() if self.task else self.feature.UseAllEdges
    def shape(self):
        if not self.task:
            return self.feature.Shape
        # Connected selection can queue a preview after the last pick event.
        if self.task.scheduler.timer.isActive():
            self.task.scheduler.flush()
        self.assertIsNotNone(self.task.result_shape, self.task.status.text())
        return self.task.result_shape
    def activate(self):
        if self.task:self.task.activate_list()
        else:self.button.setChecked(True)

    def pick(self, edge, mode='Single Curve'):
        selection_toolbar.preferences().SetString('CurveIntent', mode)
        self.activate()
        controller = curve_selection._controller
        controller.picking = True
        QtCore.QTimer.singleShot(0, controller.end_pick)
        Gui.Selection.addSelection(self.solid, edge)
        QtTest.QTest.qWait(100)

    def clear(self):
        self.items.selectAll()
        if self.task:self.task.remove_profile()
        else:next(a for a in self.items.actions() if a.text()=='Remove').trigger()
        self.assertFalse(self.refs())

    def cancel(self):
        if self.task:self.task.reject();return
        box=next(box for box in Gui.getMainWindow().findChildren(QtWidgets.QDialogButtonBox)
                 if box.isVisible() and box.button(QtWidgets.QDialogButtonBox.Cancel))
        QtTest.QTest.mouseClick(box.button(QtWidgets.QDialogButtonBox.Cancel),QtCore.Qt.LeftButton)
        QtTest.QTest.qWait(50)

    def test_history_nickname_in_edge_target_and_appearance_lists(self):
        from freecad_plus import appearance_task, extrude_task, history_operations, panel
        self.solid.Label = 'Push cap'
        history_operations.set_nickname(self.solid, 'Locking sleeve', 'Extrude 01')
        self.enter(self.solid, 'Edge3')
        self.assertEqual(self.task.solid_label.text(), 'Solid: Locking sleeve')
        self.assertEqual(self.items.item(0).text(), 'Locking sleeve · Edge3')
        self.assertEqual(self.source(), self.solid)
        self.cancel()
        history_operations.set_nickname(self.solid, 'Panel bezel', 'Extrude 01')
        Gui.Selection.clearSelection()
        task = extrude_task.show()
        try:
            task.modes['Add'].click()
            task.pick = 'target'
            self.gesture(self.solid)
            self.assertEqual(task.fields['target'].text(), 'Panel bezel')
            self.assertEqual(task.links['target'], (self.solid, ''))
        finally:
            task.reject()
        key = panel.identity(self.solid)
        task = appearance_task.open_task(self.owner, ((key, ''),))
        try:
            self.assertEqual(task.form.catalog[key]['label'], 'Panel bezel')
            self.assertEqual(task.form.targets, [(key, None)])
        finally:
            task.reject()
        history_operations.set_nickname(self.solid, '', 'Extrude 01')
        self.assertEqual(history_operations.selection_label(self.solid, self.owner), 'Extrude 01')
        self.assertEqual(self.solid.Label, 'Extrude 01')

    def test_fillet_rim_keeps_uniform_finish_in_scene_and_on_disk(self):
        import os
        from pathlib import Path
        from pivy import coin
        from freecad_plus import appearance, dressup
        sketch = modeling.new_sketch(self.doc)
        sketch.addGeometry(Part.Circle(App.Vector(), App.Vector(0,0,1), 11), False)
        self.doc.recompute()
        base = extrusion.save(self.doc, [(sketch,'')], {}, dict(extrusion.DEFAULTS,length=10))
        red = (203/255, 33/255, 31/255)
        appearance.apply(self.owner, [(base,None)], red)
        self.assertEqual(len(base.ViewObject.ShapeAppearance), 3)
        rim = next('Edge'+str(i+1) for i,e in enumerate(base.Shape.Edges) if e.CenterOfMass.z > 9)
        result = dressup.save(self.doc, [(base,rim)], {'target':(base,'')}, dict(dressup.DEFAULTS,radius=2))

        def check(obj):
            self.assertEqual(len(obj.Shape.Faces), 4)
            self.assertEqual(len(obj.ViewObject.ShapeAppearance), 1)
            search = coin.SoSearchAction()
            search.setType(coin.SoMaterial.getClassTypeId())
            search.setInterest(coin.SoSearchAction.ALL)
            search.setSearchingAll(True)
            search.apply(obj.ViewObject.RootNode)
            nodes = [p.getTail() for p in search.getPaths() if str(p.getTail().getName()) == 'ShapeMaterial']
            self.assertTrue(nodes)
            for node in nodes:
                for actual, expected in zip(node.diffuseColor[0].getValue(), red):
                    self.assertAlmostEqual(actual, expected, delta=1/255)
        check(result)
        name = result.Name
        path = Path(os.environ['PLUS_TEST_DIR'])/'red-rim.cadprt'
        document.save_document(self.doc, path)
        App.closeDocument(self.doc.Name)
        self.doc = document.open_document(path)
        check(self.doc.getObject(name))

    def test_inheritance_does_not_flatten_distinct_finishes(self):
        from freecad_plus import appearance
        appearance.apply(self.owner, [(self.solid,None)], (.8,.1,.1))
        appearance.apply(self.owner, [(self.solid,2)], transparency=35)
        values = appearance.inherited_materials(self.solid)
        self.assertEqual(len(values), 6)
        self.assertAlmostEqual(values[1].Transparency, .35)
        self.assertAlmostEqual(values[0].Transparency, 0)
        appearance.apply(self.owner, [(self.solid,2)], (.1,.2,.8), transparency=0)
        values = appearance.inherited_materials(self.solid)
        self.assertEqual(len(values), 6)
        self.assertNotEqual(values[0].DiffuseColor, values[1].DiffuseColor)

    def test_whole_solid_and_empty_entry_require_explicit_edges(self):
        for selected in (self.solid, self.body, None):
            Gui.activeDocument().activeView().setActiveObject('pdbody',None)
            feature = self.enter(selected)
            self.assertEqual(self.source(),self.solid)
            self.assertFalse(self.refs());self.assertFalse(self.all_edges())
            self.assertTrue(self.task.pick=='profile' if self.task else self.button.isChecked());self.assertTrue(self.items.isEnabled())
            self.pick('Edge1');self.assertEqual(self.refs(),['Edge1'])
            self.assertTrue(self.shape().isValid())
            self.cancel()

    def test_clear_and_connected_pick_drains_native_notifications_once(self):
        self.enter(self.solid,'Edge1')
        for _ in range(3):
            self.clear()
            self.pick('Edge1','Connected Curves')
            self.assertEqual(set(self.refs()),{'Edge'+str(i) for i in range(1,13)})
            self.assertEqual(self.items.count(),12)
            self.assertFalse(self.all_edges())
            self.assertTrue(self.shape().isValid())
            self.assertFalse(curve_selection._controller.pending)
        self.clear();self.pick('Edge1')
        self.assertEqual(self.refs(),['Edge1'])
        volume=self.shape().Volume
        if self.task:self.assertTrue(self.task.accept());self.feature=self.task.result
        else:accept_task()
        name=self.feature.Name;identity=self.feature.ID
        self.doc.undo();self.assertIsNone(self.doc.getObject(name))
        self.doc.redo();self.assertEqual(self.doc.getObject(name).ID,identity)
        self.assertAlmostEqual(self.doc.getObject(name).Shape.Volume,volume)
        document.save_document(self.doc,self.output/'Fillet.cadprt')

    def test_tangent_pick_and_shared_chamfer_collector(self):
        for command in ('PartDesign_Fillet','PartDesign_Chamfer'):
            Gui.activeDocument().activeView().setActiveObject('pdbody',self.body)
            self.enter(self.solid,'Edge1',command)
            self.clear();self.pick('Edge1','Tangent Curves')
            self.assertEqual(self.refs(),['Edge1'])
            self.clear();self.pick('Edge1','Connected Curves')
            self.assertEqual(len(self.refs()),12)
            self.assertTrue(self.shape().isValid())
            self.cancel()

    def test_selected_solid_ignores_other_active_body(self):
        other=self.owner.newObject('PartDesign::Body','OtherBody')
        box=other.newObject('PartDesign::AdditiveBox','OtherBox');self.doc.recompute()
        Gui.activeDocument().activeView().setActiveObject('pdbody',other)
        feature=self.enter(self.solid,'Edge1')
        self.assertEqual(feature.getParentGeoFeatureGroup(),self.body)
        self.assertEqual(other.Tip,box)
        self.assertEqual(Gui.activeDocument().activeView().getActiveObject('pdbody'),other)

    def test_queued_chain_cannot_select_after_task_cancel(self):
        self.enter(self.solid,'Edge1');self.clear();self.activate()
        selection_toolbar.preferences().SetString('CurveIntent','Connected Curves')
        curve_selection._controller.picking=True
        Gui.Selection.addSelection(self.solid,'Edge1')
        self.cancel();Gui.Selection.clearSelection()
        QtTest.QTest.qWait(100)
        self.assertFalse(Gui.Selection.getSelection())
        self.assertFalse(curve_selection._controller.pending)

    def test_real_viewport_pick_after_clearing_edges(self):
        self.enter(self.solid,'Edge1');self.clear();self.activate()
        for obj in self.doc.Objects:
            if obj.TypeId in ('App::Origin','App::Line','App::Plane'):obj.Visibility=False
        selection_toolbar.preferences().SetString('CurveIntent','Connected Curves')
        view=Gui.activeDocument().activeView();view.setCameraType('Orthographic')
        view.setAnimationEnabled(False);view.viewTop();view.fitAll()
        view.getCameraNode().height=40;QtTest.QTest.qWait(150)
        widget=view.graphicsView().viewport();ratio=widget.devicePixelRatioF()
        screen=view.getPointOnScreen(App.Vector(10,0,10))
        position=QtCore.QPoint(round(screen[0]/ratio),widget.height()-1-round(screen[1]/ratio))
        event=QtGui.QMouseEvent(QtCore.QEvent.MouseMove,QtCore.QPointF(position),
                               QtCore.QPointF(widget.mapToGlobal(position)),QtCore.Qt.NoButton,
                               QtCore.Qt.NoButton,QtCore.Qt.NoModifier)
        QtWidgets.QApplication.sendEvent(widget,event);QtTest.QTest.qWait(80)
        QtTest.QTest.mouseClick(widget,QtCore.Qt.LeftButton,QtCore.Qt.NoModifier,position)
        QtTest.QTest.qWait(150)
        self.assertEqual(set(self.refs()),{'Edge'+str(i) for i in range(1,13)})
        self.assertTrue(self.shape().isValid())
        Gui.getMainWindow().findChild(QtWidgets.QDockWidget,'Tasks').grab().save(
            str(self.output/'fillet-after-clear.png'))

    def gesture(self, obj, sub='', remove=False, chain=False):
        from freecad_plus.selection_list import pick_intent
        controller = curve_selection._controller
        if chain:controller.picking = True
        with pick_intent(remove):Gui.Selection.addSelection(obj, sub)
        # Release modifier before queued chain delivery; intent must survive.
        controller.end_pick()
        QtTest.QTest.qWait(100)

    def test_shift_native_lists_and_delayed_chain(self):
        for command in ('PartDesign_Fillet', 'PartDesign_Chamfer', 'PartDesign_Draft'):
            self.enter(self.solid, command=command)
            self.clear()
            refs = ['Face1','Face2'] if command.endswith('Draft') else ['Edge1','Edge2']
            selection_toolbar.preferences().SetString('CurveIntent','Single Curve')
            self.gesture(self.solid,refs[0]);self.gesture(self.solid,refs[1])
            self.gesture(self.solid,refs[0])
            self.assertEqual(self.refs(),refs)
            self.gesture(self.solid,refs[0],True);self.assertEqual(self.refs(),[refs[1]])
            self.gesture(self.solid,refs[0],True);self.assertEqual(self.refs(),[refs[1]])
            self.gesture(self.solid,refs[1],True);self.assertFalse(self.refs())
            if not command.endswith('Draft'):
                selection_toolbar.preferences().SetString('CurveIntent','Connected Curves')
                self.gesture(self.solid,'Edge1',chain=True);self.assertEqual(len(self.refs()),12)
                self.gesture(self.solid,'Edge1',chain=True);self.assertEqual(len(self.refs()),12)
                self.gesture(self.solid,'Edge1',True,True);self.assertFalse(self.refs())
                self.assertFalse(curve_selection._controller.pending)
                self.assertFalse(curve_selection._controller.busy)
            if command.endswith('Draft'):
                for button_name,sub,prop in (('buttonPlane','Face3','NeutralPlane'),('buttonLine','Edge1','PullDirection')):
                    button=Gui.getMainWindow().findChild(QtWidgets.QToolButton,button_name)
                    button.setChecked(True)
                    self.gesture(self.solid,sub);self.assertEqual(getattr(self.feature,prop)[0],self.solid)
                    self.gesture(self.solid,sub,True);self.assertIsNone(getattr(self.feature,prop))
                    self.gesture(self.solid,sub,True);self.assertIsNone(getattr(self.feature,prop))
            self.cancel()

    def test_shift_python_profiles_and_single_references(self):
        from freecad_plus import extrude_task,revolve_task,loft_task,thicken_task,shell_task
        other = modeling.new_sketch(self.doc)
        for geo in self.sketch.Geometry:other.addGeometry(geo,False)
        other.Placement.Base.z=20;self.doc.recompute()
        third = modeling.new_sketch(self.doc)
        for geo in self.sketch.Geometry:third.addGeometry(geo,False)
        third.Placement.Base.z=30;self.doc.recompute()
        sheet=self.owner.newObject('Part::Feature','Sheet');sheet.Shape=Part.makePlane(8,8);self.doc.recompute()
        for module,refs in ((extrude_task,[(self.sketch,'Edge1'),(self.sketch,'Edge2')]),
                            (revolve_task,[(self.sketch,'Edge1'),(self.sketch,'Edge2')]),
                            (loft_task,[(self.sketch,''),(other,''),(third,'')]),
                            (thicken_task,[(sheet,'Face1')]),
                            (shell_task,[(self.solid,'Face1'),(self.solid,'Face2')])):
            Gui.Selection.clearSelection();task=module.show()
            try:
                if module in (extrude_task,revolve_task):task.outputs['Sheet'].click()
                for obj,sub in refs:self.gesture(obj,sub)
                expected=list(task.refs);self.assertEqual(len(expected),len(refs),(module.__name__,task.status.text()))
                self.gesture(*refs[0]);self.assertEqual(task.refs,expected)
                self.gesture(*refs[0],remove=True);self.assertEqual(task.refs,expected[1:])
                self.gesture(*refs[0],remove=True);self.assertEqual(task.refs,expected[1:])
                self.gesture(*refs[0]);self.assertEqual(task.refs,expected[1:]+expected[:1])
            finally:task.reject()
        task=extrude_task.show()
        try:
            task.modes['Add'].click();task.pick='target'
            self.gesture(self.solid);self.assertEqual(task.links['target'],(self.solid,''))
            task.pick='target';self.gesture(self.solid,remove=True)
            self.assertNotIn('target',task.links);task.changed();self.assertNotIn('target',task.links)
            task.pick='target';self.gesture(self.solid,remove=True);self.assertNotIn('target',task.links)
        finally:task.reject()

    def test_shift_placement_references_and_history_clicks(self):
        from freecad_plus import plane_task,sketch_task,panel,loft_task
        xy=next(o for o in self.owner.Origin.OriginFeatures if o.Role=='XY_Plane')
        xz=next(o for o in self.owner.Origin.OriginFeatures if o.Role=='XZ_Plane')
        point=self.owner.newObject('Part::Feature','Point');point.Shape=Part.Vertex(App.Vector(2,3,0));self.doc.recompute()
        for module in (plane_task,sketch_task):
            Gui.Selection.clearSelection();task=module.show()
            try:
                self.gesture(xy);self.gesture(xy);self.assertEqual(task.refs,[(xy,'')])
                self.gesture(xz);self.assertEqual(task.refs,[(xz,'')])
                self.gesture(xy,remove=True);self.assertEqual(task.refs,[(xz,'')])
                self.gesture(xz,remove=True);self.assertFalse(task.refs)
                self.gesture(xy);task.pick_target='origin'
                self.gesture(point,'Vertex1');self.gesture(point,'Vertex1');self.assertEqual(len(task.origin_refs),1)
                self.gesture(point,'Vertex1',True);self.assertFalse(task.origin_refs)
                task.pick_target='axis';self.gesture(self.sketch,'Edge1');self.gesture(self.sketch,'Edge1')
                self.assertEqual(len(task.axis_refs),1);self.gesture(self.sketch,'Edge1',True);self.assertFalse(task.axis_refs)
            finally:task.reject()
        other=modeling.new_sketch(self.doc);other.addGeometry(Part.Circle(App.Vector(),App.Vector(0,0,1),2),False)
        third=modeling.new_sketch(self.doc);third.addGeometry(Part.Circle(App.Vector(),App.Vector(0,0,1),3),False)
        other.Placement.Base.z=20;third.Placement.Base.z=30
        from freecad_plus import history_operations
        history_operations.set_nickname(other,'Upper ring','Sketch 02')
        self.doc.recompute();Gui.Selection.clearSelection();task=loft_task.show()
        try:
            p=panel._panel;p.refresh();QtTest.QTest.qWait(150);tree=p.trees[2]
            def click(obj,shift=False):
                p.refresh();QtTest.QTest.qWait(60)
                item=p._maps[2][('history',panel.identity(obj))];tree.scrollToItem(item)
                rect=tree.visualItemRect(item);pos=QtCore.QPoint(rect.left()+80,rect.center().y())
                QtTest.QTest.mouseClick(tree.viewport(),QtCore.Qt.LeftButton,
                                       QtCore.Qt.ShiftModifier if shift else QtCore.Qt.NoModifier,pos)
                QtTest.QTest.qWait(100)
            click(self.sketch);click(other);click(self.sketch)
            self.assertEqual([ref[0] for ref in task.refs],[self.sketch,other])
            self.assertIn('Upper ring', task.profiles.item(1).text())
            click(third)
            self.assertEqual([ref[0] for ref in task.refs],[self.sketch,other,third])
            click(other,True);self.assertEqual([ref[0] for ref in task.refs],[self.sketch,third])
            click(other,True);self.assertEqual([ref[0] for ref in task.refs],[self.sketch,third])
            # The ordered Loft collector requires a minimum of two profiles.
            click(self.sketch,True);self.assertEqual([ref[0] for ref in task.refs],[self.sketch,third])
        finally:task.reject()

    def test_real_shift_viewport_removes_connected_edges(self):
        self.enter(self.solid)
        for obj in self.doc.Objects:
            if obj.TypeId in ('App::Origin','App::Line','App::Plane','App::Point'):obj.Visibility=False
        selection_toolbar.preferences().SetString('CurveIntent','Connected Curves')
        view=Gui.activeDocument().activeView();view.setCameraType('Orthographic')
        view.setAnimationEnabled(False);view.viewTop();view.fitAll();view.getCameraNode().height=40
        QtTest.QTest.qWait(150)
        widget=view.graphicsView().viewport();ratio=widget.devicePixelRatioF()
        screen=view.getPointOnScreen(App.Vector(4,0,10))
        position=QtCore.QPoint(round(screen[0]/ratio),widget.height()-1-round(screen[1]/ratio))
        def click(shift=False):
            move=QtGui.QMouseEvent(QtCore.QEvent.MouseMove,QtCore.QPointF(position),
                QtCore.QPointF(widget.mapToGlobal(position)),QtCore.Qt.NoButton,QtCore.Qt.NoButton,QtCore.Qt.NoModifier)
            QtWidgets.QApplication.sendEvent(widget,move);QtTest.QTest.qWait(80)
            QtTest.QTest.mouseClick(widget,QtCore.Qt.LeftButton,
                                   QtCore.Qt.ShiftModifier if shift else QtCore.Qt.NoModifier,position)
            QtTest.QTest.qWait(150)
        click();self.assertEqual(len(self.refs()),12)
        click();self.assertEqual(len(self.refs()),12)
        click(True);self.assertFalse(self.refs())
        click(True);self.assertFalse(self.refs())
        click();self.assertEqual(len(self.refs()),12)
        self.assertTrue(self.shape().isValid())

    def test_real_shift_extrude_and_shell_viewport(self):
        from freecad_plus import extrude_task,shell_task
        selection_toolbar.preferences().SetString('CurveIntent','Single Curve')
        for module,point in ((extrude_task,App.Vector(4,0,0)),(shell_task,App.Vector(10,6,10))):
            for obj in self.doc.Objects:
                if obj.TypeId in ('App::Origin','App::Line','App::Plane','App::Point'):obj.Visibility=False
            self.sketch.Visibility=module is extrude_task
            self.solid.Visibility=module is shell_task;self.body.Visibility=module is shell_task
            Gui.Selection.clearSelection();task=module.show()
            try:
                if module is extrude_task:task.outputs['Sheet'].click()
                view=Gui.activeDocument().activeView();view.setCameraType('Orthographic')
                view.setAnimationEnabled(False);view.viewTop();view.fitAll();view.getCameraNode().height=40
                QtTest.QTest.qWait(150)
                widget=view.graphicsView().viewport();ratio=widget.devicePixelRatioF()
                screen=view.getPointOnScreen(point)
                pos=QtCore.QPoint(round(screen[0]/ratio),widget.height()-1-round(screen[1]/ratio))
                def click(shift=False):
                    move=QtGui.QMouseEvent(QtCore.QEvent.MouseMove,QtCore.QPointF(pos),
                        QtCore.QPointF(widget.mapToGlobal(pos)),QtCore.Qt.NoButton,QtCore.Qt.NoButton,QtCore.Qt.NoModifier)
                    QtWidgets.QApplication.sendEvent(widget,move);QtTest.QTest.qWait(80)
                    QtTest.QTest.mouseClick(widget,QtCore.Qt.LeftButton,
                        QtCore.Qt.ShiftModifier if shift else QtCore.Qt.NoModifier,pos)
                    QtTest.QTest.qWait(150)
                click();self.assertEqual(len(task.refs),1,(module.__name__,task.status.text()))
                before=list(task.refs);click();self.assertEqual(task.refs,before)
                Gui.getMainWindow().findChild(QtWidgets.QDockWidget,'Tasks').grab().save(str(self.output/(task.title+'-selected.png')))
                click(True);self.assertFalse(task.refs)
                click(True);self.assertFalse(task.refs)
                if module is extrude_task:
                    for i in range(4):self.gesture(self.sketch,'Edge'+str(i+1))
                    screen=view.getPointOnScreen(App.Vector(10,6,0))
                    pos=QtCore.QPoint(round(screen[0]/ratio),widget.height()-1-round(screen[1]/ratio))
                    click(True);self.assertFalse(task.refs)
                    self.gesture(self.sketch)
                    self.gesture(self.sketch,'Edge1');self.assertEqual(task.refs,[(self.sketch,'')])
                    screen=view.getPointOnScreen(App.Vector(4,0,0))
                    pos=QtCore.QPoint(round(screen[0]/ratio),widget.height()-1-round(screen[1]/ratio))
                    click(True);self.assertEqual(len(task.refs),3)
                    task.clear_profile()
                Gui.getMainWindow().findChild(QtWidgets.QDockWidget,'Tasks').grab().save(str(self.output/(task.title+'-removed.png')))
            finally:task.reject()

    def test_legacy_whole_solid_still_offers_native_all_edges(self):
        legacy=App.newDocument('LegacyFillet')
        body=legacy.addObject('PartDesign::Body','Body')
        box=body.newObject('PartDesign::AdditiveBox','Box');legacy.recompute()
        Gui.activeDocument().activeView().setActiveObject('pdbody',body)
        feature=self.enter(box)
        self.assertTrue(feature.UseAllEdges);self.assertEqual(len(feature.Base[1]),12)
        self.cancel();App.closeDocument(legacy.Name)
