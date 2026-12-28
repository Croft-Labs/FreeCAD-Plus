# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native associative projection groups and the embedded editor lifecycle."""
import os,unittest
from pathlib import Path
import FreeCAD as App,FreeCADGui as Gui,Part,Sketcher
from PySide6 import QtCore,QtWidgets,QtTest
from freecad_plus import document,modeling,panel,projections,projection_task

def settle():Gui.updateGui();QtTest.QTest.qWait(250)

class TestProjectionGroups(unittest.TestCase):
    def setUp(self):
        if 'PLUS_TEST_DIR' not in os.environ:self.skipTest('Requires an isolated GUI profile')
        self.before=set(App.listDocuments());Gui.activateWorkbench('PartDesignWorkbench')
        self.doc=document.new_document('ProjectionGroups');self.owner=document.validate(self.doc).Definitions[0]
        self.source=modeling.new_sketch(self.doc)
        for a,b in [((0,0,0),(0,10,0)),((0,10,0),(10,10,0)),((10,10,0),(10,0,0))]:
            self.source.addGeometry(Part.LineSegment(App.Vector(*a),App.Vector(*b)))
        self.doc.recompute();self.s=modeling.new_sketch(self.doc);self.doc.recompute()
        panel.show_panel().refresh();Gui.getMainWindow().showNormal();Gui.getMainWindow().resize(1450,1000);settle()

    def tearDown(self):
        if projection_task._active:projection_task._active.reject()
        for name in set(App.listDocuments())-self.before:
            if Gui.getDocument(name).getInEdit():Gui.getDocument(name).resetEdit()
            App.closeDocument(name)
        settle()

    def create(self,n=3):return projections.save(self.s,[(self.source,'Edge'+str(i+1)) for i in range(n)])
    def enter(self):
        Gui.activateWorkbench('SketcherWorkbench');self.assertTrue(Gui.getDocument(self.doc.Name).setEdit(self.s.Name));settle()
    def rows(self,name):
        w=Gui.getMainWindow().findChild(QtWidgets.QListWidget,name);self.assertIsNotNone(w)
        return [w.item(i) for i in range(w.count()) if not w.item(i).isHidden()]
    def delete(self,key,remove):
        self.doc.openTransaction('Delete projection')
        try:
            projections.delete_selection(self.s,['Pattern'+('Elements' if remove else '')+'Projection:'+key]);self.doc.commitTransaction()
        except Exception:self.doc.abortTransaction();raise

    def test_sources_and_stable_members_on_edit(self):
        key=self.create(2);before=projections.records(self.s)[key]['members']
        refs=projections.sources(self.s,projections.records(self.s)[key]);self.assertEqual(len(refs),2)
        projections.save(self.s,refs+[(self.source,'Edge3')],key)
        self.assertTrue(set(before)<=set(projections.records(self.s)[key]['members']))
        self.assertEqual(len(self.s.ExternalGeo),5)

    def test_source_update(self):
        self.create(1);ids=projections.identities(self.s)
        self.source.moveGeometry(0,2,App.Vector(0,18,0));self.doc.recompute()
        self.assertAlmostEqual(self.s.ExternalGeo[2].EndPoint.y,18)
        self.assertEqual(projections.identities(self.s),ids)

    def test_delete_group_undo_redo(self):
        key=self.create();self.delete(key,True)
        self.assertEqual(len(self.s.ExternalGeo),2);self.assertEqual(self.source.GeometryCount,3)
        self.doc.undo();self.doc.recompute();self.assertIn(key,projections.records(self.s));self.assertEqual(len(self.s.ExternalGeo),5)
        self.doc.redo();self.doc.recompute();self.assertNotIn(key,projections.records(self.s))

    def test_release_identity_constraints_undo(self):
        key=self.create();ids=set(projections.identities(self.s))
        self.s.addGeometry(Part.LineSegment(App.Vector(0,0,0),App.Vector(3,0,0)))
        self.s.addConstraint(Sketcher.Constraint('Coincident',0,1,-3,1));self.s.solve()
        self.delete(key,False)
        self.assertEqual(self.s.GeometryCount,4);self.assertEqual(len(self.s.ExternalGeo),2)
        self.assertEqual(self.s.ConstraintCount,1);self.assertGreaterEqual(self.s.Constraints[0].Second,0)
        self.assertTrue(ids<={str(f.Id) for f in self.s.GeometryFacadeList});self.assertEqual(self.s.solve(),0)
        self.doc.undo();self.doc.recompute();self.assertIn(key,projections.records(self.s));self.assertEqual(self.s.GeometryCount,1)

    def test_reference_mode_release(self):
        key=projections.save(self.s,[(self.source,'Edge1')],defining=False)
        projections.save(self.s,projections.sources(self.s,projections.records(self.s)[key])+[(self.source,'Edge2')],key)
        self.assertTrue(all(not Sketcher.ExternalGeometryFacade(g).testFlag('Defining') for g in self.s.ExternalGeo[2:]))
        self.delete(key,False)
        self.assertTrue(all(self.s.getConstruction(i) for i in range(2)));self.assertEqual(self.s.solve(),0)

    def test_dependency_guard_atomic(self):
        key=self.create(1);self.s.addGeometry(Part.LineSegment(App.Vector(0,0,0),App.Vector(3,0,0)))
        self.s.addConstraint(Sketcher.Constraint('Coincident',0,1,-3,1));self.s.solve()
        with self.assertRaisesRegex(ValueError,'constraint'):self.delete(key,True)
        self.assertIn(key,projections.records(self.s));self.assertEqual(len(self.s.ExternalGeo),3)

    def test_duplicate_and_invalid_input_atomic(self):
        key=self.create(1)
        with self.assertRaises(Exception):self.create(1)
        self.assertEqual(list(projections.records(self.s)),[key]);self.assertEqual(len(self.s.ExternalGeo),3)
        with self.assertRaises(ValueError):projections.save(self.s,[(self.s,'Edge1')])

    def test_save_reopen(self):
        key=self.create();ids=projections.identities(self.s);name=self.s.Name
        path=Path(os.environ['PLUS_TEST_DIR'])/'projection.cadprt';document.save_document(self.doc,path);App.closeDocument(self.doc.Name)
        self.doc=document.open_document(path);self.s=self.doc.getObject(name)
        self.assertEqual(projections.identities(self.s),ids);self.assertEqual(len(projections.sources(self.s,projections.records(self.s)[key])),3)

    def sketch_panels(self):
        dock=Gui.getMainWindow().findChild(QtWidgets.QDockWidget,'Tasks')
        return {w.metaObject().className() for w in dock.findChildren(QtWidgets.QWidget)
                if w.isVisible() and w.metaObject().className().startswith('SketcherGui::TaskSketcher')}

    def test_task_apply_cancel_done(self):
        # Force the next external row below the initial viewport.
        for x in range(30):
            self.s.addGeometry(Part.LineSegment(App.Vector(x,20,0),App.Vector(x,25,0)))
        self.doc.recompute()

        def check_projection_rows(count,curves):
            listing=Gui.getMainWindow().findChild(QtWidgets.QListWidget,'listWidgetElements')
            rows=self.rows('listWidgetElements')
            self.assertEqual(len(rows),30+count)
            groups=[row for row in rows if row.text().startswith('External projection')]
            self.assertEqual(len(groups),count)
            latest=next(row for row in groups if row.text().startswith(f'External projection {count} '))
            self.assertIn(f'{curves} curves',latest.text())
            self.assertTrue(listing.viewport().rect().intersects(listing.visualItemRect(latest)))

        self.enter()
        previous=self.sketch_panels()
        self.assertTrue(previous)
        Gui.runCommand('Sketcher_Projection');settle();task=projection_task._active;self.assertIsNotNone(task)
        self.assertFalse(self.sketch_panels())
        for i in (1,2):Gui.Selection.addSelection(self.source,'Edge'+str(i));settle()
        self.assertEqual(task.sources.count(),2);self.assertEqual(len(self.s.ExternalGeo),2)
        Gui.getMainWindow().grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/'projection-task.png'))
        QtTest.QTest.mouseClick(task.apply_button,QtCore.Qt.LeftButton);settle()
        self.assertEqual(task.sources.count(),0);self.assertEqual(len(projections.records(self.s)),1)
        self.assertFalse(self.sketch_panels())
        check_projection_rows(1,2)
        Gui.Selection.addSelection(self.source,'Edge3');settle();QtTest.QTest.mouseClick(task.cancel,QtCore.Qt.LeftButton);settle()
        self.assertIsNone(projection_task._active);self.assertEqual(len(self.s.ExternalGeo),4)
        Gui.runCommand('Sketcher_Projection');settle();task=projection_task._active
        Gui.Selection.addSelection(self.source,'Edge3');settle();QtTest.QTest.mouseClick(task.done,QtCore.Qt.LeftButton);settle()
        self.assertEqual(len(projections.records(self.s)),2);self.assertIsNone(projection_task._active)
        check_projection_rows(2,1)
        self.assertEqual(self.sketch_panels(),previous)

    def test_grouped_lists_and_edit_cancel(self):
        key=self.create();self.enter()
        previous=self.sketch_panels()
        self.assertTrue(previous)
        for name in ('listWidgetConstraints','listWidgetElements'):
            rows=[r for r in self.rows(name) if r.text().startswith('External projection')]
            self.assertEqual(len(rows),1);self.assertIn('3 curves',rows[0].text())
        listing=Gui.getMainWindow().findChild(QtWidgets.QListWidget,'listWidgetConstraints');row=next(r for r in self.rows('listWidgetConstraints') if r.text().startswith('External projection'))
        listing.setCurrentItem(row);listing.itemActivated.emit(row);settle()
        self.assertIsNotNone(projection_task._active);self.assertEqual(projection_task._active.sources.count(),3)
        self.assertFalse(self.sketch_panels())
        projection_task._active.clear_rows();projection_task._active.reject();settle()
        self.assertEqual(self.sketch_panels(),previous)
        self.assertIn(key,projections.records(self.s));self.assertEqual(len(self.s.ExternalGeo),5)

    def select_row(self,name):
        listing=Gui.getMainWindow().findChild(QtWidgets.QListWidget,name)
        row=next(r for r in self.rows(name) if r.text().startswith('External projection'))
        listing.clearSelection();listing.scrollToItem(row);settle();rect=listing.visualItemRect(row)
        QtTest.QTest.mouseClick(listing.viewport(),QtCore.Qt.LeftButton,QtCore.Qt.NoModifier,
                               QtCore.QPoint(rect.left()+min(160,rect.width()-8),rect.center().y()))
        listing.setFocus();settle();return listing

    def test_native_elements_delete(self):
        key=self.create();self.enter();listing=self.select_row('listWidgetElements')
        QtTest.QTest.keyClick(listing,QtCore.Qt.Key_Delete);settle()
        self.assertNotIn(key,projections.records(self.s));self.assertEqual(len(self.s.ExternalGeo),2)
        self.doc.undo();settle();self.assertIn(key,projections.records(self.s))

    def test_native_constraints_delete(self):
        key=self.create();self.enter();listing=self.select_row('listWidgetConstraints')
        self.assertIn('PatternProjection:'+key,Gui.Selection.getSelectionEx()[0].SubElementNames)
        QtTest.QTest.keyClick(listing,QtCore.Qt.Key_Delete);settle()
        self.assertNotIn(key,projections.records(self.s));self.assertEqual(self.s.GeometryCount,3)
        self.assertEqual(len(self.rows('listWidgetElements')),3);self.assertEqual(self.s.DoF,12)

    def test_native_marker_select_delete(self):
        from pivy import coin
        from PySide6 import QtGui
        key=self.create();self.enter();self.source.Visibility=False
        view=Gui.activeDocument().activeView();view.viewTop();view.fitAll();settle()
        search=coin.SoSearchAction();search.setName('ConstraintGroup');search.setSearchingAll(True);search.apply(view.getSceneGraph())
        self.assertIsNotNone(search.getPath());node=search.getPath().getTail();self.assertEqual(node.getNumChildren(),1)
        point=node.getChild(0).getChild(1).getField('abPos').getValue();screen=view.getPointOnScreen(App.Vector(*point))
        widget=view.graphicsView().viewport();ratio=widget.devicePixelRatioF()
        seed=QtCore.QPoint(round(screen[0]/ratio),widget.height()-1-round(screen[1]/ratio));found=None
        for dy in sorted(range(-25,26,3),key=abs):
            for dx in sorted(range(-25,26,3),key=abs):
                position=seed+QtCore.QPoint(dx,dy)
                event=QtGui.QMouseEvent(QtCore.QEvent.MouseMove,QtCore.QPointF(position),QtCore.QPointF(widget.mapToGlobal(position)),QtCore.Qt.NoButton,QtCore.Qt.NoButton,QtCore.Qt.NoModifier)
                QtWidgets.QApplication.sendEvent(widget,event)
                if not Gui.Selection.getPreselection().SubElementNames:continue
                QtTest.QTest.qWait(QtWidgets.QApplication.doubleClickInterval()+10)
                QtTest.QTest.mouseClick(widget,QtCore.Qt.LeftButton,pos=position)
                selected=Gui.Selection.getSelectionEx()
                if selected and 'PatternProjection:'+key in selected[0].SubElementNames:found=position;break
            if found is not None:break
        self.assertIsNotNone(found,'The projection marker is pickable')
        for name in ('listWidgetConstraints','listWidgetElements'):
            Gui.getMainWindow().findChild(QtWidgets.QListWidget,name).grab().save(str(Path(os.environ['PLUS_TEST_DIR'])/(name+'.png')))
        view.saveImage(str(Path(os.environ['PLUS_TEST_DIR'])/'projection-viewport.png'),1100,700,'Current')
        QtTest.QTest.mouseClick(widget,QtCore.Qt.LeftButton,pos=found);settle()
        self.assertIsNotNone(projection_task._active);self.assertEqual(projection_task._active.group,key)
        projection_task._active.reject();settle()
        Gui.Selection.clearSelection();Gui.Selection.addSelection(self.s,'PatternProjection:'+key);settle()
        widget.setFocus();QtTest.QTest.keyClick(widget,QtCore.Qt.Key_Delete);settle()
        self.assertNotIn(key,projections.records(self.s));self.assertEqual(self.s.GeometryCount,3)

    def test_point_and_face_sources(self):
        # The original native command accepts vertices and faces as well as edges.
        key=projections.save(self.s,[(self.source,'Vertex1')]);self.assertEqual(len(projections.members(self.s,projections.records(self.s)[key])),1, repr((projections.records(self.s),projections.identities(self.s),self.s.ExternalGeometry)))
        self.delete(key,True)
        face=self.doc.addObject('PartDesign::Feature','SourceFace');face.Shape=Part.makePlane(12,8)
        self.owner.addObject(face)
        document.reorder_history(self.doc,self.owner,face,document.history(self.doc,self.owner).index(self.s))
        self.doc.recompute()
        key=projections.save(self.s,[(face,'Face1')]);self.assertEqual(len(projections.members(self.s,projections.records(self.s)[key])),4)

    def test_visibility_and_source_recompute(self):
        key=self.create();self.enter();listing=Gui.getMainWindow().findChild(QtWidgets.QListWidget,'listWidgetConstraints')
        row=next(r for r in self.rows('listWidgetConstraints') if r.text().startswith('External projection'))
        row.setCheckState(QtCore.Qt.Unchecked);settle();self.assertFalse(projections.records(self.s)[key]['visible'])
        self.doc.undo();settle();self.assertTrue(projections.records(self.s)[key]['visible'])
        listing=Gui.getMainWindow().findChild(QtWidgets.QListWidget,'listWidgetElements')
        row=next(r for r in self.rows('listWidgetElements') if r.text().startswith('External projection'))
        rect=listing.visualItemRect(row)
        QtTest.QTest.mouseClick(listing.viewport(),QtCore.Qt.LeftButton,pos=QtCore.QPoint(rect.left()+12,rect.center().y()));settle()
        self.assertTrue(all(g.getExtensionOfType('SketcherGui::ViewProviderSketchGeometryExtension').VisualLayerId==2 for g in self.s.ExternalGeo[2:]))
        Gui.getDocument(self.doc.Name).resetEdit();self.source.moveGeometry(0,2,App.Vector(0,18,0));self.doc.recompute()
        self.assertTrue(all(g.getExtensionOfType('SketcherGui::ViewProviderSketchGeometryExtension').VisualLayerId==2 for g in self.s.ExternalGeo[2:]))

    def test_remove_source_edit_retains_other_identities(self):
        key=self.create();old=projections.records(self.s)[key]
        refs=projections.sources(self.s,old);keep={tag for tag,index in projections.identities(self.s).items() if self.s.externalSource(index) in refs[:2]}
        projections.save(self.s,refs[:2],key)
        self.assertEqual(set(projections.records(self.s)[key]['members']),keep)
        self.doc.undo();self.doc.recompute();self.assertEqual(set(projections.records(self.s)[key]['members']),set(old['members']))

    def test_task_gestures_labels_and_undo(self):
        from freecad_plus.selection_list import pick_intent,feature_picker_active
        self.enter();Gui.runCommand('Sketcher_Projection');settle();task=projection_task._active
        self.assertTrue(feature_picker_active())
        for _ in range(2):Gui.Selection.addSelection(self.source,'Edge1');settle()
        self.assertEqual(task.sources.count(),1);self.assertEqual(task.sources.item(0).text(),'Sketch.Edge1')
        self.assertFalse(task.sources.item(0).icon().isNull())
        with pick_intent(True):Gui.Selection.addSelection(self.source,'Edge1');settle()
        self.assertEqual(task.sources.count(),0)
        with pick_intent(True):Gui.Selection.addSelection(self.source,'Edge2');settle()
        self.assertEqual(task.sources.count(),0)
        Gui.Selection.addSelection(self.source,'Edge1');settle();self.assertTrue(task.apply())
        Gui.Selection.addSelection(self.source,'Edge2');settle();self.doc.undo();settle()
        self.assertEqual(task.sources.count(),0);self.assertFalse(projections.records(self.s))
        self.assertIsNotNone(Gui.getDocument(self.doc.Name).getInEdit())
