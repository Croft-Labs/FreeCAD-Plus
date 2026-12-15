# SPDX-License-Identifier: LGPL-2.1-or-later
import copy,json,os,unittest
from pathlib import Path
import FreeCAD as App,FreeCADGui as Gui,Part,Sketcher
from PySide6 import QtCore,QtGui,QtWidgets,QtTest
from freecad_plus import document,editing,variables,variable_task,quantity_fields,quantity_links,sketch_dimension


class TestVariables(unittest.TestCase):
    def setUp(self):
        self.before=set(App.listDocuments());self.doc=document.new_document('VariableTest');self.root=document.validate(self.doc);self.owner=self.root.Definitions[0]
        editing.edit((self.root.Group[0],));self.dialogs=[]
        prefs=App.ParamGet('User parameter:BaseApp/Preferences/Units')
        self.precision={key:prefs.GetInt(key,default) for key,default in (('Decimals',2),('SecondaryDecimals',3))}
        App.ParamGet('User parameter:BaseApp/Preferences/Units').SetInt('Decimals',2)
        App.ParamGet('User parameter:BaseApp/Preferences/Units').SetInt('SecondaryDecimals',2)
    def tearDown(self):
        from freecad_plus import measurement_task
        if measurement_task._popup:measurement_task._popup.reject()
        if variable_task._active:variable_task._active.reject()
        for dlg in self.dialogs:dlg.close()
        for name in set(App.listDocuments())-self.before:App.closeDocument(name)
        prefs=App.ParamGet('User parameter:BaseApp/Preferences/Units')
        for key,value in self.precision.items():prefs.SetInt(key,value)
        QtTest.QTest.qWait(20)
    def create(self):
        d=variables.Draft(self.doc,self.owner);r=d.add('Pitch','0.5 in','Pin spacing');d.add('Count','2');d.add('OverallLength','Pitch * Count + 2 mm')
        self.doc.openTransaction('Variables');d.apply();self.doc.commitTransaction();return d,r
    def sketch(self):
        obj=self.owner.newObject('Sketcher::SketchObject','Sketch');obj.addGeometry(Part.LineSegment(App.Vector(0,0,0),App.Vector(28.486647,0,0)),False)
        obj.addConstraint(Sketcher.Constraint('Distance',0,28.486647));self.doc.recompute();return obj
    def editor(self,sketch,new=False):
        path=Path(__file__).resolve().parents[2]/'Sketcher/Gui/InsertDatum.ui'
        if not path.exists():path=Path('C:/Users/dgium/Documents/__Apps/FreeCAD/FreeCAD-Plus/src/Mod/Sketcher/Gui/InsertDatum.ui')
        dlg=Gui.UiLoader().load(str(path));dlg.label.setText('Length:');dlg.labelEdit.setProperty('value',sketch.getDatum(0));dlg.name.setText('ExistingConstraintName')
        e=sketch_dimension.Editor(dlg,sketch,0,new);self.dialogs.append(dlg);dlg.show();QtTest.QTest.qWait(50);return e
    def test_native_id_rename_recompute_save_and_undo(self):
        d,r=self.create();obj=self.doc.getObject(r['object']);prop=r['property'];uid=variables.identity(obj,prop)
        feature=self.owner.newObject('PartDesign::Feature','Consumer');feature.addProperty('App::PropertyLength','Length');feature.setExpression('Length',obj.Name+'.'+prop);self.doc.recompute()
        d=variables.Draft(self.doc,self.owner);d.rename(uid,'PinPitch');self.doc.openTransaction('Rename');d.apply();self.doc.commitTransaction()
        self.assertEqual(variables.identity(obj,prop),uid);self.assertAlmostEqual(feature.Length.Value,12.7)
        self.assertEqual(variables.display_expression(self.doc,obj.Name+'.'+prop),'PinPitch');self.assertIn('PinPitch',next(r for r in variables.rows(self.doc) if r['name']=='OverallLength')['value'])
        self.doc.undo();self.assertIn('Pitch',[r['name'] for r in variables.rows(self.doc)]);self.doc.redo()
        objname=obj.Name;path=Path(os.environ['PLUS_TEST_DIR'])/'variables.cadprt';document.save_document(self.doc,path);App.closeDocument(self.doc.Name);self.doc=document.open_document(path)
        self.assertEqual(variables.identity(self.doc.getObject(objname),prop),uid)
    def test_legacy_adoption_and_precise_values(self):
        legacy=self.owner.newObject('App::VarSet','Legacy');legacy.addProperty('App::PropertyLength','Width');legacy.Width=28.4866471234567
        d=variables.Draft(self.doc,self.owner);uid=d.rows[0]['id'];d.rename(uid,'SheetWidth');d.apply()
        self.assertEqual(legacy.Width.Value,28.4866471234567);self.assertEqual(variables.identity(legacy,'Width'),uid);document.validate(self.doc)
    def test_variable_name_rules_preserve_legacy_bindings(self):
        for bad in ('X','AB','2AB','X12','x000123'):
            draft=variables.Draft(self.doc,self.owner)
            draft.add(bad,'2 mm')
            with self.assertRaises(ValueError):draft.apply()
            self.assertEqual(variables.rows(self.doc),[])
        legacy=self.owner.newObject('App::VarSet','Legacy')
        legacy.addProperty('App::PropertyLength','XY')
        legacy.XY=8
        draft=variables.Draft(self.doc,self.owner)
        row=draft.add('X1X','XY / 2')
        draft.apply()
        path=Path(os.environ['PLUS_TEST_DIR'])/'short-names.cadprt'
        document.save_document(self.doc,path)
        App.closeDocument(self.doc.Name)
        self.doc=document.open_document(path)
        draft=variables.Draft(self.doc)
        for bad in ('X','AB','2AB','X12','x000123'):
            with self.assertRaises(ValueError):draft.rename(row['id'],bad)
        old=next(r for r in draft.rows if r['name']=='XY')
        old['value']='18 mm'
        draft.apply()
        self.assertAlmostEqual(draft.evaluate('X1X').Value,9)
        draft.rename(old['id'],'Pitch')
        draft.apply()
        self.assertAlmostEqual(draft.evaluate('X1X').Value,9)
        self.assertEqual({r['name'] for r in draft.rows},{'Pitch','X1X'})

    def test_duplicates_cycles_units_and_delete_are_guarded(self):
        d,r=self.create();d=variables.Draft(self.doc,self.owner);d.add('Pitch','1 mm')
        with self.assertRaises(ValueError):d.validate()
        d=variables.Draft(self.doc,self.owner);d.rows[0]['value']='OverallLength'
        with self.assertRaises(ValueError):d.validate()
        d=variables.Draft(self.doc,self.owner);d.rows=[row for row in d.rows if row['name']!='Pitch']
        with self.assertRaises(Exception):d.validate()
        d=variables.Draft(self.doc,self.owner);d.rows[0]['value']='30 deg'
        with self.assertRaises(ValueError):d.validate()
    def test_pending_popup_cancel_and_parent_commit(self):
        field=quantity_fields.QuantityNumber();field.setRange(-1000,1000);popup=variable_task.Popup(field);self.dialogs.append(popup)
        row=popup.draft.add('Spacing','1 in','Test notes');popup.form.grid.fill();popup.form.grid.selectRow(0);popup.use()
        self.assertFalse(any(o.TypeId=='App::VarSet' for o in self.doc.Objects));self.assertAlmostEqual(field.value(),25.4)
        feature=self.owner.newObject('Part::Feature','Feature');feature.addProperty('App::PropertyLength','Length')
        self.doc.openTransaction('Parent');quantity_fields.save(feature,quantity_fields.units({'Length':field}));self.doc.recompute();self.doc.commitTransaction()
        self.assertAlmostEqual(feature.Length.Value,25.4);document.validate(self.doc);self.doc.undo();self.assertFalse(any(o.TypeId=='App::VarSet' for o in self.doc.Objects))
    def test_task_apply_reset_cancel(self):
        task=variable_task.show();task.draft.add('WallThickness','1.5 mm','Wall');task.form.grid.fill();self.assertTrue(task.apply(),task.form.status.text())
        self.assertFalse(task.form.grid.selectedItems());self.assertEqual(task.form.grid.rowCount(),1)
        task.draft.rows[0]['name']='NotSaved';task.reject();self.assertEqual(variables.rows(self.doc)[0]['name'],'WallThickness')
    def test_stale_editor_does_not_overwrite(self):
        d,r=self.create();stale=variables.Draft(self.doc,self.owner);d.rename(r['id'],'PinPitch');d.apply()
        stale.apply();self.assertEqual(variables.rows(self.doc)[0]['name'],'PinPitch')
        stale=variables.Draft(self.doc,self.owner);d.rows[0]['value']='1 in';d.apply()
        with self.assertRaises(ValueError):stale.apply()
        self.assertAlmostEqual(getattr(self.doc.getObject(r['object']),r['property']).Value,25.4)
        stale=variables.Draft(self.doc,self.owner);stale.rename(r['id'],'LocalPitch');d.rename(r['id'],'RemotePitch');d.apply()
        with self.assertRaises(ValueError):stale.apply()
        self.assertEqual(variables.rows(self.doc)[0]['name'],'RemotePitch')
    def test_formula_completion_growth_and_precision(self):
        self.create();sketch=self.sketch();e=self.editor(sketch,True)
        self.assertAlmostEqual(e.number.value(),28.48)
        e.formula.setPlainText('1.123456789 in');self.assertAlmostEqual(e.number.value(),28.5358024406)
        e.fx.setChecked(True);e.formula.setPlainText('Pitch * 2 + 2 mm');e.feedback();self.assertTrue(e.ok.isEnabled());self.assertIn('1.08',e.result.text())
        height=e.formula.height();e.formula.setPlainText('Pitch +\nPitch +\nPitch +\nPitch +\nPitch');self.assertGreater(e.formula.height(),height)
        e.formula.setPlainText('Pit');cursor=e.formula.textCursor();cursor.movePosition(QtGui.QTextCursor.End);e.formula.setTextCursor(cursor);e.formula.suggest();QtTest.QTest.keyClick(e.formula,QtCore.Qt.Key_Tab);self.assertEqual(e.formula.toPlainText(),'Pitch')
        e.reference.setChecked(True);self.assertTrue(e.publish.isVisible());self.assertTrue(e.formula.isReadOnly());self.assertFalse(e.form.findChildren(QtWidgets.QLineEdit,'name'))
    def test_existing_precision_and_dimension_cancel(self):
        sketch=self.sketch();e=self.editor(sketch);self.assertAlmostEqual(e.number.value(),28.486647)
        e.name.setText('NewLength');e.dialog.reject();self.assertFalse(variables.rows(self.doc));self.assertAlmostEqual(sketch.getDatum(0).Value,28.486647)

    def test_variable_section_collapses_resizes_and_retains_draft(self):
        sketch=self.sketch();before=sketch.getDatum(0).Value
        for new in (True,False):
            e=self.editor(sketch,new=new);QtTest.QTest.qWait(80)
            self.assertTrue(e.publish_toggle.isChecked());self.assertTrue(e.name.isVisible())
            e.publish_toggle.click();QtTest.QTest.qWait(80)
            compact=e.dialog.height()
            QtTest.QTest.mouseClick(e.publish_toggle,QtCore.Qt.LeftButton);QtTest.QTest.qWait(80)
            self.assertTrue(e.name.isVisible());self.assertTrue(e.notes.isVisible())
            self.assertGreater(e.dialog.height(),compact)
            e.name.setText('OverallLength');e.notes.setPlainText('Optional length description')
            QtTest.QTest.mouseClick(e.publish_toggle,QtCore.Qt.LeftButton);QtTest.QTest.qWait(80)
            self.assertEqual(e.dialog.height(),compact);self.assertFalse(e.name.isVisible())
            self.assertEqual(e.name.text(),'OverallLength');self.assertEqual(e.notes.toPlainText(),'Optional length description')
            e.reference.setChecked(True);self.assertTrue(e.publish.isVisible());self.assertTrue(e.formula.isReadOnly())
            e.reference.setChecked(False);self.assertTrue(e.publish.isVisible());self.assertFalse(e.name.isVisible())
            e.dialog.reject()
        self.assertFalse(variables.rows(self.doc));self.assertAlmostEqual(sketch.getDatum(0).Value,before)

    def test_native_new_dimension_collapsed_variable_accept_and_reopen(self):
        sketch=self.owner.newObject('Sketcher::SketchObject','Sketch')
        sketch.addGeometry(Part.LineSegment(App.Vector(),App.Vector(28.486647,0,0)),False);self.doc.recompute()
        Gui.activeDocument().setEdit(sketch.Name);Gui.Selection.clearSelection();Gui.Selection.addSelection(self.doc.Name,sketch.Name,'Edge1')
        observed={}
        def interact():
            try:
                e=next(iter(sketch_dimension._editors.values()))
                self.assertTrue(e.publish_toggle.isChecked());self.assertTrue(e.name.isVisible())
                e.dialog.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'dimension-collapsed.png'))
                QtTest.QTest.qWait(60)
                e.formula.setPlainText('12.3456789 mm');e.name.setText('OverallLength');e.notes.setPlainText('Precise length')
                e.dialog.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'dimension-expanded.png'))
                e.publish_toggle.click();QtTest.QTest.qWait(60);e.accept()
                self.assertFalse(e.dialog.isVisible(),e.status.text())
            except BaseException as error:observed['error']=repr(error)
            finally:
                for dlg in QtWidgets.QApplication.topLevelWidgets():
                    if isinstance(dlg,QtWidgets.QDialog) and dlg.objectName()=='PlusSketchDatumDialog' and dlg.isVisible():dlg.reject()
        try:
            QtCore.QTimer.singleShot(100,interact);Gui.runCommand('Sketcher_ConstrainDistance',0)
            self.assertNotIn('error',observed,observed);self.assertEqual(sketch.ConstraintCount,1)
            self.assertAlmostEqual(sketch.getDatum(0).Value,12.3456789)
            row=variables.rows(self.doc)[0];self.assertEqual(row['name'],'OverallLength');self.assertEqual(row['notes'],'Precise length')
            self.assertTrue(row['dimension']);self.assertTrue(row['property'].startswith('Constraints.'))
        finally:Gui.activeDocument().resetEdit()
        e=self.editor(sketch);self.assertTrue(e.publish_toggle.isChecked())
        self.assertTrue(e.name.isVisible());self.assertEqual(e.name.text(),'OverallLength');self.assertEqual(e.notes.toPlainText(),'Precise length');e.dialog.reject()
        name=sketch.Name;path=Path(os.environ['PLUS_TEST_DIR'])/'variable-section.cadprt'
        document.save_document(self.doc,path);App.closeDocument(self.doc.Name);self.doc=document.open_document(path)
        self.assertAlmostEqual(self.doc.getObject(name).getDatum(0).Value,12.3456789)
        self.assertEqual(variables.rows(self.doc)[0]['name'],'OverallLength')

    def test_native_dimension_leaders_plain_with_formula_and_state_colors(self):
        sketch=self.sketch();sketch.setExpression('Constraints[0]','14.2433235 mm * 2')
        circle=sketch.addGeometry(Part.Circle(App.Vector(10,10,0),App.Vector(0,0,1),5),False)
        diameter=sketch.addConstraint(Sketcher.Constraint('Diameter',circle,10.0));self.doc.recompute()
        def labels():
            result=[]
            def visit(node):
                if node.getTypeId().getName()=='SoDatumLabel':
                    result.append((' '.join(node.getField('string').getValues()),tuple(node.getField('textColor').getValue())))
                if hasattr(node,'getNumChildren'):
                    for i in range(node.getNumChildren()):visit(node.getChild(i))
            visit(Gui.activeDocument().activeView().getSceneGraph());return result
        def color(text):return next(value for label,value in labels() if text in label)
        expression=list(sketch.ExpressionEngine)
        try:
            Gui.activeDocument().setEdit(sketch.Name);Gui.Selection.clearSelection();QtTest.QTest.qWait(80)
            self.assertTrue(all('ƒ' not in label for label,_ in labels()),labels())
            regular=color('10.00');self.assertEqual(color('28.49'),regular)
            Gui.Selection.addSelection(self.doc.Name,sketch.Name,'Constraint1');QtTest.QTest.qWait(80)
            self.assertNotEqual(color('28.49'),regular)
            Gui.Selection.clearSelection();QtTest.QTest.qWait(80);self.assertEqual(color('28.49'),regular)
            sketch.setDriving(diameter,False);self.doc.recompute();QtTest.QTest.qWait(80)
            self.assertTrue(any(label.startswith('(') and '10.00' in label for label,_ in labels()))
            self.assertNotEqual(color('10.00'),regular)
            sketch.setActive(0,False);self.doc.recompute();QtTest.QTest.qWait(80)
            self.assertNotEqual(color('28.49'),regular);self.assertEqual(list(sketch.ExpressionEngine),expression)
            sketch.setActive(0,True);sketch.setExpression('Constraints[0]','20 mm * 2');self.doc.recompute();QtTest.QTest.qWait(80)
            self.assertEqual(color('40.00'),regular);self.assertTrue(all('ƒ' not in label for label,_ in labels()))
            Gui.activeDocument().activeView().viewTop();Gui.activeDocument().activeView().fitAll()
            Gui.activeDocument().activeView().saveImage(str(Path(os.environ['PLUS_TEST_DIR'])/'plain-leaders.png'),900,600,'Current')
        finally:Gui.activeDocument().resetEdit()
    def test_dimension_variable_creation_prepares_native_accept(self):
        sketch=self.sketch();self.doc.openTransaction('Dimension');e=self.editor(sketch);e.name.setText('OverallLength');e.notes.setPlainText('Length of the body');e.formula.setPlainText('1.25 in');e.accept()
        self.assertTrue(e.native.property('PlusInlineDatum'));expression=e.native.property('PlusExpression');self.assertTrue(variables.rows(self.doc)[0]['dimension'])
        sketch.setExpression('Constraints[0]',expression);self.doc.recompute();self.assertAlmostEqual(sketch.getDatum(0).Value,31.75)
        self.doc.abortTransaction();self.assertFalse(variables.rows(self.doc))

    def test_formula_unit_hint_excludes_scalar_arithmetic(self):
        for text in ('1.4 mm * 0.7','1.4 mm * 2','1.4 mm / 2','1.4 mm - 0.4 mm'):
            with self.subTest(text=text):
                self.assertIsNone(variables.literal_unit(text,App.Units.Length))
                draft=variables.Draft(self.doc,self.owner);row=draft.add('FormulaLength',text);row['unit']='mm'
                expected=draft.evaluate(text).Value
                self.doc.openTransaction('Formula variable')
                try:
                    draft.apply();self.assertEqual(row['unit'],'mm')
                    self.assertAlmostEqual(getattr(self.doc.getObject(row['object']),row['property']).Value,expected)
                finally:self.doc.abortTransaction()
        for text,unit in (('1.25 in','in'),('2 mm^2','mm^2'),('3 m/s^2','m/s^2')):
            self.assertEqual(variables.literal_unit(text,App.Units.Quantity(text).Unit),unit)

    def test_native_named_dimension_accepts_arithmetic(self):
        sketch=self.sketch();Gui.activeDocument().setEdit(sketch.Name)
        def invoke(action):
            errors=[]
            Gui.Selection.clearSelection();Gui.Selection.addSelection(self.doc.Name,sketch.Name,'Constraint1')
            def interact():
                e=next(iter(sketch_dimension._editors.values()))
                try:action(e)
                except BaseException as error:errors.append(error);e.dialog.reject()
                finally:
                    if e.dialog.isVisible():e.dialog.reject()
            QtCore.QTimer.singleShot(150,interact);Gui.runCommand('Sketcher_ChangeDimensionConstraint',0)
            if errors:raise errors[0]
        def create(e):
            e.publish_toggle.click();e.name.setText('between_tines');e.formula.setPlainText('1.4 mm * 0.7')
            self.assertAlmostEqual(e.number.value(),.98);e.ok.click()
            self.assertFalse(e.dialog.isVisible(),e.status.text())
        invoke(create);self.assertAlmostEqual(sketch.getDatum(0).Value,.98)
        row=next(r for r in variables.rows(self.doc) if r['name']=='between_tines');identity=row['id']
        def reopen(e):
            self.assertEqual(e.name.text(),'between_tines');self.assertIn('0.7',e.formula.toPlainText())
            e.dialog.adjustSize();Gui.updateGui();QtTest.QTest.qWait(150)
            e.dialog.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'accepted-formula-reopened.png'))
            e.formula.setPlainText('1.4 mm * 0.8');e.dialog.reject()
        invoke(reopen);self.assertAlmostEqual(sketch.getDatum(0).Value,.98)
        Gui.activeDocument().resetEdit();name=sketch.Name;path=Path(os.environ['PLUS_TEST_DIR'])/'named-formula.cadprt'
        document.save_document(self.doc,path);App.closeDocument(self.doc.Name);self.doc=document.open_document(path)
        sketch=self.doc.getObject(name);self.assertAlmostEqual(sketch.getDatum(0).Value,.98)
        self.assertEqual(next(r for r in variables.rows(self.doc) if r['name']=='between_tines')['id'],identity)

    def test_real_native_dimension_command(self):
        sketch=self.sketch();Gui.activeDocument().setEdit(sketch.Name);Gui.Selection.clearSelection();Gui.Selection.addSelection(self.doc.Name,sketch.Name,'Constraint1')
        self.doc.openTransaction('Edit dimension');observed={}
        def interact():
            try:
                editor=next(iter(sketch_dimension._editors.values()));observed['editor']=True
                self.assertFalse(editor.dialog.findChild(QtWidgets.QLineEdit,'name').isVisible())
                editor.name.setText('BodyLength');editor.notes.setPlainText('Length of the enclosure');editor.formula.setPlainText('1.125 in')
                editor.form.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'native-sketch-dimension.png'))
                QtTest.QTest.keyClick(editor.formula,QtCore.Qt.Key_Return);observed['error']=editor.status.text() if editor.dialog.isVisible() else None
            except Exception as error:observed['exception']=str(error)
            finally:
                for dlg in QtWidgets.QApplication.topLevelWidgets():
                    if isinstance(dlg,QtWidgets.QDialog) and dlg.objectName()=='PlusSketchDatumDialog' and dlg.isVisible():dlg.reject()
        QtCore.QTimer.singleShot(100,interact);Gui.runCommand('Sketcher_ChangeDimensionConstraint',0)
        self.assertTrue(observed.get('editor'),observed);self.assertNotIn('exception',observed);self.assertIsNone(observed.get('error'),observed)
        self.assertAlmostEqual(sketch.getDatum(0).Value,28.575);self.assertEqual(variables.rows(self.doc)[0]['name'],'BodyLength')
        self.assertTrue(variables.rows(self.doc)[0]['dimension']);Gui.activeDocument().resetEdit()

    def test_home_command_active_owner_without_selection(self):
        Gui.Selection.clearSelection();Gui.runCommand('Std_VarSet',0);task=variable_task._active;self.assertIsNotNone(task)
        task.draft.add('Width','2 in','Width of the panel');task.form.grid.fill();self.assertTrue(task.apply(),task.form.status.text())
        self.assertTrue(any(o.TypeId=='App::VarSet' for o in self.owner.Group));document.validate(self.doc)
        task.form.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'native-variable-task.png'));task.reject()

    def test_sketch_formula_popup_and_measurement_viewer(self):
        from freecad_plus import measurements,measurement_task
        from pivy import coin
        self.create();box=self.owner.newObject('Part::Feature','Box');box.Shape=Part.makeBox(25.4,10,5);self.doc.recompute()
        measure=measurements.save(self.doc,self.owner,[(box,'Face1'),(box,'Face2')],'Distance','in','MeasuredWidth')
        sketch=self.sketch();Gui.activeDocument().setEdit(sketch.Name)
        view=Gui.activeDocument().activeView();view.setAnimationEnabled(False);view.viewTop();view.fitAll()
        e=self.editor(sketch);e.dialog.setModal(True);e.dialog.hide();e.dialog.show();e.measure_value();task=measurement_task._popup
        task.dialog.move(20,50);e.dialog.move(20,50);QtTest.QTest.qWait(100)
        self.assertEqual(e.dialog.windowModality(),QtCore.Qt.NonModal)
        search=coin.SoSearchAction();search.setType(coin.SoType.fromName('SoFrameLabel'));search.setInterest(coin.SoSearchAction.ALL);search.setSearchingAll(True);search.apply(measure.ViewObject.RootNode)
        widget=view.graphicsView().viewport();ratio=widget.devicePixelRatioF();hit=None
        for path in search.getPaths():
            matrix=coin.SoGetMatrixAction(coin.SbViewportRegion(widget.width(),widget.height()));matrix.apply(path)
            point=matrix.getMatrix().multVecMatrix(coin.SbVec3f(0,0,0));screen=view.getPointOnScreen(App.Vector(*point.getValue()))
            for dx in range(-40,120,8):
                for dy in range(-24,25,8):
                    xy=(int(screen[0]+dx),int(screen[1]+dy));info=view.getObjectInfo(xy,0)
                    if info:
                        obj=self.doc.getObject(info['Object']);obj=obj.getSubObject(info.get('Component',''),1) if info.get('Component') else obj
                        if obj==measure:hit=xy;break
                if hit:break
            if hit:break
        self.assertIsNotNone(hit,'Native measurement annotation must be visible in sketch editing')
        QtTest.QTest.mouseClick(widget,QtCore.Qt.LeftButton,QtCore.Qt.NoModifier,QtCore.QPoint(round(hit[0]/ratio),widget.height()-1-round(hit[1]/ratio)));QtTest.QTest.qWait(100)
        self.assertEqual(task.existing,measure,task.form.status.text());self.assertTrue(task.accept(),task.form.status.text())
        self.assertTrue(e.form.isEnabled());self.assertAlmostEqual(e.number.value(),25.4)
        e.fx.setChecked(True);e.formula.setPlainText('Pitch * 2 + 2 mm');e.form.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'native-inline-formula.png'))
        self.assertTrue(e.ok.isEnabled());e.dialog.reject();Gui.activeDocument().resetEdit()

    def test_pending_variable_in_body_pattern_and_rename(self):
        from freecad_plus import transform_task
        box=self.owner.newObject('Part::Feature','Box');box.Shape=Part.makeBox(2,2,2);self.doc.recompute()
        task=transform_task.show('Linear pattern');task.addSelection(self.doc.Name,box.Name,'');field=task.form.steps[0].value
        popup=variable_task.Popup(field);row=popup.draft.add('Pitch','0.5 in','Distance between copies');popup.form.grid.fill();popup.form.grid.selectRow(0);popup.use()
        self.assertFalse(variables.rows(self.doc));self.assertTrue(task.apply(),task.form.status.text());feature=task.results[0];task.reject()
        var=self.doc.getObject(row['object']);prop=row['property'];identity=variables.identity(var,prop);before=feature.Shape.BoundBox.XLength
        task=transform_task.show(feature=feature);QtTest.QTest.qWait(60);popup=variable_task.Popup(task.form.steps[0].value)
        field=task.form.steps[0].value
        self.assertIn('Pitch',field._formula_controller.formula.toPlainText(),str(getattr(field,'_quantity_reference',None)))
        popup.form.grid.item(0,0).setText('CopySpacing');popup.form.grid.item(0,1).setText('1 in');popup.form.grid.selectRow(0)
        popup.show();QtTest.QTest.qWait(40);popup.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'native-variable-popup.png'));popup.use()
        self.assertTrue(task.apply(),task.form.status.text());task.reject()
        self.assertEqual(variables.identity(var,prop),identity);self.assertEqual(variables.rows(self.doc)[0]['name'],'CopySpacing');self.assertGreater(feature.Shape.BoundBox.XLength,before)
        self.doc.undo();self.assertEqual(variables.rows(self.doc)[0]['name'],'Pitch')

    def test_inline_formula_creates_variable_and_reopens(self):
        d,r=self.create();sketch=self.sketch();self.doc.openTransaction('Formula dimension');e=self.editor(sketch)
        e.fx.setChecked(True);e.formula.setPlainText('Pitch * 2 + 2 mm');e.name.setText('BodyLength');e.notes.setPlainText('Includes edge clearance');e.accept()
        self.assertTrue(e.native.property('PlusInlineDatum'),e.status.text());expr=e.native.property('PlusExpression');sketch.setExpression('Constraints[0]',expr);self.doc.recompute();self.doc.commitTransaction()
        self.assertAlmostEqual(sketch.getDatum(0).Value,27.4);e=self.editor(sketch);self.assertEqual(e.name.text(),'BodyLength');self.assertFalse(e.fx.isChecked());self.assertIn('Pitch',e.formula.toPlainText());e.dialog.reject()
        d=variables.Draft(self.doc,self.owner);d.rename(r['id'],'PinPitch');d.apply();e=self.editor(sketch);self.assertIn('PinPitch',e.formula.toPlainText());e.dialog.reject()

    def test_formula_invalid_and_self_dependency_leave_document_unchanged(self):
        sketch=self.sketch();e=self.editor(sketch);before=[o.Name for o in self.doc.Objects]
        e.fx.setChecked(True);e.formula.setPlainText('30 deg');e.feedback();self.assertFalse(e.ok.isEnabled());self.assertEqual(e.result.text(),'—')
        e.formula.setPlainText('Sketch.Constraints[0]');e.name.setText('Circular');e.accept();self.assertFalse(e.native.property('PlusInlineDatum'));self.assertEqual(before,[o.Name for o in self.doc.Objects]);e.dialog.reject()

    def test_secondary_precision_and_history_editor(self):
        App.ParamGet('User parameter:BaseApp/Preferences/Units').SetInt('SecondaryDecimals',4)
        self.assertEqual(sketch_dimension.places('in'),4);self.assertEqual(sketch_dimension.places('mm'),2)
        d,r=self.create();editing.edit_feature(self.doc,self.doc.getObject(r['object']));self.assertIsNotNone(variable_task._active);variable_task._active.reject()

    def test_entered_units_order_and_integer_guards(self):
        d,r=self.create();saved=variables.rows(self.doc)
        self.assertEqual([row['name'] for row in saved],['Pitch','Count','OverallLength']);self.assertEqual(saved[0]['unit'],'in')
        integer=self.owner.newObject('App::VarSet','IntegerVars');integer.addProperty('App::PropertyInteger','Copies');integer.Copies=3
        d=variables.Draft(self.doc,self.owner);next(row for row in d.rows if row['name']=='Copies')['value']='3.5'
        with self.assertRaises(ValueError):d.apply()
        self.assertEqual(integer.Copies,3)

    def test_angular_variable_and_formula_popup_caret(self):
        d=variables.Draft(self.doc,self.owner);d.add('Tilt','30 deg');d.add('OtherTilt','5 deg');d.apply()
        sketch=self.owner.newObject('Sketcher::SketchObject','Sketch');sketch.addGeometry(Part.LineSegment(App.Vector(),App.Vector(10,10,0)),False)
        sketch.addConstraint(Sketcher.Constraint('Angle',0,0.7853981633974483));self.doc.recompute();e=self.editor(sketch)
        self.assertEqual(e.number._unit,'deg');e.fx.setChecked(True);e.formula.setPlainText('Tilt + OtherTilt')
        self.assertEqual(e.result.text(),'35.00 deg')
        cursor=e.formula.textCursor();cursor.movePosition(QtGui.QTextCursor.End);e.formula.setTextCursor(cursor)
        popup=variable_task.Popup(e.number);self.dialogs.append(popup);popup.form.grid.item(0,0).setText('AngleOfTilt');popup.form.grid.selectRow(1);popup.use()
        self.assertEqual(e.formula.toPlainText(),'AngleOfTilt + OtherTilt');self.assertTrue(e.ok.isEnabled())
        e.name.setText('FinalTilt');self.doc.openTransaction('Angle dimension');e.accept();self.assertTrue(e.native.property('PlusInlineDatum'),e.status.text())
        sketch.setExpression('Constraints[0]',e.native.property('PlusExpression'));self.doc.recompute();self.assertAlmostEqual(sketch.getDatum(0).Value,35)
        self.doc.abortTransaction();self.assertEqual([r['name'] for r in variables.rows(self.doc)],['Tilt','OtherTilt'])

    def test_native_new_dimension_truncates_and_cancel_is_atomic(self):
        sketch=self.owner.newObject('Sketcher::SketchObject','Sketch');sketch.addGeometry(Part.LineSegment(App.Vector(),App.Vector(28.486647,0,0)),False);self.doc.recompute()
        Gui.activeDocument().setEdit(sketch.Name);Gui.Selection.clearSelection();Gui.Selection.addSelection(self.doc.Name,sketch.Name,'Edge1');observed={}
        def interact():
            try:
                editor=next(iter(sketch_dimension._editors.values()));observed['value']=editor.number.value();editor.name.setText('CancelledLength');editor.dialog.reject()
            except Exception as error:observed['exception']=str(error)
            finally:
                for dlg in QtWidgets.QApplication.topLevelWidgets():
                    if isinstance(dlg,QtWidgets.QDialog) and dlg.objectName()=='PlusSketchDatumDialog' and dlg.isVisible():dlg.reject()
        QtCore.QTimer.singleShot(100,interact);Gui.runCommand('Sketcher_ConstrainDistance',0)
        self.assertNotIn('exception',observed);self.assertAlmostEqual(observed.get('value',0),28.48);self.assertFalse(variables.rows(self.doc));self.assertEqual(sketch.ConstraintCount,0)
        Gui.activeDocument().resetEdit()

    def test_multiple_dimension_popups_share_pending_variables(self):
        form=QtWidgets.QDialog();self.dialogs.append(form);layout=QtWidgets.QVBoxLayout(form)
        fields={name:quantity_fields.QuantityNumber() for name in ('Length','Width')}
        for field in fields.values():field.setRange(0,1000);layout.addWidget(field)
        popup=variable_task.Popup(fields['Length']);self.dialogs.append(popup);popup.draft.add('OverallLength','1 in');popup.form.grid.fill();popup.form.grid.selectRow(0);popup.use()
        popup=variable_task.Popup(fields['Width']);self.dialogs.append(popup);self.assertEqual(popup.draft.rows[0]['name'],'OverallLength')
        popup.draft.add('Width','OverallLength / 2');popup.form.grid.fill();popup.form.grid.selectRow(1);popup.use()
        feature=self.owner.newObject('Part::Feature','Consumer');feature.addProperty('App::PropertyLength','Length');feature.addProperty('App::PropertyLength','Width')
        self.doc.openTransaction('Two linked dimensions');quantity_fields.save(feature,quantity_fields.units(fields));self.doc.recompute();self.doc.commitTransaction()
        self.assertAlmostEqual(feature.Length.Value,25.4);self.assertAlmostEqual(feature.Width.Value,12.7);self.assertEqual(len(variables.rows(self.doc)),2)
        self.doc.undo();self.assertFalse(variables.rows(self.doc))

    def test_real_native_multiline_formula(self):
        self.create();sketch=self.sketch();Gui.activeDocument().setEdit(sketch.Name);Gui.Selection.clearSelection();Gui.Selection.addSelection(self.doc.Name,sketch.Name,'Constraint1')
        self.doc.openTransaction('Multiline dimension');observed={}
        def interact():
            try:
                editor=next(iter(sketch_dimension._editors.values()));editor.fx.setChecked(True);editor.formula.setPlainText('Pitch * 2 +\n2 mm');editor.accept()
                observed['error']=editor.status.text() if editor.dialog.isVisible() else None
            except Exception as error:observed['exception']=str(error)
            finally:
                for dlg in QtWidgets.QApplication.topLevelWidgets():
                    if isinstance(dlg,QtWidgets.QDialog) and dlg.objectName()=='PlusSketchDatumDialog' and dlg.isVisible():dlg.reject()
        QtCore.QTimer.singleShot(100,interact);Gui.runCommand('Sketcher_ChangeDimensionConstraint',0)
        self.assertNotIn('exception',observed);self.assertIsNone(observed.get('error'),observed);self.assertAlmostEqual(sketch.getDatum(0).Value,27.4)
        self.assertIn('V_',dict(sketch.ExpressionEngine)['Constraints[0]']);Gui.activeDocument().resetEdit()

    def test_compact_sketch_formula_in_inches_survives_save_reopen(self):
        sketch=self.sketch();self.doc.openTransaction('Compact sketch dimension');e=self.editor(sketch)
        e.formula.setPlainText('1in');e.formula.setPlainText('2 * 2.5');self.assertFalse(e.fx.isChecked())
        self.assertAlmostEqual(e.number.value(),127);e.fx.setChecked(True);e.fx.setChecked(False)
        self.assertEqual(e.formula.toPlainText(),'2 * 2.5');e.accept()
        self.assertTrue(e.native.property('PlusInlineDatum'),e.status.text());self.doc.recompute();self.doc.commitTransaction()
        self.assertAlmostEqual(sketch.getDatum(0).Value,127)
        path=Path(os.environ['PLUS_TEST_DIR'])/'compact-sketch.cadprt';name=sketch.Name;document.save_document(self.doc,path);App.closeDocument(self.doc.Name)
        self.doc=document.open_document(path);self.root=document.validate(self.doc);self.owner=self.root.Definitions[0];sketch=self.doc.getObject(name)
        e=self.editor(sketch);self.assertEqual(e.formula.toPlainText(),'2 * 2.5');self.assertIn('*',dict(sketch.ExpressionEngine)['Constraints[0]']);e.dialog.reject()

    def test_rename_refreshes_open_sketch_and_grid_and_stores_canonical_sources(self):
        draft,row=self.create();sketch=self.sketch();editor=self.editor(sketch);editor.formula.setPlainText('Pitch * Count + 2 mm')
        from freecad_plus.variable_ui import Form
        form=Form(variables.Draft(self.doc,self.owner));self.dialogs.append(form);form.show()
        rename=variables.Draft(self.doc,self.owner);rename.rename(row['id'],'PinPitch');rename.apply();QtTest.QTest.qWait(50)
        self.assertEqual(editor.formula.toPlainText(),'PinPitch * Count + 2 mm');self.assertAlmostEqual(editor.number.value(),27.4)
        self.assertEqual(form.grid.item(0,0).text(),'PinPitch');self.assertIn('PinPitch',form.grid.item(2,1).text())
        registry=variables.metadata(self.doc.getObject(row['object']))
        overall=next(r for r in variables.rows(self.doc) if r['name']=='OverallLength')
        self.assertIn(row['property'],registry[overall['property']]['text']);self.assertNotIn('PinPitch',registry[overall['property']]['text'])
        before=[(r['id'],r['property']) for r in variables.rows(self.doc)];path=Path(os.environ['PLUS_TEST_DIR'])/'renamed-variables.cadprt'
        editor.dialog.reject();form.close();document.save_document(self.doc,path);App.closeDocument(self.doc.Name);self.doc=document.open_document(path)
        self.assertEqual([(r['id'],r['property']) for r in variables.rows(self.doc)],before)
        self.assertIn('PinPitch',next(r['value'] for r in variables.rows(self.doc) if r['name']=='OverallLength'))

    def test_duplicate_rename_does_not_change_existing_references(self):
        draft,row=self.create();before=copy.deepcopy(draft.rows)
        for name in ('Count','','bad name','mm'):
            with self.assertRaises(ValueError):draft.rename(row['id'],name)
        self.assertEqual(draft.rows,before)


