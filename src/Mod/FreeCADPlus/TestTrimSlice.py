# SPDX-License-Identifier: LGPL-2.1-or-later
"""Linked two-Body trim/slice regression tests in an isolated FreeCAD GUI."""
import json,os,unittest
from pathlib import Path
import FreeCAD as App,FreeCADGui as Gui,Part
from PySide6 import QtTest
from freecad_plus import document,editing,trim_body,trim_task,planes,history_operations,quantity_links
from TestApprovedWorkflows import TestApprovedWorkflows as Fixtures


class TestTrimSlice(unittest.TestCase):
    setUp=Fixtures.setUp
    tearDown=Fixtures.tearDown

    def settings(self,**changes):
        values=dict(mode=1,plane=0,offset=12,reverse=False,keep_both=True)
        values.update(changes);return values

    def create(self,**changes):
        first=trim_body.save(self.doc,(self.box,''),[],self.settings(**changes),result_name='Lower half',second_name='Upper half')
        return first,trim_body.second(first)

    def pair(self,first,second,volume=14400):
        self.assertIsNotNone(second)
        self.assertNotEqual(first.getParentGeoFeatureGroup(),second.getParentGeoFeatureGroup())
        for obj in (first,second):
            self.assertTrue(obj.Shape.isValid());self.assertEqual(obj.GeometryError,'')
            self.assertIn(obj.getParentGeoFeatureGroup(),self.owner.Group)
            self.assertIn(obj,document.history(self.doc,self.owner))
        self.assertAlmostEqual(first.Shape.Volume+second.Shape.Volume,volume,5)
        self.assertAlmostEqual(first.Shape.common(second.Shape).Volume,0,5)
        self.assertEqual(second.TrimSource,first);document.validate(self.doc)

    def test_two_bodies_plane_ownership_history_and_undo(self):
        unrelated=self.owner.newObject('PartDesign::Body','UnrelatedBody')
        Gui.activeDocument().activeView().setAnimationEnabled(False)
        Gui.activeDocument().activeView().setActiveObject('pdbody',unrelated)
        undo=self.doc.UndoCount;first,second=self.create();self.pair(first,second)
        self.assertAlmostEqual(first.Shape.Volume,8640,5);self.assertAlmostEqual(second.Shape.Volume,5760,5)
        self.assertEqual(self.doc.UndoCount,undo+1);self.assertFalse(self.box.Visibility)
        self.assertEqual(list(unrelated.Group),[])
        self.assertEqual(history_operations.describe(first),('New Solid','new body'))
        self.assertEqual(history_operations.describe(second),('New Solid','new body'))
        names=[first.Name,second.Name];self.doc.undo()
        self.assertTrue(all(self.doc.getObject(name) is None for name in names));self.assertTrue(self.box.Visibility)
        self.doc.redo();self.doc.recompute();self.pair(*(self.doc.getObject(name) for name in names))

    def test_surfaces_curved_and_joined_keep_both(self):
        curved=self.owner.newObject('Part::Feature','CurvedTool')
        curve=Part.Arc(App.Vector(-5,-5,8),App.Vector(15,-5,16),App.Vector(35,-5,8)).toShape()
        curved.Shape=curve.extrude(App.Vector(0,34,0))
        a=self.owner.newObject('Part::Feature','LeftSheet');a.Shape=Part.makePlane(25,50,App.Vector(-10,-10,12))
        b=self.owner.newObject('Part::Feature','RightSheet');b.Shape=Part.makePlane(25,50,App.Vector(15,-10,12))
        for refs in ([(self.sheet,'')],[(a,''),(b,'')],[(curved,'')]):
            first=trim_body.save(self.doc,(self.box,''),refs,self.settings(mode=0,offset=0))
            self.pair(first,trim_body.second(first))

    def test_invalid_cut_and_duplicate_names_leave_no_results(self):
        before=(len(self.doc.Objects),self.doc.UndoCount,self.box.Visibility)
        for values in (self.settings(offset=40),self.settings(mode=0,offset=0)):
            with self.assertRaises(ValueError):trim_body.save(self.doc,(self.box,''),[],values)
            self.assertEqual(before,(len(self.doc.Objects),self.doc.UndoCount,self.box.Visibility))
        self.sheet.Shape=Part.makePlane(15,10,App.Vector(2,2,12))
        with self.assertRaisesRegex(ValueError,'ends inside'):
            trim_body.save(self.doc,(self.box,''),[(self.sheet,'')],self.settings(mode=0,offset=0))
        with self.assertRaisesRegex(ValueError,'different names'):
            trim_body.save(self.doc,(self.box,''),[],self.settings(),result_name='Same',second_name='Same')
        self.assertEqual(before,(len(self.doc.Objects),self.doc.UndoCount,self.box.Visibility))

    def test_source_changes_recompute_both_and_downstream(self):
        first,second=self.create()
        consumer=self.owner.newObject('Part::Cut','Downstream');consumer.Base=second.getParentGeoFeatureGroup();consumer.Tool=self.box
        self.box.Shape=Part.makeBox(35,24,20);self.doc.recompute()
        self.pair(first,second,16800)
        self.assertAlmostEqual(second.Shape.Volume,6720,5)
        self.assertTrue(consumer.Shape.isNull() or consumer.Shape.Volume<1e-5)

    def test_shared_expression_recomputes_both(self):
        variable=self.owner.newObject('App::VarSet','Depth')
        variable.addProperty('App::PropertyLength','Value');variable.Value=10
        refs={'@reference:offset':json.dumps(quantity_links.reference(variable,'Value'))}
        first,second=self.create(offset=10,units=refs)
        self.assertAlmostEqual(first.Shape.Volume,7200,5)
        variable.Value=8;self.doc.recompute();self.pair(first,second)
        self.assertAlmostEqual(first.Shape.Volume,5760,5);self.assertAlmostEqual(second.Shape.Volume,8640,5)

    def test_secondary_edit_cancel_then_apply_updates_pair_in_place(self):
        first,second=self.create();identities=[first.Name,second.Name];saved=first.TrimSettings;undo=self.doc.UndoCount
        task=editing.edit_feature(self.doc,second)
        self.assertIs(task.feature,first);self.assertTrue(task.form.keep_both.isChecked())
        self.assertEqual(task.names.values(),['Lower half','Upper half']);self.assertFalse(task.form.reverse.isEnabled())
        task.form.offset.setValue(8);task.names.fields['second'].setText('Cancelled name');task.reject()
        self.assertEqual(saved,first.TrimSettings);self.assertEqual(second.Label,'Upper half');self.assertEqual(undo,self.doc.UndoCount)
        task=trim_task.show(second);task.form.offset.setValue(8)
        task.names.fields['second'].setText('Top piece');self.assertTrue(task.apply(),task.form.status.text())
        self.assertEqual(second.Label,'Top piece');self.assertEqual(identities,[first.Name,second.Name]);self.pair(first,second)
        self.assertAlmostEqual(first.Shape.Volume,5760,5)
        self.assertTrue(task.form.keep_one.isChecked());self.assertEqual(len(task.names.keys),1);task.reject()

    def test_switch_modes_removes_only_unreferenced_second_body(self):
        first,second=self.create();second_name=second.Name;body_name=second.getParentGeoFeatureGroup().Name
        trim_body.save(self.doc,(self.box,''),[],self.settings(keep_both=False),first)
        self.assertIsNone(self.doc.getObject(second_name));self.assertIsNone(self.doc.getObject(body_name))
        self.assertEqual(first.Shape.Volume,8640);document.validate(self.doc)
        self.doc.undo();self.doc.recompute();second=self.doc.getObject(second_name);self.pair(first,second)
        consumer=self.owner.newObject('Part::Feature','Consumer');consumer.addProperty('App::PropertyLink','Source');consumer.Source=second
        saved=first.TrimSettings;count=len(self.doc.Objects);undo=self.doc.UndoCount
        with self.assertRaisesRegex(ValueError,'depends on'):
            trim_body.save(self.doc,(self.box,''),[],self.settings(keep_both=False),first)
        self.assertEqual(first.TrimSettings,saved);self.assertEqual(count,len(self.doc.Objects));self.assertEqual(undo,self.doc.UndoCount)
        self.assertEqual(consumer.Source,second)
        task=trim_task.show(first);task.form.keep_one.setChecked(True);task.refresh()
        self.assertFalse(task.completion.apply.isEnabled());self.assertFalse(task.completion.done.isEnabled());task.reject()

    def test_switch_protects_body_references_and_later_features(self):
        first,second=self.create();body=second.getParentGeoFeatureGroup()
        consumer=self.owner.newObject('Part::Feature','BodyConsumer');consumer.addProperty('App::PropertyLink','Source');consumer.Source=body
        with self.assertRaisesRegex(ValueError,'depends on'):trim_body.removable_body(second)
        self.doc.removeObject(consumer.Name)
        later=body.newObject('PartDesign::Feature','Later');later.Shape=second.Shape
        with self.assertRaisesRegex(ValueError,'later features'):trim_body.removable_body(second)

    def test_legacy_one_side_reverse_and_upgrade(self):
        settings=self.settings(reverse=True);settings.pop('keep_both')
        first=trim_body.save(self.doc,(self.box,''),[],settings)
        self.assertIsNone(trim_body.second(first));self.assertAlmostEqual(first.Shape.Volume,5760,5)
        task=trim_task.show(first);self.assertTrue(task.form.keep_one.isChecked());self.assertTrue(task.form.reverse.isEnabled())
        task.form.keep_both.setChecked(True);task.refresh()
        from freecad_plus.task_panel import Operation
        self.assertEqual(task.preview_operation(),Operation.MODIFY)
        self.assertEqual(len(task.result_shape.Solids),2)
        self.assertTrue(task.apply(),task.form.status.text());task.reject();self.pair(first,trim_body.second(first))
        self.assertAlmostEqual(first.Shape.Volume,8640,5)

    def test_recompute_error_clears_both_and_recovers(self):
        first,second=self.create();self.box.Shape=Part.makeBox(30,24,5);self.doc.recompute()
        self.assertTrue(first.Shape.isNull());self.assertTrue(second.Shape.isNull())
        self.assertTrue(first.GeometryError);self.assertTrue(second.GeometryError)
        self.box.Shape=Part.makeBox(30,24,20);self.doc.recompute();self.pair(first,second)

    def test_materials_preserved_and_local_edits_retained(self):
        self.box.ViewObject.ShapeAppearance=[App.Material(DiffuseColor=(.2,.7,.3),Transparency=.25)]
        first,second=self.create()
        for obj in (first,second):
            for mat in obj.ViewObject.ShapeAppearance:
                self.assertAlmostEqual(mat.DiffuseColor[1],.7,5);self.assertAlmostEqual(mat.Transparency,.25,5)
        second.ViewObject.ShapeAppearance=[App.Material(DiffuseColor=(.8,.1,.2))]
        trim_body.save(self.doc,(self.box,''),[],self.settings(offset=10),first)
        self.assertAlmostEqual(second.ViewObject.ShapeAppearance[0].DiffuseColor[0],.8,5)

    def test_saved_pair_and_runtime_panel(self):
        first,second=self.create(offset=6.35,offset_unit='in')
        task=trim_task.show(second);task.refresh();QtTest.QTest.qWait(150)
        out=Path(os.environ['PLUS_TEST_DIR']);task.form.grab().save(str(out/'trim-slice-both.png'))
        self.assertEqual(task.form.offset.suffix(),' in');task.reject()
        document.save_document(self.doc,out/'TrimSlice.cadprt')
        (out/'trim-slice-identities.json').write_text(json.dumps([first.Name,second.Name]))

    def test_datum_plane_and_placed_component(self):
        self.owner.Placement=App.Placement(App.Vector(70,-40,15),App.Rotation(App.Vector(0,0,1),35))
        datum=planes.save(self.doc,[(self.sheet,'')])
        first=trim_body.save(self.doc,(self.box,''),[(datum,'')],self.settings(plane=3,offset=0))
        second=trim_body.second(first);self.pair(first,second)
        self.assertAlmostEqual(first.Shape.Volume,8640,5)
        self.assertAlmostEqual(planes.shape(self.owner,(first,'')).BoundBox.ZMax,12,5)
        self.assertAlmostEqual(planes.shape(self.owner,(second,'')).BoundBox.ZMin,12,5)

    def test_invalid_second_name_rolls_back_first_body_and_settings(self):
        first,second=self.create();before=(first.Label,second.Label,first.TrimSettings,len(self.doc.Objects),self.doc.UndoCount)
        with self.assertRaises(ValueError):
            trim_body.save(self.doc,(self.box,''),[],self.settings(offset=8),first,result_name='Changed',second_name=self.box.Label)
        self.assertEqual(before,(first.Label,second.Label,first.TrimSettings,len(self.doc.Objects),self.doc.UndoCount))
        self.pair(first,second)


def verify_fresh_process(folder):
    folder=Path(folder);doc=document.open_document(folder/'TrimSlice.cadprt')
    try:
        editing.edit((document.validate(doc).Group[0],))
        first,second=[doc.getObject(name) for name in json.loads((folder/'trim-slice-identities.json').read_text())]
        assert trim_body.second(first)==second and second.TrimSource==first
        assert isinstance(second.Proxy,trim_body.SliceSide)
        task=editing.edit_feature(doc,second)
        assert task.form.keep_both.isChecked() and task.form.offset.suffix()==' in'
        task.form.offset.setValue(8)
        assert task.apply(),task.form.status.text()
        task.reject();assert abs(first.Shape.Volume-5760)<1e-5
        assert abs(first.Shape.Volume+second.Shape.Volume-14400)<1e-5
        document.save_document(doc,folder/'TrimSliceEdited.cadprt')
    finally:App.closeDocument(doc.Name)
