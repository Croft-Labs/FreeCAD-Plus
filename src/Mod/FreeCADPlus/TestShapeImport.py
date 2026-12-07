# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native CAD import ownership, failure isolation and History recovery."""
import os
from pathlib import Path
import unittest
import time
from unittest.mock import patch
import FreeCAD as App
import FreeCADGui as Gui
import Part
import Import
from PySide6 import QtTest, QtCore, QtWidgets
from freecad_plus import document, editing, hierarchy, external, panel, shape_import


class TestShapeImport(unittest.TestCase):
    def setUp(self):
        if 'PLUS_TEST_DIR' not in os.environ: self.skipTest('Use an isolated validation profile')
        self.out = Path(os.environ['PLUS_TEST_DIR']) / self._testMethodName
        self.out.mkdir(exist_ok=True)
        self.before = set(App.listDocuments())
        self.doc = document.new_document('ImportDestination')
        self.root = document.validate(self.doc)
        self.part = self.root.Definitions[0]
        self.path = (self.root.Group[0],)
        editing.edit(self.path)
        self.file = self.out / 'bracket.step'
        fixture = App.newDocument('ExportFixture')
        obj = fixture.addObject('Part::Feature', 'Bracket')
        obj.Shape = Part.makeBox(2, 3, 4)
        obj.Placement.Base = App.Vector(7, 11, 13)
        obj.ViewObject.ShapeColor = (0.2, 0.6, 0.8)
        Import.export([obj], str(self.file), keepPlacement=True)
        App.closeDocument(fixture.Name); App.setActiveDocument(self.doc.Name)
        self.reader = getattr(Import.insert, '_native_reader', Import.insert)

    def tearDown(self):
        if App.getActiveTransaction(): App.closeActiveTransaction(True)
        Gui.Selection.clearSelection()
        for name in reversed(list(App.listDocuments())):
            if name not in self.before: App.closeDocument(name)
        QtTest.QTest.qWait(60)

    def snapshot(self):
        return tuple((o.Name, o.ID) for o in self.doc.Objects), self.doc.UndoCount

    def plan(self, reader=None):
        return shape_import.Plan(self.file, self.doc, reader or self.reader)

    def test_real_step_commit_undo_redo_and_save(self):
        before = self.snapshot()
        plan = self.plan()
        self.assertEqual(self.snapshot(), before)
        try: created = plan.commit()
        finally: plan.close()
        self.assertEqual(len(created), 1)
        definition = created[0].LinkedObject
        geometry = next(o for o in definition.Group if o.isDerivedFrom('Part::Feature'))
        self.assertAlmostEqual(geometry.Shape.Volume, 24)
        self.assertIn(geometry, document.history(self.doc, definition))
        self.assertEqual(self.doc.UndoCount, before[1] + 1)
        self.assertEqual(editing.context_path(self.doc), (self.part, self.path))
        document.validate(self.doc)
        self.doc.undo(); self.assertEqual(self.snapshot()[0], before[0]); document.validate(self.doc)
        self.doc.redo(); document.validate(self.doc)
        document.save_document(self.doc, self.out/'imported.cadprt')
        self.file.unlink()
        name = self.doc.Name; App.closeDocument(name)
        self.doc = document.open_document(self.out/'imported.cadprt')
        document.validate(self.doc)
        self.assertTrue(any(getattr(o, 'ImportSource', '') == 'bracket.step' for o in self.doc.Objects))

    def test_flat_geometry_placement_and_downstream(self):
        plan = self.plan()
        (self.out/'native-placement.txt').write_text('\n'.join(
            f'{o.Name}: placement={o.Placement}, shape={o.Shape.Placement}, bounds={o.Shape.BoundBox}'
            for o in plan.roots))
        try: imported = plan.commit(geometry=True)[0]
        finally: plan.close()
        self.assertIn(imported, self.part.Group)
        self.assertAlmostEqual(imported.Shape.BoundBox.XMin, 7)
        self.assertAlmostEqual(imported.Shape.BoundBox.YMin, 11)
        self.assertAlmostEqual(imported.Shape.BoundBox.ZMin, 13)
        self.assertAlmostEqual(imported.Shape.cut(Part.makeBox(1, 10, 10, App.Vector(7, 9, 10))).Volume, 12)
        self.assertTrue(imported.Shape.Faces[0].isValid())
        self.assertIn(imported, document.history(self.doc, self.part))

    def test_nested_and_repeated_shape_links(self):
        def reader(filename, name):
            doc = App.getDocument(name)
            assembly = doc.addObject('App::Part', 'Assembly')
            assembly.Placement.Base = App.Vector(10, 0, 0)
            shape = doc.addObject('Part::Feature', 'Sheet')
            shape.Shape = Part.makePlane(3, 4)
            shape.Placement.Base = App.Vector(0, 2, 0)
            shape.Visibility = False
            for x in (1, 5):
                link = doc.addObject('App::Link', 'Instance')
                link.setLink(shape); link.LinkTransform = True
                link.LinkPlacement.Base = App.Vector(x, 0, 0)
                assembly.addObject(link)
        plan = self.plan(reader)
        try: root_link = plan.commit()[0]
        finally: plan.close()
        assembly = root_link.LinkedObject
        self.assertEqual(len(assembly.Group), 2)
        self.assertEqual(assembly.Group[0].LinkedObject, assembly.Group[1].LinkedObject)
        self.assertAlmostEqual(assembly.Placement.Base.x, 10)
        self.assertAlmostEqual(assembly.Group[1].LinkPlacement.Base.x, 5)
        self.assertAlmostEqual(assembly.Group[0].LinkedObject.Placement.Base.y, 2)
        self.assertTrue(assembly.Group[0].LinkedObject.Group[0].Visibility)
        document.validate(self.doc)

    def test_file_context_and_linkgroup(self):
        editing.edit_file(self.doc)
        def reader(filename, name):
            doc = App.getDocument(name)
            shape = doc.addObject('Part::Feature', 'Surface'); shape.Shape = Part.makePlane(2, 2)
            group = doc.addObject('App::LinkGroup', 'Group'); group.ElementList = [shape]
        plan = self.plan(reader)
        try: created = plan.commit()
        finally: plan.close()
        self.assertIn(created[0], self.root.Group)
        self.assertFalse(any(o.TypeId == 'App::LinkGroup' for o in self.doc.Objects))
        document.validate(self.doc)

    def test_failure_abort_and_cancel_do_not_touch_target(self):
        before = self.snapshot(); docs = set(App.listDocuments())
        for error in (ValueError('reader failed'), App.Base.AbortIOException('cancel')):
            def reader(filename, name):
                App.getDocument(name).addObject('Part::Feature', 'Partial')
                raise error
            with self.assertRaises(type(error)): self.plan(reader)
            self.assertEqual(self.snapshot(), before)
            self.assertEqual(set(App.listDocuments()), docs)
        plan = self.plan(); plan.close()
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(set(App.listDocuments()), docs)

    def test_source_change_and_target_change_rejected(self):
        plan = self.plan()
        try:
            self.file.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'source file changed'): plan.commit()
        finally: plan.close()
        self.assertEqual(len(self.root.Definitions), 1)

    def test_unsupported_reader_result_rejected(self):
        before = self.snapshot()
        def reader(filename, name): App.getDocument(name).addObject('App::FeaturePython', 'Unknown')
        with self.assertRaisesRegex(ValueError, 'unsupported imported object'): self.plan(reader)
        self.assertEqual(self.snapshot(), before)

    def test_history_recovers_orphan_and_retry(self):
        with document.transaction(self.doc, 'Fixture shape'):
            valid = self.doc.addObject('Part::Feature', 'Existing'); valid.Shape = Part.makeBox(1, 1, 1)
            self.part.addObject(valid)
        orphan = self.doc.addObject('Part::Feature', 'Orphan'); orphan.Shape = Part.makePlane(2, 2)
        self.doc.recompute()
        widget = panel.show_panel(); widget.tabs.setCurrentIndex(2); widget.refresh()
        self.assertTrue(widget._recovery)
        self.assertTrue(all(t.topLevelItemCount() for t in widget.trees))
        labels = [item.text(0) for item in widget._maps[2].values()]
        self.assertIn('Existing', labels)
        self.assertTrue(any('outside part ownership' in label for label in labels))
        self.assertIn('Orphan', widget._recovery_details)
        with self.assertRaises(ValueError): document.validate(self.doc)
        widget.grab().save(str(self.out/'history-recovery.png'))
        self.doc.removeObject(orphan.Name); self.doc.recompute(); widget.refresh()
        self.assertFalse(widget._recovery)
        self.assertFalse(widget.recovery_actions.isVisible())
        document.validate(self.doc)

    def test_review_apply_cancel_and_done(self):
        from freecad_plus.shape_import_task import Review
        plan = self.plan(); dialog = Review(plan); dialog.show()
        try:
            self.assertTrue(dialog.controller.apply())
            after = self.snapshot()
            self.assertFalse(dialog.has_pending())
            self.assertTrue(dialog.controller.cancel())
            self.assertEqual(self.snapshot(), after)
        finally: dialog.deleteLater(); plan.close()

    def test_native_dispatch_and_direct_reader_use_boundary(self):
        from freecad import module_io
        with patch('freecad_plus.shape_import.insert', return_value=['guarded']) as guarded:
            result = module_io.OpenInsertObject('Import', str(self.file), 'insert', self.doc.Name)
            self.assertEqual(result, ['guarded']); guarded.assert_called_once()
        shape_import.install()
        with patch('freecad_plus.shape_import.insert', return_value=['direct']) as guarded:
            self.assertEqual(Import.insert(str(self.file), self.doc.Name), ['direct'])
            guarded.assert_called_once()

    def test_unqualified_dispatch_does_not_mutate(self):
        from freecad import module_io
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, 'not yet qualified'):
            module_io.OpenInsertObject('Part', 'unqualified.xyz', 'insert', self.doc.Name)
        self.assertEqual(before, self.snapshot())

    def test_external_target_uses_defining_file(self):
        document.save_document(self.doc, self.out/'host.cadprt')
        other = document.new_document('ExternalSource')
        part = document.validate(other).Definitions[0]; part.Label = 'External part'
        document.save_document(other, self.out/'source.cadprt')
        external.import_file(self.doc, other)
        App.setActiveDocument(self.doc.Name); editing.edit_unused(self.doc, part)
        before = self.snapshot(); count = other.UndoCount
        plan = self.plan()
        try: result = plan.commit()
        finally: plan.close()
        self.assertEqual(result[0].Document, other)
        # Native cross-document links can enlist the host in the same transaction;
        # its object identities and modeling content must stay unchanged.
        self.assertEqual(self.snapshot()[0], before[0])
        self.assertEqual(other.UndoCount, count + 1)
        document.validate(self.doc)

    def test_native_file_import_dialog_and_real_review(self):
        from freecad_plus.shape_import_task import Review
        previous = QtWidgets.QApplication.testAttribute(QtCore.Qt.AA_DontUseNativeDialogs)
        QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_DontUseNativeDialogs, True)
        timer = QtCore.QTimer(); deadline = time.monotonic() + 15; seen = []
        def choose():
            modal = QtWidgets.QApplication.activeModalWidget()
            if time.monotonic() > deadline:
                if isinstance(modal, QtWidgets.QDialog): modal.reject()
                return
            if isinstance(modal, QtWidgets.QFileDialog):
                seen.append('file')
                modal.selectNameFilter('STEP with colors (*.step *.STEP *.stp *.STP)')
                modal.findChild(QtWidgets.QLineEdit, 'fileNameEdit').setText(str(self.file))
                modal.accept()
            elif isinstance(modal, Review):
                seen.append('review'); modal.grab().save(str(self.out/'import-review.png'))
                modal.controller.done()
            elif isinstance(modal, QtWidgets.QDialog) and 'TaskImportStep' in modal.metaObject().className():
                modal.accept()
        timer.timeout.connect(choose); timer.start(30)
        try: Gui.runCommand('Std_Import')
        finally:
            timer.stop(); QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_DontUseNativeDialogs, previous)
        self.assertIn('review', seen)
        self.assertTrue(any(getattr(o, 'ImportSource', '') for o in self.doc.Objects))
        document.validate(self.doc)

    def test_open_plus_cancel_and_accept(self):
        from freecad_plus.shape_import_task import Review
        before = set(App.listDocuments())
        with patch.object(Review, 'exec', lambda dlg: dlg.controller.cancel()):
            self.assertIsNone(shape_import.open_file(str(self.file), Import))
        self.assertEqual(set(App.listDocuments()), before)
        with patch.object(Review, 'exec', lambda dlg: dlg.controller.done()):
            opened = shape_import.open_file(str(self.file), Import)
        self.assertTrue(opened)
        self.assertEqual(opened.FileName, '')
        document.validate(opened)
        self.assertTrue(document.validate(opened).Definitions)

    def test_real_step_assembly_reader_options(self):
        import ImportGui
        fixture = App.newDocument('AssemblyExport')
        assembly = fixture.addObject('App::Part', 'Assembly')
        for i in range(2):
            obj = fixture.addObject('Part::Feature', 'Piece')
            obj.Shape = Part.makeBox(2, 3, 4)
            obj.Placement = App.Placement(App.Vector(10 * i, 0, 0), App.Rotation())
            assembly.addObject(obj)
        fixture.recompute(); Import.export([assembly], str(self.file), keepPlacement=True)
        App.closeDocument(fixture.Name); App.setActiveDocument(self.doc.Name)
        reader = getattr(ImportGui.insert, '_native_reader', ImportGui.insert)
        for options in ({'merge':False, 'useLinkGroup':True}, {'merge':False, 'useLinkGroup':False}, {'merge':True}):
            plan = shape_import.Plan(self.file, self.doc, reader, options=options)
            try: result = plan.commit()
            finally: plan.close()
            self.assertTrue(result); document.validate(self.doc)
            self.doc.undo(); document.validate(self.doc)

    def test_commit_failure_rolls_back_and_target_change_blocks(self):
        plan = self.plan(); before = self.snapshot()
        try:
            with patch('freecad_plus.shape_import.appearance', side_effect=RuntimeError('copy failed')):
                with self.assertRaisesRegex(RuntimeError, 'copy failed'): plan.commit()
            self.assertEqual(self.snapshot(), before)
            with document.transaction(self.doc, 'Other change'):
                shape = self.part.newObject('Part::Feature', 'Other'); shape.Shape = Part.makeBox(1, 1, 1)
            with self.assertRaisesRegex(ValueError, 'contents changed'): plan.commit()
        finally: plan.close()

    def test_native_brep_iges_and_step_surfaces(self):
        fixture = App.newDocument('SurfaceExport')
        face = fixture.addObject('Part::Feature', 'Surface'); face.Shape = Part.makePlane(5, 7)
        fixture.recompute()
        files = []
        for suffix in ('.brep', '.iges', '.step'):
            path = self.out / ('surface' + suffix)
            (Import if suffix == '.step' else Part).export([face], str(path))
            files.append(path)
        App.closeDocument(fixture.Name); App.setActiveDocument(self.doc.Name)
        for path in files:
            module = Import if path.suffix == '.step' else Part
            reader = getattr(module.insert, '_native_reader', module.insert)
            plan = shape_import.Plan(path, self.doc, reader)
            try: created = plan.commit(geometry=True)
            finally: plan.close()
            self.assertAlmostEqual(sum(o.Shape.Area for o in created), 35)
            self.assertTrue(all(not o.Shape.Solids for o in created))
            document.validate(self.doc)

    def test_materials_retained_and_scaled_links_refused(self):
        def reader(filename, name):
            obj = App.getDocument(name).addObject('Part::Feature', 'ColoredBox')
            obj.Shape = Part.makeBox(2, 3, 4)
            obj.ViewObject.ShapeAppearance = [App.Material(DiffuseColor=color) for color in
                  [(1., 0., 0.), (0., 1., 0.), (0., 0., 1.), (1., 1., 0.), (1., 0., 1.), (0., 1., 1.)]]
        plan = self.plan(reader)
        colors = [m.DiffuseColor for m in plan.roots[0].ViewObject.ShapeAppearance]
        try: imported = plan.commit(geometry=True)[0]
        finally: plan.close()
        self.assertEqual([m.DiffuseColor for m in imported.ViewObject.ShapeAppearance], colors)
        def scaled(filename, name):
            reader(filename, name)
            doc = App.getDocument(name)
            link = doc.addObject('App::Link', 'Scaled'); link.setLink(doc.ColoredBox); link.Scale = 2
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, 'scaled'): self.plan(scaled)
        self.assertEqual(self.snapshot(), before)
