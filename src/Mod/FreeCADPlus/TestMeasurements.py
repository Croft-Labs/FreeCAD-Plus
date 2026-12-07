# SPDX-License-Identifier: LGPL-2.1-or-later
import os
import unittest
from pathlib import Path
import FreeCAD as App,FreeCADGui as Gui,Part
from PySide6 import QtCore,QtGui,QtWidgets,QtTest
from freecad_plus import document,editing,measurements,measurement_task,panel,quantity_links,quantity_fields,dimension_actions


class TestMeasurements(unittest.TestCase):
    def setUp(self):
        self.before=set(App.listDocuments())
        self.doc=document.new_document('MeasureTest');self.root=document.validate(self.doc);self.owner=self.root.Definitions[0]
        editing.edit((self.root.Group[0],))
        self.box=self.owner.newObject('Part::Feature','Box');self.box.Shape=Part.makeBox(25.4,12.7,6.35);self.doc.recompute()
        Gui.Selection.clearSelection()
    def tearDown(self):
        for task in (measurement_task._popup,measurement_task._active):
            if task:task.reject()
        Gui.Selection.clearSelection()
        for name in set(App.listDocuments())-self.before:App.closeDocument(name)
        QtTest.QTest.qWait(30)
    def test_native_evaluation_without_document_mutations(self):
        before=[o.Name for o in self.doc.Objects];undo=self.doc.UndoCount
        self.doc.openTransaction('Parent task')
        self.box.Label='Pending change'
        self.assertTrue(self.doc.HasPendingTransaction)
        undo=self.doc.UndoCount
        mode,values=measurements.evaluate([(self.box,'Edge1')],'Length')
        self.assertEqual(mode,'Length');self.assertGreater(values['Length'].Value,0)
        mode,values=measurements.evaluate([(self.box,'Face1'),(self.box,'Face2')],'Distance')
        self.assertAlmostEqual(values['Distance'].Value,25.4)
        self.assertEqual(before,[o.Name for o in self.doc.Objects]);self.assertEqual(undo,self.doc.UndoCount);self.assertEqual(App.ActiveDocument,self.doc)
        self.assertTrue(self.doc.HasPendingTransaction);self.doc.abortTransaction()

    def plane_pair(self):
        from freecad_plus import planes
        xy=next(o for o in self.owner.Origin.OriginFeatures if o.Role=='XY_Plane')
        return xy,planes.save(self.doc,[(xy,'')],10)

    def history_pick(self,obj,modifiers=QtCore.Qt.NoModifier):
        widget=panel.show_panel();widget.refresh();widget.tabs.setCurrentIndex(2)
        tree=widget.trees[2];tree.expandAll()
        item=next(item for item in widget._maps[2].values() if item.data(0,panel._ROLE).kind=='history' and panel.lookup(item.data(0,panel._ROLE).ref)==obj)
        tree.scrollToItem(item);QtTest.QTest.qWait(50)
        rect=tree.visualItemRect(item)
        x=tree.columnViewportPosition(0)+tree.columnWidth(0)-15
        QtTest.QTest.mouseClick(tree.viewport(),QtCore.Qt.LeftButton,modifiers,QtCore.QPoint(x,rect.center().y()))
        QtTest.QTest.qWait(60)

    def test_origin_plane_distance_angle_saved_recompute_and_reopen(self):
        xy,offset=self.plane_pair();xz=next(o for o in self.owner.Origin.OriginFeatures if o.Role=='XZ_Plane')
        before=[o.Name for o in self.doc.Objects];undo=self.doc.UndoCount
        mode,values,points=measurements.evaluate([(offset,''),(xy,'')],with_positions=True)
        self.assertEqual(mode,'Distance');self.assertAlmostEqual(values['Distance'].Value,10)
        self.assertTrue(all(p.Length<100 for p in points));self.assertLess(measurements.center((xy,'')).Length,1e-7)
        self.assertAlmostEqual(measurements.evaluate([(xy,''),(xz,'')],'Angle')[1]['Angle'].Value,90)
        self.assertEqual([o.Name for o in self.doc.Objects],before);self.assertEqual(self.doc.UndoCount,undo)
        obj=measurements.save(self.doc,self.owner,[(offset,''),(xy,'')],'Distance','mm')
        self.assertEqual(measurements.references(obj),[(offset,''),(xy,'')])
        self.doc.openTransaction('Move plane');offset.Offset=14;self.doc.recompute();self.doc.commitTransaction()
        self.assertAlmostEqual(obj.Distance.Value,14);self.doc.undo();self.doc.recompute();self.assertAlmostEqual(obj.Distance.Value,10)
        self.doc.redo();self.doc.recompute();self.assertAlmostEqual(obj.Distance.Value,14)
        name=obj.Name;file=Path(os.environ['PLUS_TEST_DIR'])/'origin-plane-measurement.cadprt'
        document.save_document(self.doc,file);App.closeDocument(self.doc.Name);self.doc=document.open_document(file)
        obj=self.doc.getObject(name);self.assertAlmostEqual(measurements.results(obj)['Distance'].Value,14)

    def test_measurement_history_picks_own_extrude_and_plane_workflows(self):
        from freecad_plus import extrude_task,plane_task
        xy,offset=self.plane_pair()
        sketch=self.owner.newObject('Sketcher::SketchObject','Profile');sketch.addGeometry(Part.Circle(App.Vector(),App.Vector(0,0,1),4),False);self.doc.recompute()
        for kind in ('Extrude','Plane'):
            Gui.Selection.clearSelection()
            if kind=='Extrude':Gui.Selection.addSelection(sketch);parent=extrude_task.show();field=parent.end1['length']
            else:parent=plane_task.show();field=parent.offset
            try:
                refs=list(parent.refs);selected=[(e.ObjectName,tuple(e.SubElementNames)) for e in Gui.Selection.getSelectionEx('*',0)]
                before=field.value();task=measurement_task.popup(field)
                self.history_pick(offset);self.history_pick(xy)
                self.assertEqual(task.refs,[(offset,''),(xy,'')],task.form.status.text());self.assertAlmostEqual(task.values['Distance'].Value,10)
                self.assertEqual(parent.refs,refs);self.assertEqual([(e.ObjectName,tuple(e.SubElementNames)) for e in Gui.Selection.getSelectionEx('*',0)],selected)
                self.history_pick(xy);self.assertEqual(len(task.refs),2)
                self.history_pick(xy,QtCore.Qt.ShiftModifier);self.assertEqual(task.refs,[(offset,'')])
                self.history_pick(xy,QtCore.Qt.ShiftModifier);self.assertEqual(task.refs,[(offset,'')])
                self.history_pick(xy);task.form.picks.setCurrentRow(0);task.remove();self.assertEqual(task.refs,[(xy,'')])
                task.clear();self.assertEqual(task.form.picks.count(),0)
                self.history_pick(offset);self.history_pick(xy)
                if kind=='Extrude':
                    task.dialog.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'extrude-plane-measurement.png'))
                    self.assertTrue(task.accept(),task.form.status.text());self.assertAlmostEqual(field.value(),10)
                else:task.reject();self.assertEqual(field.value(),before)
                self.assertEqual(parent.refs,refs)
            finally:
                if measurement_task._popup:measurement_task._popup.reject()
                parent.reject()

    def test_measurement_viewer_preempts_parent_region_and_shift(self):
        from freecad_plus import extrude_task
        xy,offset=self.plane_pair();self.box.Visibility=False
        sketch=self.owner.newObject('Sketcher::SketchObject','Profile');sketch.addGeometry(Part.Circle(App.Vector(),App.Vector(0,0,1),15),False);sketch.Placement.Base.z=20;self.doc.recompute()
        Gui.Selection.clearSelection();Gui.Selection.addSelection(sketch);parent=extrude_task.show()
        try:
            view=Gui.activeDocument().activeView();view.setAnimationEnabled(False);view.viewAxonometric()
            xy.Visibility=True;offset.Visibility=True;view.fitAll();QtTest.QTest.qWait(200)
            task=measurement_task.popup(parent.end1['length']);task.form.mode.setCurrentText('Distance');task.dialog.move(30,70);QtTest.QTest.qWait(150)
            widget=view.graphicsView().viewport();ratio=widget.devicePixelRatioF();hits={}
            for x in range(25,round(widget.width()*ratio)-25,12):
                for y in range(25,round(widget.height()*ratio)-25,12):
                    info=view.getObjectInfo((x,y))
                    if not info:continue
                    obj=self.doc.getObject(info['Object']);obj=obj.getSubObject(info.get('Component',''),1) if info.get('Component') else obj
                    if obj in (xy,offset) and obj.Name not in hits:hits[obj.Name]=(x,y)
                if len(hits)==2:break
            self.assertEqual(len(hits),2,'Both planes must be pickable in the real viewer')
            parent_calls=[];original=parent.pick_region_at
            def record(*args,**kwargs):parent_calls.append(args);return original(*args,**kwargs)
            parent.pick_region_at=record
            def click(obj,modifiers=QtCore.Qt.NoModifier):
                x,y=hits[obj.Name];QtTest.QTest.mouseClick(widget,QtCore.Qt.LeftButton,modifiers,QtCore.QPoint(round(x/ratio),widget.height()-1-round(y/ratio)));QtTest.QTest.qWait(80)
            click(offset);click(xy)
            self.assertEqual(task.form.picks.count(),2,task.form.status.text());self.assertAlmostEqual(task.values['Distance'].Value,10)
            self.assertFalse(parent_calls,'The parent must not consume measurement viewer clicks')
            click(xy,QtCore.Qt.ShiftModifier);self.assertEqual(task.form.picks.count(),1)
            click(xy,QtCore.Qt.ShiftModifier);self.assertEqual(task.form.picks.count(),1)
            click(xy);self.assertEqual(task.form.picks.count(),2)
            self.assertEqual(parent.refs,[(sketch,'')]);task.reject()
            click(offset);self.assertTrue(parent_calls,'Closing the utility must restore parent picking')
        finally:
            if measurement_task._popup:measurement_task._popup.reject()
            parent.reject()

    def test_plane_measurement_link_drives_extrude_and_saved_edit(self):
        from freecad_plus import extrude_task
        xy,offset=self.plane_pair()
        sketch=self.owner.newObject('Sketcher::SketchObject','Profile');sketch.addGeometry(Part.Circle(App.Vector(),App.Vector(0,0,1),3),False);self.doc.recompute()
        Gui.Selection.clearSelection();Gui.Selection.addSelection(sketch);parent=extrude_task.show()
        try:
            task=measurement_task.popup(parent.end1['length']);self.history_pick(offset);self.history_pick(xy)
            task.form.save.setChecked(True);task.form.link.setChecked(True)
            self.assertTrue(task.accept(),task.form.status.text())
            self.assertFalse(any(measurements.is_measurement(o) for o in self.doc.Objects))
            accepted=parent.accept();self.assertTrue(accepted,parent.status.text() if not accepted else '');feature=parent.result
        finally:
            if measurement_task._popup:measurement_task._popup.reject()
            if not parent.closed:parent.reject()
        measured=next(o for o in self.doc.Objects if measurements.is_measurement(o))
        self.assertEqual(measurements.references(measured),[(offset,''),(xy,'')]);self.assertAlmostEqual(feature.Shape.BoundBox.ZLength,10)
        offset.Offset=14;self.doc.recompute();self.assertAlmostEqual(measured.Distance.Value,14);self.assertAlmostEqual(feature.Shape.BoundBox.ZLength,14)
        volume=feature.Shape.Volume;task=editing.edit_feature(self.doc,feature)
        self.assertAlmostEqual(task.end1['length'].value(),14)
        popup=measurement_task.popup(task.end1['length']);self.history_pick(offset);self.history_pick(xy);popup.reject();task.reject()
        self.assertAlmostEqual(feature.Shape.Volume,volume)
        name=feature.Name;file=Path(os.environ['PLUS_TEST_DIR'])/'measured-extrude.cadprt';document.save_document(self.doc,file)
        App.closeDocument(self.doc.Name);self.doc=document.open_document(file);feature=self.doc.getObject(name)
        self.assertAlmostEqual(feature.Shape.BoundBox.ZLength,14)
    def test_save_units_history_edit_and_cancel(self):
        obj=measurements.save(self.doc,self.owner,[(self.box,'Face1'),(self.box,'Face2')],'Distance','in','Gap')
        self.assertEqual(obj.DisplayUnit,'in');self.assertIn(obj,document.history(self.doc,self.owner));document.validate(self.doc)
        task=measurement_task.show(obj);self.assertEqual(task.form.units.currentText(),'in');task.form.units.setCurrentText('cm');task.reject();self.assertEqual(obj.DisplayUnit,'in')
        obj2=measurements.save(self.doc,self.owner,[(self.box,'Edge1')],'Length','mm','Edge')
        rows=panel.snapshot(self.doc,self.owner,()) if hasattr(panel,'snapshot') else None
        widget=panel.show_panel();widget.refresh();groups=[r for r in widget._maps[2].values() if r.data(0,panel._ROLE).kind=='measurement_group']
        self.assertEqual(len(groups),1);self.assertEqual(groups[0].childCount(),2)
        widget.tabs.setCurrentIndex(2);groups[0].setExpanded(True);QtTest.QTest.qWait(80)
        widget.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'history-measurements.png'))
        groups[0].setExpanded(False);widget.refresh();self.assertFalse(groups[0].isExpanded())
        path=Path(os.environ['PLUS_TEST_DIR'])/'measure.cadprt';document.save_document(self.doc,path);name=obj.Name
        App.closeDocument(self.doc.Name);self.doc=document.open_document(path);obj=self.doc.getObject(name)
        self.assertEqual(obj.DisplayUnit,'in');self.assertAlmostEqual(obj.Distance.Value,25.4)
    def test_task_apply_reset_done_and_cancel(self):
        task=measurement_task.show();task.addSelection(self.doc.Name,self.box.Name,'Edge1');task.form.units.setCurrentText('in')
        QtTest.QTest.qWait(60);task.form.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'measurement-task.png'))
        self.assertTrue(task.apply(),task.form.status.text());obj=task.result
        self.assertEqual(obj.DisplayUnit,'in');self.assertFalse(task.refs);self.assertEqual(task.form.mode.currentText(),'Auto');self.assertEqual(task.form.units.currentText(),'mm')
        task.form.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'measurement-reset.png'))
        task.addSelection(self.doc.Name,self.box.Name,'Edge2');task.reject();self.assertEqual(len([o for o in self.doc.Objects if measurements.is_measurement(o)]),1)
    def test_native_quantity_reference_recompute_and_cycle(self):
        var=self.owner.newObject('App::VarSet','Variables');var.addProperty('App::PropertyLength','Pitch');var.Pitch='1 in'
        feature=self.owner.newObject('Part::Feature','Target');feature.Shape=Part.makeBox(1,1,1);feature.addProperty('App::PropertyLength','Length')
        field=quantity_fields.QuantityNumber();field.setRange(0,1000)
        dimension_actions.set_field(field,var.Pitch,'in',quantity_links.reference(var,'Pitch'))
        quantity_fields.save(feature,quantity_fields.units({'Length':field}));self.doc.recompute();self.assertAlmostEqual(feature.Length.Value,25.4)
        var.Pitch='2 in';self.doc.recompute();self.assertAlmostEqual(feature.Length.Value,50.8)
        with self.assertRaises(ValueError):quantity_links.resolve(quantity_links.reference(feature,'Length'),self.doc,feature)

    def test_measurement_modes_and_free_points(self):
        circle=self.owner.newObject('Part::Feature','Circle');circle.Shape=Part.makeCircle(10)
        line=self.owner.newObject('Part::Feature','Line');line.Shape=Part.makeLine(App.Vector(),App.Vector(10,0,0))
        other=self.owner.newObject('Part::Feature','Other');other.Shape=Part.makeLine(App.Vector(),App.Vector(0,10,0));self.doc.recompute()
        cases=[('Radius',[(circle,'')],'Radius',10),('Angle',[(line,''),(other,'')],'Angle',90),
               ('Area',[(self.box,'Face1')],'Area',12.7*6.35),('Volume',[(self.box,'')],'Volume',25.4*12.7*6.35),
               ('Position',[(self.box,'Vertex1')],'X',self.box.Shape.Vertexes[0].Point.x)]
        for mode,refs,key,expected in cases:
            with self.subTest(mode=mode):self.assertAlmostEqual(measurements.evaluate(refs,mode)[1][key].Value,expected)
        refs=[(self.box,'Face1'),(self.box,'Face2')];points=[App.Vector(1,2,3),App.Vector(4,6,3)]
        self.assertAlmostEqual(measurements.evaluate(refs,'Distance Free',points=points)[1]['Distance'].Value,5)
        obj=measurements.save(self.doc,self.owner,refs,'Distance Free','in',points=points)
        task=measurement_task.show(obj);self.assertAlmostEqual(task.values['Distance'].Value,5);task.reject()

    def test_pending_pattern_measurement_not_duplicated_on_edit(self):
        from freecad_plus import transform_task
        task=transform_task.show('Linear pattern');task.addSelection(self.doc.Name,self.box.Name,'')
        popup=measurement_task.popup(task.form.steps[0].value);popup.addSelection(self.doc.Name,self.box.Name,'Edge1')
        popup.form.save.setChecked(True);popup.form.link.setChecked(True)
        self.assertTrue(popup.accept(),popup.form.status.text());self.assertTrue(task.apply(),task.form.status.text())
        feature=task.results[0];task.reject()
        self.assertEqual(len([o for o in self.doc.Objects if measurements.is_measurement(o)]),1)
        task=transform_task.show(feature=feature);self.assertTrue(task.apply(),task.form.status.text());task.reject()
        self.assertEqual(len([o for o in self.doc.Objects if measurements.is_measurement(o)]),1)
    def test_variable_picker_and_measurement_reuse(self):
        var=self.owner.newObject('App::VarSet','Variables');var.addProperty('App::PropertyLength','Pitch');var.Pitch='1 in';var.addProperty('App::PropertyAngle','Draft');var.Draft=5
        field=quantity_fields.QuantityNumber();field.setRange(0,1000)
        from freecad_plus.variable_task import Popup
        dialog=Popup(field);dialog.show();QtTest.QTest.qWait(40);dialog.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'variables.png'))
        self.assertEqual(sum(not dialog.form.grid.isRowHidden(i) for i in range(dialog.form.grid.rowCount())),1);dialog.use();self.assertAlmostEqual(field.value(),25.4)
        measurement=measurements.save(self.doc,self.owner,[(self.box,'Face1'),(self.box,'Face2')],'Distance','in')
        task=measurement_task.popup(field);task.addSelection(self.doc.Name,measurement.Name,'');self.assertIs(task.existing,measurement)
        task.form.units.setCurrentText('cm')
        self.assertTrue(task.accept(),task.form.status.text());self.assertEqual(field._quantity_reference['object'],measurement.Name);self.assertEqual(field._unit,'cm')

    def test_actual_viewer_measurement_click_preserves_parent_selection(self):
        from freecad_plus import transform_task
        win=Gui.getMainWindow();win.showNormal();win.resize(1500,1000)
        measure=measurements.save(self.doc,self.owner,[(self.box,'Face1'),(self.box,'Face2')],'Distance','in','Width')
        view=Gui.activeDocument().activeView();view.setAnimationEnabled(False);view.viewTop();view.fitAll()
        parent=transform_task.show('Linear pattern');parent.addSelection(self.doc.Name,self.box.Name,'')
        dimension_actions.scan();QtTest.QTest.qWait(150)
        self.assertTrue(parent.form.steps[0].value.property('PlusDimensionActions'))
        parent.form.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'dimension-buttons.png'))
        # The shared parent has scrollable sections; its full minimum content
        # height need not fit in the dock. The popup must preserve this live task.
        self.assertTrue(parent.form.isVisible())
        task=measurement_task.popup(parent.form.steps[0].value);task.dialog.move(30,80);QtTest.QTest.qWait(150)
        self.assertEqual(task.shared_panel.completion.done.text(),'Use measurement')
        self.assertFalse(task.shared_panel.completion.apply.isVisible())
        scene=view.getSceneGraph();from pivy import coin
        search=coin.SoSearchAction();search.setType(coin.SoType.fromName('SoFrameLabel'));search.setInterest(coin.SoSearchAction.ALL);search.setSearchingAll(True);search.apply(measure.ViewObject.RootNode)
        hits=[];widget=view.graphicsView().viewport();ratio=widget.devicePixelRatioF()
        for path in search.getPaths():
            matrix=coin.SoGetMatrixAction(coin.SbViewportRegion(widget.width(),widget.height()));matrix.apply(path)
            point=matrix.getMatrix().multVecMatrix(coin.SbVec3f(0,0,0));screen=view.getPointOnScreen(App.Vector(*point.getValue()))
            for dx in range(-40,121,10):
                for dy in range(-30,31,10):
                    coords=(int(screen[0]+dx),int(screen[1]+dy));info=view.getObjectInfo(coords,0)
                    if info:
                        obj=self.doc.getObject(info['Object']);obj=obj.getSubObject(info.get('Component',''),1) if info.get('Component') else obj
                        if obj==measure:
                            nearby=[view.getObjectInfo((coords[0]+a,coords[1]+b),0) for a,b in ((-3,0),(3,0),(0,-3),(0,3))]
                            if all(item and item['Object']==info['Object'] and item.get('Component')==info.get('Component') for item in nearby):hits.append(coords);break
                if hits:break
            if hits:break
        self.assertTrue(hits,'The saved native annotation must be pickable in the viewer')
        captured=[]
        view.removeEventCallbackPivy(coin.SoMouseButtonEvent.getClassTypeId(),task.click)
        def capture(callback):
            coords=tuple(callback.getEvent().getPosition().getValue());captured.append((coords,view.getObjectInfo(coords)))
            task.viewer_click(callback)
        task.click=view.addEventCallbackPivy(coin.SoMouseButtonEvent.getClassTypeId(),capture)
        x,y=hits[0];position=QtCore.QPoint(round(x/ratio),widget.height()-1-round(y/ratio))
        QtTest.QTest.mouseClick(widget,QtCore.Qt.LeftButton,QtCore.Qt.NoModifier,position);QtTest.QTest.qWait(150)
        self.assertEqual(task.existing,measure,str((task.form.status.text(),hits,captured,ratio)));self.assertEqual(parent.refs,[(self.box,'')])
        task.dialog.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'viewer-measurement.png'))
        self.assertTrue(task.accept());self.assertEqual(parent.form.steps[0].value._quantity_reference['object'],measure.Name);parent.reject()

    def test_pattern_reference_survives_recompute_edit_and_undo(self):
        from freecad_plus import transform_task
        var=self.owner.newObject('App::VarSet','Variables');var.addProperty('App::PropertyLength','Pitch');var.Pitch='1 in'
        task=transform_task.show('Linear pattern');task.addSelection(self.doc.Name,self.box.Name,'')
        field=task.form.steps[0].value
        dimension_actions.set_field(field,var.Pitch,'in',quantity_links.reference(var,'Pitch'))
        self.assertTrue(task.apply(),task.form.status.text());feature=task.results[0];task.reject()
        before=feature.Shape.BoundBox.XLength;var.Pitch='2 in';self.doc.recompute()
        self.assertGreater(feature.Shape.BoundBox.XLength,before)
        task=transform_task.show(feature=feature)
        self.assertAlmostEqual(task.form.steps[0].value.value(),50.8)
        self.assertEqual(task.form.steps[0].value._quantity_reference['object'],var.Name);task.reject()

    def test_pending_popup_measurement_commits_with_parent_and_undo(self):
        from freecad_plus import plane_task
        task=plane_task.show();task.refs=[(self.owner.Origin.OriginFeatures[3],'')]
        popup=measurement_task.popup(task.offset);popup.addSelection(self.doc.Name,self.box.Name,'Edge1')
        popup.form.save.setChecked(True);popup.form.link.setChecked(True)
        self.assertTrue(popup.accept(),popup.form.status.text());self.assertFalse(any(measurements.is_measurement(o) for o in self.doc.Objects))
        task.reject();self.assertFalse(any(measurements.is_measurement(o) for o in self.doc.Objects))
        feature=self.owner.newObject('Part::Feature','Target');feature.Shape=Part.makeBox(1,1,1);feature.addProperty('App::PropertyLength','Length')
        field=quantity_fields.QuantityNumber();field.setRange(0,1000)
        popup=measurement_task.popup(field);popup.addSelection(self.doc.Name,self.box.Name,'Edge1');popup.form.save.setChecked(True);popup.form.link.setChecked(True)
        self.assertTrue(popup.accept(),popup.form.status.text())
        with document.transaction(self.doc,'Dimension'):
            quantity_fields.save(feature,quantity_fields.units({'Length':field}))
        self.assertEqual(len([o for o in self.doc.Objects if measurements.is_measurement(o)]),1)
        self.doc.undo();self.assertFalse(any(measurements.is_measurement(o) for o in self.doc.Objects))

    def test_native_bound_dimension_actions_and_expression(self):
        var=self.owner.newObject('App::VarSet','Variables');var.addProperty('App::PropertyLength','Pitch');var.Pitch='1 in'
        feature=self.owner.newObject('Part::Feature','Target');feature.Shape=Part.makeBox(1,1,1);feature.addProperty('App::PropertyLength','Length')
        form=QtWidgets.QWidget();layout=QtWidgets.QFormLayout(form);field=Gui.UiLoader().createWidget('Gui::QuantitySpinBox');field.setProperty('unit','mm')
        field.setProperty('binding',self.doc.Name+'#'+feature.Name+'.Length');layout.addRow('Length',field)
        dimension_actions.attach(field);self.assertEqual(len(form.findChildren(QtWidgets.QToolButton)),3)
        self.doc.openTransaction('Native edit')
        dimension_actions.set_field(field,var.Pitch,'in',quantity_links.reference(var,'Pitch'));self.doc.recompute();self.assertAlmostEqual(feature.Length.Value,25.4,msg=field._formula_controller.status.text())
        self.doc.abortTransaction();self.assertFalse(feature.ExpressionEngine);form.close()

    def test_position_and_center_of_mass_links_and_missing_sources(self):
        for mode,sub,expected in (('Position','Vertex1',0),('Center of mass','',12.7)):
            obj=measurements.save(self.doc,self.owner,[(self.box,sub)],mode,'in')
            ref=quantity_links.reference(obj,'X');self.assertAlmostEqual(quantity_links.resolve(ref)[2].Value,expected)
            feature=self.owner.newObject('Part::Feature','Target');feature.addProperty('App::PropertyLength','Length')
            quantity_links.apply(feature,{'@reference:Length':__import__('json').dumps(ref)})
            self.doc.recompute();self.assertAlmostEqual(feature.Length.Value,expected)
        distance=measurements.save(self.doc,self.owner,[(self.box,'Face1'),(self.box,'Face2')],'Distance','in')
        ref=quantity_links.reference(distance,'Distance');self.doc.removeObject(self.box.Name)
        with self.assertRaises((ValueError,RuntimeError,ReferenceError)):quantity_links.resolve(ref)

    def test_mesh_and_sketch_recipe_links_recompute(self):
        from freecad_plus import mesh_task,mesh_shape,sketch_pattern_linked,sketch_pattern_edit
        from TestLinkedSketchPattern import options
        import Sketcher
        var=self.owner.newObject('App::VarSet','Variables');var.addProperty('App::PropertyLength','Deviation');var.Deviation='.01 in'
        task=mesh_task.show();field=task.form.controls['spinSurfaceDeviation']
        dimension_actions.set_field(field,var.Deviation,'in',quantity_links.reference(var,'Deviation'))
        task.addSelection(self.doc.Name,self.box.Name,'');self.assertTrue(task.apply(),task.form.status.text());mesh=task.result;task.reject()
        var.Deviation='.02 in';self.doc.recompute()
        self.assertAlmostEqual(mesh_shape.linked_settings(mesh)['parameters']['LinearDeflection'],.508)
        sketch=self.owner.newObject('Sketcher::SketchObject','Sketch');sketch.addGeometry(Part.Circle(App.Vector(),App.Vector(0,0,1),2))
        field=quantity_fields.QuantityNumber();field.setRange(0,1000)
        dimension_actions.set_field(field,var.Deviation,'in',quantity_links.reference(var,'Deviation'))
        settings=options(3,.508);settings['d1']['units']=quantity_fields.units({'value':field})
        group=sketch_pattern_linked.save(sketch,[0],settings)
        var.Deviation='1 in';self.doc.recompute()
        self.assertAlmostEqual(sketch_pattern_edit.load(sketch,group)[2]['d1']['value'],25.4)
        self.assertAlmostEqual(max(g.Center.x for g in sketch.Geometry),50.8)

    def test_legacy_spacing_and_image_calibration_links(self):
        import json
        from freecad_plus import sketch_pattern,reference_image
        from TestLinkedSketchPattern import options
        var=self.owner.newObject('App::VarSet','Variables');var.addProperty('App::PropertyLength','Pitch');var.Pitch='10 mm'
        metadata={'known':'mm','@reference:known':json.dumps(quantity_links.reference(var,'Pitch'))}
        image=QtGui.QImage(100,50,QtGui.QImage.Format_RGB32);image.fill(QtGui.QColor('white'))
        path=Path(os.environ['PLUS_TEST_DIR'])/'calibration.png';image.save(str(path))
        state=reference_image.defaults();state.update(calibration_distance=10,units=metadata)
        obj=reference_image.save(self.doc,str(path),None,100,50,state)
        sketch=self.owner.newObject('Sketcher::SketchObject','LegacySketch');sketch.addGeometry(Part.Circle(App.Vector(),App.Vector(0,0,1),2))
        settings=options(3,10);settings['d1']['units']={'value':'mm','@reference:value':json.dumps(quantity_links.reference(var,'Pitch'))}
        sketch_pattern.apply(sketch,[0],settings,True);var.Pitch='20 mm';self.doc.recompute()
        self.assertAlmostEqual(obj.XSize.Value,200);self.assertAlmostEqual(obj.YSize.Value,100)
        drivers=[c.Value for c in sketch.Constraints if c.PatternDriver]
        self.assertTrue(drivers);self.assertTrue(all(abs(v-20)<1e-6 for v in drivers))