class TestConstraintVariableList(unittest.TestCase):
    def setUp(self):
        from freecad_plus import reference_dimensions
        self.doc=App.newDocument('ConstraintVariableList');self.doc.UndoMode=1
        self.sketch=self.doc.addObject('Sketcher::SketchObject','Sketch')
        for i,length in enumerate((4.76,2,3,.98)):
            self.sketch.addGeometry(Part.LineSegment(App.Vector(0,i*5,0),App.Vector(length,i*5,0)))
            self.sketch.addConstraint(Sketcher.Constraint('Distance',i,length))
        self.sketch.setDriving(0,False)
        reference_dimensions.publish(self.sketch,0,'tine_span',unit='mm')
        self.sketch.renameConstraint(1,'OldDrivingName');self.sketch.renameConstraint(2,'OrdinaryName')
        draft=variables.Draft(self.doc);self.row=draft.add('tine_pitch','2 mm');draft.apply()
        self.sketch.setExpression('Constraints[1]',self.row['object']+'.'+self.row['property'])
        self.doc.recompute();self.names=[c.Name for c in self.sketch.Constraints]
        self.expressions=list(self.sketch.ExpressionEngine)
        Gui.activeDocument().setEdit(self.sketch.Name);self.wait()
        self.listing=Gui.getMainWindow().findChild(QtWidgets.QListWidget,'listWidgetConstraints')
        self.assertIsNotNone(self.listing)

    def wait(self):
        Gui.updateGui();QtTest.QTest.qWait(150)

    def tearDown(self):
        if Gui.activeDocument() and Gui.activeDocument().getInEdit():Gui.activeDocument().resetEdit()
        if self.doc.Name in App.listDocuments():App.closeDocument(self.doc.Name)

    def test_names_marker_tooltips_checkbox_and_native_identity(self):
        self.assertIn('tine_span [Variable]',self.listing.item(0).text())
        self.assertIn('tine_pitch [Variable]',self.listing.item(1).text())
        self.assertIn('OrdinaryName',self.listing.item(2).text())
        self.assertIn('Constraint4',self.listing.item(3).text())
        for i in (2,3):self.assertNotIn('[Variable]',self.listing.item(i).text())
        self.assertIn('Driven (measured)',self.listing.item(0).toolTip())
        self.assertIn('Driving dimension',self.listing.item(1).toolTip())
        self.assertNotEqual(self.listing.item(0).icon().cacheKey(),self.listing.item(1).icon().cacheKey())
        for i in (0,1,2,3):
            item=self.listing.item(i);previous=item.checkState()
            item.setCheckState(QtCore.Qt.Unchecked if previous==QtCore.Qt.Checked else QtCore.Qt.Checked)
            self.wait();self.listing.item(i).setCheckState(previous);self.wait()
        self.assertEqual(self.names,[c.Name for c in self.sketch.Constraints])
        self.assertEqual(self.expressions,list(self.sketch.ExpressionEngine))
        self.listing.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'constraints-installed.png'))

    def test_native_list_rename_undo_redo_and_reopen(self):
        for i,new in ((0,'measured_span'),(1,'driving_pitch')):
            self.assertNotIn('[Variable]',self.listing.item(i).data(QtCore.Qt.EditRole))
            self.listing.item(i).setData(QtCore.Qt.EditRole,new);self.wait()
            self.assertIn(new+' [Variable]',self.listing.item(i).text())
            self.assertEqual(self.names,[c.Name for c in self.sketch.Constraints])
            self.assertEqual(self.expressions,list(self.sketch.ExpressionEngine))
        Gui.activeDocument().resetEdit();self.doc.undo();self.wait()
        self.assertEqual(sketch_dimension.leader_names(self.sketch)[1],'tine_pitch')
        self.doc.redo();self.wait()
        self.assertEqual(sketch_dimension.leader_names(self.sketch)[1],'driving_pitch')
        path=Path(os.environ['PLUS_TEST_DIR'])/'constraint-variables.FCStd'
        self.doc.recompute();self.doc.saveAs(str(path));name=self.doc.Name;App.closeDocument(name)
        self.doc=App.openDocument(str(path));self.sketch=self.doc.getObject('Sketch')
        Gui.activeDocument().setEdit(self.sketch.Name);self.wait()
        self.listing=Gui.getMainWindow().findChild(QtWidgets.QListWidget,'listWidgetConstraints')
        self.assertIn('measured_span [Variable]',self.listing.item(0).text())
        self.assertIn('driving_pitch [Variable]',self.listing.item(1).text())
        self.assertEqual(self.names,[c.Name for c in self.sketch.Constraints])
        self.assertEqual(self.expressions,list(self.sketch.ExpressionEngine))

    def test_external_rename_refresh_and_invalid_names(self):
        draft=variables.Draft(self.doc);draft.rename(self.row['id'],'new_pitch');draft.apply();self.wait()
        self.assertIn('new_pitch [Variable]',self.listing.item(1).text())
        for bad in ('tine_span','bad name','mm','','X','AB','2AB','X12','x000123'):
            with self.assertRaises(ValueError):sketch_dimension.rename_variable(self.sketch,1,bad)
        self.assertEqual(self.names,[c.Name for c in self.sketch.Constraints])
        self.assertEqual(self.expressions,list(self.sketch.ExpressionEngine))
        self.assertIn('new_pitch [Variable]',self.listing.item(1).text())


