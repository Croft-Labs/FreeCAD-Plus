# SPDX-License-Identifier: LGPL-2.1-or-later
"""Actual Qt interaction and native ownership checks for the component panel."""
import os
from pathlib import Path
import unittest

import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore, QtTest, QtWidgets
from freecad_plus import document, hierarchy, editing, external, panel


def settle():
    QtTest.QTest.qWait(60)


class TestComponentFocus(unittest.TestCase):
    def setUp(self):
        TestComponentPanel.setUp(self)
        from freecad_plus import assembly_ui
        self.widget.activate_assembly(self.parent, (self.second,))
        assembly_ui.set_all(self.widget, False)
        self.widget.tabs.setCurrentIndex(2);self.widget.refresh();settle()

    def tearDown(self):TestComponentPanel.tearDown(self)

    def selected(self, index):
        return [item.data(0,panel._ROLE) for item in self.widget.trees[index].selectedItems()]

    def pick(self, obj, sub):
        Gui.Selection.clearSelection();Gui.Selection.addSelection(obj.Document.Name,obj.Name,sub);settle()
        self.widget._sync_selection(reveal=True)

    def test_face_pick_maps_both_trees_without_changing_native_selection_or_context(self):
        body=self.pad.getParentGeoFeatureGroup()
        sub=hierarchy.subname((self.second,self.nested))+body.Name+'.'+self.pad.Name+'.Face1'
        before=(editing.context_path(self.doc),self.doc.UndoCount,self.widget.tabs.currentIndex())
        self.pick(self.root,sub)
        self.assertEqual([r.ref for r in self.selected(0)],[panel.identity(self.child)])
        self.assertEqual([r.path for r in self.selected(1)],[(panel.identity(self.second),panel.identity(self.nested))])
        actual=Gui.Selection.getSelectionEx('',0)[0].SubElementNames[0]
        self.assertEqual(Part.splitSubname(actual)[::2],Part.splitSubname(sub)[::2])
        self.assertEqual((editing.context_path(self.doc),self.doc.UndoCount,self.widget.tabs.currentIndex()),before)
        Gui.Selection.clearSelection();settle()
        self.assertEqual(self.selected(0),[]);self.assertEqual(self.selected(1),[])

    def test_repeated_instances_and_condensed_group_keep_exact_pick(self):
        from freecad_plus import assembly_ui
        other=hierarchy.add_instance(self.parent,self.child);self.widget.refresh();settle()
        sub=hierarchy.subname((self.second,other))+self.pad.getParentGeoFeatureGroup().Name+'.'+self.pad.Name+'.Edge1'
        self.pick(self.root,sub)
        self.assertEqual([r.path[-1] for r in self.selected(1)],[panel.identity(other)])
        assembly_ui.set_all(self.widget,True);self.widget._sync_selection(reveal=True)
        group=next(i for i in self.widget.trees[1].selectedItems() if i.data(0,panel._ROLE).kind=='instance_group')
        self.assertFalse(group.isExpanded())
        actual=Gui.Selection.getSelectionEx('',0)[0].SubElementNames[0]
        self.assertEqual(Part.splitSubname(actual)[::2],Part.splitSubname(sub)[::2])
        assembly_ui.set_all(self.widget,False)
        # Native addSelection can qualify a bare feature with the active route.
        # Test genuinely unqualified input at the projection boundary instead.
        parts,occurrences=panel.component_selection({(self.doc.Name,self.pad.Name,'Face1')},
            [i.data(0,panel._ROLE) for i in self.widget._maps[0].values()],
            [i.data(0,panel._ROLE) for i in self.widget._maps[1].values()])
        self.assertEqual(parts,{panel.identity(self.child)});self.assertEqual(occurrences,set())

    def test_isolated_root_nested_geometry_and_multi_selection(self):
        editing.edit_in_assembly(self.doc,self.parent,(self.nested,))
        self.widget.activate_assembly(self.parent);self.widget.refresh();settle()
        sub=self.nested.Name+'.'+self.pad.getParentGeoFeatureGroup().Name+'.'+self.pad.Name+'.Face1'
        self.pick(self.parent,sub)
        self.assertEqual([r.ref for r in self.selected(0)],[panel.identity(self.child)])
        self.assertEqual([r.path[-1] for r in self.selected(1)],[panel.identity(self.nested)])
        assembly_row=next(i.data(0,panel._ROLE) for i in self.widget._maps[1].values()
                          if i.data(0,panel._ROLE).kind=='assembly')
        Gui.Selection.addSelection(*assembly_row.selection);settle();self.widget._sync_selection()
        self.assertEqual({r.ref for r in self.selected(0)},{panel.identity(self.parent),panel.identity(self.child)})
        self.assertEqual(len(self.selected(1)),2)

    def test_geometry_owner_ignores_duplicate_labels(self):
        self.unused.Label=self.child.Label
        self.widget.refresh()
        sub=hierarchy.subname((self.second,self.nested))+self.pad.getParentGeoFeatureGroup().Name+'.'+self.pad.Name+'.Face1'
        self.pick(self.root,sub)
        self.assertEqual([r.ref for r in self.selected(0)],[panel.identity(self.child)])
        self.assertEqual([r.path[-1] for r in self.selected(1)],[panel.identity(self.nested)])

    def test_step_child_solid_geometry_maps_to_its_own_part(self):
        import ImportGui
        from freecad_plus import shape_import
        fixture=App.newDocument('FocusStepSource');obj=fixture.addObject('Part::Feature','SolidBundle')
        obj.Shape=Part.makeCompound([Part.makeBox(2,3,4),Part.makeBox(2,3,4,App.Vector(5,0,0))])
        file=self.output/'bundle.step';ImportGui.export([obj],str(file));App.closeDocument(fixture.Name)
        App.setActiveDocument(self.doc.Name);editing.edit((self.second,self.nested))
        plan=shape_import.Plan(file,self.doc,getattr(ImportGui.insert,'_native_reader',ImportGui.insert))
        try:created=plan.commit(solid_parts=True)
        finally:plan.close()
        source_part=created[0].LinkedObject;link=next(o for o in source_part.Group if o.TypeId=='App::Link')
        feature=next(o for o in link.LinkedObject.Group if getattr(o,'ImportOriginalObject',''))
        self.widget.refresh();settle()
        sub=hierarchy.subname((self.second,self.nested,created[0],link))+feature.Name+'.Face1'
        self.pick(self.root,sub)
        self.assertEqual([r.ref for r in self.selected(0)],[panel.identity(link.LinkedObject)])
        self.assertEqual([r.path[-1] for r in self.selected(1)],[panel.identity(link)])


