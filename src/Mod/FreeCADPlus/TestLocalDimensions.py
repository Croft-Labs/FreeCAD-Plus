# SPDX-License-Identifier: LGPL-2.1-or-later
import unittest
import os,math
from pathlib import Path
import FreeCAD as App
import Part,Sketcher
from freecad_plus import local_dimensions as local,variables

class LocalDimensions(unittest.TestCase):
    def setUp(self):
        self.doc=App.newDocument('LocalDimensionTest')
        self.sketch=self.doc.addObject('Sketcher::SketchObject','Sketch')
        for y,length in [(0,200),(20,20),(40,56)]:
            i=self.sketch.addGeometry(Part.LineSegment(App.Vector(0,y,0),App.Vector(length,y,0)),True)
            self.sketch.addConstraint(Sketcher.Constraint('Distance',i,float(length)))
        self.doc.recompute()
    def tearDown(self):App.closeDocument(self.doc.Name)

    def test_per_dimension_units_undo_and_reopen(self):
        def units():return [c.PresentationUnit for c in self.sketch.Constraints]
        local.edit_dimension(self.sketch,0,text='200 mm')
        local.edit_dimension(self.sketch,1,text='2cm')
        local.edit_dimension(self.sketch,2,text='1828.8 mm')
        local.edit_dimension(self.sketch,2,text='72 in')
        self.assertEqual(units(),['mm','cm','in'])
        self.assertAlmostEqual(self.sketch.getDatum(2).Value,1828.8)
        self.doc.undo()
        self.assertEqual(units(),['mm','cm','mm'])
        self.doc.redo()
        self.assertEqual(units(),['mm','cm','in'])
        with self.assertRaises(ValueError):local.edit_dimension(self.sketch,2,text='72 deg')
        self.assertEqual(units(),['mm','cm','in'])
        path=Path(os.environ['PLUS_TEST_DIR'])/'local-units.FCStd'
        self.doc.saveAs(str(path));App.closeDocument(self.doc.Name)
        self.doc=App.openDocument(str(path));self.sketch=self.doc.getObject('Sketch')
        self.assertEqual(units(),['mm','cm','in'])
        self.assertEqual(local.rows(self.sketch)[2]['value'],'72 in')
        local.edit_dimension(self.sketch,2,text='2')
        self.assertAlmostEqual(self.sketch.getDatum(2).Value,50.8)
        local.edit_dimension(self.sketch,2,text='L1 / 2')
        self.assertAlmostEqual(self.sketch.getDatum(2).Value,100)
        self.assertEqual(units(),['mm','cm','in'])
        self.sketch.delConstraint(1)
        self.assertEqual(local.names(self.sketch),['L1','L3'])
        self.assertEqual(units(),['mm','in'])

    def test_published_dimension_units_and_binding(self):
        local.edit_dimension(self.sketch,0,text='2 in',name='WingChord')
        local.edit_dimension(self.sketch,1,text='WingChord / 2')
        local.edit_dimension(self.sketch,0,name='RootChord')
        self.assertEqual(local.shared_row(self.sketch,0)['unit'],'in')
        local.edit_dimension(self.sketch,0,text='10 cm')
        self.assertEqual(local.shared_row(self.sketch,0)['unit'],'cm')
        self.assertEqual(self.sketch.Constraints[0].PresentationUnit,'cm')
        self.assertAlmostEqual(self.sketch.getDatum(1).Value,50)
        self.assertEqual(local.names(self.sketch),['L1','L2','L3'])

    def test_bound_value_keeps_variable_and_dialog_units(self):
        draft=variables.Draft(self.doc)
        row=draft.add('SpanLength','50.8 mm')
        draft.apply()
        binding=row['object']+'.'+row['property']
        self.sketch.setExpression('Constraints[0]',binding)
        self.sketch.addProperty('App::PropertyMap','QuantityPresentationUnits')
        self.sketch.QuantityPresentationUnits={'Constraints[0]':'mm','Constraints[1]':'cm'}
        self.doc.recompute()
        local.edit_dimension(self.sketch,0,text='2 in')
        self.assertEqual(self.sketch.Constraints[0].PresentationUnit,'in')
        self.assertEqual(self.sketch.QuantityPresentationUnits,{'Constraints[0]':'in','Constraints[1]':'cm'})
        self.assertEqual(local.shared_row(self.sketch,0)['unit'],'in')
        self.assertIn(binding,dict(self.sketch.ExpressionEngine).values())
        self.assertAlmostEqual(self.sketch.getDatum(0).Value,50.8)

    def test_table_angle_and_radius_units(self):
        i=self.sketch.addGeometry(Part.Circle(App.Vector(0,60,0),App.Vector(0,0,1),4))
        self.sketch.addConstraint(Sketcher.Constraint('Radius',i,4.0))
        self.sketch.addConstraint(Sketcher.Constraint('Angle',0,0.0))
        local.edit_dimension(self.sketch,3,text='0.25 in')
        local.edit_dimension(self.sketch,4,text='30 deg')
        self.assertEqual([c.PresentationUnit for c in self.sketch.Constraints][3:],['in','deg'])
        self.assertAlmostEqual(self.sketch.getDatum(3).Value,6.35)
        self.assertAlmostEqual(self.sketch.getDatum(4).Value,30)

    def test_local_formula_and_identity(self):
        self.assertEqual(local.names(self.sketch),['L1','L2','L3'])
        local.edit_dimension(self.sketch,1,text='0.10 * L1')
        local.edit_dimension(self.sketch,0,text='150 mm')
        self.assertAlmostEqual(self.sketch.getDatum(1).Value,15)
        self.sketch.delConstraint(2)
        self.sketch.addConstraint(Sketcher.Constraint('Distance',2,42.0))
        self.assertEqual(local.names(self.sketch),['L1','L2','L4'])
    def test_reserved_and_descriptive_names(self):
        for name in ['X','AB','_X']:
            with self.assertRaisesRegex(ValueError,'at least 3 characters'):variables.check_name(name)
        for name in ['L1','X1','X12','b12','A5','R04','L100','x00042','Z'+'9'*100]:
            with self.assertRaisesRegex(ValueError,'reserved for local dimension IDs'):variables.check_name(name)
        for name in ['1XX','2Width','Hole pitch','Wing-Width','mm']:
            with self.assertRaises(ValueError):variables.check_name(name)
        for name in ['X1X','AA1','X12_','WingChord','Width2','ThicknessRatio','L_100','_offset','HolePitch']:
            variables.check_name(name)

    def test_variable_names_on_sketch_dimensions(self):
        local.edit_dimension(self.sketch,0,name='X1X')
        self.sketch.setDriving(1,False)
        for name in ('X','XY','X12','x12345','1AA'):
            with self.assertRaises(ValueError):local.edit_dimension(self.sketch,0,name=name)
            with self.assertRaises(ValueError):local.edit_dimension(self.sketch,1,name=name)
        self.assertEqual([r['shared'] for r in local.rows(self.sketch)],['X1X','',''])
        local.edit_dimension(self.sketch,2,text='X1X / 2')
        self.assertAlmostEqual(self.sketch.getDatum(2).Value,100)
        self.assertEqual(local.names(self.sketch),['L1','L2','L3'])

    def test_three_digit_serial_and_table_width(self):
        import FreeCADGui as Gui
        from PySide6 import QtWidgets,QtTest
        lines=[Part.LineSegment(App.Vector(0,y,0),App.Vector(10,y,0)) for y in range(60,162)]
        indices=self.sketch.addGeometry(lines,True)
        self.sketch.addConstraint([Sketcher.Constraint('Distance',i,10.0) for i in indices])
        self.doc.recompute()
        self.assertEqual(local.names(self.sketch)[98:101],['L99','L100','L101'])
        local.edit_dimension(self.sketch,99,name='HolePitch')
        local.edit_dimension(self.sketch,100,text='L100 / 2')
        path=Path(os.environ['PLUS_TEST_DIR'])/'long-local-dimensions.FCStd'
        self.doc.saveAs(str(path))
        App.closeDocument(self.doc.Name)
        self.doc=App.openDocument(str(path))
        self.sketch=self.doc.getObject('Sketch')
        i=self.sketch.addGeometry(Part.LineSegment(App.Vector(0,162,0),App.Vector(10,162,0)),True)
        self.sketch.addConstraint(Sketcher.Constraint('Distance',i,10.0))
        self.assertEqual(local.names(self.sketch)[-1],'L106')
        local.edit_dimension(self.sketch,99,text='18 mm')
        self.assertAlmostEqual(self.sketch.getDatum(100).Value,9)
        Gui.activeDocument().setEdit(self.sketch.Name)
        try:
            QtTest.QTest.qWait(500)
            panel=Gui.getMainWindow().findChild(QtWidgets.QWidget,'PlusLocalDimensions')
            self.assertIsNotNone(panel)
            grid=panel.findChild(QtWidgets.QTableWidget)
            self.assertEqual(grid.rowCount(),106)
            self.assertEqual(grid.item(99,0).text(),'L100')
            self.assertEqual(grid.item(99,1).text(),'HolePitch')
            self.assertIn('L100',grid.item(100,2).text())
            self.assertGreaterEqual(grid.columnWidth(0),grid.fontMetrics().horizontalAdvance('L100')+8)
            grid.scrollToItem(grid.item(99,0),QtWidgets.QAbstractItemView.PositionAtCenter)
            QtTest.QTest.qWait(120)
            panel.grab().save(str(path.with_name('dimension-table-100.png')))
        finally:Gui.activeDocument().resetEdit()

    def test_shared_alias_keeps_local_id(self):
        local.edit_dimension(self.sketch,0,name='WingChord')
        self.assertEqual(local.names(self.sketch)[0],'L1')
        local.edit_dimension(self.sketch,1,text='0.10 * L1')
        self.assertEqual(local.rows(self.sketch)[0]['shared'],'WingChord')
        local.edit_dimension(self.sketch,0,text='150 mm')
        self.assertAlmostEqual(self.sketch.getDatum(1).Value,15)
    def test_independent_copy(self):
        local.edit_dimension(self.sketch,1,text='0.10 * L1')
        local.edit_dimension(self.sketch,2,text='0.28 * L1')
        other=self.doc.addObject('Sketcher::SketchObject','Copy')
        other.carbonCopy(self.sketch.Name,True,True)
        local.edit_dimension(other,0,text='150 mm')
        self.assertAlmostEqual(other.getDatum(1).Value,15)
        self.assertAlmostEqual(other.getDatum(2).Value,42)
        self.assertAlmostEqual(self.sketch.getDatum(0).Value,200)
    def test_missing_and_cycles(self):
        with self.assertRaises(ValueError):local.edit_dimension(self.sketch,1,text='0.1 * L99')
        with self.assertRaises(Exception):local.edit_dimension(self.sketch,0,text='0.1 * L1')
        self.assertAlmostEqual(self.sketch.getDatum(0).Value,200)

    def test_shared_expression_and_cross_sketch_consumer(self):
        local.edit_dimension(self.sketch,1,text='0.1 * L1',name='WingThickness')
        other=self.doc.addObject('Sketcher::SketchObject','Other')
        other.addGeometry(Part.LineSegment(App.Vector(),App.Vector(10,0,0)))
        other.addConstraint(Sketcher.Constraint('Distance',0,10.0))
        local.edit_dimension(other,0,text='WingThickness * 2')
        local.edit_dimension(self.sketch,0,text='150 mm')
        self.assertAlmostEqual(other.getDatum(0).Value,30)

    def test_geometric_constraints_do_not_count(self):
        self.sketch.addConstraint(Sketcher.Constraint('Horizontal',0))
        self.assertEqual(local.names(self.sketch),['L1','L2','L3',''])

    def test_typed_ids(self):
        i=self.sketch.addGeometry(Part.Circle(App.Vector(0,60,0),App.Vector(0,0,1),4))
        self.sketch.addConstraint(Sketcher.Constraint('Radius',i,4.0))
        j=self.sketch.addGeometry(Part.Circle(App.Vector(30,60,0),App.Vector(0,0,1),5))
        self.sketch.addConstraint(Sketcher.Constraint('Diameter',j,10.0))
        self.sketch.addConstraint(Sketcher.Constraint('Angle',0,0.0))
        self.assertEqual(local.names(self.sketch)[3:],['R4','D5','A6'])

    def test_undo_redo_and_persisted_counter(self):
        local.edit_dimension(self.sketch,1,text='0.1 * L1')
        self.doc.undo();self.assertEqual(local.names(self.sketch),['L1','L2','L3'])
        self.doc.redo();self.assertIn('L1',local.rows(self.sketch)[1]['value'])
        self.sketch.delConstraint(2)
        path=Path(os.environ['PLUS_TEST_DIR'])/'local-dimensions.FCStd';self.doc.saveAs(str(path))
        App.closeDocument(self.doc.Name);self.doc=App.openDocument(str(path));self.sketch=self.doc.getObject('Sketch')
        self.sketch.addConstraint(Sketcher.Constraint('Distance',2,56.0))
        self.assertEqual(local.names(self.sketch),['L1','L2','L4'])
        local.edit_dimension(self.sketch,0,text='150 mm');self.assertAlmostEqual(self.sketch.getDatum(1).Value,15)

    def test_reorder_after_unreferenced_deletion(self):
        local.edit_dimension(self.sketch,2,text='0.1 * L2')
        self.sketch.delConstraint(0)
        self.assertEqual(local.names(self.sketch),['L2','L3'])
        self.assertIn('L2',local.rows(self.sketch)[1]['value'])
        local.edit_dimension(self.sketch,0,text='30 mm');self.assertAlmostEqual(self.sketch.getDatum(1).Value,3)

    def test_referenced_deletion_is_blocked(self):
        local.edit_dimension(self.sketch,1,text='0.1 * L1')
        with self.assertRaises(Exception):self.sketch.delConstraint(0)
        self.assertEqual(local.names(self.sketch),['L1','L2','L3'])

    def test_copy_into_nonempty_sketch(self):
        local.edit_dimension(self.sketch,1,text='0.1 * L1')
        other=self.doc.addObject('Sketcher::SketchObject','Other')
        other.addGeometry(Part.Circle(App.Vector(40,90,0),App.Vector(0,0,1),3))
        other.addConstraint(Sketcher.Constraint('Radius',0,3.0))
        other.carbonCopy(self.sketch.Name,True,True)
        self.assertEqual(local.names(other),['R1','L2','L3','L4'])
        local.edit_dimension(other,1,text='150 mm');self.assertAlmostEqual(other.getDatum(2).Value,15)

    def test_linked_copy_still_tracks_source(self):
        other=self.doc.addObject('Sketcher::SketchObject','Linked')
        other.carbonCopy(self.sketch.Name,True)
        local.edit_dimension(self.sketch,0,text='150 mm');self.assertAlmostEqual(other.getDatum(0).Value,150)

    def test_whole_sketch_duplicate_is_local(self):
        local.edit_dimension(self.sketch,0,name='WingChord')
        local.edit_dimension(self.sketch,1,text='0.1 * L1')
        other=self.doc.copyObject(self.sketch)
        self.assertEqual(local.rows(other)[0]['shared'],'')
        local.edit_dimension(other,0,text='150 mm')
        self.assertAlmostEqual(other.getDatum(1).Value,15);self.assertAlmostEqual(self.sketch.getDatum(0).Value,200)

    def test_native_three_column_table(self):
        import FreeCADGui as Gui
        from PySide6 import QtCore,QtWidgets,QtTest
        Gui.activeDocument().setEdit(self.sketch.Name)
        try:
            QtTest.QTest.qWait(500)
            panel=Gui.getMainWindow().findChild(QtWidgets.QWidget,'PlusLocalDimensions')
            self.assertIsNotNone(panel)
            grid=panel.findChild(QtWidgets.QTableWidget)
            self.assertEqual(grid.columnCount(),3);self.assertEqual(grid.rowCount(),3)
            headers=[grid.horizontalHeaderItem(j) for j in range(3)]
            self.assertEqual([h.text() for h in headers],['ID','Variable name','Value / expression'])
            for j,scope in enumerate(('this sketch only','anywhere in this part','previously defined variable names')):
                self.assertIn(scope,headers[j].toolTip())
                self.assertGreaterEqual(grid.columnWidth(j),grid.horizontalHeader().sectionSizeHint(j))
            self.assertLessEqual(grid.columnWidth(0),grid.fontMetrics().horizontalAdvance('D88')+16)
            space=grid.viewport().width()-grid.columnWidth(0)
            if all(grid.horizontalHeader().sectionSizeHint(j)<=p*space for j,p in [(1,.4),(2,.6)]):
                self.assertAlmostEqual(grid.columnWidth(1),space*.4,delta=1)
                self.assertEqual(grid.columnWidth(1)+grid.columnWidth(2),space)
            self.assertFalse(grid.item(0,0).flags() & QtCore.Qt.ItemIsEditable)
            ink=grid.palette().text().color().lightness()
            self.assertGreater(abs(ink-grid.item(0,0).background().color().lightness()),100)
            grid.item(0,1).setText('WingChord');QtTest.QTest.qWait(400)
            self.assertEqual(local.rows(self.sketch)[0]['shared'],'WingChord')
            grid.item(1,2).setText('0.1 * L1');QtTest.QTest.qWait(400)
            self.assertAlmostEqual(self.sketch.getDatum(1).Value,20)
            grid.item(0,1).setText('X1');QtTest.QTest.qWait(400)
            self.assertEqual(local.rows(self.sketch)[0]['shared'],'WingChord')
            panel.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'dimension-table.png'))
            panel.status.setText('');panel.grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'dimension-table-valid.png'))
            Gui.activeDocument().activeView().viewTop();Gui.activeDocument().activeView().fitAll()
            for mode,label in [(0,'horizontal'),(1,'aligned')]:
                App.ParamGet('User parameter:BaseApp/Preferences/Units').SetInt('DimensionTextOrientation',mode)
                local.refresh_views();QtTest.QTest.qWait(100)
                Gui.activeDocument().activeView().saveImage(str(Path(os.environ['PLUS_TEST_DIR'])/(label+'.png')),1000,650,'Current')
        finally:Gui.activeDocument().resetEdit()

    def test_flipped_independent_copy(self):
        local.edit_dimension(self.sketch,1,text='0.1 * L1')
        other=self.doc.addObject('Sketcher::SketchObject','Flipped')
        other.Placement.Rotation=App.Rotation(App.Vector(0,1,0),180)
        other.carbonCopy(self.sketch.Name,True,True)
        local.edit_dimension(other,0,text='150 mm')
        self.assertAlmostEqual(other.getDatum(1).Value,15)

    def test_reference_dimension_local_formula(self):
        self.sketch.setDriving(0,False)
        local.edit_dimension(self.sketch,1,text='0.1 * L1')
        self.assertAlmostEqual(self.sketch.getDatum(1).Value,20)

    def test_legacy_reserved_variable_remains_qualified(self):
        obj=self.doc.addObject('App::VarSet','Legacy');obj.addProperty('App::PropertyLength','X1');obj.X1=23
        self.sketch.setExpression('Constraints[0]','Legacy.X1');self.doc.recompute()
        self.assertEqual(local.display(self.sketch,'Legacy.X1'),'Legacy.X1')
        local.edit_dimension(self.sketch,1,text='Legacy.X1 / 2')
        self.assertAlmostEqual(self.sketch.getDatum(1).Value,11.5)
        with self.assertRaises(ValueError):local.edit_dimension(self.sketch,1,text='X1 / 2')
