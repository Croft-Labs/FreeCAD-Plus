# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native geometry, saved lifecycle and precision checks for combined Helix."""
import os,math,unittest
from pathlib import Path
import FreeCAD as App,FreeCADGui as Gui,Part
from PySide6 import QtCore,QtWidgets,QtTest
from freecad_plus import document,hierarchy,modeling,editing,helix,helix_task,planes

class TestHelixWorkflow(unittest.TestCase):
    def setUp(self):
        if 'PLUS_TEST_DIR' not in os.environ:self.skipTest('Needs isolated validation directory')
        self.before_docs=set(App.listDocuments())
        self.doc=document.new_document('HelixFixture');self.root=document.validate(self.doc);self.owner=self.root.Definitions[0]
        editing.edit((self.root.Group[0],));self.task=None
    def tearDown(self):
        if self.task and not self.task.closed:self.task.reject()
        if Gui.Control.activeDialog():Gui.Control.closeDialog()
        Gui.Selection.clearSelection()
        if self.doc.Name in App.listDocuments():App.closeDocument(self.doc.Name)
        for name in set(App.listDocuments())-self.before_docs:App.closeDocument(name)
    def profile(self,opened=False):
        s=modeling.new_sketch(self.doc);s.Placement.Rotation=App.Rotation(App.Vector(1,0,0),90)
        s.addGeometry(Part.LineSegment(App.Vector(7,0,0),App.Vector(9,0,0)) if opened else Part.Circle(App.Vector(8,0,0),App.Vector(0,0,1),1),False)
        self.doc.recompute();return s
    def target(self,offset=0):
        body=self.owner.newObject('PartDesign::Body','Body');f=body.newObject('PartDesign::Feature','Cylinder')
        f.Shape=Part.makeCylinder(8,20,App.Vector(offset,0,-1));self.doc.recompute();return f
    def snapshot(self):return (self.doc.UndoCount,[(o.Name,o.ID,getattr(o,'Visibility',None)) for o in self.doc.Objects])
    def task_for(self,profile,which='Helix'):
        Gui.Selection.clearSelection();Gui.Selection.addSelection(profile);self.task=helix_task.show(which=which);return self.task
    def test_native_four_modes_solid_sheet_and_flat_spiral(self):
        for opened in (False,True):
            p=self.profile(opened)
            for mode in helix.DEFINITIONS:
                with self.subTest(opened=opened,mode=mode):
                    values=dict(helix.DEFAULTS,output='Sheet' if opened else 'Solid',definition=mode,angle=5,growth=2)
                    before=self.snapshot();shape,_,_=helix.evaluate(self.owner,[(p,'')],{},values)
                    self.assertTrue(shape.isValid());self.assertEqual(len(shape.Solids),0 if opened else 1);self.assertEqual(before,self.snapshot())
            shape,_,_=helix.evaluate(self.owner,[(p,'')],{},dict(values,definition=helix.DEFINITIONS[3],height=0,growth=4,turns=2))
            self.assertTrue(shape.isValid());self.assertEqual(len(shape.Solids),0 if opened else 1)
    def test_handedness_reverse_closed_sheet_and_holes(self):
        p=self.profile()
        for left in (False,True):
            for reverse in (False,True):
                shape,_,_=helix.evaluate(self.owner,[(p,'')],{},dict(helix.DEFAULTS,left=left,reverse=reverse))
                self.assertTrue(shape.isValid());self.assertEqual(len(shape.Solids),1)
        shape,_,_=helix.evaluate(self.owner,[(p,'')],{},dict(helix.DEFAULTS,output='Sheet'))
        self.assertTrue(shape.isValid());self.assertFalse(shape.Solids)
        p.addGeometry(Part.Circle(App.Vector(8,0,0),App.Vector(0,0,1),.5),False);self.doc.recompute()
        shape,_,_=helix.evaluate(self.owner,[(p,'')],{},helix.DEFAULTS);self.assertTrue(shape.isValid())
    def test_boolean_target_outside_and_no_contact(self):
        p=self.profile();target=self.target();other=self.target(60)
        Gui.activeDocument().activeView().setActiveObject('pdbody',other.getParentGeoFeatureGroup())
        for mode in ('Add','Subtract'):
            shape,_,_=helix.evaluate(self.owner,[(p,'')],{'target':(target,'')},dict(helix.DEFAULTS,operation=mode))
            self.assertTrue(shape.isValid());self.assertTrue(shape.Volume>target.Shape.Volume if mode=='Add' else shape.Volume<target.Shape.Volume)
            with self.assertRaises(helix.InvalidResult):helix.evaluate(self.owner,[(p,'')],{'target':(other,'')},dict(helix.DEFAULTS,operation=mode))
        shape,_,_=helix.evaluate(self.owner,[(p,'')],{'target':(target,'')},dict(helix.DEFAULTS,operation='Subtract',outside=True))
        self.assertGreater(shape.Volume,0);self.assertLess(shape.Volume,target.Shape.Volume)
    def test_invalid_inputs_are_atomic(self):
        p=self.profile();before=self.snapshot()
        for values in [dict(pitch=0),dict(turns=0,definition=helix.DEFINITIONS[1]),dict(angle=90),dict(pitch=float('nan')),dict(operation='Subtract'),dict(axis='Selected axis / line')]:
            with self.assertRaises(ValueError):helix.save(self.doc,[(p,'')],{},dict(helix.DEFAULTS,**values))
            self.assertEqual(before,self.snapshot())
        opened=self.profile(True)
        with self.assertRaises(ValueError):helix.save(self.doc,[(opened,'')],{},helix.DEFAULTS)
    def test_save_edit_undo_source_and_reopen(self):
        p=self.profile();f=helix.save(self.doc,[(p,'')],{},helix.DEFAULTS);name=f.Name;identity=f.ID;volume=f.Shape.Volume
        helix.save(self.doc,[(p,'')],{},dict(helix.DEFAULTS,height=24),f);self.assertEqual(f.ID,identity);self.assertGreater(f.Shape.Volume,volume)
        self.doc.undo();self.doc.recompute();self.assertAlmostEqual(f.Helix_height,18)
        self.doc.redo();self.doc.recompute();self.assertAlmostEqual(f.Helix_height,24)
        old=f.Shape.Volume
        p.delGeometry(0);p.addGeometry(Part.Circle(App.Vector(9,0,0),App.Vector(0,0,1),1),False);self.doc.recompute();self.assertNotAlmostEqual(f.Shape.Volume,old)
        path=Path(os.environ['PLUS_TEST_DIR'])/'helix-save.cadprt';document.save_document(self.doc,path)
        App.closeDocument(self.doc.Name);self.doc=App.openDocument(str(path));f=self.doc.getObject(name);self.doc.recompute()
        self.assertTrue(helix.is_helix(f));self.assertTrue(f.Shape.isValid());self.assertFalse(f.HelixError)
    def test_sheet_switch_and_parameter_drafts(self):
        p=self.profile();task=self.task_for(p);task.automatic.setChecked(False)
        task.modes['Add'].click();task.outputs['Sheet'].click();self.assertEqual(task.mode(),'New Solid');self.assertNotIn('target',task.links)
        self.assertTrue(all(not b.isEnabled() for b in task.modes.values()))
        task.outputs['Solid'].click();self.assertEqual(task.mode(),'New Solid');self.assertEqual(task.refs,[(p,'')])
        for i,visible in enumerate([{'pitch','height','angle'},{'pitch','turns','angle'},{'height','turns','angle'},{'height','turns','growth'}]):
            task.definition.setCurrentIndex(i);self.assertEqual({k for k,row in task.dimension_rows.items() if not row.isHidden()},visible)
        task.definition.setCurrentIndex(0);self.assertEqual(task.dimensions['height'].value(),18)
    def test_preference_decimals_extra_precision_and_save(self):
        prefs=App.ParamGet('User parameter:BaseApp/Preferences/Units');old=prefs.GetInt('Decimals',2)
        try:
            prefs.SetInt('Decimals',2);p=self.profile();task=self.task_for(p);task.automatic.setChecked(False);field=task.dimensions['pitch']
            self.assertEqual(field.textFromValue(6),'6.00 mm')
            from freecad_plus import dimension_actions
            dimension_actions.attach(field);editor=field._formula_controller
            self.assertEqual(editor.formula.toPlainText(),'6.00 mm')
            editor.formula.setPlainText('6.123456789 mm');self.assertTrue(editor.commit());task.commit_numbers()
            self.assertAlmostEqual(field.value(),6.123456789,places=12);self.assertIn('6.123456789',field.text())
            prefs.SetInt('Decimals',4);self.assertEqual(field.textFromValue(6),'6.0000 mm')
            self.assertTrue(task.accept());f=task.result;self.assertAlmostEqual(f.Helix_pitch,6.123456789,places=12)
            self.task=helix_task.show(f);self.assertAlmostEqual(self.task.dimensions['pitch'].value(),6.123456789,places=12)
            self.task.reject()
            path=Path(os.environ['PLUS_TEST_DIR'])/'helix-precision.cadprt';document.save_document(self.doc,path)
            name=f.Name;App.closeDocument(self.doc.Name);self.doc=App.openDocument(str(path));self.assertAlmostEqual(self.doc.getObject(name).Helix_pitch,6.123456789,places=12)
        finally:prefs.SetInt('Decimals',old)
    def test_quantity_units_and_dimensionless_precision(self):
        p=self.profile();before=self.snapshot();task=self.task_for(p);task.automatic.setChecked(False)
        for key,text,expected in [('pitch','0.246813579 in',0.246813579*25.4),('turns','3.123456789',3.123456789),('angle','5.123456789 deg',5.123456789)]:
            field=task.dimensions[key];field.lineEdit().setText(text);field.interpretText();task.commit_numbers();self.assertAlmostEqual(field.value(),expected,places=11)
        task.reject();self.assertEqual(before,self.snapshot())
    def test_axis_frames_and_selected_reference(self):
        p=self.profile();axis=self.owner.newObject('PartDesign::Line','Axis');axis.Placement=App.Placement()
        self.doc.recompute()
        a,_,_=helix.evaluate(self.owner,[(p,'')],{},dict(helix.DEFAULTS,axis='Component Z axis'))
        b,_,_=helix.evaluate(self.owner,[(p,'')],{'axis':(axis,'')},dict(helix.DEFAULTS,axis='Selected axis / line'))
        self.assertAlmostEqual(a.Volume,b.Volume,places=5)
        self.owner.Placement=App.Placement(App.Vector(20,10,5),App.Rotation(App.Vector(0,1,0),30));self.doc.recompute()
        c,_,_=helix.evaluate(self.owner,[(p,'')],{},dict(helix.DEFAULTS,axis='Component Z axis'));self.assertAlmostEqual(a.Volume,c.Volume,places=5)
    def test_saved_sheet_and_edit_cancel(self):
        p=self.profile(True);f=helix.save(self.doc,[(p,'')],{},dict(helix.DEFAULTS,output='Sheet'))
        self.assertFalse(f.Shape.Solids);before=self.snapshot();self.task=helix_task.show(f);self.task.reject();self.assertEqual(before,self.snapshot())
    def test_native_solid_parity_and_sheet_default(self):
        p=self.profile();shape,_,_=helix.evaluate(self.owner,[(p,'')],{},helix.DEFAULTS)
        native_body=self.owner.newObject('PartDesign::Body','NativeBody');native=native_body.newObject('PartDesign::AdditiveHelix','Native')
        native.BaseFeature=None;native.Profile=(p,[]);native.ReferenceAxis=(p,['V_Axis']);native.HasBeenEdited=True
        native.Pitch=6;native.Height=18;native.Refine=False;self.doc.recompute()
        self.assertTrue(native.MakeSolid);self.assertTrue(native.Shape.isValid())
        self.assertAlmostEqual(shape.Volume,native.Shape.Volume,places=5)
    def test_downstream_links_and_late_reference_rejection(self):
        p=self.profile();f=helix.save(self.doc,[(p,'')],{},helix.DEFAULTS)
        downstream=f.getParentGeoFeatureGroup().newObject('PartDesign::Fillet','Fillet');downstream.Base=(f,['Edge1']);downstream.Radius=.1
        self.doc.recompute();self.assertTrue(downstream.Shape.isValid())
        helix.save(self.doc,[(p,'')],{},dict(helix.DEFAULTS,height=20),f);self.doc.recompute()
        self.assertEqual(downstream.Base[0],f);self.assertTrue(downstream.Shape.isValid())
        late=self.profile();before=self.snapshot()
        with self.assertRaises(ValueError):helix.save(self.doc,[(late,'')],{},helix.DEFAULTS,f)
        self.assertEqual(before,self.snapshot())
    def test_native_and_plus_dispatch(self):
        p=self.profile()
        for command,mode in [('FreeCADPlus_Helix','New Solid'),('PartDesign_AdditiveHelix','Add'),('PartDesign_SubtractiveHelix','Subtract')]:
            Gui.Selection.clearSelection();Gui.Selection.addSelection(p);Gui.runCommand(command)
            from freecad_plus import extrude_task
            self.task=extrude_task._active;self.assertIsInstance(self.task,helix_task.HelixTask);self.assertEqual(self.task.mode(),mode);self.task.reject()
    def test_imported_owner_recomputes_outside_edit_context(self):
        from freecad_plus import external
        out=Path(os.environ['PLUS_TEST_DIR']);document.save_document(self.doc,out/'HelixHost.cadprt')
        source=document.new_document('HelixSource');self.owner=document.validate(source).Definitions[0];self.owner.Label='Imported coil'
        document.save_document(source,out/'HelixSource.cadprt');external.import_file(self.doc,source)
        App.setActiveDocument(self.doc.Name);editing.edit_unused(self.doc,self.owner)
        p=self.profile();source.recompute();f=helix.save(self.doc,[(p,'')],{},helix.DEFAULTS);self.assertEqual(f.Document,source)
        self.task=helix_task.show(f);self.task.render();self.assertTrue(self.task.valid);self.task.reject();editing.edit_file(self.doc)
        f.Helix_height=24;source.recompute();self.assertTrue(f.Shape.isValid());self.assertFalse(f.HelixError)
    def test_formula_parameter_recomputes(self):
        from freecad_plus import variables,dimension_actions
        draft=variables.Draft(self.doc,self.owner);draft.add('CoilPitch','6 mm');draft.apply()
        p=self.profile();task=self.task_for(p);field=task.dimensions['pitch'];dimension_actions.attach(field)
        editor=field._formula_controller;editor.formula.setPlainText('CoilPitch + 0.123456789 mm');self.assertTrue(editor.commit());task.commit_numbers()
        self.assertTrue(task.accept());f=task.result;self.assertAlmostEqual(f.Helix_pitch,6.123456789,places=12)
        self.assertIn('Helix_pitch',dict(f.ExpressionEngine))
    def test_plus_and_classic_task_cards(self):
        from TestTaskEntryWorkflows import action_boxes,settle
        Gui.activateWorkbench('PartDesignWorkbench');p=self.profile()
        prefs=App.ParamGet('User parameter:BaseApp/Preferences/General');old=prefs.GetInt('TaskPanelUIMode',0)
        try:
            for mode in (0,1):
                prefs.SetInt('TaskPanelUIMode',mode);Gui.Selection.clearSelection();Gui.Selection.addSelection(p);settle()
                labels=[label for _,items in action_boxes() for label in items]
                if mode==0:self.assertEqual(labels.count('Helix'),1);self.assertNotIn('Additive Helix',labels);self.assertNotIn('Subtractive Helix',labels)
                else:self.assertIn('Additive Helix',labels);self.assertIn('Subtractive Helix',labels)
        finally:prefs.SetInt('TaskPanelUIMode',old)

def suite():return unittest.defaultTestLoader.loadTestsFromTestCase(TestHelixWorkflow)