class TestComponentPanel(unittest.TestCase):
    def setUp(self):
        if 'PLUS_TEST_DIR' not in os.environ:
            self.skipTest('Set PLUS_TEST_DIR to an isolated validation directory')
        self.output = Path(os.environ['PLUS_TEST_DIR']) / self._testMethodName
        self.output.mkdir(exist_ok=True)
        self.activation_prefs = App.ParamGet('User parameter:BaseApp/Preferences/Mod/FreeCADPlus')
        self.saved_activation_notice = self.activation_prefs.GetBool('SuppressAssemblyActivationNotice', False)
        self.activation_prefs.SetBool('SuppressAssemblyActivationNotice', True)
        self.before = set(App.listDocuments())
        # Drain native delayed SyncView selection before creating the next fixture.
        Gui.Selection.clearSelection()
        QtTest.QTest.qWait(350)
        self.doc = document.new_document('PanelFixture')
        self.root = document.validate(self.doc)
        self.parent = self.root.Definitions[0]
        self.child = hierarchy.create_definition(self.doc, 'Shared child')
        self.nested = hierarchy.add_instance(self.parent, self.child)
        self.first = self.root.Group[0]
        self.second = hierarchy.add_instance(self.root, self.parent,
                                            App.Placement(App.Vector(25, 0, 0), App.Rotation()))
        editing.edit((self.second, self.nested))
        self.sketch = editing.new_sketch(self.doc)
        self.sketch.addGeometry(Part.Circle(App.Vector(), App.Vector(0, 0, 1), 2), False)
        self.doc.recompute()
        self.pad = editing.pad(self.doc, self.sketch, 5)
        self.unused = hierarchy.create_definition(self.doc, 'Unused component')
        self.widget = panel.show_panel()
        self.widget.resize(380, 650)
        settle()

    def tearDown(self):
        self.activation_prefs.SetBool('SuppressAssemblyActivationNotice', self.saved_activation_notice)
        self.widget.close()
        settle()
        Gui.Selection.clearSelection()
        for name in set(App.listDocuments()) - self.before:
            App.closeDocument(name)
        settle()

    def rows(self, index):
        return [(item, item.data(0, panel._ROLE)) for item in self.widget._maps[index].values()]

    def occurrence(self, path):
        key = tuple(panel.identity(o) for o in path)
        if not any(row.path == key and not row.anchor for _, row in self.rows(1)):
            self.widget.activate_assembly(path[0].LinkedObject, path=(path[0],))
            settle()
        return next(item for item, row in self.rows(1) if row.path == key)

    def model(self, definition):
        return next(item for item, row in self.rows(0) if row.ref == panel.identity(definition) and row.kind == 'model')

    def click(self, tree_index, item, double=False, modifier=QtCore.Qt.NoModifier):
        self.widget.tabs.setCurrentIndex(tree_index)
        tree = self.widget.trees[tree_index]
        tree.scrollToItem(item)
        settle()
        point = tree.visualItemRect(item).center()
        QtTest.QTest.mouseClick(tree.viewport(), QtCore.Qt.LeftButton, modifier, point)
        if double:
            QtTest.QTest.mouseDClick(tree.viewport(), QtCore.Qt.LeftButton, modifier, point)
        settle()

    def test_projection_ownership_and_history_without_body_rows(self):
        self.widget.activate_assembly(self.parent)
        before = [(o.Name, o.ID) for o in self.doc.Objects]
        undo = self.doc.UndoCount
        self.assertEqual([self.widget.tabs.tabText(i) for i in range(3)], ['Parts', 'Assembly', 'History'])
        self.assertEqual(self.widget.trees[1].topLevelItemCount(), 1)
        self.assertFalse(self.widget.trees[1].topLevelItem(0).icon(0).isNull())
        self.assertEqual(len([r for _, r in self.rows(0) if r.kind == 'model']), 3)
        self.assertEqual(len([r for _, r in self.rows(1) if r.kind == 'occurrence']), 1)
        history = [panel.lookup(r.ref) for _, r in self.rows(2) if r.kind == 'history']
        self.assertEqual(history, [next(o for o in self.child.Origin.OriginFeatures if o.TypeId == 'App::Point'), *[o for o in self.child.Origin.OriginFeatures
                                                     if o.TypeId in ('App::Line', 'App::Plane')],
                                   self.sketch, self.pad])
        self.assertNotIn('PartDesign::Body', [o.TypeId for o in history])
        # A repeated refresh must not recreate rows, geometry or transactions.
        row = self.occurrence((self.second, self.nested))
        self.widget.refresh()
        self.assertIs(self.occurrence((self.second, self.nested)), row)
        self.assertEqual([(o.Name, o.ID) for o in self.doc.Objects], before)
        self.assertEqual(self.doc.UndoCount, undo)

    def test_mouse_selection_double_click_edit_and_model_occurrence_memory(self):
        initial = editing.context_path(self.doc)
        first_child = self.occurrence((self.first, self.nested))
        self.click(1, first_child)
        self.assertEqual(editing.context_path(self.doc), initial)
        selected = Gui.Selection.getSelectionEx(self.doc.Name, 0)
        self.assertTrue(selected, f'{self.widget.message.text()} selectedRows={len(self.widget.trees[1].selectedItems())} rect={self.widget.trees[1].visualItemRect(first_child)} visible={self.widget.trees[1].isVisible()} selection={Gui.Selection.getSelectionEx()}')
        self.assertEqual(tuple(selected[0].SubElementNames), (hierarchy.subname((self.first, self.nested)),))
        # An observer update between clicks retains the same row and intended target.
        self.parent.Label = 'Renamed parent'
        settle()
        self.assertIs(first_child, self.occurrence((self.first, self.nested)))
        self.click(1, first_child, double=True)
        self.assertEqual(self.widget.tabs.currentIndex(), 2)
        self.assertEqual(editing.context_path(self.doc), (self.child, (self.first, self.nested)))
        for item, row in self.rows(1):
            if row.kind == 'occurrence' and row.ref == panel.identity(self.child):
                self.assertTrue(item.font(0).bold())
                self.assertTrue(item.data(0, panel._ACTIVE))
        self.assertTrue(self.model(self.child).font(0).bold())
        self.assertTrue(first_child.data(0, panel._EDITED))
        self.click(1, self.occurrence((self.second, self.nested)), double=True)
        self.click(1, self.occurrence((self.first,)), double=True)
        self.click(0, self.model(self.child), double=True)
        self.assertEqual(self.widget.tabs.currentIndex(), 2)
        self.assertEqual(editing.context_path(self.doc)[1], (self.second, self.nested))
        assembly_item = self.widget.trees[1].topLevelItem(0)
        self.click(1, assembly_item)
        self.assertEqual(editing.context_path(self.doc)[0], self.child)
        # File-root editing remains an internal compatibility operation, not a tree row.
        editing.edit_file(self.doc); settle()
        with self.assertRaises(ValueError): editing.context_path(self.doc)
        self.assertEqual(len(self.rows(2)), 4)
        before = len(self.doc.Objects)
        self.widget.edit_row(self.model(self.unused).data(0, panel._ROLE))
        self.assertEqual(editing.context_path(self.doc), (self.unused, ()))
        self.assertEqual(len(self.doc.Objects), before)

    def test_refresh_reconnects_to_the_document_area_after_qt_deletes_it(self):
        from shiboken6 import delete

        stale = QtWidgets.QMdiArea()
        self.widget._mdi.subWindowActivated.disconnect(self.widget.schedule)
        self.widget._mdi = stale
        delete(stale)
        self.widget.refresh()
        self.assertIs(self.widget._mdi, Gui.getMainWindow().centralWidget())
        self.assertFalse(self.widget._recovery)

    def test_tab_guard_stale_rows_and_per_view_context(self):
        old_row = self.occurrence((self.second, self.nested)).data(0, panel._ROLE)
        old_view = Gui.activeDocument().activeView()
        first_subwindow = Gui.getMainWindow().findChild(QtWidgets.QMdiArea).activeSubWindow()
        Gui.activeDocument().createView('Gui::View3DInventor')
        editing.edit((self.first, self.nested)); settle()
        self.widget.edit_row(self.model(self.parent).data(0, panel._ROLE))
        self.widget.edit_row(self.model(self.child).data(0, panel._ROLE))
        self.assertEqual(editing.context_path(self.doc)[1], (self.first, self.nested))
        Gui.getMainWindow().findChild(QtWidgets.QMdiArea).setActiveSubWindow(first_subwindow)
        settle()
        self.assertEqual(Gui.activeDocument().activeView(), old_view)
        self.assertEqual(editing.context_path(self.doc)[1], (self.second, self.nested))
        # Finish native delayed SyncView selection before the independent tab guard check.
        QtTest.QTest.qWait(350)
        other = document.new_document('OtherPanelFile')
        with self.assertRaises(ValueError): self.widget.edit_row(old_row)
        settle()
        self.assertEqual(self.widget._binding[0], other)
        App.setActiveDocument(self.doc.Name); settle()
        with document.transaction(self.doc, 'Remove occurrence'):
            self.doc.removeObject(self.second.Name)
        settle()
        with self.assertRaises(ValueError): self.widget.edit_row(old_row)
        self.doc.undo(); self.doc.recompute(); settle()
        restored = self.doc.getObject(old_row.path[0][2])
        self.assertIsNotNone(restored)
        self.assertEqual(len([r for _, r in self.rows(1) if r.kind == 'occurrence']), 1)

    def test_nested_import_labels_and_external_edit_remain_in_assembly(self):
        document.save_document(self.doc, self.output / 'Assembly.cadprt')
        source = document.new_document('Hardware')
        source_root = document.validate(source)
        source_root.Definitions[0].Label = self.child.Label
        document.save_document(source, self.output / 'Hardware.cadprt')
        leaf = document.new_document('Fasteners')
        document.save_document(leaf, self.output / 'Fasteners.cadprt')
        external.import_file(source, leaf)
        document.save_document(source)
        external.import_file(self.doc, source)
        link = hierarchy.add_instance(self.root, source_root.Definitions[0])
        App.setActiveDocument(self.doc.Name); settle()
        labels = [r.label for _, r in self.rows(0)]
        self.assertIn('Shared child (Hardware)', labels)
        self.assertIn('Part001 (Fasteners)', labels)
        self.assertIn('Hardware', labels)
        self.assertIn('Fasteners', labels)
        self.click(0, self.model(source_root.Definitions[0]), double=True)
        self.assertEqual(App.ActiveDocument, self.doc)
        self.assertEqual(editing.context_path(self.doc), (source_root.Definitions[0], (link,)))
        sketch = editing.new_sketch(self.doc); settle()
        self.assertEqual(sketch.Document, source)
        definition = source_root.Definitions[0]
        self.assertEqual([panel.lookup(r.ref) for _, r in self.rows(2) if r.kind == 'history'],
                         [next(o for o in definition.Origin.OriginFeatures if o.TypeId == 'App::Point'), *[o for o in definition.Origin.OriginFeatures
                                              if o.TypeId in ('App::Line', 'App::Plane')], sketch])

    def test_file_origin_visibility_persistence_and_no_display_model_mutation(self):
        editing.edit_file(self.doc); settle()
        origin = self.root.Origin
        origin.Visibility = False; settle()
        plane_item = next(item for item, row in self.rows(2) if panel.lookup(row.ref).TypeId == 'App::Plane')
        plane = panel.lookup(plane_item.data(0, panel._ROLE).ref)
        plane.Visibility = False; settle()
        plane_item.setCheckState(0, QtCore.Qt.Checked); settle()
        self.assertTrue(plane.Visibility)
        self.assertTrue(origin.Visibility)
        self.doc.undo(); self.doc.recompute(); settle()
        self.assertFalse(origin.Visibility)
        self.doc.redo(); self.doc.recompute(); settle()
        self.assertTrue(origin.Visibility)
        path = document.save_document(self.doc, self.output / 'Panel.cadprt')
        ids = {o.Name: o.ID for o in self.doc.Objects}
        self.widget.close(); App.closeDocument(self.doc.Name)
        self.doc = document.open_document(path)
        self.widget = panel.show_panel(); settle()
        self.assertEqual({o.Name: o.ID for o in self.doc.Objects}, ids)
        self.assertEqual(self.widget.trees[1].topLevelItemCount(), 0)
        self.assertEqual(len(self.rows(2)), 4)

    def test_event_coalescing_idle_and_observer_cleanup(self):
        before = self.widget.refresh_count
        for i in range(20): self.child.Label = 'Child ' + str(i)
        settle()
        self.assertLessEqual(self.widget.refresh_count - before, 2)
        self.assertEqual(self.model(self.child).text(0), 'Child 19')
        before = self.widget.refresh_count
        QtTest.QTest.qWait(350)
        self.assertEqual(self.widget.refresh_count, before)
        callbacks = len(editing._context_observers)
        managed = getattr(self.widget, '_ui_mode_managed', False)
        # Managed docks hide on close; actual destruction must release observers.
        self.widget.dispose(); self.widget.close(); settle()
        self.assertEqual(len(editing._context_observers), callbacks - 1)
        before = self.widget.refresh_count
        self.child.Label = 'After close'; self.doc.recompute(); settle()
        self.assertEqual(self.widget.refresh_count, before)
        self.widget = panel.show_panel(); settle()
        self.widget._ui_mode_managed = managed
        self.assertEqual(len(editing._context_observers), callbacks)


