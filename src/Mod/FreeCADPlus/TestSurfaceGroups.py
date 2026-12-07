# SPDX-License-Identifier: LGPL-2.1-or-later
import os,json,unittest
from pathlib import Path
from unittest.mock import patch
import FreeCAD as App, FreeCADGui as Gui, Part
from PySide6 import QtCore,QtTest,QtWidgets,QtGui
from freecad_plus import document,editing,surface_groups as sg,surface_group_task as ui,shape_import


class TestSurfaceGroups(unittest.TestCase):
    def setUp(self):
        if 'PLUS_TEST_DIR' not in os.environ:self.skipTest('Use the isolated profile runner')
        self.out=Path(os.environ['PLUS_TEST_DIR'])/self._testMethodName;self.out.mkdir(exist_ok=True)
        self.before=set(App.listDocuments());self.doc=document.new_document('SurfaceTest')
        self.owner=document.validate(self.doc).Definitions[0];self.path=(document.validate(self.doc).Group[0],)
        editing.edit(self.path)
        with document.transaction(self.doc,'Source surfaces'):
            self.source=self.owner.newObject('Part::Feature','Source')
            self.source.Shape=Part.makeCompound([face.copy() for face in Part.makeBox(2,3,4).Faces])
        self.doc.recompute()
    def tearDown(self):
        if ui._active and not ui._active.closed:ui._active.reject()
        Gui.Selection.clearSelection()
        if App.getActiveTransaction():App.closeActiveTransaction(True)
        for name in reversed(list(App.listDocuments())):
            if name not in self.before:App.closeDocument(name)
        QtTest.QTest.qWait(50)
    def draft(self):return sg.load(self.owner)
    def accepted(self):
        groups=self.draft();groups[0].confirmed=True;sg.save(self.owner,groups);return groups

    def solid_fixture(self,count=2,mixed=False):
        solids=[Part.makeBox(2,3,4,App.Vector(i*3,0,0)) for i in range(count)]
        sheets=[f.copy() for f in Part.makeBox(1,2,3,App.Vector(-5,0,0)).Faces] if mixed else []
        self.source.Shape=Part.makeCompound(solids+sheets);self.doc.recompute()
        return self.source.Shape.exportBrepToString()

    def test_56_solids_are_atomic_members_and_auto_groups(self):
        before=self.solid_fixture(56);draft=self.draft()[0]
        self.assertEqual([s for o,s in draft.refs],[f'Solid{i+1}' for i in range(56)])
        self.assertEqual(len(sg.members(self.owner,draft)),56);self.assertEqual(sg.faces(self.owner,draft),[])
        with patch.object(sg,'sew',side_effect=AssertionError('Solids must never be sewn')):
            found=sg.suggest(self.owner,draft,.1)
        self.assertEqual(len(found),56);self.assertTrue(all(len(g.refs)==1 for g in found))
        self.assertEqual(before,self.source.Shape.exportBrepToString())
        self.assertEqual(self.source.getParentGeoFeatureGroup(),self.owner)

    def test_solid_move_copy_visibility_and_persistence(self):
        before=self.solid_fixture();draft=self.draft();origin=draft[0];other=sg.Group('Other');draft.append(other)
        origin.hidden.add(sg.key(origin.refs[0]));sg.transfer(draft,origin,other,[0],copy=True)
        self.assertEqual([len(g.refs) for g in draft],[2,1]);self.assertEqual(other.hidden,origin.hidden)
        sg.transfer(draft,origin,other,[0]);self.assertEqual([len(g.refs) for g in draft],[1,1])
        sg.save(self.owner,draft);self.assertEqual(before,self.source.Shape.exportBrepToString())
        self.assertEqual(sum(len(g.obj.Shape.Solids) for g in draft),2)
        self.assertEqual(other.obj.ViewObject.Proxy.rendered,set())
        self.assertEqual(len(origin.obj.ViewObject.Proxy.rendered),1)
        document.save_document(self.doc,self.out/'groups.cadprt');App.closeDocument(self.doc.Name)
        self.doc=document.open_document(self.out/'groups.cadprt');self.owner=document.validate(self.doc).Definitions[0]
        reloaded=sg.load(self.owner);self.assertEqual([len(g.refs) for g in reloaded],[1,1])
        self.assertEqual([len(g.hidden) for g in reloaded],[0,1])
        self.doc.recompute();self.assertTrue(all(not g.obj.SurfaceError for g in reloaded))
        self.assertEqual(reloaded[1].obj.ViewObject.Proxy.rendered,set())
        self.assertEqual(len(reloaded[0].obj.ViewObject.Proxy.rendered),1)

    def test_copy_display_deduplicates_and_group_visibility_restores_other_copy(self):
        self.solid_fixture();draft=self.draft();copy=sg.Group('Copy');draft.append(copy)
        sg.transfer(draft,draft[0],copy,[0],copy=True);sg.save(self.owner,draft)
        self.assertEqual([len(g.obj.ViewObject.Proxy.rendered) for g in draft],[2,0])
        draft[0].obj.Visibility=False
        self.assertEqual([len(g.obj.ViewObject.Proxy.rendered) for g in draft],[0,1])
        draft[0].obj.Visibility=True
        self.assertEqual([len(g.obj.ViewObject.Proxy.rendered) for g in draft],[2,0])

    def test_mixed_group_sewing_excludes_solids_even_after_reopen(self):
        before=self.solid_fixture(mixed=True);draft=self.draft()
        self.assertEqual(len(draft[0].refs),8);self.assertEqual(sg.surface_count(draft[0]),6)
        draft[0].confirmed=True;sg.save(self.owner,draft)
        result=sg.create_results(self.owner,draft,.001,True)[0]
        self.assertAlmostEqual(result.Shape.Volume,6);self.assertEqual(len(result.Shape.Solids),1)
        self.assertEqual(before,self.source.Shape.exportBrepToString())
        result_name=result.Name;document.save_document(self.doc,self.out/'mixed.cadprt');App.closeDocument(self.doc.Name)
        self.doc=document.open_document(self.out/'mixed.cadprt');self.doc.recompute()
        self.assertAlmostEqual(self.doc.getObject(result_name).Shape.Volume,6)
        self.assertFalse(self.doc.getObject(result_name).SewError)

    def test_solid_identity_guard_detects_reorder_and_keeps_old_face_guards(self):
        self.solid_fixture();draft=self.draft()[0]
        self.source.Shape=Part.makeCompound(list(reversed(self.source.Shape.Solids)));self.doc.recompute()
        with self.assertRaisesRegex(ValueError,'changed'):sg.members(self.owner,draft)

    def test_curved_members_keep_identity_after_display_meshing(self):
        self.source.Shape=Part.makeCompound([Part.makeTorus(10,2),Part.makeSphere(3,App.Vector(20,0,0)),Part.makeCylinder(3,8,App.Vector(30,0,0)).Faces[0]])
        self.doc.recompute();draft=self.draft()[0];before=list(draft.guards)
        for ref in draft.refs:sg.member_shape(ref).writeInventor(Mode=0,Deviation=.2)
        self.assertEqual([sg.member_fingerprint(r) for r in draft.refs],before)
        self.assertEqual(len(sg.members(self.owner,draft)),3)

    def test_legacy_face_groups_are_read_without_migration_and_upgrade_on_apply(self):
        refs=sg.inventory(self.owner)
        with document.transaction(self.doc,'Legacy group'):
            obj=self.owner.newObject('Part::FeaturePython','LegacyGroup');sg.SurfaceGroup(obj);sg.ViewGroup(obj.ViewObject)
            for i,ref in enumerate(refs):
                obj.addProperty('App::PropertyLinkSubGlobal',f'SurfaceSource{i}');setattr(obj,f'SurfaceSource{i}',(ref[0],[ref[1]]))
            obj.SurfaceSourceCount=len(refs);obj.SurfaceGuards=[sg.fingerprint(sg.member_shape(r)) for r in refs]
            obj.MembershipConfirmed=True
        identity=obj.ID;draft=sg.load(self.owner)
        self.assertEqual(obj.SurfaceGroupVersion,1);self.assertNotIn('HiddenMembers',obj.PropertiesList)
        result=sg.create_results(self.owner,draft,.001,True)[0];self.assertAlmostEqual(result.Shape.Volume,24)
        sg.save(self.owner,draft);self.assertEqual(obj.ID,identity);self.assertEqual(obj.SurfaceGroupVersion,2)
        self.assertAlmostEqual(result.Shape.Volume,24);self.assertFalse(result.SewError)

    def test_mixed_materials_and_residual_edges_preserved(self):
        self.solid_fixture(mixed=True)
        edge=Part.makeLine(App.Vector(-10,0,0),App.Vector(-10,5,0))
        self.source.Shape=Part.makeCompound([self.source.Shape,edge])
        colors=[App.Material(DiffuseColor=(i/20.,.4,.7)) for i in range(18)]
        self.source.ViewObject.ShapeAppearance=colors
        draft=self.draft();sg.save(self.owner,draft)
        self.assertEqual([m.DiffuseColor for m in draft[0].obj.ViewObject.ShapeAppearance],[m.DiffuseColor for m in colors])
        rest=[o for o in self.owner.Group if getattr(o,'GeometryRemainderVersion',0)]
        self.assertEqual(len(rest),1);self.assertAlmostEqual(rest[0].Shape.Length,5)
        self.assertTrue(rest[0].Visibility);self.assertEqual(len(sg.inventory(self.owner)),8)

    def test_solid_task_individual_hide_isolate_apply_cancel_and_sewing_skip(self):
        self.solid_fixture();task=ui.show();root=task.tree.topLevelItem(0)
        self.assertEqual(root.childCount(),2);self.assertFalse(task.continue_button.isEnabled())
        root.child(0).setCheckState(0,QtCore.Qt.Unchecked)
        self.assertEqual([j for node,i,j in task.pick_nodes],[1])
        task.tree.clearSelection();root.child(0).setSelected(True);task.show_selected()
        self.assertEqual([j for node,i,j in task.pick_nodes],[0])
        task.restore_filter();self.assertEqual([j for node,i,j in task.pick_nodes],[1])
        self.assertTrue(task.apply());task.tree.topLevelItem(0).child(1).setCheckState(0,QtCore.Qt.Unchecked)
        task.reject();loaded=sg.load(self.owner)[0]
        self.assertEqual(len(loaded.hidden),1);self.assertEqual(len(loaded.obj.ViewObject.Proxy.rendered),1)
        task=ui.show();task.tabs.setCurrentIndex(2)
        with patch.object(sg,'sew',side_effect=AssertionError('Solids must never be sewn')):task.render(force=True)
        self.assertEqual(task.selected_results(),[]);task.reject()

    def test_source_unchanged_and_membership_move_copy(self):
        initial=self.source.Shape.exportBrepToString();draft=self.draft();source=draft[0]
        other=sg.Group('Other');draft.append(other)
        sg.transfer(draft,source,other,[0,1],copy=True)
        self.assertEqual([len(g.refs) for g in draft],[6,2])
        sg.transfer(draft,source,other,[0,1]);self.assertEqual([len(g.refs) for g in draft],[4,2])
        sg.save(self.owner,draft);document.validate(self.doc)
        self.assertEqual(initial,self.source.Shape.exportBrepToString())
        self.assertEqual(self.source.getParentGeoFeatureGroup(),self.owner)
        self.assertFalse(self.source.Visibility)
        self.doc.undo();self.assertFalse(any(sg.is_group(o) for o in self.doc.Objects))
        self.doc.redo();self.assertEqual([len(g.refs) for g in sg.load(self.owner)],[4,2])

    def test_missing_source_and_changed_face_do_not_rebind(self):
        accepted=self.accepted();obj=accepted[0].obj
        self.source.Shape=Part.makeCompound([f.copy() for f in Part.makeBox(3,4,5).Faces]);self.doc.recompute()
        self.assertTrue(obj.SurfaceError);self.assertTrue(obj.Shape.isNull())
        with self.assertRaisesRegex(ValueError,'changed'):sg.faces(self.owner,accepted[0])
        self.doc.removeObject(self.source.Name);self.doc.recompute()
        self.assertTrue(obj.SurfaceError);self.assertEqual(len(sg.references(obj)),6)

    def test_sew_solid_and_downstream_undo(self):
        accepted=self.accepted();before=self.doc.UndoCount
        result=sg.create_results(self.owner,accepted,.001,True,names=['Closed housing'])[0]
        self.assertEqual(result.getParentGeoFeatureGroup().TypeId,'PartDesign::Body')
        self.assertEqual(result.Label,'Closed housing');self.assertAlmostEqual(result.Shape.Volume,24)
        self.assertTrue(result.Shape.isValid());self.assertEqual(self.doc.UndoCount,before+1)
        self.assertAlmostEqual(result.Shape.cut(Part.makeBox(1,3,4)).Volume,12)
        name=result.Name;self.doc.undo();self.assertIsNone(self.doc.getObject(name))
        self.doc.redo();self.assertAlmostEqual(self.doc.getObject(name).Shape.Volume,24)
        document.validate(self.doc)

    def test_tolerance_binding_controls_actual_gap(self):
        faces=[f.copy() for f in Part.makeBox(2,3,4).Faces]
        faces[-1].translate(App.Vector(0,0,.0005))
        with self.assertRaises(ValueError):sg.sew(faces,.000001,True)
        result=sg.sew(faces,.001,True)
        self.assertTrue(result.isValid());self.assertGreater(result.Volume,23.99)

    def test_open_disconnected_duplicates_and_nonmanifold(self):
        faces=[f.copy() for f in self.source.Shape.Faces]
        sheet=sg.sew(faces[:-1],.001,False);self.assertFalse(sheet.isClosed())
        with self.assertRaises(ValueError):sg.sew(faces[:-1],.001,True)
        with self.assertRaises(ValueError):sg.sew(faces+[Part.makePlane(1,1,App.Vector(10,10,10))],.001,False)
        with self.assertRaises(ValueError):sg.sew(faces+[faces[0]],.001,True)
        with self.assertRaises(ValueError):sg.sew(faces,0,True)

    def test_adjacent_edge_distance_includes_hidden_members(self):
        with document.transaction(self.doc,'Near source'):
            nearby=self.owner.newObject('Part::Feature','Nearby')
            nearby.Shape=Part.makeCompound([Part.makePlane(1,1,App.Vector(2.04,0,0)),Part.makePlane(1,1,App.Vector(20,0,0))])
            nearby.Visibility=False
        refs=[(self.source,'Face5')]
        candidates=[(nearby,'Face1'),(nearby,'Face2')]
        result=sg.adjacent(self.owner,refs,candidates,.1)
        self.assertEqual([r for r,_ in result],[candidates[0]])
        self.assertFalse(sg.adjacent(self.owner,refs,candidates,.01))
        self.assertFalse(nearby.Visibility)

    def test_312_surfaces_produce_12_unconfirmed_groups(self):
        self.source.Shape=Part.makeCompound([Part.makePlane(1,1,App.Vector(group*10,row,0)) for group in range(12) for row in range(26)])
        self.doc.recompute();draft=self.draft()[0]
        result=sg.suggest(self.owner,draft,.001)
        self.assertEqual(len(result),12);self.assertEqual([len(g.refs) for g in result],[26]*12)
        self.assertFalse(any(g.confirmed for g in result));self.assertEqual(len(draft.refs),312)

    def auto_fixture(self, shapes, tolerance=.001, *, keep_shells=False):
        original = [f.copy() for shape in shapes for f in shape.Faces]
        self.source.Shape = Part.makeCompound(shapes if keep_shells else original)
        self.doc.recompute()
        before = self.source.Shape.exportBrepToString()
        draft = self.draft()[0]
        result = sg.suggest(self.owner, draft, tolerance)
        self.assertEqual(before, self.source.Shape.exportBrepToString())
        self.assertEqual(sorted(sg.key(r) for g in result for r in g.refs),
                         sorted(sg.key(r) for r in draft.refs))
        self.assertFalse(any(g.confirmed for g in result))
        return result

    def assert_no_cross_body_group(self, result, first_count):
        for group in result:
            sides = {int(sub[4:]) <= first_count for _, sub in group.refs}
            self.assertEqual(len(sides), 1, group.name)

    def test_auto_disjoint_closed_boxes_and_point_contact(self):
        for point in (App.Vector(10,0,0), App.Vector(2,3,4)):
            result = self.auto_fixture([Part.makeBox(2,3,4), Part.makeBox(2,3,4,point)])
            self.assertEqual(sorted(len(g.refs) for g in result), [6,6])
            self.assert_no_cross_body_group(result, 6)

    def test_auto_edge_contact_does_not_merge_two_boxes(self):
        result = self.auto_fixture([Part.makeBox(2,3,4), Part.makeBox(2,3,4,App.Vector(2,3,0))])
        self.assertEqual(sorted(len(g.refs) for g in result), [6,6])
        self.assert_no_cross_body_group(result, 6)
        self.assertTrue(all('competing edges' in g.name for g in result))

    def test_auto_face_contact_leaves_duplicate_faces_for_review(self):
        result = self.auto_fixture([Part.makeBox(2,3,4), Part.makeBox(2,3,4,App.Vector(2,0,0))])
        self.assertEqual(sorted(len(g.refs) for g in result), [1,1,5,5])
        self.assert_no_cross_body_group(result, 6)
        self.assertEqual(sum('overlapping surfaces' in g.name for g in result), 2)

    def test_auto_tangent_cylinders_do_not_merge(self):
        result = self.auto_fixture([Part.makeCylinder(2,4), Part.makeCylinder(2,4,App.Vector(4,0,0))])
        self.assertEqual(sorted(len(g.refs) for g in result), [3,3])
        self.assert_no_cross_body_group(result, 3)

    def test_auto_bearing_and_wheel_contact_is_ambiguous(self):
        wheel = Part.makeCylinder(5,3).cut(Part.makeCylinder(2,3))
        bearing = Part.makeCylinder(2,3).cut(Part.makeCylinder(1,3))
        result = self.auto_fixture([wheel, bearing])
        self.assert_no_cross_body_group(result, len(wheel.Faces))
        self.assertEqual(sorted(len(g.refs) for g in result), [1,1,3,3])
        self.assertEqual(sum('overlapping surfaces' in g.name for g in result), 2)

    def test_auto_preserves_declared_contacting_shells(self):
        wheel = Part.makeCylinder(5,3).cut(Part.makeCylinder(2,3))
        bearing = Part.makeCylinder(2,3).cut(Part.makeCylinder(1,3))
        result = self.auto_fixture([wheel.Shells[0], bearing.Shells[0]], keep_shells=True)
        self.assertEqual([len(g.refs) for g in result], [4,4])
        self.assert_no_cross_body_group(result, 4)
        for group in result:
            self.assertTrue(sg.sew(sg.faces(self.owner, group), .001, True).isValid())

    def test_auto_crossing_partial_and_near_parallel_edges_stay_separate(self):
        base = Part.makePlane(2,2)
        # Point crossing, a short edge on a long one, and overlapping parallel sheets.
        for other in (Part.makePlane(2,2,App.Vector(1,-1,0)),
                      Part.makePlane(1,1,App.Vector(2,0,0)),
                      Part.makePlane(2,2,App.Vector(0,0,.0005))):
            result = self.auto_fixture([base, other])
            self.assertEqual([len(g.refs) for g in result], [1,1])

    def test_auto_matching_curved_edges_and_small_gap(self):
        cylinder = Part.makeCylinder(2,4)
        result = self.auto_fixture([cylinder])
        self.assertEqual([len(g.refs) for g in result], [3])
        tiles = [Part.makePlane(1,1), Part.makePlane(1,1,App.Vector(1.0005,0,0))]
        self.assertEqual([len(g.refs) for g in self.auto_fixture(tiles,.001)], [2])
        self.assertEqual([len(g.refs) for g in self.auto_fixture(tiles,.00001)], [1,1])

    def test_auto_three_way_boundary_remains_unassigned(self):
        faces = [Part.makePlane(1,1), Part.makePlane(1,1,App.Vector(0,-1,0))]
        third = Part.makePlane(1,1)
        third.rotate(App.Vector(), App.Vector(1,0,0), 90)
        result = self.auto_fixture(faces + [third])
        self.assertEqual([len(g.refs) for g in result], [1,1,1])
        self.assertTrue(all('competing edges' in g.name for g in result))

    def test_auto_task_cancel_and_accepted_groups_reopen(self):
        wheel = Part.makeCylinder(5,3).cut(Part.makeCylinder(2,3))
        bearing = Part.makeCylinder(2,3).cut(Part.makeCylinder(1,3))
        self.source.Shape = Part.makeCompound([f.copy() for s in (wheel,bearing) for f in s.Faces])
        self.doc.recompute()
        task = ui.show(); task.find_groups()
        self.assertEqual(sorted(len(g.refs) for g in task.groups), [0,1,1,3,3])
        task.reject()
        self.assertFalse(any(sg.is_group(o) for o in self.doc.Objects))
        self.assertTrue(self.source.Visibility)
        task = ui.show(); task.find_groups(); self.assertTrue(task.apply()); task.reject()
        path = self.out/'automatic-groups.cadprt'
        document.save_document(self.doc,path); App.closeDocument(self.doc.Name)
        self.doc = document.open_document(path)
        self.owner = document.validate(self.doc).Definitions[0]
        reopened = sg.load(self.owner)
        self.assertEqual(sorted(len(g.refs) for g in reopened), [0,1,1,3,3])
        self.assertFalse(any(g.confirmed for g in reopened))

    def test_batch_failure_atomic_and_unconfirmed_blocked(self):
        draft=self.draft();draft.append(sg.Group('Open',draft[0].refs[:-1],True,True,None,draft[0].guards[:-1]))
        sg.save(self.owner,draft);before=set(self.doc.Objects)
        with self.assertRaises(ValueError):sg.create_results(self.owner,draft,.001,True)
        self.assertEqual(set(self.doc.Objects),before)
        draft[0].confirmed=True;sg.save(self.owner,draft)
        with self.assertRaises(ValueError):sg.create_results(self.owner,draft,.001,True)
        self.assertEqual(set(self.doc.Objects),before)

    def test_reopen_membership_and_result_without_source_file(self):
        accepted=self.accepted();result=sg.create_results(self.owner,accepted,.001,True)[0]
        document.save_document(self.doc,self.out/'groups.cadprt')
        name=self.doc.Name;App.closeDocument(name);self.doc=document.open_document(self.out/'groups.cadprt')
        self.doc.recompute();document.validate(self.doc)
        result=next(o for o in self.doc.Objects if sg.is_result(o));self.assertFalse(result.SewError)
        self.assertAlmostEqual(result.Shape.Volume,24)

    def test_group_transaction_failure_leaves_draft_retryable(self):
        draft=self.draft();before=set(self.doc.Objects)
        with patch.object(sg.SurfaceGroup,'execute',side_effect=RuntimeError('fixture failure')):
            # A guarded face lookup failure is reliably surfaced before mutation.
            draft[0].guards[0]='bad'
            with self.assertRaises(ValueError):sg.save(self.owner,draft)
        self.assertEqual(set(self.doc.Objects),before);self.assertIsNone(draft[0].obj)

    def test_task_expansion_visibility_isolation_copy_move_cancel(self):
        task=ui.show();QtTest.QTest.qWait(100)
        task.tree.expandAll();self.assertTrue(task.tree.topLevelItem(0).isExpanded())
        task.tree.collapseAll();self.assertFalse(task.tree.topLevelItem(0).isExpanded())
        task.tree.topLevelItem(0).setCheckState(0,QtCore.Qt.Unchecked)
        self.assertFalse(task.groups[0].visible)
        task.show_only();self.assertEqual(task.isolated,0)
        task.restore_filter();self.assertIsNone(task.isolated)
        task.groups.append(sg.Group('Other'));task.refresh_lists()
        root=task.tree.topLevelItem(0);task.tree.clearSelection();root.child(0).setSelected(True)
        task.destination.setCurrentIndex(1);task.transfer(True)
        self.assertEqual([len(g.refs) for g in task.groups],[6,1])
        task.tree.clearSelection();task.tree.topLevelItem(0).child(0).setSelected(True);task.destination.setCurrentIndex(1);task.transfer(False)
        self.assertEqual([len(g.refs) for g in task.groups],[5,1])
        task.form.resize(680,900);task.form.grab().save(str(self.out/'group-controls.png'))
        task.reject();self.assertTrue(self.source.Visibility)
        self.assertFalse(any(sg.is_group(o) for o in self.doc.Objects))

    def test_task_apply_then_cancel_keeps_accepted_groups(self):
        task=ui.show();task.groups[0].confirmed=True
        self.assertTrue(task.apply(),str(task.shared.controller.issues))
        self.assertEqual(len(sg.load(self.owner)),1);self.assertFalse(task.dirty)
        task.groups[0].name='Unaccepted rename';task.dirty=True;task.reject()
        self.assertNotEqual(sg.load(self.owner)[0].name,'Unaccepted rename')
        self.assertFalse(self.source.Visibility)

    def test_task_sewing_apply_edit_and_cancel(self):
        self.accepted();task=ui.show();task.tabs.setCurrentIndex(2);task.solid.setChecked(True)
        task.process.topLevelItem(0).setCheckState(0,QtCore.Qt.Checked)
        self.assertTrue(task.apply(),str(task.shared.controller.issues));result=task.results[0]
        self.assertAlmostEqual(result.Shape.Volume,24);task.reject()
        task=editing.edit_feature(self.doc,result);self.assertEqual(task.tabs.currentIndex(),2)
        task.tolerance.setValue(.002);self.assertTrue(task.apply(),str(task.shared.controller.issues))
        self.assertEqual(task.results[0],result);self.assertAlmostEqual(result.JoiningTolerance.Value,.002)
        task.reject()

    def test_history_group_edit_and_curved_open_boundary(self):
        cylinder=Part.makeCylinder(2,5)
        lateral=next(f for f in cylinder.Faces if isinstance(f.Surface,Part.Cylinder))
        self.source.Shape=Part.makeCompound([lateral]);self.doc.recompute()
        accepted=self.accepted();task=editing.edit_feature(self.doc,accepted[0].obj)
        self.assertEqual(task.tabs.currentIndex(),1);self.assertTrue(task.tree.topLevelItem(0).isExpanded())
        task.tabs.setCurrentIndex(2);task.process.topLevelItem(0).setCheckState(0,QtCore.Qt.Checked);task.render(force=True)
        self.assertEqual(len(task.open_boundaries),2);self.assertTrue(task.valid)
        task.reject()

    def test_source_container_keeps_direct_surfaces_without_child_parts(self):
        file=self.out/'dummy.step';file.write_text('fixture')
        def reader(filename,name):
            doc=App.getDocument(name);assembly=doc.addObject('App::Part','SourcePart')
            for i in range(12):
                surface=doc.addObject('Part::Feature','Sheet');surface.Shape=Part.makePlane(1,1,App.Vector(i,0,0));assembly.addObject(surface)
        plan=shape_import.Plan(file,self.doc,reader)
        try:created=plan.commit()
        finally:plan.close()
        source=created[0].LinkedObject
        self.assertEqual(len(source.Group),12);self.assertTrue(all(o.TypeId=='Part::Feature' for o in source.Group))
        self.assertEqual(len(document.validate(self.doc).Definitions),2)

    def test_placement_and_materials_survive_grouping_and_sewing(self):
        self.source.Placement=App.Placement(App.Vector(8,9,10),App.Rotation(App.Vector(0,0,1),30))
        self.source.ViewObject.ShapeAppearance=[App.Material(DiffuseColor=(i/6.,.4,.6)) for i in range(6)]
        self.doc.recompute();accepted=self.accepted();group=accepted[0].obj
        self.assertEqual([m.DiffuseColor for m in group.ViewObject.ShapeAppearance],[m.DiffuseColor for m in self.source.ViewObject.ShapeAppearance])
        result=sg.create_results(self.owner,accepted,.001,True)[0]
        expected=self.source.Placement.multVec(App.Vector(1,1.5,2))
        self.assertLess((result.Shape.CenterOfMass-expected).Length,1e-7)
        self.assertAlmostEqual(result.Shape.Volume,24)

    def test_task_find_groups_adjacent_and_reopen_visibility(self):
        task=ui.show();task.tree.setCurrentItem(task.tree.topLevelItem(0))
        task.find_groups();self.assertEqual(len(task.groups),2)
        self.assertEqual(len(task.groups[1].refs),6);self.assertFalse(task.groups[1].confirmed)
        task.tree.setCurrentItem(task.tree.topLevelItem(1));task.confirm()
        task.show_adjacent();self.assertEqual(len(task.matches),0)
        task.groups[1].visible=False;task.dirty=True;self.assertTrue(task.apply())
        task.reject();self.assertFalse(self.source.Visibility)
        reopened=sg.load(self.owner);self.assertFalse(reopened[1].visible)
        task=ui.show();self.assertFalse(task.groups[1].visible);task.reject()

    def test_real_step_repeated_assembly_preserves_structure_and_preferences(self):
        import Import,ImportGui
        fixture=App.newDocument('SourceAssembly')
        assembly=fixture.addObject('App::Part','Pump')
        shape=fixture.addObject('Part::Feature','Housing');shape.Shape=Part.makeCompound([f.copy() for f in Part.makeBox(2,3,4).Faces])
        for i in range(2):
            link=fixture.addObject('App::Link','HousingInstance');link.setLink(shape);link.LinkPlacement.Base=App.Vector(i*10,0,0);assembly.addObject(link)
        fixture.recompute();file=self.out/'assembly.step';Import.export([assembly],str(file),keepPlacement=True)
        App.closeDocument(fixture.Name);App.setActiveDocument(self.doc.Name)
        reader=getattr(ImportGui.insert,'_native_reader',ImportGui.insert)
        options={'merge':True,'useLinkGroup':False,'reduceObjects':True,'expandCompound':True,'mode':1}
        plan=shape_import.Plan(file,self.doc,reader,options=options)
        try:
            self.assertFalse(plan.options['options']['merge']);self.assertFalse(plan.options['options']['reduceObjects'])
            created=plan.commit()
        finally:plan.close()
        self.assertTrue(options['merge']);document.validate(self.doc)
        imported=created[0].LinkedObject
        links=[o for o in imported.Group if o.TypeId=='App::Link']
        self.assertEqual(len(links),2);self.assertEqual(links[0].LinkedObject,links[1].LinkedObject)
        self.assertAlmostEqual(abs(links[1].LinkPlacement.Base.x-links[0].LinkPlacement.Base.x),10)

    def test_import_review_can_continue_to_group_task(self):
        from freecad_plus.shape_import_task import Review
        file=self.out/'dummy.step';file.write_text('fixture')
        def reader(filename,name):
            obj=App.getDocument(name).addObject('Part::Feature','Surface');obj.Shape=Part.makePlane(3,4)
        plan=shape_import.Plan(file,self.doc,reader);dialog=Review(plan)
        try:
            self.assertTrue(dialog.controller.apply());self.assertTrue(dialog.organize.isEnabled())
            with patch.object(QtWidgets.QInputDialog,'getItem',return_value=(self.owner.Label,True)):
                dialog.organize_surfaces()
            QtTest.QTest.qWait(100);self.assertIsNotNone(ui._active)
            self.assertEqual(ui._active.tabs.currentIndex(),1);ui._active.reject()
        finally:dialog.deleteLater();plan.close()

    def test_real_step_distinct_products_remain_separate_parts(self):
        import Import,ImportGui
        fixture=App.newDocument('SeparateProducts');assembly=fixture.addObject('App::Part','Assembly')
        for i,label in enumerate(('Housing','Cover')):
            obj=fixture.addObject('Part::Feature',label)
            obj.Shape=Part.makeCompound([f.copy() for f in Part.makeBox(2,3,4).Faces])
            obj.Placement.Base=App.Vector(i*10,0,0);assembly.addObject(obj)
        fixture.recompute();file=self.out/'products.step';Import.export([assembly],str(file),keepPlacement=True)
        App.closeDocument(fixture.Name);App.setActiveDocument(self.doc.Name)
        reader=getattr(ImportGui.insert,'_native_reader',ImportGui.insert);plan=shape_import.Plan(file,self.doc,reader)
        try:created=plan.commit()
        finally:plan.close()
        imported=created[0].LinkedObject;links=[o for o in imported.Group if o.TypeId=='App::Link']
        self.assertEqual(len(links),2)
        self.assertEqual({link.LinkedObject.Label for link in links},{'Housing','Cover'})
        self.assertTrue(all(len(link.LinkedObject.Group)==1 for link in links))
        self.assertEqual(len(document.validate(self.doc).Definitions),4)

    def test_group_search_cancel_does_not_change_membership(self):
        draft=self.draft()[0];before=list(draft.refs)
        def cancel(*args):raise ValueError('canceled')
        with self.assertRaisesRegex(ValueError,'canceled'):sg.suggest(self.owner,draft,.001,cancel)
        self.assertEqual(draft.refs,before)

    def test_actual_viewport_click_and_shift_remove(self):
        view=Gui.activeDocument().activeView();view.setCameraType('Orthographic');view.setAnimationEnabled(False);view.viewTop()
        task=ui.show();view.fitAll();QtTest.QTest.qWait(200)
        point=view.getPointOnScreen(App.Vector(1,1.5,4));widget=view.graphicsView().viewport();ratio=widget.devicePixelRatioF()
        pos=QtCore.QPoint(round(point[0]/ratio),widget.height()-1-round(point[1]/ratio))
        move=QtGui.QMouseEvent(QtCore.QEvent.MouseMove,QtCore.QPointF(pos),QtCore.QPointF(widget.mapToGlobal(pos)),QtCore.Qt.NoButton,QtCore.Qt.NoButton,QtCore.Qt.NoModifier)
        QtWidgets.QApplication.sendEvent(widget,move);QtTest.QTest.qWait(80)
        QtTest.QTest.mouseClick(widget,QtCore.Qt.LeftButton,QtCore.Qt.NoModifier,pos);QtTest.QTest.qWait(100)
        self.assertEqual(len(task.selected_refs()),1)
        QtTest.QTest.mouseClick(widget,QtCore.Qt.LeftButton,QtCore.Qt.ShiftModifier,pos);QtTest.QTest.qWait(100)
        self.assertEqual(len(task.selected_refs()),0)
        task.reject()

    def test_open_boundaries_are_visible_in_sewing_preview(self):
        draft=self.draft();draft[0].refs=draft[0].refs[:-1];draft[0].guards=draft[0].guards[:-1]
        draft[0].confirmed=True;sg.save(self.owner,draft)
        # The unassigned sixth face remains separate; select only the open group.
        task=ui.show()
        if task.dirty:self.assertTrue(task.apply())
        task.tabs.setCurrentIndex(2);task.process.topLevelItem(0).setCheckState(0,QtCore.Qt.Checked)
        task.solid.setChecked(True);task.render(force=True)
        self.assertFalse(task.valid);self.assertEqual(len(task.open_boundaries),4)
        self.assertGreater(task.shared.backend.geometry.getNumChildren(),0)
        task.reject()
