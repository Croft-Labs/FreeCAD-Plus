# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native CAD import ownership, failure isolation and History recovery."""
import os
from pathlib import Path
import unittest
import time
import gzip
import zipfile
from unittest.mock import patch
import FreeCAD as App
import FreeCADGui as Gui
import Part
import Import
from PySide6 import QtTest, QtCore, QtWidgets, QtGui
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

    def test_solid_compound_explains_all_three_stages_without_splitting(self):
        from freecad_plus.shape_import_task import Review
        def reader(filename, name):
            obj = App.getDocument(name).addObject('Part::Feature', 'SolidBundle')
            obj.Shape = Part.makeCompound([Part.makeBox(2,3,4), Part.makeBox(1,2,3,App.Vector(6,0,0))])
        dialog = Review(self.plan(reader))
        try:
            self.assertEqual(dialog.tabs.count(), 3)
            for i in range(3): self.assertTrue(dialog.tabs.isTabEnabled(i))
            self.assertEqual(dialog.solid_count, 2)
            self.assertEqual(dialog.surface_count, 0)
            self.assertIn('need no sewing', dialog.sew_note.text())
            self.assertTrue(dialog.organize.isEnabled())
            self.assertTrue(dialog.controller.apply())
            shapes = [o.Shape for o in self.doc.Objects if getattr(o,'ImportSource','')]
            self.assertEqual(len(shapes), 1)
            self.assertEqual(len(shapes[0].Solids), 2)
            self.assertAlmostEqual(shapes[0].Volume, 30)
            self.assertEqual(len(dialog.imported_parts), 1)
            self.assertIn('stage 2', dialog.sew_note.text())
        finally: dialog.controller.cancel(); dialog.deleteLater()

    def test_review_idle_cursor_balances_native_busy_cursor(self):
        from freecad_plus.shape_import_task import Review
        dialog = Review(self.plan()); seen=[]
        QtWidgets.QApplication.setOverrideCursor(QtCore.Qt.WaitCursor)
        try:
            def cancel():
                seen.append(QtWidgets.QApplication.overrideCursor().shape())
                dialog.controller.cancel()
            QtCore.QTimer.singleShot(30, cancel)
            dialog.exec()
            self.assertEqual(seen, [QtCore.Qt.ArrowCursor])
            self.assertEqual(QtWidgets.QApplication.overrideCursor().shape(), QtCore.Qt.WaitCursor)
        finally:
            QtWidgets.QApplication.restoreOverrideCursor()
            dialog.controller.cancel(); dialog.deleteLater()

    def test_solid_parts_replace_compound_preserving_colors_placement_and_single_undo(self):
        from freecad_plus.shape_import_task import Review
        from freecad_plus import surface_groups as sg
        def reader(filename,name):
            obj=App.getDocument(name).addObject('Part::Feature','Bundle')
            obj.Shape=Part.makeCompound([Part.makeBox(2,3,4),Part.makeBox(1,2,3,App.Vector(6,0,0)),Part.makePlane(1,1,App.Vector(0,0,8))])
            obj.Placement.Base=App.Vector(10,20,30)
            obj.ViewObject.ShapeAppearance=[App.Material(DiffuseColor=(i/15.,.5,.6)) for i in range(13)]
        plan=self.plan(reader);dialog=Review(plan);before=self.snapshot();source=plan.roots[0]
        expected=[(s.Volume,s.CenterOfMass) for s in source.Shape.Solids]
        original_colors=[m.DiffuseColor for m in source.ViewObject.ShapeAppearance]
        try:
            self.assertFalse(dialog.solid_parts.isChecked());dialog.solid_parts.setChecked(True)
            self.assertEqual(len(dialog.part_preview),2)
            self.assertTrue(dialog.controller.apply(),str(dialog.controller.issues))
            owner=dialog.created[0].LinkedObject;links=[o for o in owner.Group if o.TypeId=='App::Link']
            self.assertEqual(len(links),2)
            self.assertFalse(any(getattr(o,'ImportSolidsSeparated',False) for o in self.doc.Objects))
            self.assertFalse(any(hasattr(o,'Shape') and o.Shape.Solids for o in owner.Group if o.TypeId!='App::Link'))
            actual=[];colors=[]
            for link in links:
                feature=next(o for o in link.LinkedObject.Group if getattr(o,'ImportOriginalObject',''))
                shape=feature.Shape.copy();shape.Placement=owner.Placement.multiply(shape.Placement)
                actual.append((shape.Volume,shape.CenterOfMass));colors.extend(m.DiffuseColor for m in feature.ViewObject.ShapeAppearance)
                self.assertEqual(sg.inventory(link.LinkedObject),[(feature,'Solid1')])
            for a,b in zip(actual,expected):
                self.assertAlmostEqual(a[0],b[0]);self.assertTrue(a[1].isEqual(b[1],1e-8))
            self.assertEqual(colors,original_colors[:12]);self.assertEqual(len(sg.inventory(owner)),1)
            self.assertEqual(self.doc.UndoCount,before[1]+1);document.validate(self.doc)
            dialog.controller.done();self.doc.undo();self.assertEqual(self.snapshot()[0],before[0])
            self.doc.redo();document.validate(self.doc)
            document.save_document(self.doc,self.out/'solid-parts.cadprt');App.closeDocument(self.doc.Name)
            self.doc=document.open_document(self.out/'solid-parts.cadprt');document.validate(self.doc)
            self.assertEqual(sum(bool(getattr(o,'ImportOriginalObject','')) for o in self.doc.Objects),2)
            self.assertEqual(sum(len(o.Shape.Solids) for o in self.doc.Objects if o.TypeId=='Part::Feature'),2)
        finally:dialog.controller.cancel();dialog.deleteLater()

    def test_solid_parts_cancel_and_failure_are_atomic(self):
        from freecad_plus.shape_import_task import Review
        from freecad_plus import surface_groups as sg
        before=self.snapshot();dialog=Review(self.plan());dialog.solid_parts.setChecked(True)
        self.assertTrue(dialog.controller.cancel());dialog.deleteLater();self.assertEqual(self.snapshot(),before)
        dialog=Review(self.plan());dialog.solid_parts.setChecked(True)
        try:
            with patch.object(sg,'materials',side_effect=ValueError('Material failure')):
                self.assertFalse(dialog.controller.apply())
            self.assertEqual(self.snapshot(),before);self.assertTrue(dialog.pending)
        finally:dialog.controller.cancel();dialog.deleteLater()

    def test_solid_parts_keep_repeated_source_definition_shared(self):
        def reader(filename,name):
            doc=App.getDocument(name);assembly=doc.addObject('App::Part','Assembly')
            source=doc.addObject('Part::Feature','Bundle');source.Shape=Part.makeCompound([Part.makeBox(1,2,3),Part.makeBox(1,2,3,App.Vector(4,0,0))])
            for i in range(2):
                link=doc.addObject('App::Link','Occurrence');link.setLink(source);link.LinkTransform=True
                link.LinkPlacement.Base=App.Vector(i*20,0,0);assembly.addObject(link)
        plan=self.plan(reader)
        try:created=plan.commit(solid_parts=True)
        finally:plan.close()
        assembly=created[0].LinkedObject;occurrences=[o for o in assembly.Group if o.TypeId=='App::Link']
        self.assertEqual(len(occurrences),2);self.assertEqual(occurrences[0].LinkedObject,occurrences[1].LinkedObject)
        self.assertEqual([o.LinkPlacement.Base.x for o in occurrences],[0,20])
        self.assertEqual(len([o for o in occurrences[0].LinkedObject.Group if o.TypeId=='App::Link']),2)
        self.assertEqual(sum(bool(getattr(o,'ImportOriginalObject','')) for o in self.doc.Objects),2)
        self.assertFalse(any(o.TypeId=='Part::Feature' for o in occurrences[0].LinkedObject.Group))
        document.validate(self.doc)

    def test_import_and_organize_opens_current_surface_part_only(self):
        from freecad_plus.shape_import_task import Review
        from freecad_plus import surface_group_task
        def reader(filename, name):
            obj = App.getDocument(name).addObject('Part::Feature','LooseSurfaces')
            obj.Shape = Part.makeCompound([Part.makePlane(2,3),Part.makePlane(2,3,App.Vector(0,0,4))])
        # An unrelated eligible part must not trigger a chooser or receive this handoff.
        prior = self.plan(reader)
        old = prior.commit()[0].LinkedObject; prior.close()
        dialog = Review(self.plan(reader)); before=self.doc.UndoCount
        try:
            self.assertTrue(dialog.organize.isEnabled())
            self.assertIn('Import and organize', dialog.organize.text())
            with patch.object(surface_group_task,'show') as show, patch.object(QtWidgets.QInputDialog,'getItem') as chooser:
                dialog.organize_surfaces(); QtTest.QTest.qWait(50)
                show.assert_called_once(); chooser.assert_not_called()
            self.assertTrue(dialog.controller.closed)
            self.assertEqual(len(dialog.imported_parts), 1)
            self.assertNotEqual(dialog.imported_parts[0], old)
            self.assertEqual(editing.context_path(self.doc)[0], dialog.imported_parts[0])
            self.assertEqual(self.doc.UndoCount, before+1)
        finally: dialog.controller.cancel(); dialog.deleteLater()

    def test_failed_import_stays_in_review_before_organizer(self):
        from freecad_plus.shape_import_task import Review
        from freecad_plus import surface_group_task
        dialog = Review(self.plan())
        try:
            with patch.object(dialog.plan,'commit',side_effect=ValueError('Import failed')), patch.object(surface_group_task,'show') as show:
                dialog.organize_surfaces(); QtTest.QTest.qWait(20)
                show.assert_not_called()
            self.assertTrue(dialog.pending)
            self.assertFalse(dialog.controller.closed)
            self.assertIn('Import failed',str(dialog.controller.issues))
        finally: dialog.controller.cancel(); dialog.deleteLater()

    def test_native_menu_handoff_reaches_groups_then_creates_solid(self):
        import ImportGui
        from freecad_plus import surface_group_task
        fixture=App.newDocument('SurfaceFixture')
        obj=fixture.addObject('Part::Feature','Surfaces')
        obj.Shape=Part.makeCompound([f.copy() for f in Part.makeBox(2,3,4).Faces])
        ImportGui.export([obj],str(self.file));App.closeDocument(fixture.Name)
        App.setActiveDocument(self.doc.Name)
        try:
            self.exercise_native_step_command(lambda:Gui.runCommand('Std_Import'),
                'STEP with colors (*.step *.STEP *.stp *.STP)',
                lambda dlg:QtTest.QTest.mouseClick(dlg.organize,QtCore.Qt.LeftButton))
            task=surface_group_task._active
            self.assertIsNotNone(Gui.Control.activeDialog())
            self.assertEqual(task.tabs.currentIndex(),1)
            self.assertEqual(sum(len(g.refs) for g in task.groups),6)
            task.tree.setCurrentItem(task.tree.topLevelItem(0));task.confirm()
            task.continue_sewing();self.assertEqual(task.tabs.currentIndex(),2)
            task.solid.setChecked(True);task.process.topLevelItem(0).setCheckState(0,QtCore.Qt.Checked)
            task.render(force=True);self.assertTrue(task.valid)
            self.assertTrue(task.apply(),str(task.shared.controller.issues))
            self.assertEqual(len(task.results),1)
            self.assertAlmostEqual(task.results[0].Shape.Volume,24)
            task.form.grab().save(str(self.out/'sewing.png'))
        finally:
            if Gui.Control.activeDialog():surface_group_task._active.reject()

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

    def test_all_step_dispatchers_route_before_native_options(self):
        from freecad import module_io
        import importlib
        for name in ('Import', 'ImportGui', 'Part', 'stepZ'):
            module = importlib.import_module(name)
            for method in ('open', 'insert'):
                with self.subTest(reader=name, method=method), patch.object(module, 'importOptions', create=True,
                        side_effect=AssertionError('Native STEP options bypassed review')), patch.object(
                        shape_import, 'route_step', return_value=['review']) as routed:
                    result = module_io.OpenInsertObject(name, str(self.file), method,
                                                       self.doc.Name if method == 'insert' else '')
                    self.assertEqual(result, ['review']); routed.assert_called_once()

    def test_direct_step_reader_open_insert_and_native_signatures(self):
        import ImportGui
        from freecad_plus.shape_import_task import Review
        shape_import.install()
        seen = []
        def cancel(dlg): seen.append(dlg.plan.filename); dlg.controller.cancel()
        calls = [lambda: Import.insert(str(self.file), self.doc.Name),
                 lambda: Import.open(name=str(self.file), docName=self.doc.Name),
                 lambda: Import.insert(str(self.file), self.doc.Name, False, True, False, 1),
                 lambda: ImportGui.insert(name=str(self.file), docName=self.doc.Name, merge=True),
                 lambda: ImportGui.open(str(self.file), self.doc.Name, {'merge':True}),
                 lambda: Part.insert(str(self.file), self.doc.Name),
                 lambda: Part.open(str(self.file)),
                 lambda: Import.open(str(self.file)),
                 lambda: ImportGui.open(str(self.file))]
        before = self.snapshot(); docs = set(App.listDocuments())
        with patch.object(Review, 'exec', cancel):
            for call in calls:
                count = len(seen); call(); self.assertEqual(len(seen), count+1)
                self.assertEqual(self.snapshot(), before); self.assertEqual(set(App.listDocuments()), docs)

    def test_import_into_ordinary_document_reviews_new_plus_without_conversion(self):
        from freecad import module_io
        from freecad_plus.shape_import_task import Review
        ordinary = App.newDocument('Ordinary')
        original = ordinary.addObject('Part::Feature','Existing'); original.Shape = Part.makeBox(1,1,1)
        ordinary.recompute(); before = tuple((o.Name,o.ID) for o in ordinary.Objects)
        docs = set(App.listDocuments())
        with patch.object(Review, 'exec', lambda dlg: dlg.controller.cancel()):
            self.assertIsNone(module_io.OpenInsertObject('ImportGui',str(self.file),'insert',ordinary.Name))
        self.assertEqual(set(App.listDocuments()),docs); self.assertEqual(App.ActiveDocument,ordinary)
        with patch.object(Review, 'exec', lambda dlg: dlg.controller.done()):
            opened = module_io.OpenInsertObject('ImportGui',str(self.file),'insert',ordinary.Name)
        self.assertTrue(shape_import.is_plus(opened)); document.validate(opened)
        self.assertFalse(shape_import.is_plus(ordinary)); self.assertEqual(tuple((o.Name,o.ID) for o in ordinary.Objects),before)
        self.assertAlmostEqual(original.Shape.Volume,1)

    def test_explicit_classic_preserved_but_plus_document_always_reviewed(self):
        import ImportGui
        from freecad_plus import ui_modes
        from freecad_plus.shape_import_task import Review
        ordinary = App.newDocument('Classic')
        with patch.object(ui_modes,'modes',return_value=('Classic',)*3), patch.object(Review,'exec',
                side_effect=AssertionError('Classic document unexpectedly routed')):
            ImportGui.insert(str(self.file),ordinary.Name)
        self.assertFalse(shape_import.is_plus(ordinary)); self.assertTrue(ordinary.Objects)
        App.setActiveDocument(self.doc.Name)
        seen=[]
        with patch.object(ui_modes,'modes',return_value=('Classic',)*3), patch.object(Review,'exec',
                lambda dlg:(seen.append(True),dlg.controller.cancel())):
            ImportGui.open(str(self.file),self.doc.Name)
        self.assertEqual(seen,[True])

    def test_open_classic_choice_does_not_reenter_step_review(self):
        import ImportGui
        from freecad_plus.shape_import_task import Review
        seen=[]; docs=set(App.listDocuments())
        def classic(dlg):
            seen.append(True)
            next(b for b in dlg.findChildren(QtWidgets.QPushButton) if b.text()=='Open Classic').click()
        with patch.object(Review,'exec',classic): shape_import.open_file(str(self.file),ImportGui)
        self.assertEqual(seen,[True]); made=[App.getDocument(n) for n in set(App.listDocuments())-docs]
        self.assertEqual(len(made),1); self.assertFalse(shape_import.is_plus(made[0]))

    def test_compressed_step_gzip_zip_and_archive_validation(self):
        import stepZ
        from freecad_plus.shape_import_task import Review
        for kind in ('gzip','zip'):
            archive=self.out/(kind+'.STPZ')
            if kind=='gzip':
                with gzip.open(archive,'wb') as stream:stream.write(self.file.read_bytes())
            else:
                with zipfile.ZipFile(archive,'w') as stream:
                    stream.writestr('README.txt','Fixture');stream.write(self.file,'nested/model.STEP')
            with patch.object(Review,'exec',lambda dlg:dlg.controller.done()):
                made=stepZ.insert(str(archive),self.doc.Name)
            self.assertTrue(made);document.validate(self.doc)
            self.assertTrue(any(getattr(o,'ImportSource','')==archive.name for o in self.doc.Objects))
            self.doc.undo();document.validate(self.doc)
        archive=self.out/'ambiguous.stpz'
        with zipfile.ZipFile(archive,'w') as stream:
            stream.write(self.file,'one.step');stream.write(self.file,'two.step')
        before=self.snapshot();docs=set(App.listDocuments())
        with self.assertRaisesRegex(ValueError,'exactly one'):
            stepZ.insert(str(archive),self.doc.Name)
        self.assertEqual(self.snapshot(),before);self.assertEqual(set(App.listDocuments()),docs)

    def test_step_with_colors_keeps_real_native_face_appearance(self):
        import ImportGui
        from freecad_plus.shape_import_task import Review
        fixture=App.newDocument('Colors');obj=fixture.addObject('Part::Feature','ColorBox')
        obj.Shape=Part.makeBox(2,3,4)
        colors=[(1.,0.,0.),(0.,1.,0.),(0.,0.,1.),(1.,1.,0.),(1.,0.,1.),(0.,1.,1.)]
        obj.ViewObject.ShapeAppearance=[App.Material(DiffuseColor=c) for c in colors]
        fixture.recompute();ImportGui.export([obj],str(self.file));App.closeDocument(fixture.Name)
        App.setActiveDocument(self.doc.Name)
        with patch.object(Review,'exec',lambda dlg:dlg.controller.done()):
            ImportGui.insert(str(self.file),self.doc.Name)
        geometry=[o for o in self.doc.Objects if getattr(o,'ImportSource','')]
        actual=[tuple(m.DiffuseColor[:3]) for o in geometry for m in o.ViewObject.ShapeAppearance]
        self.assertEqual(set(actual),set(colors));document.validate(self.doc)

    def exercise_native_step_command(self, action, filter_name=None, on_review=None):
        from freecad_plus.shape_import_task import Review
        previous=QtWidgets.QApplication.testAttribute(QtCore.Qt.AA_DontUseNativeDialogs)
        QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_DontUseNativeDialogs,True)
        timer=QtCore.QTimer();deadline=time.monotonic()+20;seen=[]
        def choose():
            modal=QtWidgets.QApplication.activeModalWidget()
            if time.monotonic()>deadline:
                if isinstance(modal,QtWidgets.QDialog):modal.reject()
                return
            if isinstance(modal,QtWidgets.QFileDialog):
                seen.append('file')
                if filter_name:modal.selectNameFilter(filter_name)
                modal.findChild(QtWidgets.QLineEdit,'fileNameEdit').setText(str(self.file));modal.accept()
            elif isinstance(modal,Review):
                seen.append('review');modal.grab().save(str(self.out/'routed-review.png'))
                cursor=QtWidgets.QApplication.overrideCursor()
                seen.append(('cursor',cursor.shape() if cursor else None))
                if on_review:on_review(modal)
                else:modal.controller.cancel()
            elif isinstance(modal,QtWidgets.QDialog) and 'TaskImportStep' in modal.metaObject().className():
                seen.append('native-options');modal.reject()
        timer.timeout.connect(choose);timer.start(30)
        before=self.snapshot();docs=set(App.listDocuments())
        try:action()
        finally:timer.stop();QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_DontUseNativeDialogs,previous)
        self.assertEqual(seen.count('review'),1,seen);self.assertNotIn('native-options',seen)
        self.assertIn(('cursor',QtCore.Qt.ArrowCursor),seen)
        if on_review is None:
            self.assertEqual(self.snapshot()[0],before[0]);self.assertEqual(set(App.listDocuments()),docs)
        QtTest.QTest.qWait(80)
        self.assertFalse(any(d.HasPendingTransaction for d in App.listDocuments().values()),'Import left a pending transaction')

    def test_all_native_step_buttons_and_gui_links_use_review(self):
        for command,filter_name in [('Std_Import','STEP with colors (*.step *.STEP *.stp *.STP)'),
                                    ('Part_Import','STEP (*.stp *.step)'),
                                    ('Part_Import','STEP with colors (*.stp *.step)'),
                                    ('Std_Open','STEP with colors (*.step *.STEP *.stp *.STP)')]:
            with self.subTest(command=command,filter=filter_name):
                self.exercise_native_step_command(lambda:Gui.runCommand(command),filter_name)
        self.exercise_native_step_command(lambda:Gui.insert(str(self.file),self.doc.Name))
        self.exercise_native_step_command(lambda:Gui.open(str(self.file)))

    def test_native_review_apply_commits_before_command_returns(self):
        seen=[]
        def apply_cancel(dlg):
            self.assertTrue(dlg.controller.apply());seen.append(True)
            self.assertFalse(any(d.HasPendingTransaction for d in App.listDocuments().values()))
            dlg.controller.cancel()
        for command in ('Std_Import','Std_Open'):
            App.setActiveDocument(self.doc.Name)
            self.exercise_native_step_command(lambda:Gui.runCommand(command),
                'STEP with colors (*.step *.STEP *.stp *.STP)',apply_cancel)
        self.assertEqual(seen,[True,True]);document.validate(self.doc)
        self.assertTrue(any(getattr(o,'ImportSource','') for o in self.doc.Objects))

    def test_drop_dispatch_missing_destination_and_pending_edit(self):
        from freecad import module_io
        from freecad_plus.shape_import_task import Review
        docs=set(App.listDocuments());seen=[]
        with patch.object(Review,'exec',lambda dlg:(seen.append(True),dlg.controller.cancel())):
            module_io.OpenInsertObject('ImportGui',str(self.file),'insert','MissingDropDestination')
        self.assertEqual(seen,[True]);self.assertEqual(set(App.listDocuments()),docs)
        self.doc.openTransaction('Owner edit')
        obj=self.part.newObject('Part::Feature','Pending');obj.Shape=Part.makeBox(1,1,1)
        before=tuple(self.doc.Objects)
        try:
            with self.assertRaisesRegex(ValueError,'current operation'):
                shape_import.route_step(str(self.file),self.doc)
            self.assertTrue(self.doc.HasPendingTransaction);self.assertEqual(tuple(self.doc.Objects),before)
            self.assertAlmostEqual(obj.Shape.Volume,1)
        finally:self.doc.abortTransaction()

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
