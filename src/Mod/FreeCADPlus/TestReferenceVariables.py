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

    def test_native_variable_leader_names_and_edit_expansion(self):
        s,a,b=self.setup_measurement()
        draft=variables.Draft(self.doc,self.owner);row=draft.add('tine_radius','4 mm','Driving dimension');draft.apply()
        expr=row['object']+'.'+row['property'];s.setExpression('Constraints[0]',expr)
        s.renameConstraint(0,'ArbitraryName');s.renameConstraint(4,'OrdinaryName');self.doc.recompute()
        before=([c.Name for c in s.Constraints],list(s.ExpressionEngine))
        prefs=App.ParamGet('User parameter:BaseApp/Preferences/Mod/Sketcher');old=prefs.GetBool('ShowDimensionalName',True)
        prefs.SetBool('ShowDimensionalName',True)
        def labels():
            result=[]
            def visit(node):
                if node.getTypeId().getName()=='SoDatumLabel':result.append(' '.join(node.getField('string').getValues()))
                if hasattr(node,'getNumChildren'):
                    for i in range(node.getNumChildren()):visit(node.getChild(i))
            visit(Gui.activeDocument().activeView().getSceneGraph());return ' | '.join(result)
        def edit(e,name,expanded):
            self.assertEqual(e.publish_toggle.isChecked(),expanded,(e.index,e.expression,list(s.ExpressionEngine),e.variable_id))
            self.assertEqual(e.name.isVisible(),expanded);self.assertEqual(e.name.text(),name)
            e.dialog.reject()
        try:
            Gui.activeDocument().setEdit(s.Name);QtTest.QTest.qWait(100)
            text=labels();self.assertIn('R1 = ',text);self.assertNotIn('ArbitraryName',text)
            self.assertIn('(D2 = ',text);self.assertNotIn('Measured_',text);self.assertIn('R5 = ',text)
            self.invoke_dimension(s,0,lambda e:edit(e,'tine_radius',True))
            self.invoke_dimension(s,1,lambda e:edit(e,'MeasuredWidth',True))
            self.invoke_dimension(s,4,lambda e:edit(e,'',True))
            self.assertEqual(before,([c.Name for c in s.Constraints],list(s.ExpressionEngine)))
            self.doc.openTransaction('Rename displayed variables');draft=variables.Draft(self.doc,self.owner)
            draft.rename(a['id'],'tine_span');draft.rename(row['id'],'pin_radius');draft.apply();self.doc.commitTransaction();QtTest.QTest.qWait(100)
            text=labels();self.assertIn('(D2 = ',text);self.assertIn('R1 = ',text)
            self.assertNotIn('MeasuredWidth',text);self.assertNotIn('tine_radius',text)
            self.assertEqual(before,([c.Name for c in s.Constraints],list(s.ExpressionEngine)))
            self.doc.undo();QtTest.QTest.qWait(100);self.assertIn('D2 = ',labels());self.assertIn('R1 = ',labels())
            self.doc.redo();QtTest.QTest.qWait(100);self.assertIn('D2 = ',labels())
            Gui.activeDocument().resetEdit();prefs.SetBool('ShowDimensionalName',False)
            Gui.activeDocument().setEdit(s.Name);QtTest.QTest.qWait(100)
            self.assertNotIn('tine_span',labels());self.assertNotIn('pin_radius',labels())
            Gui.activeDocument().resetEdit();prefs.SetBool('ShowDimensionalName',True)
            name=s.Name;path=Path(os.environ['PLUS_TEST_DIR'])/'variable-leader-names.cadprt'
            document.save_document(self.doc,path);App.closeDocument(self.doc.Name);self.doc=document.open_document(path);s=self.doc.getObject(name)
            Gui.activeDocument().setEdit(s.Name);QtTest.QTest.qWait(100);self.assertIn('D2 = ',labels())
            self.invoke_dimension(s,1,lambda e:edit(e,'tine_span',True))
        finally:
            Gui.activeDocument().resetEdit();prefs.SetBool('ShowDimensionalName',old)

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

    def test_measured_variable_drives_same_sketch_pattern(self):
        import json
        from freecad_plus import sketch_pattern_linked as linked,sketch_pattern_edit as edit
        from TestLinkedSketchPattern import options
        s=self.sketch();s.setDatum(0,App.Units.Quantity('4.76 mm'))
        index=s.addConstraint(Sketcher.Constraint('Distance',0,4.76));s.setDriving(index,False);self.doc.recompute()
        row=measured.publish(s,index,'tine_span',unit='mm')
        circle=s.addGeometry(Part.Circle(App.Vector(0,20,0),App.Vector(0,0,1),1));self.doc.recompute()
        value=options(3,4.76);value['d1']['units']={'@reference:value':json.dumps(dict(document=str(self.doc.Uid),context=s.Name,expression=s.Name+'.'+row['property'],entered='tine_span'))}
        key=linked.save(s,[circle],value)
        def check(pitch):
            ids=edit.identities(s);record=linked.records(s)[key]
            for n,instance in enumerate(record['instances'],1):
                copy=ids[next(iter(instance['geometry'].values()))]
                self.assertAlmostEqual(s.Geometry[copy].Center.x,n*pitch)
            self.assertAlmostEqual(record['options']['d1']['value'],pitch)
            self.assertEqual(s.solve(),0)
        check(4.76)
        s.setDatum(0,App.Units.Quantity('7 mm'));self.doc.recompute();check(7)
        s.setDatum(0,App.Units.Quantity('9 mm'));self.doc.recompute();check(9)
        self.doc.openTransaction('Rename measured pitch');draft=variables.Draft(self.doc,self.owner);draft.rename(row['id'],'RenamedPitch');draft.apply();self.doc.commitTransaction();check(9)
        name=s.Name;path=Path(os.environ['PLUS_TEST_DIR'])/'measured-pattern.cadprt';document.save_document(self.doc,path)
        App.closeDocument(self.doc.Name);self.doc=document.open_document(path);s=self.doc.getObject(name)
        s.setDatum(0,App.Units.Quantity('6 mm'));self.doc.recompute();check(6)
        # A measurement of this pattern's output cannot drive its own spacing.
        generated=edit.identities(s)[next(iter(linked.records(s)[key]['instances'][0]['geometry'].values()))]
        dim=s.addConstraint(Sketcher.Constraint('Diameter',generated,2));s.setDriving(dim,False);self.doc.recompute()
        output=measured.publish(s,dim,'OutputDiameter',unit='mm')
        bad=options(3,2);bad['d1']['units']={'@reference:value':json.dumps(dict(document=str(self.doc.Uid),context=s.Name,expression=s.Name+'.'+output['property'],entered='OutputDiameter'))}
        before=(dict(s.PatternDefinitions),list(s.ExpressionEngine),s.GeometryCount)
        with self.assertRaisesRegex(Exception,'[Cc]ircular|cycle'):linked.save(s,[circle],bad,key)
        self.assertEqual(before,(dict(s.PatternDefinitions),list(s.ExpressionEngine),s.GeometryCount));check(6)

    def test_pattern_indirect_measurement_edit_rejects_feedback(self):
        import json
        from freecad_plus import sketch_pattern_linked as linked,sketch_pattern_edit as edit
        from TestLinkedSketchPattern import options
        s,a,b=self.setup_measurement()
        value=options(3,2);value['d1']['units']={'@reference:value':json.dumps(dict(document=str(self.doc.Uid),context=s.Name,expression=s.Name+'.Constraints[2]',entered='Constraints[2]'))}
        key=linked.save(s,[2],value)
        # A valid measurement can drive a separate dimension used as pattern pitch.
        s.setExpression('Constraints[2]',a['object']+'.'+a['property']);self.doc.recompute()
        self.assertAlmostEqual(linked.records(s)[key]['options']['d1']['value'],8)
        generated=edit.identities(s)[next(iter(linked.records(s)[key]['instances'][0]['geometry'].values()))]
        dim=s.addConstraint(Sketcher.Constraint('Diameter',generated,2));s.setDriving(dim,False);self.doc.recompute()
        output=measured.publish(s,dim,'PatternOutput',unit='mm')
        before=list(s.ExpressionEngine)
        with self.assertRaisesRegex(Exception,'[Cc]ircular|cycle'):
            s.setExpression('Constraints[2]',output['object']+'.'+output['property'])
        self.assertEqual(before,list(s.ExpressionEngine));self.assertEqual(s.solve(),0)
        s.setDatum(0,App.Units.Quantity('6 mm'));self.doc.recompute()
        self.assertAlmostEqual(linked.records(s)[key]['options']['d1']['value'],12)

    def test_native_pattern_accepts_measured_pitch_and_chains(self):
        from freecad_plus import sketch_pattern_linked as linked,sketch_pattern_edit as edit
        from TestLinkedSketchPattern import options
        s,a,b=self.setup_measurement()
        first=linked.save(s,[0],options(2,20))
        generated=edit.identities(s)[next(iter(linked.records(s)[first]['instances'][0]['geometry'].values()))]
        dim=s.addConstraint(Sketcher.Constraint('Diameter',generated,8));s.setDriving(dim,False);self.doc.recompute()
        measured.publish(s,dim,'tine_span',unit='mm')
        Gui.activeDocument().setEdit(s.Name);Gui.Selection.clearSelection();Gui.Selection.addSelection(self.doc.Name,s.Name,'Edge3')
        Gui.runCommand('Sketcher_Translate');QtTest.QTest.qWait(150)
        task=Gui.getMainWindow().findChild(QtWidgets.QWidget,'SketchPatternPanel')
        self.assertIsNotNone(task);task.d1.method.setCurrentText('Vector');task.d1.count.setValue(2)
        field=task.d1.value._formula_controller;field.formula.setPlainText('tine_span + 2 mm');field.prepare();task.sync()
        # Apply becomes available after the scheduled formula preview runs.
        task.scheduler.flush()
        self.assertTrue(task.apply.isEnabled(),task.status.text());self.assertTrue(task.apply_pattern(),task.status.text())
        key=next(k for k in linked.records(s) if k!=first)
        task.notify('finish');QtTest.QTest.qWait(100);Gui.activeDocument().resetEdit();self.doc.recompute()
        s.setDatum(0,App.Units.Quantity('6 mm'));self.doc.recompute()
        output=edit.identities(s)[next(iter(linked.records(s)[key]['instances'][0]['geometry'].values()))]
        self.assertAlmostEqual(s.Geometry[output].Center.x,s.Geometry[2].Center.x+14)
        self.assertAlmostEqual(linked.records(s)[key]['options']['d1']['value'],14)
        Gui.activeDocument().setEdit(s.Name);QtTest.QTest.qWait(100)
        listing=Gui.getMainWindow().findChild(QtWidgets.QListWidget,'listWidgetConstraints')
        row=next(listing.item(i) for i in range(listing.count()) if listing.item(i).data(QtCore.Qt.UserRole+1)==key)
        listing.itemActivated.emit(row);QtTest.QTest.qWait(150)
        task=Gui.getMainWindow().findChild(QtWidgets.QWidget,'SketchPatternPanel')
        self.assertIn('tine_span',task.d1.value._formula_controller.formula.toPlainText())
        task.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'measured-pattern-dialog.png'))
        before=list(s.ExpressionEngine);task.notify('cancel');QtTest.QTest.qWait(100)
        self.assertEqual(before,list(s.ExpressionEngine));Gui.activeDocument().resetEdit()

    def test_measured_angle_drives_circular_pattern_without_unit_drift(self):
        import json
        from freecad_plus import sketch_pattern_linked as linked,sketch_pattern_edit as edit
        s=self.owner.newObject('Sketcher::SketchObject','AngularPattern')
        s.addGeometry(Part.LineSegment(App.Vector(),App.Vector(8,4,0)))
        s.addConstraint(Sketcher.Constraint('Angle',0,math.radians(30)))
        s.addConstraint(Sketcher.Constraint('Angle',0,math.radians(30)));s.setDriving(1,False)
        s.addGeometry(Part.Circle(App.Vector(10,0,0),App.Vector(0,0,1),1));self.doc.recompute()
        row=measured.publish(s,1,'MeasuredAngle',unit='deg')
        ref=dict(document=str(self.doc.Uid),context=s.Name,expression=s.Name+'.'+row['property']+' / 2',entered='MeasuredAngle / 2')
        value=dict(pattern='Circular',directions='Angular',center=(-1,1),angular=dict(mode='One dimension',count=3,value=15,spacing='Pitch',units={'@reference:value':json.dumps(ref)}))
        key=linked.save(s,[1],value)
        for angle in (80,40):
            s.setDatum(0,App.Units.Quantity(str(angle)+' deg'));self.doc.recompute()
            for n,instance in enumerate(linked.records(s)[key]['instances'],1):
                g=s.Geometry[edit.identities(s)[next(iter(instance['geometry'].values()))]]
                self.assertAlmostEqual(g.Center.x,10*math.cos(math.radians(angle*n/2)))
                self.assertAlmostEqual(g.Center.y,10*math.sin(math.radians(angle*n/2)))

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
            self.assertIn('D2',e.formula.toPlainText());self.assertFalse(e.name.text())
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

    def test_reference_name_validation_and_legacy_notes(self):
        s,first,_=self.setup_measurement()
        for bad in ('X','AB','2AB','X12','x000123'):
            with self.assertRaises(ValueError):measured.publish(s,1,bad)
        records=measured.registry(s)
        records[s.Constraints[1].Name]['name']='XY'
        measured.write(s,records)
        Gui.activeDocument().setEdit(s.Name)
        def edit(e):
            self.assertEqual(e.name.text(),'XY')
            e.name.setText('X')
            e.accept()
            self.assertTrue(e.dialog.isVisible())
            self.assertIn('at least 3 characters',e.status.text())
            e.name.setText('XY')
            e.notes.setPlainText('Existing measurement')
            e.accept()
            self.assertFalse(e.dialog.isVisible(),e.status.text())
        try:self.invoke_dimension(s,1,edit)
        finally:Gui.activeDocument().resetEdit()
        row=next(r for r in measured.rows(s) if r['id']==first['id'])
        self.assertEqual((row['name'],row['notes']),('XY','Existing measurement'))
        self.assertEqual(measured.publish(s,1,'X1X')['id'],first['id'])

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
            self.assertTrue(e.publish.isVisible());self.assertTrue(e.publish_toggle.isChecked())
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