class TestVariableSurfaces(unittest.TestCase):
    def setUp(self):
        from freecad_plus import reference_dimensions
        self.docs=set(App.listDocuments());self.widgets=[];self.window_geometry=Gui.getMainWindow().saveGeometry()
        self.prefs=App.ParamGet('User parameter:BaseApp/Preferences/General')
        self.mode=self.prefs.GetInt('TaskPanelUIMode',0);self.prefs.SetInt('TaskPanelUIMode',0)
        self.doc=App.newDocument('VariableSurfaces');self.doc.UndoMode=1
        self.sketch=self.doc.addObject('Sketcher::SketchObject','Sketch')
        for i,length in enumerate((4.76,2,3,.98)):
            self.sketch.addGeometry(Part.LineSegment(App.Vector(0,i*5,0),App.Vector(length,i*5,0)))
            self.sketch.addConstraint(Sketcher.Constraint('Distance',i,length))
        self.sketch.setDriving(0,False)
        self.measured=reference_dimensions.publish(self.sketch,0,'tine_span',unit='mm')
        self.sketch.renameConstraint(1,'OldDrivingName');self.sketch.renameConstraint(2,'OrdinaryName')
        draft=variables.Draft(self.doc);self.row=draft.add('tine_pitch','2 mm');draft.apply()
        self.varset=self.doc.getObject(self.row['object'])
        self.sketch.setExpression('Constraints[1]',self.row['object']+'.'+self.row['property'])
        self.consumer=self.doc.addObject('PartDesign::Feature','Consumer');self.consumer.addProperty('App::PropertyLength','Length')
        self.consumer.setExpression('Length',self.sketch.Name+'.'+self.measured['property']);self.doc.recompute()
        self.names=[c.Name for c in self.sketch.Constraints];self.engine=list(self.sketch.ExpressionEngine)
        Gui.getMainWindow().showNormal();Gui.getMainWindow().resize(1300,900);self.wait()

    def wait(self):Gui.updateGui();QtTest.QTest.qWait(160)

    def tearDown(self):
        for w in reversed(self.widgets):
            try:w.close();w.deleteLater()
            except RuntimeError:pass
        for name in set(App.listDocuments())-self.docs:App.closeDocument(name)
        self.prefs.SetInt('TaskPanelUIMode',self.mode)
        Gui.getMainWindow().restoreGeometry(self.window_geometry)
        self.wait()

    def walk(self,model,parent=QtCore.QModelIndex()):
        for row in range(model.rowCount(parent)):
            index=model.index(row,0,parent);yield index
            yield from self.walk(model,index)

    def tree(self,obj,needle):
        Gui.Selection.clearSelection();Gui.Selection.addSelection(obj);self.wait()
        trees=[t for t in Gui.getMainWindow().findChildren(QtWidgets.QTreeView) if t.inherits('Gui::PropertyEditor::PropertyEditor')]
        tree=next(t for t in trees if any(needle in str(i.data()) for i in self.walk(t.model())))
        tree.expandAll();self.wait();return tree

    def test_native_property_names_and_tooltips(self):
        tree=self.tree(self.sketch,'tine_span');rows=list(self.walk(tree.model()))
        text=[str(i.data()) for i in rows]
        self.assertIn('tine_span [Variable]',text);self.assertIn('tine_pitch [Variable]',text)
        self.assertTrue(any('Ordinary' in t for t in text));self.assertIn('Constraint4',text)
        for index in rows:
            self.assertNotIn('Measured_',str(index.data()));self.assertNotIn('V_',str(index.data(QtCore.Qt.ToolTipRole)))
        target=next(i for i in rows if str(i.data()).startswith('tine_span'))
        tree.scrollTo(target,QtWidgets.QAbstractItemView.PositionAtTop);tree.repaint();self.wait()
        tree.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'properties-sketch.png'))
        tree=self.tree(self.varset,'tine_pitch');rows=list(self.walk(tree.model()))
        self.assertIn('tine_pitch [Variable]',[str(i.data()) for i in rows])
        for index in rows:self.assertNotIn('V_',str(index.data(QtCore.Qt.ToolTipRole)))
        target=next(i for i in rows if str(i.data()).startswith('tine_pitch'))
        tree.scrollTo(target,QtWidgets.QAbstractItemView.PositionAtTop);tree.repaint();self.wait()
        tree.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'properties-variables.png'))
        self.assertEqual(self.names,[c.Name for c in self.sketch.Constraints]);self.assertEqual(self.engine,list(self.sketch.ExpressionEngine))

    def test_existing_property_rows_follow_rename_undo(self):
        tree=self.tree(self.sketch,'tine_span');model=tree.model()
        index=next(i for i in self.walk(model) if str(i.data()).startswith('tine_span'))
        retained=QtCore.QPersistentModelIndex(index)
        draft=variables.Draft(self.doc);draft.rename(self.measured['id'],'measured_width')
        self.doc.openTransaction('Rename variable');draft.apply();self.doc.commitTransaction();self.wait()
        self.assertIn('measured_width',str(retained.data()));self.doc.undo();self.wait()
        self.assertIn('tine_span',str(retained.data()));self.doc.redo();self.wait()
        self.assertIn('measured_width',str(retained.data()))
        self.assertEqual(self.names,[c.Name for c in self.sketch.Constraints]);self.assertEqual(self.engine,list(self.sketch.ExpressionEngine))
        self.assertIn(self.names[0],dict(self.consumer.ExpressionEngine)['Length'])
        self.assertAlmostEqual(self.consumer.Length.Value,4.76)

    def test_property_value_edit_keeps_binding_identity(self):
        tree=self.tree(self.varset,'tine_pitch');model=tree.model()
        index=next(i for i in self.walk(model) if str(i.data()).startswith('tine_pitch'))
        value=index.siblingAtColumn(1)
        tree.scrollTo(value);tree.openPersistentEditor(value);self.wait()
        editor=tree.findChild(QtWidgets.QWidget,'PlusInlineDimension');self.assertIsNotNone(editor)
        editor.formula.setPlainText('3.25 mm');QtTest.QTest.keyClick(editor.formula,QtCore.Qt.Key_Return);self.doc.recompute();self.wait()
        self.assertAlmostEqual(getattr(self.varset,self.row['property']).Value,3.25)
        self.assertAlmostEqual(self.sketch.getDatum(1).Value,3.25)
        self.assertEqual(self.engine,list(self.sketch.ExpressionEngine))
        tree.closePersistentEditor(value)
        tree=self.tree(self.sketch,'tine_span');index=next(i for i in self.walk(tree.model()) if str(i.data()).startswith('tine_span'))
        self.assertFalse(index.siblingAtColumn(1).flags() & QtCore.Qt.ItemIsEditable)

    def expression_editor(self):
        field=Gui.UiLoader().createWidget('Gui::QuantitySpinBox');self.widgets.append(field)
        field.setProperty('binding',self.doc.Name+'#'+self.consumer.Name+'.Length')
        field.resize(300,45);field.show();field.setFocus();self.wait()
        labels=[w for w in field.findChildren(QtWidgets.QLabel) if 'ExpressionLabel' in w.metaObject().className()]
        self.assertTrue(labels);self.assertTrue(any('tine_span' in w.toolTip() for w in labels))
        self.assertFalse(any('Measured_' in w.toolTip() for w in labels))
        QtTest.QTest.keyClicks(field,'=');self.wait()
        dlg=next(w for w in QtWidgets.QApplication.topLevelWidgets() if w.objectName()=='DlgExpressionInput' and w.isVisible())
        self.widgets.append(dlg);edit=dlg.findChild(QtWidgets.QPlainTextEdit,'expression');self.assertIsNotNone(edit)
        return dlg,edit

    def test_native_completion_alias_search_and_canonical_insertion(self):
        dlg,edit=self.expression_editor();edit.setFocus();edit.clear();QtTest.QTest.keyClicks(edit,self.varset.Name+'.tine_');self.wait()
        completer=edit.findChild(QtWidgets.QCompleter);self.assertIsNotNone(completer)
        # Programmatic changes use the same native tokenizer/completion signal.
        completer.setCompletionPrefix(self.varset.Name+'.tine_');self.wait()
        self.assertGreater(completer.completionCount(),0)
        self.assertIn('tine_pitch',[str(completer.completionModel().index(i,0).data()) for i in range(completer.completionCount())])
        completer.setCurrentRow(0);canonical=completer.currentCompletion()
        self.assertEqual(canonical,self.varset.Name+'.'+self.row['property'])
        completer.activated[str].emit(canonical);self.wait();self.assertIn(self.row['property'],edit.toPlainText())
        self.assertAlmostEqual(self.consumer.evalExpression(edit.toPlainText()).Value,2)
        edit.setPlainText(self.sketch.Name+'.Constraints.tine_');edit.moveCursor(QtGui.QTextCursor.End);self.wait()
        completer.setCompletionPrefix(self.sketch.Name+'.Constraints.tine_');self.wait()
        values=[]
        for i in range(completer.completionCount()):
            completer.setCurrentRow(i);values.append((str(completer.currentIndex().data()),completer.currentCompletion()))
        self.assertIn(('tine_span',self.sketch.Name+'.'+self.measured['property']),values)
        self.assertIn(('tine_pitch',self.sketch.Name+'.Constraints.OldDrivingName'),values)
        completer.complete();self.wait()
        completer.popup().grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'completion.png'))
        dlg.reject();self.assertEqual(self.engine,list(self.sketch.ExpressionEngine))

    def test_context_expressions_classic_and_unregistered_names(self):
        path=self.measured['property'];prop=self.row['property']
        self.assertEqual(variables.property_expression(self.sketch,'.'+path+' * 2'),'tine_span * 2')
        self.assertEqual(variables.property_expression(self.varset,prop+' * 2'),'tine_pitch * 2')
        self.assertEqual(variables.property_expression(self.doc,self.sketch.Name+'.'+path),'tine_span')
        self.assertEqual(variables.property_name(self.sketch,'Constraints.OrdinaryName'),'')
        self.assertEqual(variables.property_name(self.varset,'V_not_registered'),'')
        self.prefs.SetInt('TaskPanelUIMode',1)
        self.assertEqual(variables.property_name(self.sketch,path),'')
        self.assertEqual(variables.property_expression(self.sketch,'.'+path),'.'+path)
        tree=self.tree(self.sketch,'Measured_');self.assertFalse(any('[Variable]' in str(i.data()) for i in self.walk(tree.model())))

    def test_save_reopen_preserves_names_and_paths(self):
        path=Path(os.environ['PLUS_TEST_DIR'])/'variable-surfaces.FCStd'
        self.doc.recompute();self.doc.saveAs(str(path));App.closeDocument(self.doc.Name)
        self.doc=App.openDocument(str(path));self.sketch=self.doc.getObject('Sketch')
        tree=self.tree(self.sketch,'tine_span')
        self.assertTrue(any('tine_pitch' in str(i.data()) for i in self.walk(tree.model())))
        self.assertEqual(self.names,[c.Name for c in self.sketch.Constraints]);self.assertEqual(self.engine,list(self.sketch.ExpressionEngine))
        self.assertAlmostEqual(self.doc.getObject('Consumer').Length.Value,4.76)


    def test_other_document_names_are_resolved_in_owner_context(self):
        other=App.newDocument('OtherVariables');other.UndoMode=1
        draft=variables.Draft(other);row=draft.add('different_pitch','7 mm');draft.apply()
        obj=other.getObject(row['object']);other.removeObject(obj.Name)
        obj=other.addObject('App::VarSet',self.varset.Name);obj.addProperty('App::PropertyLength',self.row['property'])
        setattr(obj,self.row['property'],7)
        obj.addProperty('App::PropertyString',variables.META)
        setattr(obj,variables.META,json.dumps({self.row['property']:dict(id='other',name='different_pitch')}))
        self.assertEqual(variables.property_name(obj,self.row['property']),'different_pitch')
        self.assertEqual(variables.property_name(self.varset,self.row['property']),'tine_pitch')
        tree=self.tree(self.varset,'tine_pitch');self.assertFalse(any('different_pitch' in str(i.data()) for i in self.walk(tree.model())))
        self.assertEqual(variables.property_expression(obj,self.row['property']+' * 2'),'different_pitch * 2')

    def test_open_completion_follows_variable_rename_and_undo(self):
        dlg,edit=self.expression_editor();edit.setFocus();edit.clear();QtTest.QTest.keyClicks(edit,self.varset.Name+'.tine_');self.wait()
        completer=edit.findChild(QtWidgets.QCompleter);self.assertGreater(completer.completionCount(),0)
        draft=variables.Draft(self.doc);draft.rename(self.row['id'],'pin_pitch')
        self.doc.openTransaction('Rename variable');draft.apply();self.doc.commitTransaction();self.wait()
        completer.setCompletionPrefix(self.varset.Name+'.pin_');self.wait()
        self.assertGreater(completer.completionCount(),0);completer.setCurrentRow(0)
        self.assertEqual(completer.currentIndex().data(),'pin_pitch')
        self.assertEqual(completer.currentCompletion(),self.varset.Name+'.'+self.row['property'])
        self.doc.undo();self.wait();completer.setCompletionPrefix(self.varset.Name+'.tine_');self.wait()
        self.assertGreater(completer.completionCount(),0);completer.setCurrentRow(0)
        self.assertEqual(completer.currentIndex().data(),'tine_pitch');dlg.reject()
