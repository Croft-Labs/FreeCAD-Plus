# SPDX-License-Identifier: LGPL-2.1-or-later
import os,unittest
from pathlib import Path
import FreeCAD as App,FreeCADGui as Gui,Part
from PySide6 import QtCore,QtWidgets,QtTest
from freecad_plus import (document,editing,modeling,extrusion,extrude_task,planes,plane_task,
                         result_names,derived_geometry,clone_task,transforms,transform_task,
                         mesh_shape,mesh_task,trim_task,trim_body,sketch_task)


class TestResultNames(unittest.TestCase):
    def setUp(self):
        self.before=set(App.listDocuments());Gui.Selection.clearSelection()
        self.doc=document.new_document('ResultNames');self.owner=document.validate(self.doc).Definitions[0]
        self.owner.Label='Bracket';editing.edit((document.validate(self.doc).Group[0],))
        with document.transaction(self.doc,'Fixture'):
            self.box=self.owner.newObject('Part::Feature','Box');self.box.Shape=Part.makeBox(20,15,10)
            self.sketch=self.owner.newObject('Sketcher::SketchObject','Profile')
            self.sketch.addGeometry(Part.Circle(App.Vector(),App.Vector(0,0,1),3),False)

    def tearDown(self):
        from freecad_plus import operation_task
        if operation_task._active:operation_task._active.reject()
        for module in (extrude_task,plane_task,sketch_task,clone_task,transform_task,mesh_task,trim_task):
            task=getattr(module,'_active',None)
            if task:task.reject()
        if Gui.activeDocument() and Gui.activeDocument().getInEdit():Gui.activeDocument().resetEdit()
        if Gui.Control.activeDialog():Gui.Control.closeDialog()
        for name in set(App.listDocuments())-self.before:App.closeDocument(name)
        QtTest.QTest.qWait(60)

    def type_name(self,field,value):
        field.setFocus();field.selectAll();QtTest.QTest.keyClicks(field,value)

    def test_result_labels_keep_spaces_on_paste_and_programmatic_input(self):
        form = QtWidgets.QWidget()
        names = result_names.Names(QtWidgets.QVBoxLayout(form), self.owner, 'Plane')
        names.field.setText('Main spar section')
        self.assertEqual(names.field.text(), 'Main spar section')
        self.assertEqual(names.value(), 'Main spar section')
        self.assertEqual(result_names.checked('Ref Image 03'), 'Ref Image 03')
        self.assertEqual(result_names.defaults(self.owner, ['Plane', 'Plane']), ['Plane_01', 'Plane_02'])
        self.assertEqual(result_names.defaults(self.owner, ['Reference image'] * 3)[2], 'Ref_Image_03')

    def test_native_file_occurrence_has_no_definition_history(self):
        host = QtWidgets.QWidget()
        QtWidgets.QVBoxLayout(host)
        root = document.validate(self.doc)
        result_names.native_open([host], root.Group[0])
        self.assertIsNone(host.findChild(result_names.Names))
        with self.assertRaisesRegex(ValueError, 'does not belong'):
            document.history(self.doc, root)

    def test_default_preview_matches_native_allocation(self):
        for seed in ('Extrude','Revolve','Loft','Thicken'):
            for i in range(2):
                expected=result_names.defaults(self.owner,[seed])[0]
                obj=self.owner.newObject('Part::Feature',seed)
                self.assertEqual(expected,obj.Label)

    def test_extrude_name_undo_edit_cancel_and_save(self):
        task=extrude_task.ExtrudeTask();task.refs=[(self.sketch,'')];task.changed()
        self.type_name(task.names.field,'Mounting boss');undo=self.doc.UndoCount
        self.assertTrue(task.accept(),task.status.text());obj=task.result;name=obj.Name
        self.assertEqual(obj.Label,'Mounting boss');self.assertEqual(self.doc.UndoCount,undo+1)
        self.doc.undo();self.assertIsNone(self.doc.getObject(name));self.doc.redo();obj=self.doc.getObject(name)
        identity=obj.ID;volume=obj.Shape.Volume
        task=extrude_task.ExtrudeTask(obj);self.assertEqual(task.names.value(),'Mounting boss')
        self.type_name(task.names.field,'Discard');task.reject();self.assertEqual(obj.Label,'Mounting boss')
        task=extrude_task.ExtrudeTask(obj);self.type_name(task.names.field,'Final boss');self.assertTrue(task.accept())
        self.assertEqual(obj.ID,identity);self.assertAlmostEqual(obj.Shape.Volume,volume)
        file=Path(os.environ['PLUS_TEST_DIR'])/'named.cadprt';document.save_document(self.doc,file)
        App.closeDocument(self.doc.Name);self.doc=document.open_document(file)
        self.assertEqual(self.doc.getObject(name).Label,'Final boss')

    def test_blank_name_rejects_without_transaction(self):
        task=extrude_task.ExtrudeTask();task.refs=[(self.sketch,'')];task.changed();task.names.field.clear()
        state=(len(self.doc.Objects),self.doc.UndoCount)
        self.assertFalse(task.accept());self.assertIn('result name',task.status.text())
        self.assertEqual(state,(len(self.doc.Objects),self.doc.UndoCount));task.reject()

    def test_mesh_prefix_sequence_and_custom_edit(self):
        settings=dict(method=0,parameters=dict(LinearDeflection=.1,AngularDeflection=.5,Relative=False))
        a=mesh_shape.save(self.doc,[(self.box,'')],settings)
        b=mesh_shape.save(self.doc,[(self.box,'')],settings)
        self.assertEqual([a.Label,b.Label],['Bracket_Mesh001','Bracket_Mesh002'])
        mesh_shape.save(self.doc,[(self.box,'')],settings,a,result_name='Export mesh')
        self.assertEqual(a.Label,'Export mesh');self.assertEqual(b.Label,'Bracket_Mesh002')

    def test_plane_and_sketch_name_fields(self):
        for cls,seed in ((plane_task.PlaneTask,'Plane'),(sketch_task.SketchPlacementTask,'Sketch')):
            task=cls();self.assertEqual(task.names.value(),result_names.defaults(self.owner,[seed])[0]);task.reject()
        support=self.owner.Origin.OriginFeatures[3]
        refs=[(next(o for o in self.owner.Origin.OriginFeatures if o.Name.startswith('XY_Plane')),'')]
        obj=planes.save(self.doc,refs,result_name='Work plane');identity=obj.ID
        planes.save(self.doc,refs,feature=obj,result_name='Offset plane')
        self.assertEqual(obj.Label,'Offset plane');self.assertEqual(obj.ID,identity)

    def test_multi_extract_names_follow_sources(self):
        task=clone_task.GeometryTask(True);task.form.faces.click();task.form.join.setChecked(False)
        task.refs=[(self.box,'Face1'),(self.box,'Face2')];task.fields()
        self.assertEqual(task.names.values(),['extracted surface','extracted surface (2)'])
        self.type_name(task.names.fields[task.names.keys[1]],'Side wall')
        task.refs.reverse();task.fields();self.assertEqual(task.names.values()[0],'Side wall')
        undo=self.doc.UndoCount;self.assertTrue(task.accept())
        self.assertEqual(task.results[0].Label,'Side wall');self.assertEqual(self.doc.UndoCount,undo+1)

    def test_transform_per_result_labels_and_apply_reset(self):
        task=transform_task.show('Linear pattern');task.refs=[(self.box,'')]
        task.form.merge.setChecked(False);task.form.steps[0].count.setValue(3);task.refresh()
        self.assertEqual(len(task.names.keys),3)
        for i,key in enumerate(task.names.keys):self.type_name(task.names.fields[key],'Copy '+str(i+1))
        task.refresh();self.assertEqual(task.names.values(),['Copy 1','Copy 2','Copy 3'])
        self.assertTrue(task.apply(),task.form.status.text());objects=task.results
        self.assertEqual([o.Label for o in objects],['Copy 1','Copy 2','Copy 3']);self.assertEqual(len(task.names.keys),1)
        task.reject();task=transform_task.show('Linear pattern',objects[0]);task.refresh()
        self.assertEqual(task.names.values(),['Copy 1','Copy 2','Copy 3']);task.reject()

    def test_trim_name_is_atomic_and_resets(self):
        task=trim_task.show();task.target=(self.box,'');task.form.mode.setCurrentIndex(1);task.form.offset.setValue(5)
        self.type_name(task.names.field,'Trimmed bracket');undo=self.doc.UndoCount
        self.assertTrue(task.apply(),task.form.status.text());self.assertEqual(task.result.Label,'Trimmed bracket')
        self.assertEqual(self.doc.UndoCount,undo+1);self.assertNotEqual(task.names.value(),'Trimmed bracket');task.reject()

    def test_native_fillet_field_accept_and_cancel(self):
        self.sketch.delGeometry(0)
        points=[App.Vector(0,0,0),App.Vector(20,0,0),App.Vector(20,15,0),App.Vector(0,15,0)]
        for i in range(4):self.sketch.addGeometry(Part.LineSegment(points[i],points[(i+1)%4]),False)
        self.doc.recompute()
        obj=extrusion.save(self.doc,[(self.sketch,'')],{},dict(extrusion.DEFAULTS,length=10))
        # PartDesign_Fillet now dispatches to the Plus panel. Open a real
        # legacy native feature to exercise the TaskView bridge instead.
        native = obj.getParentGeoFeatureGroup().newObject('PartDesign::Fillet', 'NativeFillet')
        native.Base = (obj, ['Edge1'])
        native.Radius = 1
        self.doc.recompute()
        editing.edit_feature(self.doc, native)
        QtTest.QTest.qWait(160)
        dock=Gui.getMainWindow().findChild(QtWidgets.QDockWidget,'Tasks')
        fields=dock.findChildren(QtWidgets.QLineEdit,'PlusResultName');self.assertEqual(len(fields),1)
        feature=Gui.activeDocument().getInEdit().Object;original=feature.Label
        self.type_name(fields[0],'Rounded boss');self.assertEqual(feature.Label,original)
        from TestComponentModeling import accept_task
        accept_task();self.assertEqual(feature.Label,'Rounded boss')
        editing.edit_feature(self.doc, feature);QtTest.QTest.qWait(160)
        field=dock.findChild(QtWidgets.QLineEdit,'PlusResultName');self.assertEqual(field.text(),'Rounded boss')
        self.type_name(field,'Discarded')
        box=next(b for b in dock.findChildren(QtWidgets.QDialogButtonBox) if b.isVisible() and b.button(QtWidgets.QDialogButtonBox.Cancel))
        box.button(QtWidgets.QDialogButtonBox.Cancel).click();QtTest.QTest.qWait(50)
        self.assertEqual(feature.Label,'Rounded boss')

    def test_native_immediate_boolean_review_and_undo(self):
        from freecad_plus import extrude_task, boolean_task
        with document.transaction(self.doc,'Tool'):
            tool=self.owner.newObject('Part::Feature','Tool');tool.Shape=Part.makeBox(10,10,10,App.Vector(10,0,0))
        count=len(self.doc.Objects);undo=self.doc.UndoCount
        Gui.Selection.addSelection(self.box);Gui.Selection.addSelection(tool)
        Gui.runCommand('Part_Cut');QtTest.QTest.qWait(180)
        task=extrude_task._active
        self.assertIsInstance(task,boolean_task.BooleanTask)
        self.assertEqual(task.settings()['kind'],'Subtract')
        self.assertEqual(len(self.doc.Objects),count)
        self.type_name(task.names.field,'Pocketed bracket')
        self.assertTrue(task.accept())
        result=task.result;name=result.Name
        self.assertEqual(result.Label,'Pocketed bracket');self.assertEqual(self.doc.UndoCount,undo+1)
        self.assertAlmostEqual(result.Shape.Volume,self.box.Shape.Volume-1000)
        self.doc.undo();self.assertIsNone(self.doc.getObject(name));self.doc.redo()
        self.assertEqual(self.doc.getObject(name).Label,'Pocketed bracket')

    def test_boolean_result_label_on_union_and_intersection(self):
        from freecad_plus import extrude_task
        with document.transaction(self.doc, 'Second input'):
            tool=self.owner.newObject('Part::Feature','Tool')
            tool.Shape=Part.makeBox(10,10,10,App.Vector(15,0,0))
        for command,kind,volume in [('Part_Fuse','Union',3500), ('Part_Common','Intersection',500)]:
            with self.subTest(command=command):
                Gui.Selection.clearSelection()
                Gui.Selection.addSelection(self.box)
                Gui.Selection.addSelection(tool)
                Gui.runCommand(command)
                QtTest.QTest.qWait(200)
                task=extrude_task._active
                self.assertEqual(task.settings()['kind'],kind)
                self.type_name(task.names.field,kind+' result')
                self.assertTrue(task.accept())
                self.assertEqual(task.result.Label,kind+' result')
                self.assertAlmostEqual(task.result.Shape.Volume,volume)
                self.doc.undo()
                self.doc.recompute()

    def test_native_boolean_dialog_names(self):
        from freecad_plus import extrude_task, boolean_task
        Gui.Selection.clearSelection()
        Gui.runCommand('Part_Boolean');QtTest.QTest.qWait(200)
        task=extrude_task._active
        self.assertIsInstance(task,boolean_task.BooleanTask)
        try:
            self.assertEqual(task.settings()['kind'],'Union')
            field=task.names.field
            self.type_name(field,'Custom cut')
            QtTest.QTest.mouseClick(task.kinds['Subtract'],QtCore.Qt.LeftButton)
            self.assertEqual(task.settings()['kind'],'Subtract')
            self.assertEqual(field.text(),'Custom cut')
        finally:
            task.reject()

    def test_native_primitive_name_create_and_reset(self):
        Gui.runCommand('Part_Primitives');QtTest.QTest.qWait(180)
        dock=Gui.getMainWindow().findChild(QtWidgets.QDockWidget,'Tasks')
        combo=dock.findChild(QtWidgets.QComboBox,'PrimitiveTypeCB');self.assertIsNotNone(combo)
        combo.setCurrentIndex(1)
        field=dock.findChild(QtWidgets.QLineEdit,'PlusResultName');self.assertIsNotNone(field)
        self.assertEqual(field.text(),'Box001');self.type_name(field,'Base_block')
        ids={o.ID for o in self.doc.Objects};undo=self.doc.UndoCount
        buttons=next(b for b in dock.findChildren(QtWidgets.QDialogButtonBox) if b.isVisible() and b.button(QtWidgets.QDialogButtonBox.Ok))
        buttons.button(QtWidgets.QDialogButtonBox.Ok).click();QtTest.QTest.qWait(80)
        result=next(o for o in self.doc.Objects if o.ID not in ids)
        self.assertEqual(result.Label,'Base_block');self.assertTrue(result.Shape.isValid())
        self.assertIn(result,document.history(self.doc,self.owner));self.assertEqual(self.doc.UndoCount,undo+1)
        self.assertEqual(field.text(),'Box002');Gui.Control.closeDialog()

    def test_datum_native_name_cancel(self):
        Gui.runCommand('FreeCADPlus_DatumPoint');QtTest.QTest.qWait(160)
        dock=Gui.getMainWindow().findChild(QtWidgets.QDockWidget,'Tasks')
        field=dock.findChild(QtWidgets.QLineEdit,'PlusResultName');self.assertIsNotNone(field)
        self.assertTrue(field.text().startswith('DatumPoint'))
        feature=Gui.activeDocument().getInEdit().Object;name=feature.Name
        self.type_name(field,'Datum custom')
        box=next(b for b in dock.findChildren(QtWidgets.QDialogButtonBox) if b.isVisible() and b.button(QtWidgets.QDialogButtonBox.Cancel))
        box.button(QtWidgets.QDialogButtonBox.Cancel).click();QtTest.QTest.qWait(60)
        self.assertIsNone(self.doc.getObject(name))

    def test_immediate_commands_preserve_native_features(self):
        from freecad_plus import operation_task
        with document.transaction(self.doc,'Tools'):
            tool=self.owner.newObject('Part::Feature','Tool');tool.Shape=Part.makeBox(15,15,10,App.Vector(10,0,0))
            plane=self.owner.newObject('Part::Feature','ToolPlane');plane.Shape=Part.makePlane(50,50,App.Vector(-10,-10,5))
            compound=self.owner.newObject('Part::Compound','InputCompound');compound.Links=[self.box,tool]
        cases=[('Part_Compound',[self.box,tool]),
               ('Part_JoinConnect',[self.box,tool]),('Part_BooleanFragments',[self.box,tool]),
               ('Part_XOR',[self.box,tool]),('Part_Slice',[self.box,plane]),('Part_SliceApart',[self.box,plane]),
               ('Part_ExplodeCompound',[compound])]
        for index,(command,inputs) in enumerate(cases):
            with self.subTest(command=command):
                Gui.Selection.clearSelection()
                for obj in inputs:Gui.Selection.addSelection(obj)
                undo=self.doc.UndoCount;Gui.runCommand(command);QtTest.QTest.qWait(40)
                task=operation_task._active;self.assertIsNotNone(task)
                names=['Result '+str(index)+' '+str(i) for i in range(len(task.names.keys))]
                for key,label in zip(task.names.keys,names):self.type_name(task.names.fields[key],label)
                accepted=task.accept()
                self.assertTrue(accepted,task.status.text() if not accepted else '')
                self.assertEqual([o.Label for o in task.results],names)
                self.assertEqual(self.doc.UndoCount,undo+1);document.validate(self.doc)
