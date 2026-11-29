# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native sketch visibility and operation-versus-relationship deletion."""
import os,unittest
from pathlib import Path
import FreeCAD as App,FreeCADGui as Gui,Part,Sketcher
from PySide6 import QtCore,QtWidgets,QtTest
from freecad_plus import document,modeling,panel
from freecad_plus import sketch_pattern as pattern,sketch_pattern_linked as linked,sketch_pattern_edit as editing


def settle():Gui.updateGui();QtTest.QTest.qWait(250)
def options():
    return dict(pattern='Linear',directions='One direction',hide_spacing=True,
                d1=dict(method='Vector',x=1,y=0,mode='One dimension',count=4,spacing='Pitch',value=10))


class TestPatternDeletion(unittest.TestCase):
    def setUp(self):
        if 'PLUS_TEST_DIR' not in os.environ:self.skipTest('Requires an isolated GUI profile')
        self.before=set(App.listDocuments());self.out=Path(os.environ['PLUS_TEST_DIR'])
        Gui.activateWorkbench('PartDesignWorkbench')
        self.doc=document.new_document('PatternDeletion');self.owner=document.validate(self.doc).Definitions[0]
        self.s=modeling.new_sketch(self.doc)
        self.s.addGeometry(Part.Circle(App.Vector(2,3,0),App.Vector(0,0,1),2))
        self.s.addConstraint(Sketcher.Constraint('Radius',0,2))
        self.doc.recompute();self.p=panel.show_panel();self.p.refresh();settle()
        Gui.getMainWindow().showNormal();Gui.getMainWindow().resize(1450,1000)

    def tearDown(self):
        for name in set(App.listDocuments())-self.before:
            if Gui.getDocument(name).getInEdit():Gui.getDocument(name).resetEdit()
            App.closeDocument(name)
        settle()

    def create(self,kind='linked'):
        if kind=='linked':key=linked.save(self.s,[0],options())
        else:
            value=options()
            if kind=='free':value['spacing_constraints']=False
            pattern.apply(self.s,[0],value,kind!='free')
            key=next(iter(linked.records(self.s)))
        self.doc.recompute();return key

    def enter(self):
        Gui.activateWorkbench('SketcherWorkbench');self.assertTrue(Gui.getDocument(self.doc.Name).setEdit(self.s.Name));settle()

    def listing(self,name):
        widget=Gui.getMainWindow().findChild(QtWidgets.QListWidget,name)
        self.assertIsNotNone(widget);return widget

    def rows(self,name):
        listing=self.listing(name)
        return [listing.item(i) for i in range(listing.count()) if not listing.item(i).isHidden()]

    def select_row(self,name):
        listing=self.listing(name);row=next(r for r in self.rows(name) if r.text().startswith('Pattern'))
        listing.clearSelection();listing.scrollToItem(row);settle()
        rect=listing.visualItemRect(row)
        QtTest.QTest.mouseClick(listing.viewport(),QtCore.Qt.LeftButton,QtCore.Qt.NoModifier,
                               QtCore.QPoint(rect.left()+min(150,rect.width()-8),rect.center().y()))
        listing.setFocus();settle()
        return listing

    def assert_released(self,key):
        self.assertNotIn(key,linked.records(self.s));self.assertEqual(self.s.GeometryCount,4)
        self.assertEqual(self.s.ConstraintCount,1);self.assertEqual(self.s.Constraints[0].Type,'Radius')
        self.assertFalse(any(f.testGeometryMode('PatternGenerated') for f in self.s.GeometryFacadeList))
        self.assertFalse(any(r.text().startswith('Pattern') for r in self.rows('listWidgetElements')))
        self.assertEqual(len(self.rows('listWidgetElements')),4)
        self.assertEqual(self.s.solve(),0)

    def test_history_eye_edit_and_native_visibility_restore(self):
        for shown in (False,True):
            self.s.Visibility=shown;self.doc.recompute();settle();self.enter()
            self.assertTrue(panel.history_visible(self.owner,self.s))
            drawing=self.p._sketch_drawing;self.assertIsNotNone(drawing)
            # Clicking the edited sketch eye cannot change its saved visibility.
            route=document.owned_path(self.owner,self.s)
            drawing.toggle_many((route,),False,self.s.Label);settle()
            self.assertTrue(panel.history_visible(self.owner,self.s))
            Gui.getDocument(self.doc.Name).resetEdit();settle()
            self.assertEqual(bool(self.s.Visibility),shown)
            self.assertEqual(panel.history_visible(self.owner,self.s),shown)

    def test_linked_constraint_list_delete_undo_redo(self):
        key=self.create();ids=[f.Id for f in self.s.GeometryFacadeList];self.enter()
        listing=self.select_row('listWidgetConstraints')
        self.assertIn('Pattern'+key,Gui.Selection.getSelectionEx()[0].SubElementNames)
        QtTest.QTest.keyClick(listing,QtCore.Qt.Key_Delete);settle();self.assert_released(key)
        self.assertEqual([f.Id for f in self.s.GeometryFacadeList],ids)
        self.doc.undo();settle();self.assertIn(key,linked.records(self.s));self.assertEqual(self.s.solve(),0)
        self.doc.redo();settle();self.assert_released(key)
        self.s.moveGeometry(1,3,App.Vector(17,12,0));self.doc.recompute()
        self.assertAlmostEqual(self.s.Geometry[1].Center.y,12)

    def test_viewport_relationship_delete_retains_geometry_and_reopens(self):
        key=self.create();self.enter();before=[g.toShape().exportBrepToString() for g in self.s.Geometry]
        Gui.Selection.clearSelection();Gui.Selection.addSelection(self.doc.Name,self.s.Name,'Pattern'+key);settle()
        selected=self.listing('listWidgetConstraints').selectedItems()
        self.assertEqual(len(selected),1);self.assertTrue(selected[0].text().startswith('Pattern'))
        Gui.runCommand('Std_Delete');settle();self.assert_released(key)
        self.assertEqual([g.toShape().exportBrepToString() for g in self.s.Geometry],before)
        Gui.getDocument(self.doc.Name).resetEdit();settle()
        path=self.out/'Released.cadprt';name=self.s.Name;document.save_document(self.doc,path)
        App.closeDocument(self.doc.Name);self.doc=document.open_document(path);self.s=self.doc.getObject(name)
        self.assertNotIn(key,linked.records(self.s));self.assertEqual(self.s.GeometryCount,4)
        self.assertFalse(any(f.testGeometryMode('PatternGenerated') for f in self.s.GeometryFacadeList))

    def test_elements_delete_key_removes_whole_linked_pattern(self):
        key=self.create();self.enter();listing=self.select_row('listWidgetElements')
        QtTest.QTest.keyClick(listing,QtCore.Qt.Key_Delete);settle()
        self.assertEqual(self.s.GeometryCount,1);self.assertNotIn(key,linked.records(self.s))
        self.assertEqual(self.s.ConstraintCount,1);self.doc.undo();settle()
        self.assertEqual(self.s.GeometryCount,4);self.assertIn(key,linked.records(self.s))
        self.doc.redo();settle();self.assertEqual(self.s.GeometryCount,1)

    def test_elements_context_action_removes_legacy_helpers(self):
        key=self.create('legacy');self.assertGreater(self.s.GeometryCount,4);self.enter()
        listing=self.select_row('listWidgetElements')
        self.assertTrue(QtCore.QMetaObject.invokeMethod(listing,'deleteSelectedItems',QtCore.Qt.DirectConnection));settle()
        self.assertEqual(self.s.GeometryCount,1);self.assertEqual(self.s.ConstraintCount,1)
        self.assertNotIn(key,linked.records(self.s));self.assertFalse(self.s.PatternSpacingTags)
        self.doc.undo();settle();self.assertIn(key,linked.records(self.s));self.assertEqual(self.s.solve(),0)

    def test_legacy_constraint_deletion_dissolves_elements(self):
        key=self.create('legacy');self.enter();listing=self.select_row('listWidgetConstraints')
        QtTest.QTest.keyClick(listing,QtCore.Qt.Key_Delete);settle();self.assert_released(key)
        self.assertFalse(self.s.PatternSpacingTags)

    def test_recipe_only_pattern_row_releases_free_copies(self):
        self.s.delConstraint(0);key=self.create('free')
        self.s.addConstraint(Sketcher.Constraint('Radius',0,2));self.doc.recompute()
        self.enter();listing=self.select_row('listWidgetConstraints')
        self.assertTrue(QtCore.QMetaObject.invokeMethod(listing,'deleteSelectedItems',QtCore.Qt.DirectConnection));settle()
        self.assert_released(key)

    def test_failed_dependent_delete_is_unchanged(self):
        key=self.create();first=editing.owned(linked.records(self.s)[key]);geo=editing.identities(self.s)[next(iter(first))]
        other=linked.save(self.s,[geo],options());before=self.s.GeometryCount
        with self.assertRaisesRegex(ValueError,'pattern'):
            linked.delete_selection(self.s,['PatternElements'+key])
        self.assertEqual(self.s.GeometryCount,before);self.assertEqual(set(linked.records(self.s)),{key,other})
        self.assertEqual(self.s.solve(),0)

    def test_native_viewport_icon_delete(self):
        from pivy import coin
        from PySide6 import QtGui
        self.s.delConstraint(0);key=self.create();self.enter()
        view=Gui.activeDocument().activeView();view.viewTop();view.fitAll();settle()
        view.setCamera('#Inventor V2.1 ascii\nOrthographicCamera { position 17 3 87 orientation 0 0 1 0 nearDistance 1 farDistance 200 focalDistance 87 height 45 }')
        settle();search=coin.SoSearchAction();search.setName('ConstraintGroup');search.setSearchingAll(True)
        search.apply(view.getSceneGraph());self.assertIsNotNone(search.getPath())
        node=search.getPath().getTail();self.assertEqual(node.getNumChildren(),1)
        point=node.getChild(0).getChild(1).getField('abPos').getValue()
        screen=view.getPointOnScreen(App.Vector(*point));widget=view.graphicsView().viewport();ratio=widget.devicePixelRatioF()
        seed=QtCore.QPoint(round(screen[0]/ratio),widget.height()-1-round(screen[1]/ratio));found=None
        for dy in sorted(range(-25,26,3),key=abs):
            for dx in sorted(range(-25,26,3),key=abs):
                position=seed+QtCore.QPoint(dx,dy)
                event=QtGui.QMouseEvent(QtCore.QEvent.MouseMove,QtCore.QPointF(position),QtCore.QPointF(widget.mapToGlobal(position)),QtCore.Qt.NoButton,QtCore.Qt.NoButton,QtCore.Qt.NoModifier)
                QtWidgets.QApplication.sendEvent(widget,event)
                if 'Edge4' not in Gui.Selection.getPreselection().SubElementNames:continue
                QtTest.QTest.qWait(QtWidgets.QApplication.doubleClickInterval()+10)
                QtTest.QTest.mouseClick(widget,QtCore.Qt.LeftButton,pos=position)
                selected=Gui.Selection.getSelectionEx()
                if selected and 'Pattern'+key in selected[0].SubElementNames:found=position;break
            if found is not None:break
        self.assertIsNotNone(found,'Pattern icon was pickable in the native viewport')
        self.listing('listWidgetConstraints').grab().save(str(self.out/'pattern-constraint.png'))
        self.listing('listWidgetElements').grab().save(str(self.out/'pattern-elements.png'))
        widget.setFocus();QtTest.QTest.keyClick(widget,QtCore.Qt.Key_Delete);settle()
        self.assertNotIn(key,linked.records(self.s));self.assertEqual(self.s.GeometryCount,4)
        self.assertEqual(self.s.ConstraintCount,0);self.assertEqual(self.s.DoF,12)
        self.assertEqual(len(self.rows('listWidgetElements')),4)
        self.listing('listWidgetElements').grab().save(str(self.out/'released-elements.png'))
        view.saveImage(str(self.out/'released-curves.png'),1100,720,'Current')
