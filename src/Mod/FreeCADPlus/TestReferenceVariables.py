# SPDX-License-Identifier: LGPL-2.1-or-later
import os,unittest,math
from pathlib import Path
import FreeCAD as App,FreeCADGui as Gui,Part,Sketcher
from PySide6 import QtCore,QtWidgets,QtTest
from freecad_plus import reference_dimensions as measured,variables,document,sketch_dimension
from TestVariables import TestVariables

class TestReferenceVariables(unittest.TestCase):
    setUp=TestVariables.setUp
    tearDown=TestVariables.tearDown
    sketch=TestVariables.sketch
    def invoke_dimension(self,s,index,action):
        errors=[]
        Gui.Selection.clearSelection();Gui.Selection.addSelection(self.doc.Name,s.Name,'Constraint'+str(index+1))
        def interact():
            try:action(next(iter(sketch_dimension._editors.values())))
            except BaseException as error:
                errors.append(error)
                for editor in list(sketch_dimension._editors.values()):editor.dialog.reject()
        QtCore.QTimer.singleShot(150,interact);Gui.runCommand('Sketcher_ChangeDimensionConstraint',0)
        if errors:raise errors[0]
    def setup_measurement(self):
        sketch=self.owner.newObject('Sketcher::SketchObject','MeasuredSketch')
        for x,r in ((0,4),(20,2),(40,1)):
            sketch.addGeometry(Part.Circle(App.Vector(x,0,0),App.Vector(0,0,1),r))
        sketch.addConstraint(Sketcher.Constraint('Radius',0,4))
        sketch.addConstraint(Sketcher.Constraint('Diameter',0,8));sketch.setDriving(1,False)
        sketch.addConstraint(Sketcher.Constraint('Radius',1,2))
        sketch.addConstraint(Sketcher.Constraint('Diameter',1,4));sketch.setDriving(3,False)
        sketch.addConstraint(Sketcher.Constraint('Radius',2,1))
        self.doc.recompute()
        first=measured.publish(sketch,1,'MeasuredWidth',unit='mm')
        second=measured.publish(sketch,3,'NextWidth',unit='mm')
        return sketch,first,second

    def test_same_sketch_chain_and_downstream_updates(self):
        s,a,b=self.setup_measurement()
        s.setExpression('Constraints[2]',a['object']+'.'+a['property']+' / 2 + 1 mm')
        s.setExpression('Constraints[4]',b['object']+'.'+b['property']+' / 2 + 1 mm')
        self.assertTrue(measured.dependencies(s).get(4),repr(s.ExpressionEngine))
        target=self.owner.newObject('Part::Feature','Consumer');target.addProperty('App::PropertyLength','Length')
        target.setExpression('Length',b['object']+'.'+b['property']);self.doc.recompute()
        self.assertEqual(s.solve(),0);self.assertAlmostEqual(s.Geometry[1].Radius,5);self.assertAlmostEqual(s.Geometry[2].Radius,6)
        s.setDatum(0,App.Units.Quantity('7 mm'));self.doc.recompute()
        self.assertEqual(s.solve(),0);self.assertAlmostEqual(s.Geometry[1].Radius,8);self.assertAlmostEqual(s.Geometry[2].Radius,9)
        self.assertAlmostEqual(target.Length.Value,16)

    def test_feedback_rejected_before_mutation(self):
        s,a,b=self.setup_measurement();before=list(s.ExpressionEngine)
        with self.assertRaises(Exception):s.setExpression('Constraints[0]',a['object']+'.'+a['property'])
        self.assertEqual(list(s.ExpressionEngine),before);self.assertEqual(s.solve(),0)
        s.setExpression('Constraints[2]',a['object']+'.'+a['property'])
        before=list(s.ExpressionEngine)
        with self.assertRaises(Exception):s.setExpression('Constraints[0]','Constraints[2] / 2')
        self.assertEqual(list(s.ExpressionEngine),before)
        with self.assertRaises(Exception):s.setExpression('Constraints[0]',b['object']+'.'+b['property'])
        self.assertEqual(list(s.ExpressionEngine),before);self.assertEqual(s.solve(),0)

    def test_identity_rename_reorder_save_undo(self):
        s,a,b=self.setup_measurement();expr=a['object']+'.'+a['property']
        s.setExpression('Constraints[2]',expr);self.doc.recompute()
        self.doc.openTransaction('Rename measured variable');draft=variables.Draft(self.doc,self.owner)
        draft.rename(a['id'],'LiveWidth');draft.apply();self.doc.commitTransaction()
        self.assertIn('LiveWidth',[r['name'] for r in variables.rows(self.doc)])
        self.doc.undo();self.assertIn('MeasuredWidth',[r['name'] for r in variables.rows(self.doc)])
        self.doc.redo();s.delConstraint(0);self.doc.recompute()
        self.assertEqual(next(r for r in variables.rows(self.doc) if r['id']==a['id'])['property'],a['property'])
        name=s.Name;path=Path(os.environ['PLUS_TEST_DIR'])/'measured.cadprt';document.save_document(self.doc,path)
        App.closeDocument(self.doc.Name);self.doc=document.open_document(path);s=self.doc.getObject(name)
        s.addConstraint(Sketcher.Constraint('Radius',0,6));self.doc.recompute()
        self.assertEqual(s.solve(),0);self.assertAlmostEqual(s.Geometry[1].Radius,12)

    def test_measured_value_readonly_in_variable_grid(self):
        from freecad_plus.variable_ui import Grid
        s,a,b=self.setup_measurement();draft=variables.Draft(self.doc,self.owner);grid=Grid(draft)
        row=next(i for i,r in enumerate(draft.rows) if r['id']==a['id'])
        self.assertFalse(grid.item(row,1).flags() & QtCore.Qt.ItemIsEditable)
        draft.rows[row]['value']='22 mm'
        with self.assertRaises(ValueError):draft.validate()

    def test_native_same_sketch_formula_and_reopen(self):
        s,a,b=self.setup_measurement();Gui.activeDocument().setEdit(s.Name)
        def use(e):
            from freecad_plus import variable_task
            e.formula.selectAll();e.variable.click();popup=variable_task._popup
            row=next(i for i,r in enumerate(popup.draft.rows) if r['id']==a['id'])
            popup.form.grid.selectRow(row);popup.use()
            self.assertFalse(popup.isVisible(),popup.form.status.text())
            self.assertIsNone(variable_task._popup)
            self.assertIn('MeasuredWidth',e.formula.toPlainText())
            e.formula.setPlainText('MeasuredWidth / 2 + 1 mm');e.ok.click()
            self.assertFalse(e.dialog.isVisible(),e.status.text())
        self.invoke_dimension(s,2,use)
        self.assertAlmostEqual(s.Geometry[1].Radius,5)
        def reopen(e):
            self.assertIn('MeasuredWidth',e.formula.toPlainText());self.assertFalse(e.name.text())
            e.dialog.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'same-sketch-formula.png'))
            e.dialog.reject()
        self.invoke_dimension(s,2,reopen)
        Gui.activeDocument().resetEdit();s.setDatum(0,App.Units.Quantity('7 mm'));self.doc.recompute()
        self.assertAlmostEqual(s.Geometry[1].Radius,8)

    def test_variable_removal_guard_and_downstream_sketch(self):
        s,a,b=self.setup_measurement();target=self.sketch()
        target.setExpression('Constraints[0]',a['object']+'.'+a['property']);self.doc.recompute()
        self.assertAlmostEqual(target.getDatum(0).Value,8)
        s.setDatum(0,App.Units.Quantity('9 mm'));self.doc.recompute()
        self.assertAlmostEqual(target.getDatum(0).Value,18)
        draft=variables.Draft(self.doc,self.owner);draft.rows=[r for r in draft.rows if r['id']!=a['id']]
        with self.assertRaises(ValueError):draft.validate()
        self.assertIn(a['id'],[r['id'] for r in measured.rows(s)])

    def test_angular_measurement(self):
        s=self.owner.newObject('Sketcher::SketchObject','Angles')
        for y in (0,20):s.addGeometry(Part.LineSegment(App.Vector(0,y,0),App.Vector(8,y+4,0)))
        s.addConstraint(Sketcher.Constraint('Angle',0,math.radians(30)))
        s.addConstraint(Sketcher.Constraint('Angle',0,math.radians(30)));s.setDriving(1,False)
        s.addConstraint(Sketcher.Constraint('Angle',1,math.radians(15)));self.doc.recompute()
        row=measured.publish(s,1,'MeasuredAngle',unit='deg')
        s.setExpression('Constraints[2]',row['object']+'.'+row['property']+' / 2');self.doc.recompute()
        self.assertAlmostEqual(s.getDatum(2).Value,15)
        s.setDatum(0,App.Units.Quantity('80 deg'));self.doc.recompute();self.assertEqual(s.solve(),0)
        self.assertAlmostEqual(s.getDatum(2).Value,40)

    def test_source_drag_updates_and_pattern_measurement(self):
        from freecad_plus import sketch_pattern_linked as linked
        s,a,b=self.setup_measurement()
        key=linked.save(s,[0],dict(pattern='Linear',directions='One direction',d1=dict(method='Vector',x=0,y=1,mode='One dimension',count=3,spacing='Pitch',value=20)))
        copy=s.GeometryCount-1;index=s.addConstraint(Sketcher.Constraint('Diameter',copy,8));s.setDriving(index,False)
        row=measured.publish(s,index,'CopyDiameter',unit='mm')
        s.setExpression('Constraints[2]',row['object']+'.'+row['property']);self.doc.recompute()
        s.setDatum(0,App.Units.Quantity('6 mm'));self.doc.recompute();self.assertEqual(s.solve(),0)
        self.assertAlmostEqual(s.Geometry[1].Radius,12)
        # An unconstrained source position is measured after each move.
        i=s.addConstraint(Sketcher.Constraint('DistanceX',0,3,4));s.setDriving(i,False)
        row=measured.publish(s,i,'CenterX',unit='mm')
        s.setExpression('Constraints[4]',row['object']+'.'+row['property']+' + 2 mm')
        s.moveGeometry(0,3,App.Vector(9,3,0));self.doc.recompute();self.assertEqual(s.solve(),0)
        self.assertAlmostEqual(s.Geometry[2].Radius,11)

    def test_constraint_rename_delete_and_undo(self):
        s,a,b=self.setup_measurement();self.doc.openTransaction('Rename source')
        s.renameConstraint(1,'RenamedMeasurement');self.doc.commitTransaction()
        row=next(r for r in measured.rows(s) if r['id']==a['id'])
        self.assertEqual(row['property'],'Constraints.RenamedMeasurement')
        self.doc.openTransaction('Delete unused source');s.delConstraint(1);self.doc.commitTransaction()
        self.assertNotIn(a['id'],[r['id'] for r in measured.rows(s)])
        self.doc.undo();self.assertIn(a['id'],[r['id'] for r in measured.rows(s)])
        self.doc.redo();self.assertNotIn(a['id'],[r['id'] for r in measured.rows(s)])

    def test_native_reference_dialog_publish_reopen_cancel(self):
        s=self.sketch();s.setDriving(0,False);self.doc.recompute();Gui.activeDocument().setEdit(s.Name)
        def invoke(action):
            errors=[]
            Gui.Selection.clearSelection();Gui.Selection.addSelection(self.doc.Name,s.Name,'Constraint1')
            def interact():
                try:action(next(iter(sketch_dimension._editors.values())))
                except BaseException as error:
                    errors.append(error)
                    for editor in list(sketch_dimension._editors.values()):editor.dialog.reject()
            QtCore.QTimer.singleShot(150,interact);Gui.runCommand('Sketcher_ChangeDimensionConstraint',0)
            if errors:raise errors[0]
        def create(e):
            self.assertTrue(e.reference.isChecked());self.assertTrue(e.formula.isReadOnly())
            self.assertTrue(e.publish.isVisible());self.assertFalse(e.publish_toggle.isChecked())
            e.publish_toggle.click();e.name.setText('LiveLength');e.notes.setPlainText('Measured length')
            e.dialog.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'measured-variable-dialog.png'))
            e.ok.click()
            self.assertFalse(e.dialog.isVisible(),e.status.text())
        invoke(create);self.assertEqual(len(measured.rows(s)),1)
        self.assertFalse(s.Constraints[0].Driving);identity=measured.rows(s)[0]['id']
        def cancel(e):
            self.assertEqual(e.name.text(),'LiveLength');self.assertEqual(e.notes.toPlainText(),'Measured length')
            e.name.setText('Discarded');e.dialog.reject()
        invoke(cancel);self.assertEqual(measured.rows(s)[0]['name'],'LiveLength');self.assertEqual(measured.rows(s)[0]['id'],identity)
        Gui.activeDocument().resetEdit()