class TestHistoryVisibility(unittest.TestCase):
    setUp = TestComponentPanel.setUp
    tearDown = TestComponentPanel.tearDown
    rows = TestComponentPanel.rows
    model = TestComponentPanel.model
    occurrence = TestComponentPanel.occurrence
    click = TestComponentPanel.click

    def item(self, obj):
        return next(item for item, row in self.rows(2) if row.ref == panel.identity(obj))

    def eye(self, obj):
        self.widget.tabs.setCurrentIndex(2)
        tree = self.widget.trees[2]
        item = self.item(obj)
        tree.scrollToItem(item); settle()
        point = tree.visualItemRect(item).center()
        point.setX(tree.columnViewportPosition(1) + tree.columnWidth(1) // 2)
        QtTest.QTest.mouseClick(tree.viewport(), QtCore.Qt.LeftButton, QtCore.Qt.NoModifier, point)
        settle()

    def test_origin_group_and_left_margin_survive_resize_and_collapse(self):
        from freecad_plus import part_identity
        self.widget.edit_row(self.model(self.unused).data(0, panel._ROLE))
        settle()
        tree = self.widget.trees[2]
        self.assertEqual(self.widget.tabs.currentIndex(), 2)
        self.assertEqual(tree.topLevelItemCount(), 2)
        self.assertEqual(tree.topLevelItem(0).text(tree.FEATURE_NAME), part_identity.number(self.unused))
        self.assertEqual(tree.topLevelItem(0).text(panel.HistoryTree.NICKNAME), part_identity.name(self.unused))
        origin = tree.topLevelItem(1)
        self.assertEqual(origin.text(0), 'Coordinate System')
        self.assertEqual([origin.child(i).text(0) for i in range(origin.childCount())],
                         ['Origin', 'Axes', 'Planes'])
        self.assertEqual([origin.child(1).child(i).text(0) for i in range(3)], ['X Axis', 'Y Axis', 'Z Axis'])
        self.assertEqual([origin.child(2).child(i).text(0) for i in range(3)], ['XY Plane', 'XZ Plane', 'YZ Plane'])
        point = panel.lookup(origin.child(0).data(0, panel._ROLE).ref)
        self.assertEqual(point.TypeId, 'App::Point')
        self.assertEqual(point.Placement.Base, App.Vector())
        for width in (240, 450):
            self.widget.resize(width, 650); settle()
            self.assertEqual(tree.columnViewportPosition(1), 0)
            self.assertEqual(tree.header().visualIndex(1), 0)
            for item, row in self.rows(2):
                self.assertEqual(item.icon(1).isNull(), row.kind == 'history_component')
        origin.setExpanded(False); settle()
        self.assertEqual(tree.columnViewportPosition(1), 0)
        origin.setExpanded(True); settle()
        self.assertEqual(origin.childCount(), 3)

    def group_eye(self, label):
        self.widget.tabs.setCurrentIndex(2)
        tree = self.widget.trees[2]
        item = next(i for i, r in self.rows(2) if r.kind == 'history_group' and r.label == label)
        tree.scrollToItem(item); settle()
        point = tree.visualItemRect(item).center()
        point.setX(tree.columnViewportPosition(1) + tree.columnWidth(1) // 2)
        QtTest.QTest.mouseClick(tree.viewport(), QtCore.Qt.LeftButton, QtCore.Qt.NoModifier, point)
        settle()

    def test_group_and_individual_eyes_atomic_undo_and_mixed_state(self):
        origin = self.child.Origin
        planes = [o for o in origin.OriginFeatures if o.TypeId == 'App::Plane']
        others = [o for o in origin.OriginFeatures if o not in planes]
        self.assertTrue(all(not o.Visibility for o in planes))
        self.group_eye('Planes')
        self.assertTrue(all(o.Visibility for o in planes))
        ids = {o.Name:o.ID for o in self.doc.Objects}
        Gui.Selection.clearSelection(); Gui.Selection.addSelection(self.pad); settle()
        selected = Gui.Selection.getSelection()
        undo = self.doc.UndoCount
        self.group_eye('Planes')
        self.assertEqual(self.doc.UndoCount, undo + 1)
        self.assertTrue(all(not o.Visibility for o in planes))
        self.assertTrue(all(panel.history_visible(self.child, o) for o in others))
        self.assertEqual(Gui.Selection.getSelection(), selected)
        self.doc.undo(); settle(); self.assertTrue(all(o.Visibility for o in planes))
        self.doc.redo(); settle(); self.assertTrue(all(not o.Visibility for o in planes))
        self.eye(planes[0])
        self.assertTrue(planes[0].Visibility)
        self.assertTrue(all(not o.Visibility for o in planes[1:]))
        group = next(r for _, r in self.rows(2) if r.kind == 'history_group' and r.label == 'Planes')
        self.assertEqual(group.visible, 'mixed')
        self.group_eye('Planes'); self.assertTrue(all(o.Visibility for o in planes))
        self.group_eye('Axes'); self.assertTrue(all(not o.Visibility for o in others if o.TypeId == 'App::Line'))
        point = next(o for o in others if o.TypeId == 'App::Point')
        self.eye(point); self.assertFalse(point.Visibility)
        self.group_eye('Coordinate System')
        self.assertTrue(origin.Visibility and all(o.Visibility for o in origin.OriginFeatures))
        self.group_eye('Coordinate System')
        self.assertFalse(origin.Visibility)
        self.assertTrue(all(not o.Visibility for o in origin.OriginFeatures))
        self.eye(planes[0])
        self.assertTrue(panel.history_visible(self.child, planes[0]))
        self.assertTrue(all(not o.Visibility for o in origin.OriginFeatures if o != planes[0]))
        self.assertEqual({o.Name:o.ID for o in self.doc.Objects}, ids)

    def test_defaults_creation_only_and_reopen_preserves_hidden_groups(self):
        for owner in (self.parent, self.child, self.unused):
            self.assertTrue(owner.Origin.Visibility)
            self.assertTrue(all(o.Visibility == (o.TypeId != "App::Plane") for o in owner.Origin.OriginFeatures))
        self.group_eye('Planes'); self.group_eye('Axes')
        saved = {o.Name:bool(o.Visibility) for o in self.child.Origin.OriginFeatures}
        child_name = self.child.Name
        path = document.save_document(self.doc, self.output / 'Visibility.cadprt')
        self.widget.close(); App.closeDocument(self.doc.Name)
        self.doc = document.open_document(path)
        owner = self.doc.getObject(child_name)
        self.assertEqual({o.Name:bool(o.Visibility) for o in owner.Origin.OriginFeatures}, saved)
        self.widget = panel.show_panel()
        created = hierarchy.create_definition(self.doc, 'Visible new frame')
        self.assertTrue(created.Origin.Visibility and all(o.Visibility == (o.TypeId != "App::Plane") for o in created.Origin.OriginFeatures))
        self.assertEqual({o.Name:bool(o.Visibility) for o in owner.Origin.OriginFeatures}, saved)
        empty = App.newDocument('EmptyCoordinateDocument')
        fresh = hierarchy.new_part()
        self.assertTrue(fresh.Origin.Visibility and all(o.Visibility == (o.TypeId != "App::Plane") for o in fresh.Origin.OriginFeatures))

    def test_group_eyes_during_sketch_placement_and_native_drawing(self):
        from freecad_plus import sketch_task
        task = sketch_task.show()
        try:
            self.group_eye('Planes')
            self.assertTrue(all(not o.Visibility for o in self.child.Origin.OriginFeatures if o.TypeId == 'App::Plane'))
            self.assertTrue(all(o.Visibility for o in self.child.Origin.OriginFeatures if o.TypeId != 'App::Plane'))
        finally:
            task.reject()
        self.assertTrue(all(not o.Visibility for o in self.child.Origin.OriginFeatures if o.TypeId == 'App::Plane'))
        Gui.activeDocument().setEdit(self.sketch.Name); settle()
        try:
            self.group_eye('Planes')
            self.assertTrue(all(o.Visibility for o in self.child.Origin.OriginFeatures if o.TypeId == 'App::Plane'))
            self.assertIsNotNone(Gui.activeDocument().getInEdit())
        finally:
            Gui.activeDocument().resetEdit(); settle()

    def test_eye_and_keyboard_preserve_selection_geometry_and_undo(self):
        body = self.pad.getParentGeoFeatureGroup()
        body.Visibility = True; self.pad.Visibility = True; self.sketch.Visibility = False
        self.widget.refresh()
        Gui.Selection.clearSelection(); Gui.Selection.addSelection(self.pad)
        settle()
        selected = Gui.Selection.getSelection()
        ids = {obj.Name: obj.ID for obj in self.doc.Objects}
        volume = self.pad.Shape.Volume
        before = self.doc.UndoCount
        self.eye(self.sketch)
        self.assertTrue(self.sketch.Visibility)
        self.assertEqual(self.item(self.sketch).toolTip(1), 'Hide ' + self.sketch.Label)
        self.assertEqual(Gui.Selection.getSelection(), selected)
        self.assertIsNone(Gui.getDocument(self.doc.Name).getInEdit())
        self.assertEqual(self.doc.UndoCount, before + 1)
        self.doc.undo(); settle(); self.assertFalse(self.sketch.Visibility)
        self.doc.redo(); settle(); self.assertTrue(self.sketch.Visibility)
        tree = self.widget.trees[2]
        tree.setCurrentItem(self.item(self.sketch), 0)
        QtTest.QTest.keyClick(tree, QtCore.Qt.Key_Space); settle()
        self.assertFalse(self.sketch.Visibility)
        self.assertEqual({obj.Name: obj.ID for obj in self.doc.Objects}, ids)
        self.assertAlmostEqual(self.pad.Shape.Volume, volume)

    def test_hidden_origin_and_body_reveal_in_single_transaction(self):
        origin = self.child.Origin
        plane = next(obj for obj in origin.OriginFeatures if obj.Role == 'XY_Plane')
        axis = next(obj for obj in origin.OriginFeatures if obj.Role == 'X_Axis')
        origin.Visibility = False; plane.Visibility = False; settle()
        self.eye(plane)
        self.assertTrue(origin.Visibility)
        self.assertTrue(panel.history_visible(self.child, plane))
        self.doc.undo(); settle()
        self.assertFalse(origin.Visibility); self.assertFalse(plane.Visibility)
        self.doc.redo(); settle()
        self.assertTrue(panel.history_visible(self.child, plane))
        # One plane is shown, so the mixed group first shows every member.
        self.eye(origin)
        self.assertTrue(all(o.Visibility for o in origin.OriginFeatures))
        self.eye(origin); self.assertFalse(origin.Visibility)
        self.eye(axis); self.assertTrue(panel.history_visible(self.child, axis))
        body = self.pad.getParentGeoFeatureGroup()
        body.Visibility = False; self.pad.Visibility = False; settle()
        self.eye(self.pad)
        self.assertTrue(body.Visibility); self.assertTrue(self.pad.Visibility)
        self.doc.undo(); settle()
        self.assertFalse(body.Visibility); self.assertFalse(self.pad.Visibility)

    def test_stale_context_pending_transaction_and_task_guards(self):
        row = self.item(self.pad).data(0, panel._ROLE)
        editing.edit((self.first, self.nested)); settle()
        before = (self.doc.UndoCount, self.pad.Visibility)
        with self.assertRaises(ValueError): self.widget.toggle_history_visibility(row)
        self.assertEqual((self.doc.UndoCount, self.pad.Visibility), before)
        current = self.item(self.pad).data(0, panel._ROLE)
        self.doc.openTransaction('Caller transaction')
        self.child.Label = 'Pending caller edit'
        try:
            with self.assertRaises(ValueError): self.widget.toggle_history_visibility(current)
            self.assertTrue(self.doc.HasPendingTransaction)
        finally: self.doc.abortTransaction()
        editing.edit_feature(self.doc, self.pad); settle()
        try:
            transaction = App.getActiveTransaction()
            # The native edit feature stays masked. Only other scene items toggle.
            shown = self.pad.Visibility
            self.widget.toggle_history_visibility(current)
            self.assertEqual(self.pad.Visibility, shown)
            axis = next(o for o in self.child.Origin.OriginFeatures if o.Role == 'X_Axis')
            old = axis.Visibility
            self.widget.toggle_history_visibility(self.item(axis).data(0, panel._ROLE))
            self.assertNotEqual(axis.Visibility, old)
            self.assertEqual(App.getActiveTransaction(), transaction)
            self.assertTrue(Gui.Control.activeDialog())
        finally:
            from TestFeatureCenteredModeling import TestFeatureCenteredCommands
            TestFeatureCenteredCommands.task_button(self, QtWidgets.QDialogButtonBox.Cancel)

    def test_external_visibility_is_source_owned_and_persists(self):
        import json
        document.save_document(self.doc, self.output / 'Assembly.cadprt')
        source = document.new_document('HistorySource')
        definition = document.validate(source).Definitions[0]
        document.save_document(source, self.output / 'Source.cadprt')
        external.import_file(self.doc, source)
        App.setActiveDocument(self.doc.Name)
        editing.edit_unused(self.doc, definition); settle()
        origin = definition.Origin
        axis = next(obj for obj in origin.OriginFeatures if obj.Role == 'Z_Axis')
        origin.Visibility = False; axis.Visibility = False; settle()
        before_names = self.doc.UndoNames
        assembly_ids = {obj.Name: obj.ID for obj in self.doc.Objects}
        assembly_visibility = {obj.Name: obj.Visibility for obj in self.doc.Objects}
        self.eye(axis)
        self.assertTrue(panel.history_visible(definition, axis))
        # FreeCAD may add an Undo forwarding marker in the active assembly.
        self.assertEqual(self.doc.UndoNames[1:], before_names)
        self.assertEqual(self.doc.UndoNames[0], '-> ' + source.UndoNames[0])
        self.assertEqual({obj.Name: obj.ID for obj in self.doc.Objects}, assembly_ids)
        self.assertEqual({obj.Name: obj.Visibility for obj in self.doc.Objects}, assembly_visibility)
        source.undo(); settle(); self.assertFalse(origin.Visibility)
        source.redo(); settle(); self.assertTrue(panel.history_visible(definition, axis))
        planes = [o for o in origin.OriginFeatures if o.TypeId == 'App::Plane']
        self.group_eye('Planes')
        self.assertTrue(all(o.Visibility for o in planes))
        before = source.UndoCount
        self.group_eye('Planes')
        self.assertEqual(source.UndoCount, before + 1)
        self.assertTrue(all(not o.Visibility for o in planes))
        source.undo(); settle(); self.assertTrue(all(o.Visibility for o in planes))
        source.redo(); settle(); self.assertTrue(all(not o.Visibility for o in planes))
        self.assertEqual({obj.Name: obj.Visibility for obj in self.doc.Objects}, assembly_visibility)
        document.save_document(source); document.save_document(self.doc)
        (self.output / 'expected.json').write_text(json.dumps({
            'source_ids': {obj.Name: obj.ID for obj in source.Objects},
            'definition': definition.Name, 'axis': axis.Name}))


def verify_history_fresh_process(output):
    import json
    folder = Path(output) / 'test_external_visibility_is_source_owned_and_persists'
    expected = json.loads((folder / 'expected.json').read_text())
    doc = document.open_document(folder / 'Assembly.cadprt')
    source = next(owner for owner in App.listDocuments().values() if owner != doc)
    assert {obj.Name: obj.ID for obj in source.Objects} == expected['source_ids']
    definition = source.getObject(expected['definition'])
    axis = source.getObject(expected['axis'])
    assert panel.history_visible(definition, axis)
    assert all(not o.Visibility for o in definition.Origin.OriginFeatures if o.TypeId == 'App::Plane')
    App.setActiveDocument(doc.Name); editing.edit_unused(doc, definition)
    widget = panel.show_panel(); settle()
    origin = widget.trees[2].topLevelItem(1)
    assert origin.text(0) == 'Coordinate System' and origin.childCount() == 3
    item = next(item for item in widget._maps[2].values() if item.data(0, panel._ROLE).ref == panel.identity(axis))
    assert item.toolTip(1) == 'Hide Z Axis'
    App.closeDocument(doc.Name); App.closeDocument(source.Name)


class TestTaskDockDefault(unittest.TestCase):
    """Run in an isolated profile; restart persistence is checked separately."""
    def setUp(self):
        if 'PLUS_TEST_DIR' not in os.environ:
            self.skipTest('Use an isolated native profile')
        from freecad_plus import ui_modes
        self.modes = ui_modes
        self.window = Gui.getMainWindow()
        self.tasks = self.window.findChild(QtWidgets.QDockWidget, 'Tasks')
        self.workspace = App.ParamGet('User parameter:BaseApp/Preferences/FreeCADPlus/Workspace')

    def test_startup_is_docked_right(self):
        self.assertIsNotNone(self.tasks)
        self.assertTrue(self.workspace.GetBool('TasksDockedRight', False))
        self.assertIs(self.tasks.parentWidget(), self.window)
        self.assertFalse(self.tasks.isFloating())
        self.assertTrue(self.tasks.isVisible())
        self.assertEqual(self.window.dockWidgetArea(self.tasks), QtCore.Qt.RightDockWidgetArea)
        for side in ('Left', 'Right', 'Top', 'Bottom'):
            group = App.ParamGet('User parameter:BaseApp/MainWindow/DockWindows/Overlay' + side)
            self.assertNotIn('Tasks', group.GetString('Widgets').split(','))

    def test_later_layout_choices_are_not_reset(self):
        self.assertTrue(self.workspace.GetBool('TasksDockedRight', False))
        original = Gui.activeWorkbench().name()
        try:
            self.window.addDockWidget(QtCore.Qt.LeftDockWidgetArea, self.tasks)
            self.window.resizeDocks([self.tasks], [360], QtCore.Qt.Horizontal)
            QtTest.QTest.qWait(350)
            self.modes.apply_modes(); settle()
            self.assertEqual(self.window.dockWidgetArea(self.tasks), QtCore.Qt.LeftDockWidgetArea)
            self.tasks.setFloating(True)
            self.tasks.resize(380, 460)
            self.tasks.hide()
            self.modes.apply_modes(); settle()
            self.assertTrue(self.tasks.isFloating())
            self.assertTrue(self.tasks.isHidden())
            self.assertEqual(self.tasks.size(), QtCore.QSize(380, 460))
            self.tasks.show()
            Gui.activateWorkbench('PartWorkbench'); settle()
            Gui.activateWorkbench(original); settle()
            self.assertTrue(self.tasks.isFloating())
        finally:
            self.tasks.setFloating(False)
            self.window.addDockWidget(QtCore.Qt.RightDockWidgetArea, self.tasks)
            self.tasks.show()
            self.window.resizeDocks([self.tasks], [320], QtCore.Qt.Horizontal)
            Gui.activateWorkbench(original)


class TestUIModes(unittest.TestCase):
    """Normal startup, real preference dialogs, mixed modes and shared native tasks."""
    def setUp(self):
        if 'PLUS_TEST_DIR' not in os.environ:
            self.skipTest('Use an isolated profile and PLUS_TEST_DIR for UI-mode acceptance')
        from freecad_plus import ui_modes
        self.modes=ui_modes
        self.prefs=App.ParamGet('User parameter:BaseApp/Preferences/General')
        self.window=Gui.getMainWindow()
        self.before=set(App.listDocuments())
        self.output=Path(os.environ['PLUS_TEST_DIR'])

    def tearDown(self):
        for name in set(App.listDocuments())-self.before:
            gui=Gui.getDocument(name)
            if gui.getInEdit():gui.resetEdit()
            if App.getActiveTransaction():App.closeActiveTransaction(True)
            App.closeDocument(name)
        settle()

    def choose_modes(self,values):
        for key,value in zip(self.modes.KEYS,values):self.prefs.SetInt(key,value)
        self.modes.apply_modes();settle()

    def check_model(self,plus):
        self.assertEqual(panel._panel.isVisible(),plus)
        dock=self.window.findChild(QtWidgets.QDockWidget,'Model')
        self.assertIsNotNone(dock)
        trees=[w for w in dock.findChildren(QtWidgets.QWidget) if w.metaObject().className()=='Gui::TreePanel']
        self.assertTrue(trees)
        self.assertEqual(trees[0].isHidden(),plus)
        self.assertEqual(dock.windowTitle(),'Properties' if plus else 'Model')
        self.assertTrue(dock.findChild(QtWidgets.QTreeView,'propertyEditorData'))

    def preferences(self,callback):
        errors=[];completed=[];attempts=[0]
        def interact():
            dialogs=[w for w in QtWidgets.QApplication.topLevelWidgets() if isinstance(w,QtWidgets.QDialog)]
            dlg=next((w for w in dialogs if 'DlgPreferencesImp' in w.metaObject().className() and w.isVisible()),None)
            attempts[0]+=1
            if dlg is None and attempts[0]<100:
                QtCore.QTimer.singleShot(50,interact)
                return
            try:
                self.assertIsNotNone(dlg)
                boxes=[dlg.findChild(QtWidgets.QComboBox,key) for key in self.modes.KEYS]
                self.assertTrue(all(boxes))
                callback(dlg,boxes);completed.append(True)
            except BaseException as error:errors.append(error)
            finally:
                if dlg is not None:dlg.reject()
                else:
                    for visible in dialogs:
                        if visible.isVisible():visible.reject()
        QtCore.QTimer.singleShot(250,interact)
        Gui.showPreferences('General',0);QtTest.QTest.qWait(400)
        if errors:raise errors[0]
        self.assertTrue(completed)

    def test_01_default_startup_and_preferences_cancel(self):
        self.assertEqual(self.modes.modes(),('Plus','Plus','Plus'))
        self.check_model(True)
        self.assertTrue(panel._panel.toggleViewAction().isVisible())
        def check(dlg,boxes):
            group=dlg.findChild(QtWidgets.QGroupBox,'GroupBox3')
            self.assertEqual(group.title(),'Application')
            for row,box in enumerate(boxes):
                self.assertEqual(box.currentText(),'Plus UI Mode')
                self.assertEqual([box.itemText(i) for i in range(box.count())],['Plus UI Mode','Classic UI Mode'])
                self.assertEqual(group.layout().getItemPosition(group.layout().indexOf(box))[:2],(row,1))
                box.setCurrentIndex(1)
            group.grab().save(str(self.output/'preferences.png'))
        self.preferences(check)
        self.assertEqual(self.modes.modes(),('Plus','Plus','Plus'))
        self.check_model(True)

    def test_02_mixed_modes_preserve_backend_and_menu(self):
        import itertools
        doc=document.new_document('MixedModes');root=document.validate(doc)
        sketch=editing.new_sketch(doc);sketch.addGeometry(Part.Circle(App.Vector(),App.Vector(0,0,1),2),False)
        feature=editing.pad(doc,sketch,5);doc.recompute()
        ids={o.Name:o.ID for o in doc.Objects};undo=doc.UndoCount
        owner,path=editing.context_path(doc)
        Gui.activateWorkbench('PartDesignWorkbench');settle()
        def toolbar_actions():
            return {bar.objectName():tuple(a.objectName() for a in bar.actions())
                    for bar in self.window.findChildren(QtWidgets.QToolBar)
                    # Plus split-button controls are presentation-specific and
                    # intentionally disappear in Classic mode. Native actions persist.
                    if not bar.objectName().startswith('PlusControl_')}
        actions=toolbar_actions()
        for values in itertools.product((0,1),repeat=3):
            self.choose_modes(values);self.check_model(values[0]==0)
            self.assertEqual({o.Name:o.ID for o in doc.Objects},ids);self.assertEqual(doc.UndoCount,undo)
            self.assertEqual(editing.context_path(doc),(owner,path))
            self.assertEqual(toolbar_actions(),actions);self.assertTrue(feature.Shape.isValid())
            self.assertAlmostEqual(feature.Shape.Volume,20*3.141592653589793)
            document.validate(doc)
        self.choose_modes((0,1,0))
        panel._panel.close();settle();self.assertFalse(panel._panel._closed)
        self.assertFalse(panel._panel.isVisible())
        panel._panel.toggleViewAction().trigger();settle();self.check_model(True)
        Gui.activateWorkbench('PartWorkbench');settle();self.check_model(True)
        self.assertTrue(panel._panel.toggleViewAction().isVisible())

    def test_03_native_pad_pocket_survive_presentation_changes(self):
        import json,math
        from TestComponentModeling import accept_task,messages
        from freecad_plus import geometry,display
        doc=document.new_document('SharedExtrude');root=document.validate(doc);owner=root.Definitions[0]
        Gui.activateWorkbench('PartDesignWorkbench');self.choose_modes((1,1,1))
        sketch=editing.new_sketch(doc);sketch.addGeometry(Part.Circle(App.Vector(),App.Vector(0,0,1),2),False)
        doc.recompute();Gui.Selection.clearSelection();Gui.Selection.addSelection(sketch)
        with messages() as errors:Gui.runCommand('PartDesign_Pad');settle()
        self.assertFalse(errors,errors)
        pad=Gui.getDocument(doc.Name).getInEdit().Object
        length=next(w for w in self.window.findChildren(QtWidgets.QWidget) if w.objectName()=='lengthEdit' and w.isVisible())
        self.assertTrue(length.setProperty('rawValue',5.0));settle()
        task=Gui.Control.activeDialog();transaction=App.getActiveTransaction()
        self.choose_modes((0,0,0))
        self.assertEqual(Gui.Control.activeDialog(),task);self.assertEqual(App.getActiveTransaction(),transaction)
        self.assertEqual(Gui.getDocument(doc.Name).getInEdit().Object,pad)
        accept_task();doc.recompute();self.assertAlmostEqual(pad.Shape.Volume,20*math.pi)
        profile=editing.new_sketch(doc);profile.Placement.Base=App.Vector(0,0,5)
        profile.addGeometry(Part.Circle(App.Vector(),App.Vector(0,0,1),0.5),False)
        doc.recompute();Gui.Selection.clearSelection();Gui.Selection.addSelection(profile)
        with messages() as errors:Gui.runCommand('PartDesign_Pocket');settle()
        self.assertFalse(errors,errors)
        pocket=Gui.getDocument(doc.Name).getInEdit().Object
        length=next(w for w in self.window.findChildren(QtWidgets.QWidget) if w.objectName()=='lengthEdit' and w.isVisible())
        self.assertTrue(length.setProperty('rawValue',2.0));settle()
        self.choose_modes((1,0,1));self.assertEqual(Gui.getDocument(doc.Name).getInEdit().Object,pocket)
        accept_task();doc.recompute();self.assertTrue(pocket.Shape.isValid())
        self.assertAlmostEqual(pocket.Shape.Volume,19.5*math.pi)
        name=pocket.Name;doc.undo();doc.recompute();self.assertIsNone(doc.getObject(name))
        doc.redo();doc.recompute();pocket=doc.getObject(name)
        self.assertAlmostEqual(pocket.Shape.Volume,19.5*math.pi)
        source=hierarchy.create_definition(doc,'Reference')
        foreign=source.newObject('Part::Box','Foreign');link=hierarchy.add_instance(owner,source)
        display.set_state(owner,link,part_type='Reference');doc.recompute()
        for mode in (0,1):
            self.choose_modes((mode,mode,mode))
            with self.assertRaises(ValueError):geometry.require_modeling_inputs(profile,[(foreign,'')])
        name=pocket.Name;document.validate(doc)
        document.save_document(doc,self.output/'UIModes.cadprt')
        (self.output/'expected.json').write_text(json.dumps({'ids':{o.Name:o.ID for o in doc.Objects},
            'pad':pad.Name,'pocket':name,'profile':profile.Name,'volume':pocket.Shape.Volume}))

    def test_04_preferences_apply_and_persist(self):
        self.choose_modes((0,0,0))
        def apply(dlg,boxes):
            for box,value in zip(boxes,(1,0,1)):box.setCurrentIndex(value)
            buttons=dlg.findChild(QtWidgets.QDialogButtonBox)
            buttons.button(QtWidgets.QDialogButtonBox.Apply).click();settle()
            self.assertEqual(self.modes.modes(),('Classic','Plus','Classic'));self.check_model(False)
        self.preferences(apply)
        self.preferences(lambda dlg,boxes:self.assertEqual([b.currentIndex() for b in boxes],[1,0,1]))
        App.saveParameter()


    def test_05_independent_native_tree_layout(self):
        groups={name:App.ParamGet('User parameter:BaseApp/Preferences/DockWindows/'+name)
                for name in ('ComboView','TreeView','PropertyView')}
        old={name:group.GetBool('Enabled',name=='ComboView') for name,group in groups.items()}
        try:
            for name,group in groups.items():group.SetBool('Enabled',name!='ComboView')
            QtTest.QTest.qWait(1200)
            self.choose_modes((0,0,0))
            tree=self.window.findChild(QtWidgets.QDockWidget,'Tree view')
            self.assertIsNotNone(tree);self.assertTrue(tree.isHidden())
            self.assertFalse(tree.toggleViewAction().isVisible())
            self.choose_modes((1,0,0));self.assertFalse(tree.isHidden())
            self.assertTrue(tree.toggleViewAction().isVisible())
            properties=self.window.findChild(QtWidgets.QDockWidget,'Property view')
            self.assertIsNotNone(properties);self.assertFalse(properties.isHidden())
            self.choose_modes((0,0,0));self.assertTrue(tree.isHidden())
        finally:
            for name,group in groups.items():group.SetBool('Enabled',old[name])
            QtTest.QTest.qWait(1200)
            self.choose_modes((1,0,1));App.saveParameter()


def verify_ui_modes_reopen(output):
    import json,math
    from freecad_plus import ui_modes
    assert ui_modes.modes()==('Classic','Plus','Classic')
    assert panel._panel is not None and not panel._panel.isVisible()
    expected=json.loads((Path(output)/'expected.json').read_text())
    doc=document.open_document(Path(output)/'UIModes.cadprt')
    try:
        assert {o.Name:o.ID for o in doc.Objects}==expected['ids']
        pocket=doc.getObject(expected['pocket']);assert abs(pocket.Shape.Volume-expected['volume'])<1e-7
        pocket.Length=3;doc.recompute();document.validate(doc)
        assert pocket.Shape.isValid() and abs(pocket.Shape.Volume-19.25*math.pi)<1e-7
    finally:App.closeDocument(doc.Name)


class TestNativeComponentCreation(unittest.TestCase):
    """Drive the ordinary command entry points, not only backend fixtures."""
    def setUp(self):
        if 'PLUS_TEST_DIR' not in os.environ:
            self.skipTest('Set PLUS_TEST_DIR to an isolated validation directory')
        from freecad_plus import ui_modes
        self.modes = ui_modes
        self.before = set(App.listDocuments())
        self.prefs = App.ParamGet('User parameter:BaseApp/Preferences/General')
        self.old = self.prefs.GetInt('ModelPanelUIMode', 0)
        self.output = Path(os.environ['PLUS_TEST_DIR'])

    def tearDown(self):
        Gui.Selection.clearSelection()
        for name in set(App.listDocuments()) - self.before:
            App.closeDocument(name)
        self.prefs.SetInt('ModelPanelUIMode', self.old)
        self.modes.apply_modes()
        settle()

    def model_names(self):
        return {item.data(0, panel._ROLE).ref for item in panel._panel._maps[0].values()
                if item.data(0, panel._ROLE).kind == 'model'}

    def test_start_card_creates_shared_component(self):
        start_prefs = App.ParamGet('User parameter:BaseApp/Preferences/Mod/Start')
        old_close = start_prefs.GetBool('closeStart', False)
        old_first = start_prefs.GetBool('FirstStart2024', True)
        old_workbench = Gui.activeWorkbench().name()
        sentinel = App.newDocument('StartupExisting')
        box = sentinel.addObject('Part::Box', 'ExistingBox')
        sentinel.recompute()
        existing = {o.Name: o.ID for o in sentinel.Objects}
        try:
            start_prefs.SetBool('FirstStart2024', False)
            for mode in (0, 1):
                self.prefs.SetInt('ModelPanelUIMode', mode)
                self.modes.apply_modes()
                start_prefs.SetBool('closeStart', bool(mode))
                Gui.runCommand('Start_Start'); settle()
                start = Gui.getMainWindow().findChild(QtWidgets.QWidget, 'StartView')
                self.assertIsNotNone(start)
                # Existing first-run views may already have selected the welcome page.
                start.findChild(QtWidgets.QStackedWidget).setCurrentIndex(1)
                row = start.findChild(QtWidgets.QWidget, 'CreateNewRow')
                cards = row.findChildren(QtWidgets.QPushButton)
                self.assertEqual(len(cards), 5)
                translate = lambda text: QtCore.QCoreApplication.translate('StartGui::StartView', text)
                labels = [[label.text() for label in card.findChildren(QtWidgets.QLabel)]
                          for card in cards]
                expected = ['New Component', '2D Draft', 'BIM/Architecture', 'Empty File', 'Open File']
                for texts, heading in zip(labels, expected):
                    self.assertIn(translate(heading), texts)
                self.assertTrue(any(not label.pixmap().isNull()
                                    for label in cards[0].findChildren(QtWidgets.QLabel)))
                settle()
                self.assertTrue(cards[0].isVisible())
                if mode == 0:
                    self.assertGreater(row.width(), 300)
                    self.assertTrue(row.grab().save(str(self.output / 'startup-cards.png')))
                before = set(App.listDocuments())
                QtTest.QTest.mouseClick(cards[0], QtCore.Qt.LeftButton); settle()
                self.assertEqual(len(set(App.listDocuments()) - before), 1)
                doc = App.ActiveDocument
                root = document.validate(doc)
                self.assertEqual(len(root.Definitions), 1)
                self.assertEqual(len(root.Group), 1)
                self.assertEqual(root.Group[0].LinkedObject, root.Definitions[0])
                self.assertEqual(editing.context(doc)[0], root.Definitions[0])
                self.assertFalse(any(o.isDerivedFrom('PartDesign::Body') for o in doc.Objects))
                self.assertEqual(Gui.activeWorkbench().name(), 'PartDesignWorkbench')
                self.assertEqual({o.Name: o.ID for o in sentinel.Objects}, existing)
                self.assertAlmostEqual(box.Shape.Volume, 1000)
                if mode == 0:
                    # A single component can contain both its own geometry and children.
                    parent = root.Definitions[0]
                    parent.newObject('Part::Box', 'OwnGeometry')
                    child = hierarchy.create_definition(doc, 'Child')
                    hierarchy.add_instance(parent, child)
                    doc.recompute()
                    document.save_document(doc, self.output / 'StartupComponent.cadprt')
                App.closeDocument(doc.Name); settle()
        finally:
            start_prefs.SetBool('closeStart', old_close)
            start_prefs.SetBool('FirstStart2024', old_first)
            Gui.activateWorkbench(old_workbench)

    def test_new_file_and_part_both_presentations(self):
        import json
        for mode in (0, 1):
            self.prefs.SetInt('ModelPanelUIMode', mode)
            self.modes.apply_modes()
            Gui.runCommand('Std_New'); settle()
            doc = App.ActiveDocument
            root = document.validate(doc)
            self.assertEqual([d.Label for d in root.Definitions], ['Part001'])
            self.assertEqual(len(root.Group), 1)
            self.assertEqual(root.Group[0].LinkedObject, root.Definitions[0])
            self.assertEqual(editing.context(doc)[0], root.Definitions[0])
            self.assertEqual(panel._panel.tabs.currentIndex(), 2)
            self.assertFalse(Gui.Selection.getSelection('*'))
            existing = {o.Name: o.ID for o in doc.Objects}
            placed = tuple(o.Name for o in root.Group)
            undo = doc.UndoCount
            Gui.runCommand('Std_Part'); settle()
            document.validate(doc)
            self.assertEqual([d.Label for d in root.Definitions], ['Part001', 'Part002'])
            created = root.Definitions[-1]
            name = created.Name
            self.assertIn(panel.identity(created), self.model_names())
            self.assertEqual(tuple(o.Name for o in root.Group), placed)
            self.assertEqual(sum(o.TypeId == 'App::Link' for o in doc.Objects), 1)
            self.assertFalse(any(item.data(0, panel._ROLE).kind == 'unused'
                                  for item in panel._panel._maps[1].values()))
            self.assertEqual(panel._panel.trees[1].topLevelItem(0).data(0, panel._ROLE).ref,
                             panel.identity(root.Definitions[0]))
            self.assertEqual(editing.context(doc)[0], created)
            self.assertEqual(panel._panel.tabs.currentIndex(), 2)
            self.assertFalse(Gui.Selection.getSelection('*'))
            self.assertEqual({n: doc.getObject(n).ID for n in existing}, existing)
            self.assertEqual(doc.UndoCount, undo + 1)
            doc.undo(); settle()
            self.assertIsNone(doc.getObject(name)); self.assertEqual(len(self.model_names()), 1)
            doc.redo(); settle()
            self.assertIn(panel.identity(doc.getObject(name)), self.model_names())
            self.assertEqual(tuple(o.Name for o in root.Group), placed)
            Gui.runCommand('Std_Part'); settle()
            self.assertEqual([d.Label for d in root.Definitions], ['Part001', 'Part002', 'Part003'])
            if mode == 0:
                document.save_document(doc, self.output/'CreatedModels.cadprt')
                (self.output/'creation_expected.json').write_text(json.dumps({
                    'ids': {o.Name:o.ID for o in doc.Objects}, 'definitions':[d.Name for d in root.Definitions],
                    'instances':list(placed)}), encoding='utf-8')
            App.closeDocument(doc.Name); settle()

    def test_external_definition_owns_new_part(self):
        source = document.new_document('CreationSource')
        document.save_document(source, self.output/'CreationSource.cadprt')
        doc = document.new_document('CreationAssembly')
        document.save_document(doc, self.output/'CreationAssembly.cadprt')
        external.import_file(doc, source)
        imported = document.validate(source).Definitions[0]
        editing.edit_unused(doc, imported); settle()
        root = document.validate(doc)
        domestic = tuple(d.Name for d in root.Definitions)
        source_root = document.validate(source)
        links = tuple(o.Name for o in source_root.Group)
        undo = source.UndoCount
        Gui.runCommand('Std_Part'); settle()
        self.assertEqual(tuple(d.Name for d in root.Definitions), domestic)
        self.assertEqual(len(source_root.Definitions), 2)
        self.assertEqual(source.UndoCount, undo + 1)
        created = source_root.Definitions[-1]
        self.assertIn(panel.identity(created), self.model_names())
        self.assertEqual(tuple(o.Name for o in source_root.Group), links)
        self.assertEqual(editing.context(doc)[0], created)
        self.assertEqual(panel._panel.tabs.currentIndex(), 2)
        self.assertFalse(Gui.Selection.getSelection('*'))
        source.undo(); settle()
        self.assertEqual(len(source_root.Definitions), 1)
        document.validate(doc)

    def test_empty_document_and_existing_legacy(self):
        doc = App.newDocument('EmptyNative'); doc.UndoMode = 1
        Gui.runCommand('Std_Part'); settle()
        root = document.validate(doc)
        self.assertEqual([d.Label for d in root.Definitions], ['Part001'])
        self.assertEqual(list(root.Group), [])
        self.assertEqual(len(self.model_names()), 1)
        self.assertEqual(editing.context(doc)[0], root.Definitions[0])
        self.assertEqual(panel._panel.tabs.currentIndex(), 2)
        self.assertFalse(Gui.Selection.getSelection('*'))
        self.assertEqual(list(root.Group), [])
        doc.undo(); settle(); self.assertEqual(list(doc.Objects), [])
        doc.redo(); settle(); self.assertEqual(len(document.validate(doc).Definitions), 1)
        legacy = App.newDocument('ExistingLegacy')
        box = legacy.addObject('Part::Box', 'Box'); legacy.recompute()
        old_id = box.ID
        Gui.runCommand('Std_Part'); settle()
        self.assertFalse(any('PlusFormat' in o.PropertiesList for o in legacy.Objects))
        self.assertEqual(legacy.getObject('Box').ID, old_id)
        self.assertTrue(any(o.TypeId == 'App::Part' for o in legacy.Objects))


def verify_native_creation_reopen(output):
    import json
    output = Path(output)
    expected = json.loads((output/'creation_expected.json').read_text(encoding='utf-8'))
    doc = document.open_document(output/'CreatedModels.cadprt')
    try:
        root = document.validate(doc)
        assert {o.Name:o.ID for o in doc.Objects} == expected['ids']
        assert [d.Name for d in root.Definitions] == expected['definitions']
        assert [o.Name for o in root.Group] == expected['instances']
        editing.edit_file(doc); settle()
        assert len([item for item in panel._panel._maps[0].values()
                    if item.data(0,panel._ROLE).kind == 'model']) == 3
        assert panel._panel.trees[1].topLevelItem(0).childCount() == 1
    finally:
        App.closeDocument(doc.Name)
