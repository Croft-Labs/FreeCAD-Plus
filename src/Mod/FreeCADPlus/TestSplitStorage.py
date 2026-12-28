# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native split storage tests. Require an isolated PLUS_TEST_DIR and GUI profile."""

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import UUID, uuid4

import FreeCAD as App
from freecad_plus import (
    document, external, file_actions, file_contract, file_recovery, hierarchy,
    instance_remove, panel,
)
from TestExternalDefinitions import digest, rewrite_archive


def links(part):
    return [child for child in part.Group if child.TypeId == "App::Link"]


def change_string(path, name, value):
    def edit(xml):
        field = xml.find(f".//Property[@name='{name}']/String")
        field.set("value", value)
    rewrite_archive(path, edit)


class TestSplitStorage(unittest.TestCase):
    def setUp(self):
        if not os.environ.get("PLUS_TEST_DIR"):
            self.skipTest("Set PLUS_TEST_DIR to an isolated validation directory")
        self.before = set(App.listDocuments())
        self.out = Path(tempfile.mkdtemp(dir=os.environ["PLUS_TEST_DIR"]))
        self.addCleanup(self.close_files)

    def close_files(self):
        for name in reversed(list(App.listDocuments())):
            if name not in self.before and name in App.listDocuments():
                App.closeDocument(name)

    def part(self, name, *, split=True, folder=None):
        doc = document.new_document(name, split=split)
        path = (folder or self.out) / (name + ".cadprt")
        root = document.validate(doc)
        if not split:
            root.Definitions[0].Label = name
        document.save_document(doc, path)
        return root.Definitions[0]

    def assembly(self):
        pin = self.part("M5")
        frame = self.part("Frame")
        hierarchy.add_child(frame, pin)
        hierarchy.add_instance(frame, pin, App.Placement(App.Vector(25, 0, 0), App.Rotation()))
        document.save_document(frame.Document)
        return frame, pin

    def test_identity_and_label_survive_reopen(self):
        pin = self.part("Pin")
        doc = pin.Document
        root = document.validate(doc)
        uid, part_id = str(doc.Uid), pin.PlusPartId
        self.assertEqual(UUID(part_id).version, 4)
        self.assertIn("ReadOnly", pin.getPropertyStatus("PlusPartId"))
        self.assertEqual(root.PlusCollections, "[]")
        self.assertEqual(root.PlusSchema, file_contract.SPLIT_SCHEMA)
        hierarchy.rename_definition(pin, "Hinge pin")
        document.save_document(doc)
        self.close_files()
        reopened = document.open_document(self.out / "Pin.cadprt")
        saved = document.validate(reopened).Definitions[0]
        self.assertEqual((str(reopened.Uid), saved.PlusPartId, saved.Label), (uid, part_id, "Hinge pin"))

    def test_empty_activation_from_ancestor(self):
        from PySide6 import QtCore, QtTest, QtWidgets
        from freecad_plus import display, editing, excluded

        frame, pin = self.assembly()
        name = Path(frame.Document.FileName)
        for link in links(frame):
            display.set_state(frame, link, part_type='Empty')
        document.save_document(frame.Document)
        self.close_files()
        doc = document.open_document(name)
        root = document.validate(doc)
        frame = root.Definitions[0]
        first, second = links(frame)
        editing.edit((root.Group[0],))
        dock = panel.show_panel()
        self.addCleanup(dock.close)
        QtTest.QTest.qWait(180)
        dock.activate_assembly(frame, (root.Group[0],))
        dock.tabs.setCurrentIndex(1)
        dock.refresh()
        QtTest.QTest.qWait(200)
        route = (root.Group[0], second)
        refs = tuple(panel.identity(o) for o in route)
        row = next(item.data(0, panel._ROLE) for item in dock._maps[1].values()
                   if item.data(0, panel._ROLE).path == refs)
        initial = editing.context_path(doc)
        undo = doc.UndoCount
        responses = []

        def answer(accept):
            def click():
                box = QtWidgets.QApplication.activeModalWidget()
                if not isinstance(box, QtWidgets.QMessageBox):
                    return
                responses.append((box.windowTitle(), box.defaultButton() == box.button(QtWidgets.QMessageBox.Cancel)))
                if accept:
                    next(b for b in box.buttons() if box.buttonRole(b) == QtWidgets.QMessageBox.AcceptRole).click()
                else:
                    QtTest.QTest.keyClick(box, QtCore.Qt.Key_Escape)
            QtCore.QTimer.singleShot(100, click)
            dock.edit_row(row)
            QtTest.QTest.qWait(180)

        answer(False)
        self.assertEqual(responses, [('Empty component', True)])
        self.assertEqual(editing.context_path(doc), initial)
        self.assertEqual(doc.UndoCount, undo)
        self.assertTrue(excluded.placeholder(second.LinkedObject))
        self.assertEqual(set(App.listDocuments()) - self.before, {doc.Name})
        source = self.out / 'M5.cadprt'
        saved = source.read_bytes()
        try:
            change_string(source, 'PlusPartId', str(uuid4()))
            with self.assertRaisesRegex(ValueError, 'identity'):
                answer(True)
            self.assertEqual(editing.context_path(doc), initial)
            self.assertTrue(excluded.placeholder(second.LinkedObject))
            self.assertEqual(doc.UndoCount, undo)
            self.assertEqual(set(App.listDocuments()) - self.before, {doc.Name})
        finally:
            source.write_bytes(saved)
        answer(True)
        self.assertEqual(responses, [('Empty component', True)] * 3)
        self.assertEqual(display.state(second), ('Reference', True))
        self.assertEqual(display.state(first), ('Empty', True))
        self.assertTrue(excluded.placeholder(first.LinkedObject))
        self.assertFalse(excluded.placeholder(second.LinkedObject))
        self.assertEqual(editing.context_path(doc), (second.LinkedObject, route))
        with self.assertRaisesRegex(ValueError, 'Activate the parent'):
            display.set_state(frame, second, part_type='Empty')
        self.assertEqual(doc.UndoCount, undo + 1)
        editing.edit((root.Group[0],))
        doc.undo()
        doc.recompute()
        self.assertTrue(excluded.placeholder(second.LinkedObject))
        self.assertEqual(display.state(second)[0], 'Empty')

    def test_unloaded_occurrences_restore_individually(self):
        from freecad_plus import display, excluded
        frame, pin = self.assembly()
        parent = frame.Document
        path = Path(parent.FileName)
        first, second = links(frame)
        originals = [(link.PlusOccurrenceId, link.LinkPlacement) for link in links(frame)]
        display.set_state(frame, second, part_type="Empty")
        self.assertTrue(excluded.placeholder(second.LinkedObject))
        self.assertEqual(first.LinkedObject, pin)
        self.assertEqual(document.validate(parent).Imports, [pin.Document.File])
        rows = panel.projection(parent, assembly_root=frame, condensed=True)[1]
        self.assertEqual(rows[0].children[0].kind, "instance_group")
        self.assertEqual(len(rows[0].children[0].children), 2)
        display.set_state(frame, first, part_type="Empty")
        self.assertEqual(document.validate(parent).Imports, [])
        with self.assertRaisesRegex(ValueError, 'Circular'):
            hierarchy.add_child(pin, frame)
        document.save_document(parent)
        self.close_files()
        self.assertEqual(set(external.archive_graph(path)), {path})
        self.assertEqual(len(external.archive_graph(path, include_excluded=True)), 2)
        self.assertEqual(external.archive_graph(path, include_excluded=True)[path]['dependencies'],
                         {self.out / 'M5.cadprt'})
        parent = document.open_document(path)
        self.assertEqual(set(App.listDocuments()) - self.before, {parent.Name})
        frame = document.validate(parent).Definitions[0]
        first, second = links(frame)
        source = self.out / 'M5.cadprt'
        original = source.read_bytes()
        change_string(source, 'PlusPartId', str(uuid4()))
        with self.assertRaisesRegex(ValueError, 'identity'):
            display.set_state(frame, first, part_type="Reference")
        self.assertTrue(excluded.placeholder(first.LinkedObject))
        self.assertEqual(set(App.listDocuments()) - self.before, {parent.Name})
        source.write_bytes(original)
        display.set_state(frame, first, part_type="Reference")
        self.assertTrue(excluded.placeholder(second.LinkedObject))
        self.assertNotEqual(first.LinkedObject.Document, parent)
        self.assertEqual(display.resolved(first, direct=False), ("Reference", False))
        display.set_state(frame, second, part_type="Full Component")
        self.assertEqual(first.LinkedObject, second.LinkedObject)
        self.assertFalse(any(excluded.placeholder(obj) for obj in parent.Objects))
        for link, (occurrence, placement) in zip(links(frame), originals):
            self.assertEqual(link.PlusOccurrenceId, occurrence)
            self.assertTrue(link.LinkPlacement.isSame(placement, 1e-7))
        document.save_document(parent)

    def test_group_exclusion_and_restoration_in_assembly_panel(self):
        from PySide6 import QtTest, QtWidgets
        from freecad_plus import assembly_ui, display, editing, excluded, appearance_ui
        frame, pin = self.assembly()
        path = Path(frame.Document.FileName)
        self.close_files()
        doc = document.open_document(path)
        root = document.validate(doc)
        frame = root.Definitions[0]
        editing.edit((root.Group[0],))
        dock = panel.show_panel()
        QtTest.QTest.qWait(80)
        dock.activate_assembly(frame, (root.Group[0],))
        dock.tabs.setCurrentIndex(1)
        assembly_ui.state(dock)[None] = True

        def menu(index, category, kind=None):
            dock.tabs.setCurrentIndex(index)
            dock.refresh()
            QtTest.QTest.qWait(80)
            tree = dock.trees[index]
            item = next(item for item in dock._maps[index].values()
                        if item.data(0, panel._ROLE).kind == category
                        and (index or item.data(0, panel._ROLE).ref == panel.identity(frame)))
            tree.scrollToItem(item)
            observed = []

            def inspect(popup, point):
                submenu = next(m for m in popup.findChildren(QtWidgets.QMenu) if m.title() == "Part Type")
                self.assertTrue(submenu.toolTipsVisible(), submenu.toolTip())
                observed.append({a.text(): a.toolTip() for a in submenu.actions()})
                if kind:
                    next(a for a in submenu.actions() if a.text() == kind).trigger()

            with patch.object(QtWidgets.QMenu, "exec_", inspect):
                dock._menu(tree, tree.visualItemRect(item).center())
            self.assertEqual(observed, [appearance_ui.PART_TYPE_HINTS])
            if kind:
                self.assertEqual([display.state(link)[0] for link in links(frame)], [kind, kind])

        def check_definition_menu(popup, point):
            titles = [menu.title() for menu in popup.findChildren(QtWidgets.QMenu)]
            self.assertIn('Visibility', titles)
            self.assertNotIn('Part Type', titles)

        dock.tabs.setCurrentIndex(0)
        dock.refresh()
        QtTest.QTest.qWait(100)
        tree = dock.trees[0]
        item = next(i for i in dock._maps[0].values() if i.data(0,panel._ROLE).ref == panel.identity(frame))
        tree.scrollToItem(item)
        with patch.object(QtWidgets.QMenu, 'exec_', check_definition_menu):
            dock._menu(tree, tree.visualItemRect(item).center())
        menu(1, "instance_group", "Empty")
        self.assertEqual(set(App.listDocuments()) - self.before, {doc.Name})
        self.assertEqual(sum(excluded.placeholder(o) for o in doc.Objects), 1)
        menu(1, "instance_group", "Bodies Only")
        self.assertEqual(len(set(App.listDocuments()) - self.before), 2)
        self.assertEqual(len(document.validate(doc).Imports), 1)
        self.assertEqual(links(frame)[0].LinkedObject, links(frame)[1].LinkedObject)

    def test_excluding_last_occurrence_spares_an_independent_editor(self):
        from freecad_plus import display
        frame, pin = self.assembly()
        child = pin.Document
        name = child.Name
        with document.transaction(child, "Pending edit"):
            pin.newObject("Part::Box", "PendingBox").Length = 7
        for link in links(frame):
            display.set_state(frame, link, part_type="Empty")
        self.assertIs(App.listDocuments().get(name), child)
        self.assertEqual(child.PendingBox.Length.Value, 7)
        self.assertEqual(document.validate(frame.Document).Imports, [])
        self.assertFalse(frame.Document.OutList)

    def test_group_undo_mixed_and_individual_exclusion(self):
        from freecad_plus import display, excluded
        frame, _ = self.assembly()
        path = frame.Document.FileName
        self.close_files()
        doc = document.open_document(path)
        doc.UndoMode = 1
        owner = document.validate(doc).Definitions[0]
        first, second = links(owner)
        display.set_state(owner, first, part_type="Empty")
        display.set_state(owner, second, part_type="Empty")
        self.assertFalse(doc.OutList)
        doc.undo()
        document.validate(doc)
        self.assertTrue(excluded.placeholder(first.LinkedObject))
        self.assertNotEqual(second.LinkedObject.Document, doc)
        doc.undo()
        document.validate(doc)
        self.assertEqual(first.LinkedObject, second.LinkedObject)
        doc.redo()
        doc.redo()
        document.validate(doc)
        self.assertFalse(doc.OutList)
        if App.GuiUp:
            self.assertEqual(set(App.listDocuments()) - self.before, {doc.Name})

    @unittest.skipUnless(App.GuiUp,'Requires the native Clone task')
    def test_deep_pattern_occurrence_keeps_mapped_names(self):
        from PySide6 import QtTest
        from freecad_plus import clone_task,transforms,editing,derived_geometry as derived
        stock=self.part('Terminal')
        seed=stock.newObject('Part::Box','Seed')
        seed.Length=3
        stock.Document.recompute()
        editing.edit((stock.Document.File.Group[0],))
        feature=seed
        for step in (3,6,12,24):
            feature,=transforms.save(stock.Document,[(feature,'')],
                [dict(kind='Linear pattern',axis=0,count=2,value=float(step))],merge=True)
        sub=feature.getParentGeoFeatureGroup().Name+'.'
        file=document.save_document(stock.Document)
        self.close_files()
        stock=document.open_document(file).File.Definitions[0]
        frame=self.part('Circuit')
        doc=frame.Document
        link=hierarchy.add_child(frame,stock)
        link.LinkPlacement=App.Placement(App.Vector(5,8,1),App.Rotation(App.Vector(0,0,1),90))
        doc.recompute()
        editing.edit((doc.File.Group[0],))
        reference=link.getSubObject(sub,0)
        names=reference.ElementMap
        self.assertTrue(names)
        task=clone_task.show()
        try:
            task.refs.append((link,sub))
            task.fields()
            task.refresh()
            QtTest.QTest.qWait(200)
            self.assertIsNotNone(task.overlay)
        finally:task.reject()
        mapped=derived.linked_shape(link,sub)
        self.assertEqual(mapped.ElementMap,names)
        self.assertEqual(mapped.copy().ElementMapSize,reference.ElementMapSize)
        clone,=derived.save(doc,[(link,sub)])
        self.assertAlmostEqual(clone.Shape.Volume,4800.)
        self.assertAlmostEqual((clone.Shape.Solids[0].CenterOfMass-App.Vector(0,32,6)).Length,0,places=5)
        path=document.save_document(doc)
        self.close_files()
        doc=document.open_document(path)
        doc.Clone.touch()
        doc.recompute()
        self.assertFalse(doc.Clone.GeometryError)
        self.assertAlmostEqual((doc.Clone.Shape.Solids[0].CenterOfMass-App.Vector(0,32,6)).Length,0,places=5)

    @unittest.skipUnless(App.GuiUp,'Requires the native Clone browser')
    def test_material_regions_and_picker_after_exclusion(self):
        from PySide6 import QtCore,QtWidgets,QtTest
        from freecad_plus import clone_task,geometry_picker,physical_material as pm,display,derived_geometry,editing
        parts=[]
        for i in range(2):
            part=self.part('Stock'+str(i))
            body=part.newObject('Part::Box','Source')
            part.Document.recompute()
            pm.assign(part,[body],dict(family='Aluminum',grade='Test',density=2700.+100*i,natural=True))
            document.save_document(part.Document)
            parts.append(part)
        frame=self.part('Holder')
        doc=frame.Document
        a,b=[hierarchy.add_child(frame,p) for p in parts]
        b.LinkPlacement=App.Placement(App.Vector(10,0,0),App.Rotation())
        doc.recompute()
        editing.edit((doc.File.Group[0],))
        clone,=derived_geometry.save(doc,[(a,'Source.'),(b,'Source.')],unite=True)
        display.set_state(frame,a,part_type='Empty')
        QtTest.QTest.qWait(150)
        task=clone_task.show()
        rows=[]
        def inspect():
            d=QtWidgets.QApplication.activeModalWidget()
            if d:
                try:rows.append(d.findChild(QtWidgets.QTreeWidget).topLevelItemCount())
                finally:d.reject()
        try:
            QtCore.QTimer.singleShot(80,inspect)
            geometry_picker.choose(task)
            self.assertEqual(rows,[1])
        finally:task.reject()
        self.assertAlmostEqual(sum(r.grams for r in pm.contributions(frame,assembly=False)),5.5)
        display.set_state(frame,b,part_type='Empty')
        path=document.save_document(doc)
        self.close_files()
        doc=document.open_document(path)
        self.assertAlmostEqual(sum(r.grams for r in pm.contributions(doc.File.Definitions[0])),5.5)

    def test_united_clone_across_files_partial_exclusion_and_repair(self):
        from freecad_plus import derived_geometry as derived, editing, display, excluded
        left=self.part('Left')
        left.newObject('Part::Box','Base')
        left.Document.recompute()
        document.save_document(left.Document)
        right=self.part('Right')
        box=right.newObject('Part::Box','Stock')
        right.Document.recompute()
        document.save_document(right.Document)
        frame=self.part('Frame')
        doc=frame.Document
        a=hierarchy.add_child(frame,left)
        b=hierarchy.add_child(frame,right)
        b.LinkPlacement=App.Placement(App.Vector(10,0,0),App.Rotation())
        doc.recompute()
        editing.edit((doc.File.Group[0],))
        clone,=derived.save(doc,[(a,'Base.'),(b,'Stock.')],unite=True)
        self.assertAlmostEqual(clone.Shape.Volume,2000)
        box.Length=12
        box.Document.recompute()
        doc.recompute()
        self.assertAlmostEqual(clone.Shape.Volume,2200)
        document.save_document(right.Document)
        display.set_state(frame,b,part_type='Empty')
        self.assertTrue(excluded.frozen(clone))
        self.assertNotIn(right.Document,doc.OutList)
        self.assertEqual(clone.SourceObject,left.Document.Base)
        path=document.save_document(doc)
        App.closeDocument(doc.Name)
        with document.transaction(right.Document,'Replace a secondary source'):
            right.Document.removeObject(box.Name)
            right.newObject('Part::Box','Replacement').Length=6
        document.save_document(right.Document)
        self.close_files()
        doc=document.open_document(path)
        clone=doc.Clone
        frame=doc.File.Definitions[0]
        a,b=links(frame)
        self.assertTrue(excluded.frozen(clone))
        self.assertAlmostEqual(clone.Shape.Volume,2200)
        display.set_state(frame,b,part_type='Bodies Only')
        self.assertTrue(derived.needs_body_repair(clone))
        self.assertTrue(clone.GeometryError)
        self.assertAlmostEqual(clone.Shape.Volume,2200)
        editing.edit((doc.File.Group[0],))
        task=editing.edit_feature(doc,clone)
        try:
            self.assertFalse(task.form.unite.isEnabled())
            task.form.objects.topLevelItem(1).setSelected(True)
            task.remove_inputs()
            task.pick(b,'Replacement.')
            self.assertTrue(task.form.unite.isChecked())
            self.assertTrue(task.accept(),task.shared_panel.error)
            updated,=task.results
        finally:
            if not task.closed:
                task.reject()
        self.assertEqual(updated,clone)
        self.assertFalse(clone.GeometryError)
        self.assertAlmostEqual(clone.Shape.Volume,1600)
        document.save_document(doc)
        self.close_files()
        reopened=document.open_document(path)
        self.assertAlmostEqual(reopened.Clone.Shape.Volume,1600)
        self.assertFalse(reopened.Clone.GeometryError)

    def test_united_clone_exclude_reopen_restore_and_pattern(self):
        import json
        from freecad_plus import appearance, display, derived_geometry as derived, editing, transforms, excluded
        child = self.part("Connector")
        left = child.newObject('Part::Box', 'Housing')
        right = child.newObject('Part::Box', 'Contact')
        right.Placement.Base = App.Vector(10, 0, 0)
        right.Length = 5
        child.Document.recompute()
        left.ViewObject.ShapeAppearance = [App.Material(DiffuseColor=(0., 1., 0.), Transparency=.1)]
        right.ViewObject.ShapeAppearance = [App.Material(DiffuseColor=(1., 0., 0.), Transparency=.3)]
        source = document.save_document(child.Document)
        frame = self.part("Frame")
        doc = frame.Document
        link = hierarchy.add_child(frame, child)
        editing.edit((doc.File.Group[0],))
        refs = [(link, left.Name + '.'), (link, right.Name + '.')]
        clone, = derived.save(doc, refs, unite=True)
        self.assertEqual(derived.saved_refs(clone), refs)
        with document.transaction(doc, 'Pattern one united result'):
            body = frame.newObject('PartDesign::Body', 'PatternBody')
            pattern = body.newObject('PartDesign::FeaturePython', 'Transform')
            transforms.Transform(pattern)
            pattern.TransformKind = 'Linear pattern'
            pattern.TransformSteps = json.dumps([dict(kind='Linear pattern', axis=0, count=2, value=15, measure=0)])
            pattern.TransformSources = [(clone, '')]
            pattern.MergeResults = True
        def check(doc):
            clone = doc.Clone
            self.assertFalse(clone.GeometryError)
            self.assertEqual(len(clone.Shape.Solids), 1)
            self.assertAlmostEqual(clone.Shape.Volume, 1500)
            self.assertAlmostEqual(doc.Transform.Shape.Volume, 3000)
            self.assertEqual(sorted(round(m.Transparency, 2) for m in appearance.materials(clone)),
                             [.1] * 5 + [.3] * 5)
            document.validate(doc)
        check(doc)
        path = document.save_document(doc)
        self.close_files()
        doc = document.open_document(path)
        check(doc)
        frame = doc.File.Definitions[0]
        link, = links(frame)
        display.set_state(frame, link, part_type='Empty')
        self.assertTrue(excluded.frozen(doc.Clone))
        self.assertFalse(doc.OutList)
        document.save_document(doc)
        self.close_files()
        offline = source.rename(source.with_suffix('.offline'))
        doc = document.open_document(path)
        self.assertEqual(set(App.listDocuments()) - self.before, {doc.Name})
        doc.Clone.touch()
        doc.recompute()
        check(doc)
        offline.rename(source)
        frame = doc.File.Definitions[0]
        link, = links(frame)
        display.set_state(frame, link, part_type='Bodies Only')
        self.assertFalse(excluded.frozen(doc.Clone))
        check(doc)
        right = link.LinkedObject.Document.Contact
        right.Length = 7
        right.Document.recompute()
        doc.recompute()
        self.assertAlmostEqual(doc.Clone.Shape.Volume, 1700)
        self.assertAlmostEqual(doc.Transform.Shape.Volume, 3200)

    def test_frozen_clone_pattern_and_identity_checked_restore(self):
        from freecad_plus import display, derived_geometry as derived, transforms, excluded
        import json
        child = self.part("Stock")
        box = child.newObject('Part::Box', 'StockBox')
        box.Length = 12
        child.Document.recompute()
        source = document.save_document(child.Document)
        frame = self.part("Frame")
        doc = frame.Document
        hierarchy.add_child(frame, child)
        link, = links(frame)
        with document.transaction(doc, 'Promote and pattern'):
            body = frame.newObject('PartDesign::Body', 'Body')
            clone = body.newObject('PartDesign::FeaturePython', 'Clone')
            derived.Derived(clone, 'Clone', 'body')
            clone.Source = (link, [box.Name + '.'])
            clone.SourceObject = box
            doc.recompute()
            patterned = frame.newObject('PartDesign::Body', 'PatternBody')
            pattern = patterned.newObject('PartDesign::FeaturePython', 'Transform')
            transforms.Transform(pattern)
            pattern.TransformKind = 'Linear pattern'
            pattern.TransformSteps = json.dumps([dict(kind='Linear pattern', axis=0, count=2, value=12, measure=0)])
            pattern.TransformSources = [(clone, '')]
            pattern.MergeResults = True
        self.assertAlmostEqual(pattern.Shape.Volume, 2 * box.Shape.Volume)
        volume = box.Shape.Volume
        display.set_state(frame, link, part_type='Empty')
        self.assertTrue(excluded.frozen(clone))
        self.assertFalse(doc.OutList)
        path = document.save_document(doc)
        self.close_files()
        offline = source.rename(source.with_suffix('.offline'))
        doc = document.open_document(path)
        self.assertEqual(set(App.listDocuments()) - self.before, {doc.Name})
        frame = document.validate(doc).Definitions[0]
        link, = links(frame)
        clone, pattern = doc.Clone, doc.Transform
        clone.touch()
        doc.recompute()
        self.assertTrue(excluded.frozen(clone))
        self.assertAlmostEqual(clone.Shape.Volume, volume)
        self.assertAlmostEqual(pattern.Shape.Volume, 2 * volume)
        with document.transaction(doc, 'Change local pattern quantity'):
            pattern.TransformSteps = json.dumps([dict(kind='Linear pattern', axis=0, count=3, value=12, measure=0)])
        self.assertAlmostEqual(pattern.Shape.Volume, 3 * volume)
        self.assertFalse(doc.OutList)
        with self.assertRaises(external.MissingReference):
            display.set_state(frame, link, part_type='Bodies Only')
        self.assertTrue(excluded.frozen(clone))
        offline.rename(source)
        display.set_state(frame, link, part_type='Bodies Only')
        self.assertEqual(clone.SourceObject, link.LinkedObject.Document.StockBox)
        if App.GuiUp:
            doc.UndoMode = 1
            display.set_state(frame, link, part_type='Empty')
            self.assertEqual(set(App.listDocuments()) - self.before, {doc.Name})
            doc.undo()
            document.validate(doc)
            self.assertEqual(clone.SourceObject, link.LinkedObject.Document.StockBox)
            doc.redo()
            document.validate(doc)
            self.assertTrue(excluded.frozen(clone))
            self.assertEqual(set(App.listDocuments()) - self.before, {doc.Name})
            display.set_state(frame, link, part_type='Bodies Only')
        clone.SourceObject.Length = 15
        clone.SourceObject.Document.recompute()
        doc.recompute()
        self.assertAlmostEqual(clone.Shape.Volume, 1.25 * volume)
        self.assertAlmostEqual(pattern.Shape.Volume, 3.25 * volume)

    def _replace_promoted_source(self, unload):
        from freecad_plus import display, derived_geometry as derived, editing, transforms
        child = self.part("Stock")
        box = child.newObject("Part::Box", "Original")
        box.Length = 12
        child.Document.recompute()
        document.save_document(child.Document)
        owner = self.part("Parent")
        doc = owner.Document
        hierarchy.add_child(owner, child)
        link, = links(owner)
        editing.edit((doc.File.Group[0],))
        clone, = derived.save(doc, [(link, box.Name + ".")])
        step = dict(kind='Linear pattern', axis=0, count=2, value=12, measure=0)
        pattern, = transforms.save(doc, [(clone, '')], [step], True)
        self.assertAlmostEqual(pattern.Shape.Volume, 2400)
        ids = clone.ID, pattern.ID
        names = clone.Name, pattern.Name
        if unload:
            display.set_state(owner, link, part_type="Empty")
        path = document.save_document(doc)
        App.closeDocument(doc.Name)
        with document.transaction(child.Document, 'Replace promoted stock in the next revision'):
            child.Document.removeObject(box.Name)
            replacement = child.newObject("Part::Box", "Replacement")
            replacement.Length = 15
        document.save_document(child.Document)
        self.close_files()
        doc = document.open_document(path)
        owner = document.validate(doc).Definitions[0]
        link, = links(owner)
        if unload:
            display.set_state(owner, link, part_type="Bodies Only")
        clone, pattern = (doc.getObject(n) for n in names)
        self.assertTrue(clone.GeometryError)
        self.assertIsNone(clone.SourceObject)
        self.assertAlmostEqual(clone.Shape.Volume, 1200)
        self.assertAlmostEqual(pattern.Shape.Volume, 2400)
        editing.edit((doc.File.Group[0],))
        task = editing.edit_feature(doc, clone)
        try:
            task.pick(link, 'Replacement.')
            accepted = task.accept()
            self.assertTrue(accepted, task.form.status.text() if not accepted else '')
            result, = task.results
        finally:
            if not task.closed:
                task.reject()
        self.assertEqual(result, clone)
        self.assertEqual((clone.ID, pattern.ID), ids)
        self.assertFalse(clone.GeometryError)
        self.assertFalse(pattern.GeometryError)
        self.assertAlmostEqual(clone.Shape.Volume, 1500)
        self.assertAlmostEqual(pattern.Shape.Volume, 2700)
        document.save_document(doc)
        self.close_files()
        doc = document.open_document(path)
        clone, pattern = (doc.getObject(n) for n in names)
        self.assertEqual((clone.ID, pattern.ID), ids)
        self.assertEqual(clone.SourceObject.Name, 'Replacement')
        self.assertAlmostEqual(pattern.Shape.Volume, 2700)

    def test_repair_promoted_body_in_loaded_revision(self):
        self._replace_promoted_source(False)

    def test_repair_promoted_body_after_exclusion(self):
        self._replace_promoted_source(True)

    def test_remove_excluded_child_and_clones_without_loading_source(self):
        from freecad_plus import derived_geometry as derived, display, editing, transforms
        from freecad_plus.instance_remove_ui import RemoveDialog
        child = self.part("Piece")
        box = child.newObject("Part::Box", "Stock")
        child.Document.recompute()
        source = document.save_document(child.Document)
        original = digest(source)
        owner = self.part("Parent")
        doc = owner.Document
        hierarchy.add_child(owner, child)
        link, = links(owner)
        editing.edit((doc.File.Group[0],))
        clone, = derived.save(doc, [(link, box.Name + ".")])
        step = dict(kind='Linear pattern', axis=0, count=2, value=10, measure=0)
        row, = transforms.save(doc, [(clone, '')], [step], True)
        grid, = transforms.save(doc, [(row, '')], [dict(step, axis=1)], True)
        names = [obj.Name for obj in [clone, row, grid]]
        display.set_state(owner, link, part_type="Empty")
        path = document.save_document(doc)
        self.close_files()
        doc = document.open_document(path)
        doc.UndoMode = 1
        owner = doc.File.Definitions[0]
        editing.edit((doc.File.Group[0],))
        dock = panel.show_panel()
        dock.refresh()
        dock.activate_assembly(owner, (doc.File.Group[0],))
        dock.tabs.setCurrentIndex(1)
        dock.refresh()
        selected = next(item.data(0, panel._ROLE) for item in dock._maps[1].values()
                        if item.data(0, panel._ROLE).kind == 'occurrence')
        dialog = RemoveDialog(dock, selected)
        self.assertEqual(len(dialog.plan.clones), 1)
        self.assertEqual(len(dialog.plan.patterns), 2)
        self.assertFalse(dialog.plan.blocked)
        dialog.dependents.setChecked(True)
        dialog.accept()
        self.assertTrue(dialog.result(), dialog.status.text())
        dialog.deleteLater()
        self.assertFalse(owner.Group)
        self.assertFalse(any(doc.getObject(n) for n in names))
        self.assertEqual(set(App.listDocuments()) - self.before, {doc.Name})
        doc.undo()
        doc.recompute()
        document.validate(doc)
        self.assertAlmostEqual(doc.getObject(names[-1]).Shape.Volume, 4000)
        doc.redo()
        doc.recompute()
        document.validate(doc)
        self.assertFalse(owner.Group)
        self.assertEqual(set(App.listDocuments()) - self.before, {doc.Name})
        self.assertEqual(digest(source), original)
        document.save_document(doc)
        self.assertEqual(set(external.archive_graph(path, include_excluded=True)), {path})

    def test_split_file_rejects_additional_local_parts_and_catalog_only_imports(self):
        host, other = self.part("Host"), self.part("Other")
        before = len(host.Document.Objects), host.Document.UndoCount
        with self.assertRaisesRegex(ValueError, "separate"):
            hierarchy.create_definition(host.Document, "Extra")
        with self.assertRaisesRegex(ValueError, "Add Component"):
            external.import_file(host.Document, other.Document)
        self.assertEqual((len(host.Document.Objects), host.Document.UndoCount), before)
        self.assertEqual(document.validate(host.Document).Imports, [])

    def test_legacy_file_round_trip_and_split_parent_rejection(self):
        first = self.part("Legacy", split=False)
        extra = hierarchy.create_definition(first.Document, "Second")
        hierarchy.add_child(first, extra)
        path = document.save_document(first.Document)
        original = digest(path)
        self.close_files()
        legacy = document.open_document(path)
        root = document.validate(legacy)
        self.assertEqual(root.PlusSchema, 10)
        self.assertEqual(len(root.Definitions), 2)
        self.assertNotIn("PlusPartId", root.Definitions[0].PropertiesList)
        host = self.part("Host")
        with self.assertRaisesRegex(ValueError, "schema 11"):
            hierarchy.add_child(host, root.Definitions[0])
        self.assertEqual(digest(path), original)
        self.assertEqual(links(host), [])

    def test_explicit_child_creation_and_rollback(self):
        frame = self.part("Frame")
        path = self.out / "M5.cadprt"
        before = digest(frame.Document.FileName)
        original = hierarchy._place_instance

        def fail(owner, *args):
            if owner == frame:
                raise RuntimeError("injected placement failure")
            return original(owner, *args)

        with patch.object(hierarchy, "_place_instance", side_effect=fail):
            with self.assertRaisesRegex(RuntimeError, "injected"):
                file_actions.create_linked_file(frame.Document, path, owner=frame)
        self.assertFalse(path.exists())
        self.assertEqual(document.validate(frame.Document).Imports, [])
        child = file_actions.create_linked_file(frame.Document, path, owner=frame)
        self.assertEqual(document.validate(child).PlusSchema, 11)
        self.assertEqual(links(frame)[0].LinkedObject.Document, child)
        self.assertEqual(digest(frame.Document.FileName), before)
        fingerprint = digest(path)
        with self.assertRaisesRegex(ValueError, "existing files"):
            file_actions.create_linked_file(frame.Document, path, owner=frame)
        self.assertEqual(digest(path), fingerprint)
        document.save_document(frame.Document)
        self.close_files()
        host = document.open_document(self.out / "Frame.cadprt")
        self.assertEqual(links(document.validate(host).Definitions[0])[0].LinkedObject.Label, "M5")

    def test_nested_direct_reuse_and_independent_save(self):
        frame, pin = self.assembly()
        aircraft = self.part("Aircraft")
        hierarchy.add_children(aircraft, [frame, pin])
        root = document.validate(aircraft.Document)
        self.assertEqual(len(root.Imports), 2)
        host_path = document.save_document(aircraft.Document)
        frame_path = Path(frame.Document.FileName)
        before = digest(host_path), digest(frame_path)
        paths = [link.PlusOccurrenceId for link in links(frame)]
        self.assertEqual(len(set(paths)), 2)
        self.assertTrue(all(UUID(item).version == 4 for item in paths))
        with document.transaction(pin.Document, "Independent geometry"):
            pin.newObject("Part::Box", "Bolt").Length = 13
        external.save_definition(pin)
        self.assertEqual(before, (digest(host_path), digest(frame_path)))
        self.close_files()
        doc = document.open_document(host_path)
        outer, direct = links(document.validate(doc).Definitions[0])
        pins = links(outer.LinkedObject)
        self.assertEqual([link.PlusOccurrenceId for link in pins], paths)
        self.assertEqual([link.LinkPlacement.Base.x for link in pins], [0, 25])
        self.assertTrue(all(link.LinkedObject == direct.LinkedObject for link in pins))
        self.assertEqual(direct.LinkedObject.Document.Bolt.Length.Value, 13)

    def test_unavailable_and_damaged_collection_metadata_is_optional(self):
        frame, pin = self.assembly()
        root = document.validate(frame.Document)
        library = file_contract.Reference("Missing.cadcol", file_contract.CollectionIdentity(str(uuid4())))
        path = self.out / "Frame.cadprt"
        for text in (file_contract.encode_attachments([library]), "{damaged"):
            root.PlusCollections = text
            document.save_document(root.Document)
            self.close_files()
            root = document.validate(document.open_document(path))
            self.assertEqual(root.PlusCollections, text)
            self.assertEqual(len(links(root.Definitions[0])), 2)
            self.assertEqual(len(external.archive_graph(path)), 2)

    def test_missing_source_and_substitution_with_same_uid_fail_preflight(self):
        self.assembly()
        self.close_files()
        host = self.out / "Frame.cadprt"
        pin = self.out / "M5.cadprt"
        moved = pin.rename(self.out / "Moved.cadprt")
        with self.assertRaises(external.MissingReference):
            document.open_document(host)
        change_string(moved, "PlusPartId", str(uuid4()))
        with self.assertRaisesRegex(ValueError, "mismatched"):
            file_recovery.open_resolved(host, {pin: moved})
        moved.rename(pin)
        with self.assertRaisesRegex(ValueError, "mismatched"):
            document.open_document(host)
        self.assertEqual(set(App.listDocuments()), self.before)

    def test_changed_child_on_disk_blocks_native_and_service_save(self):
        frame, pin = self.assembly()
        path = frame.Document.FileName
        original = digest(path)
        change_string(pin.Document.FileName, "PlusPartId", str(uuid4()))
        with self.assertRaisesRegex(ValueError, "identity"):
            document.save_document(frame.Document)
        with self.assertRaisesRegex(RuntimeError, "identity"):
            frame.Document.save()
        self.assertEqual(digest(path), original)

    def test_duplicate_occurrences_and_broken_root_fail_before_restore(self):
        frame, pin = self.assembly()
        second_id = links(frame)[1].PlusOccurrenceId
        path = frame.Document.FileName
        self.close_files()
        change_string(path, "PlusOccurrenceId", second_id)
        with self.assertRaisesRegex(ValueError, "Duplicate occurrence"):
            document.open_document(path)

        def detach(xml):
            node = xml.find("./ObjectData/Object[@name='File']/Properties/Property[@name='Group']/LinkList")
            node.clear()
        rewrite_archive(path, detach)
        with self.assertRaisesRegex(ValueError, "display link"):
            document.open_document(path)
        self.assertEqual(set(App.listDocuments()), self.before)

    def test_disallow_overwrite_of_different_identity(self):
        first, second = self.part("First"), self.part("Second")
        path = first.Document.FileName
        before = digest(path)
        with self.assertRaisesRegex(ValueError, "identity"):
            document.save_document(second.Document, path)
        self.assertEqual(digest(path), before)

    def test_recovery_copy_in_another_folder_retains_physical_bindings(self):
        frame, pin = self.assembly()
        foreign = self.out / "backup"
        foreign.mkdir()
        path = foreign / "FrameCopy.cadprt"
        frame.Document.saveCopy(str(path))
        saved = frame.PlusPartId, pin.PlusPartId
        self.close_files()
        reopened = document.validate(document.open_document(path)).Definitions[0]
        self.assertEqual((reopened.PlusPartId, links(reopened)[0].LinkedObject.PlusPartId), saved)

    def test_last_placement_removal_prunes_only_its_source_and_supports_undo(self):
        from PySide6 import QtTest
        from freecad_plus import editing

        frame, pin = self.assembly()
        doc = frame.Document
        root = document.validate(doc)
        source_digest = digest(pin.Document.FileName)
        editing.edit((root.Group[0],))
        dock = panel.show_panel()
        QtTest.QTest.qWait(80)
        dock.activate_assembly(frame, (root.Group[0],))
        dock.tabs.setCurrentIndex(1)
        last = links(frame)[1].PlusOccurrenceId
        for remaining in (1, 0):
            dock.refresh()
            key = panel.identity(links(frame)[0])
            row = next(item.data(0, panel._ROLE) for item in dock._maps[1].values()
                       if item.data(0, panel._ROLE).kind == "occurrence"
                       and item.data(0, panel._ROLE).path[-1] == key)
            instance_remove.remove(dock, instance_remove.plan(dock, row))
            self.assertEqual(len(document.validate(doc).Imports), remaining)
        doc.undo()
        doc.recompute()
        self.assertEqual(len(document.validate(doc).Imports), 1)
        self.assertEqual(links(frame)[0].PlusOccurrenceId, last)
        doc.redo()
        doc.recompute()
        path = document.save_document(doc)
        self.assertEqual(len(external.archive_graph(path)), 1)
        self.assertEqual(digest(pin.Document.FileName), source_digest)

    def test_sibling_directory_and_verified_relocation(self):
        folder = self.out / "Hardware"
        folder.mkdir()
        pin = self.part("M5", folder=folder)
        frame = self.part("Frame")
        link = hierarchy.add_child(frame, pin)
        occurrence = link.PlusOccurrenceId
        path = document.save_document(frame.Document)
        self.close_files()
        original = folder / "M5.cadprt"
        moved = original.rename(self.out / "New name.cadprt")
        doc = file_recovery.open_resolved(path, {original: moved})
        part = document.validate(doc).Definitions[0]
        self.assertEqual(links(part)[0].PlusOccurrenceId, occurrence)
        document.save_document(doc)
        self.close_files()
        self.assertIn(moved.resolve(), external.archive_graph(path))
        self.assertEqual(document.validate(document.open_document(path)).PlusSchema, 11)

    def test_native_copy_cannot_publish_invalid_placement(self):
        frame, pin = self.assembly()
        before = digest(frame.Document.FileName)
        bad = self.out / "Invalid.cadprt"
        links(frame)[0].PlusTargetPartId = str(uuid4())
        with self.assertRaisesRegex(RuntimeError, "mismatched"):
            frame.Document.saveCopy(str(bad))
        self.assertFalse(bad.exists())
        self.assertEqual(digest(frame.Document.FileName), before)

    def test_cycle_is_rejected_before_changes(self):
        frame, pin = self.assembly()
        before = pin.Document.UndoCount
        with self.assertRaisesRegex(ValueError, "Circular"):
            hierarchy.add_child(pin, frame)
        self.assertEqual(pin.Document.UndoCount, before)
        self.assertEqual(document.validate(pin.Document).Imports, [])

    def test_direct_link_with_a_wrong_native_uid_cannot_be_saved(self):
        frame, pin = self.assembly()
        original = digest(frame.Document.FileName)
        rewrite_archive(pin.Document.FileName, lambda xml: xml.find(
            "./Properties/Property[@name='Uid']/Uuid").set("value", str(uuid4())))
        with self.assertRaisesRegex(ValueError, "identity"):
            document.save_document(frame.Document)
        self.assertEqual(digest(frame.Document.FileName), original)

    def test_failure_after_publication_does_not_remove_another_writers_file(self):
        host = self.part("Host")
        path = self.out / "NewPart.cadprt"

        def replace(*args):
            competing = self.out / "concurrent"
            competing.write_bytes(b"Concurrent file")
            competing.replace(path)
            raise RuntimeError("placement interrupted")

        with patch.object(hierarchy, "add_child", side_effect=replace):
            with self.assertRaisesRegex(RuntimeError, "interrupted"):
                file_actions.create_linked_file(host.Document, path, owner=host)
        self.assertEqual(path.read_bytes(), b"Concurrent file")
        self.assertEqual(document.validate(host.Document).Imports, [])

    def test_legacy_export_remains_self_contained(self):
        from freecad_plus import part_transfer_ops
        frame, pin = self.assembly()
        source_id = pin.PlusPartId
        path = self.out / "Portable.cadprt"
        part_transfer_ops.export_parts([frame], path)
        self.assertEqual(len(external.archive_graph(path)), 1)
        self.assertEqual(pin.PlusPartId, source_id)
        self.close_files()
        root = document.validate(document.open_document(path))
        self.assertEqual(root.PlusSchema, 10)
        self.assertEqual(len(root.Definitions), 2)
        self.assertEqual(root.Imports, [])
