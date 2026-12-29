# SPDX-License-Identifier: LGPL-2.1-or-later
"""Derived History presentation and explicit, undoable nickname edits."""
import os
import unittest
from pathlib import Path
import FreeCAD as App, FreeCADGui as Gui, Part
from PySide6 import QtCore, QtGui, QtTest, QtWidgets
from types import SimpleNamespace
from unittest.mock import patch
from freecad_plus import document, modeling, extrusion, panel, history_operations as operations
from TestDesignInteractions import TestDesignInteractions, settle


class TestHistoryNames(unittest.TestCase):
    def test_rename_preserves_identity_and_accepts_reset(self):
        from contextlib import nullcontext
        doc = App.newDocument('NicknameMetadata')
        try:
            obj = doc.addObject('App::FeaturePython', 'Extrude')
            original = (obj.Label, obj.Name, obj.ID)
            technical = 'Extrude 01 (new body)'
            with patch.object(document, 'transaction', side_effect=lambda *args: nullcontext()):
                self.assertFalse(operations.set_nickname(obj, obj.Label, technical))
                self.assertNotIn(operations.NICKNAME, obj.PropertiesList)
                self.assertTrue(operations.set_nickname(obj, 'Housing', technical))
                self.assertEqual(operations.nickname(obj, technical), 'Housing')
                self.assertTrue(operations.set_nickname(obj, '', technical))
                self.assertEqual(operations.nickname(obj, technical), technical)
                self.assertEqual((obj.Label, obj.Name, obj.ID), (technical, *original[1:]))
        finally:
            App.closeDocument(doc.Name)

    def test_panel_columns_preserve_visibility_and_layer_positions(self):
        app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        tree = panel.HistoryTree(None)
        tree.resize(380, 240)
        tree.feature_columns(True)
        header = tree.header()
        self.assertEqual([header.logicalIndex(i) for i in range(4)], [1, tree.NICKNAME, tree.FEATURE_NAME, 2])
        self.assertEqual(tree.treePosition(), tree.NICKNAME)
        self.assertTrue(tree.isColumnHidden(2))
        self.assertEqual(tree.headerItem().text(tree.NICKNAME), 'Nickname')
        self.assertEqual(tree.headerItem().text(tree.FEATURE_NAME), 'Feature name')
        self.assertFalse(tree.isHeaderHidden())
        tree.feature_columns(False)
        self.assertTrue(tree.isHeaderHidden())
        self.assertFalse(tree.isColumnHidden(tree.NICKNAME))
        self.assertTrue(tree.isColumnHidden(tree.FEATURE_NAME))
        tree.deleteLater()
        app.processEvents()

    def feature(self, stem, label, **props):
        type_id = 'Sketcher::SketchObject' if stem.startswith('Sketch') else 'PartDesign::FeaturePython'
        return SimpleNamespace(Name=stem, TypeId=type_id, Label=label, PropertiesList=list(props), **props)

    def test_family_numbers_ignore_native_ids_and_editable_labels(self):
        counts = {}
        for obj, name, old_nickname in [
            (self.feature('Sketch022', 'Sketch 01 - Terminal housing'), 'Sketch_01', 'Terminal housing'),
            (self.feature('Extrude', 'Extrude 01 - Insulating housing', PlusExtrudeVersion=1),
             'Extrude_01', 'Insulating housing'),
            (self.feature('Sketch052', 'Sketch052'), 'Sketch_02', 'Sketch_02'),
            (self.feature('Extrude021', 'Cut 01 - Wire entry', PlusExtrudeVersion=1),
             'Extrude_02', 'Wire entry'),
            (self.feature('Boolean', 'Boolean', Boolean_kind='Union'), 'Union_01', 'Union_01'),
            (self.feature('Clone', 'cloned body', DerivedOperation='Clone', GeometryKind='body'),
             'Clone_01', 'Clone_01'),
            (self.feature('Transform', 'Pattern 01 - Terminals', TransformKind='Linear pattern'),
             'Linear_pattern_01', 'Terminals'),
            (self.feature('Sketch063', 'Phase 02 - B'), 'Sketch_03', 'Phase 02 - B')
        ]:
            obj.PropertiesList.append(operations.NICKNAME)
            obj.PlusHistoryNickname = old_nickname
            self.assertEqual(operations.automatic_name(obj, counts), name)
            self.assertEqual(operations.nickname(obj, name), obj.Label)
        self.assertEqual(operations.automatic_name(obj, {}), 'Sketch_01')

    def test_multiple_word_families_and_images_use_identifiers(self):
        obj = self.feature('ReferenceImage002', 'P-51 Side View')
        obj.TypeId = 'Image::ImagePlane'
        self.assertEqual(operations.automatic_name(obj, {'Ref_Image': 2}), 'Ref_Image_03')
        self.assertEqual(operations.nickname(obj, 'Ref_Image_03'), 'P-51 Side View')
        plane = self.feature('Plane001', 'Station B')
        self.assertEqual(operations.automatic_name(plane, {'Plane': 1}), 'Plane_02')

    def test_legacy_override_cannot_mask_native_label(self):
        obj = self.feature('Extrude', 'Extrude001', PlusExtrudeVersion=1, PlusHistoryNickname='')
        for text in ('Extrude 01 (new body)', 'Extrude 01 (subtract)'):
            self.assertEqual(operations.nickname(obj, text), obj.Label)
        obj.PlusHistoryNickname = 'Sketch 01 - Custom name'
        self.assertEqual(operations.nickname(obj, 'Extrude_02_(add)'), obj.Label)
        self.assertEqual((obj.Name, obj.Label), ('Extrude', 'Extrude001'))


class TestHistoryOperations(unittest.TestCase):
    setUp = TestDesignInteractions.setUp
    tearDown = TestDesignInteractions.tearDown
    dialog = TestDesignInteractions.dialog

    def circle(self, radius, z=0):
        sketch = modeling.new_sketch(self.doc)
        sketch.addGeometry(Part.Circle(App.Vector(), App.Vector(0, 0, 1), radius), False)
        sketch.Placement.Base.z = z; self.doc.recompute()
        return sketch

    def fixture(self, subtract=True):
        profile = self.circle(10)
        first = extrusion.save(self.doc, [(profile, '')], {}, {'length': 8.})
        profile2 = self.circle(6, 8)
        second = extrusion.save(self.doc, [(profile2, '')], {'target': (first, '')},
                                {'length': 4., 'operation': 'Add'})
        first.Label = 'extrude001'; second.Label = 'extrude002'
        features = [first, second]
        if subtract:
            profile3 = self.circle(3)
            third = extrusion.save(self.doc, [(profile3, '')], {'target': (second, '')},
                                   {'length': 12., 'operation': 'Subtract'})
            third.Label = 'extrude003'; features.append(third)
        self.panel.refresh(); settle()
        return features, profile2

    def item(self, obj):
        return next(i for i in self.panel._maps[2].values()
                    if i.data(0, panel._ROLE).ref == panel.identity(obj))

    def delete_result(self, feature, confirm=True):
        self.panel.refresh()
        tree = self.panel.trees[2]
        tree.clearSelection()
        tree.setCurrentItem(self.item(feature))
        tree.setFocus()
        settle()
        answer = QtWidgets.QMessageBox.Yes if confirm else QtWidgets.QMessageBox.No
        with patch.object(QtWidgets.QMessageBox, 'question', return_value=answer) as question, \
                patch.object(self.panel, '_message') as error:
            QtTest.QTest.keyClick(tree, QtCore.Qt.Key_Delete)
            settle()
        self.assertFalse([call for call in error.call_args_list if call.args[0]])
        question.assert_called_once()

    def test_pocket_tracks_multicolor_union_and_explicit_overrides(self):
        from freecad_plus import appearance, boolean
        refs = [extrusion.save(self.doc, [(self.circle(4,z), '')], {}, {'length':4.}) for z in (0,3)]
        paint = lambda obj,c,face=None: appearance.apply(self.owner, [(obj, face)], color=c)
        red, green, blue, black = (1.,0.,0.), (0.,1.,0.), (0.,0.,1.), (0.,0.,0.)
        paint(refs[0], red)
        paint(refs[1], blue)
        union = boolean.save(self.doc, [(refs[1],'')], {'target':(refs[0],'')}, dict(boolean.DEFAULTS,refine=False))
        def colors(obj):
            return {tuple(round(x, 2) for x in m.DiffuseColor[:3]) for m in appearance.materials(obj)}
        self.assertEqual(colors(union), {red,blue})
        paint(refs[0], green)
        self.doc.recompute()
        self.assertEqual(colors(union), {green,blue})
        cut = extrusion.save(self.doc, [(self.circle(1), '')], {'target': (union, '')},
                             {'length': 10., 'operation':'Subtract'})
        self.assertEqual(len(cut.ViewObject.ShapeAppearance),len(cut.Shape.Faces))
        self.assertEqual(colors(cut), {green,blue})
        paint(union, black, 1)
        paint(refs[0], red)
        self.doc.recompute()
        self.assertEqual(colors(union), {red,blue,black})
        self.assertEqual(colors(cut), {red,blue,black})

    def test_final_union_delete_removes_only_its_body(self):
        from freecad_plus import boolean
        refs = [extrusion.save(self.doc, [(self.circle(4,z), '')], {}, {'length':4.}) for z in (0,3)]
        feature = boolean.save(self.doc, [(refs[1],'')], {'target':(refs[0],'')}, dict(boolean.DEFAULTS))
        body = feature.getParentGeoFeatureGroup().Name
        self.delete_result(feature, confirm=False)
        self.assertIsNotNone(self.doc.getObject(body))
        self.delete_result(feature)
        self.assertIsNone(self.doc.getObject(body))
        self.assertTrue(all(o.Visibility and o.getParentGeoFeatureGroup().Visibility for o in refs))
        self.doc.undo()
        self.doc.recompute()
        self.assertEqual(self.doc.getObject(body).Tip,feature)

    def test_pattern_history_removes_only_owned_bodies_through_reopen(self):
        from freecad_plus import transforms
        path = Path(os.environ['PLUS_TEST_DIR']) / 'PatternRemoval.cadprt'
        seeds = [extrusion.save(self.doc, [(self.circle(2, z), '')], {}, {'length': 4.})
                 for z in (0, 8)]
        source_ids = {o.Name: o.ID for o in self.doc.Objects}
        step = dict(kind='Linear pattern', axis=0, count=3, value=10)
        rows = [transforms.save(self.doc, [(seed, '')], [step])[0] for seed in seeds]
        rows.extend(transforms.save(self.doc, [(rows[1], '')], [dict(step, axis=1)]))
        names = [(o.Name, o.getParentGeoFeatureGroup().Name) for o in rows]
        document.save_document(self.doc, path)
        self.panel.refresh()
        with self.assertRaisesRegex(ValueError, 'dependent'):
            self.panel._remove_history_result(self.item(rows[1]).data(0, panel._ROLE))
        undo = self.doc.UndoCount
        self.delete_result(rows[-1], confirm=False)
        self.assertEqual(self.doc.UndoCount, undo)
        self.delete_result(rows[-1])
        self.assertEqual(self.doc.UndoCount, undo + 1)
        self.doc.undo()
        self.doc.recompute()
        feature, body = names[-1]
        self.assertEqual(self.doc.getObject(body).Tip, self.doc.getObject(feature))
        self.assertEqual(len(self.doc.getObject(feature).Shape.Solids), 9)
        self.doc.redo()
        self.doc.recompute()
        for row in reversed(rows[:-1]):
            self.delete_result(row)
        for pair in names:
            for name in pair:
                self.assertIsNone(self.doc.getObject(name))
        self.assertEqual({o.Name: o.ID for o in self.doc.Objects}, source_ids)
        for seed in seeds:
            seed.getParentGeoFeatureGroup().Visibility = seed.Visibility = True
        self.doc.recompute()
        document.save_document(self.doc)
        App.closeDocument(self.doc.Name)
        reopened = document.open_document(path)
        bodies = reopened.findObjects('PartDesign::Body')
        self.assertEqual(len(bodies), 2)
        self.assertTrue(all(b.Tip and len(b.Shape.Solids) == 1 for b in bodies))

    def test_pattern_history_retains_sibling_and_protects_body_references(self):
        from freecad_plus import transforms
        source = extrusion.save(self.doc, [(self.circle(1), '')], {}, {'length': 4.})
        step = dict(kind='Linear pattern', axis=0, count=2, value=10)
        first, second = transforms.save(self.doc, [(source, '')], [step], merge=False)
        body = first.getParentGeoFeatureGroup()
        compound = self.owner.newObject('Part::Compound', 'Consumer')
        compound.Links = [body]
        self.doc.recompute()
        self.panel.refresh()
        with self.assertRaisesRegex(ValueError, 'dependent'):
            self.panel._remove_history_result(self.item(first).data(0, panel._ROLE))
        self.delete_result(second)
        self.assertEqual(compound.Links, [body])
        self.assertEqual(body.Tip, first)
        self.assertEqual(len(self.doc.findObjects('PartDesign::Body')), 2)

    def test_real_extrusions_labels_icons_selection_and_visibility(self):
        features, _ = self.fixture()
        before = [(o.Name, o.Label, o.ID, o.Shape.Volume, o.Visibility) for o in features]
        undo = self.doc.UndoCount
        native = [o.ViewObject.Icon.pixmap(32, 32).toImage() for o in features]
        for _ in range(3):self.panel.refresh()
        self.assertEqual([self.item(o).text(panel.HistoryTree.FEATURE_NAME) for o in features],
                         ['Extrude_01_(new_body)', 'Extrude_02_(add)', 'Extrude_03_(subtract)'])
        self.assertEqual([self.item(o).text(panel.HistoryTree.NICKNAME) for o in features],
                         ['extrude001', 'extrude002', 'extrude003'])
        icons = [self.item(o).icon(0).pixmap(32, 32).toImage() for o in features]
        self.assertEqual(icons[0], icons[1]); self.assertNotEqual(icons[0], icons[2])
        self.assertEqual(native, [o.ViewObject.Icon.pixmap(32, 32).toImage() for o in features])
        self.assertEqual(before, [(o.Name, o.Label, o.ID, o.Shape.Volume, o.Visibility) for o in features])
        self.assertEqual(self.doc.UndoCount, undo)
        item = self.item(features[-1]); tree = self.panel.trees[2]; tree.setCurrentItem(item); settle()
        selected = Gui.Selection.getSelectionEx('', 0)
        self.assertEqual(len(selected), 1)
        self.assertEqual((selected[0].DocumentName, selected[0].ObjectName, selected[0].SubElementNames[0]),
                         item.data(0, panel._ROLE).selection)
        row = item.data(0, panel._ROLE); shown = panel.history_visible(self.owner, features[-1])
        self.panel.toggle_history_visibility(row); settle()
        self.assertNotEqual(panel.history_visible(self.owner, features[-1]), shown)
        self.doc.undo(); settle(); self.assertEqual(panel.history_visible(self.owner, features[-1]), shown)
        Gui.Selection.clearSelection(); self.panel.refresh(); settle()
        self.panel.grab().save(str(Path(os.environ['PLUS_TEST_DIR']) / 'installed-history-operations.png'))

    def test_edit_mode_rename_and_undo_refresh_without_accumulating_suffix(self):
        features, profile = self.fixture(False); first, feature = features
        identity = feature.ID; undo = self.doc.UndoCount
        extrusion.save(self.doc, [(profile, '')], {'target': (first, '')},
                       {'length': 4., 'operation': 'Subtract', 'reverse': True}, feature)
        settle(); self.assertEqual(feature.ID, identity)
        self.assertEqual(self.item(feature).text(panel.HistoryTree.FEATURE_NAME), 'Extrude_02_(subtract)')
        self.assertEqual(self.doc.UndoCount, undo + 1)
        self.doc.undo(); settle(); self.assertEqual(self.item(feature).text(panel.HistoryTree.FEATURE_NAME), 'Extrude_02_(add)')
        with document.transaction(self.doc, 'Rename feature'):feature.Label = 'Bore (revision A)'
        settle(); self.assertEqual(self.item(feature).text(panel.HistoryTree.FEATURE_NAME), 'Extrude_02_(add)')
        self.panel.refresh(); self.assertEqual(feature.Label, 'Bore (revision A)')
        self.assertEqual(self.item(feature).text(panel.HistoryTree.NICKNAME), 'Bore (revision A)')

    def test_history_rename_edits_label_and_preserves_feature_id(self):
        profile = self.circle(5); self.panel.refresh(); settle()
        tree = self.panel.trees[2]; nick = tree.NICKNAME
        self.assertEqual([tree.headerItem().text(i) for i in (nick, tree.FEATURE_NAME)], ['Nickname', 'Feature name'])
        self.assertFalse(tree.isHeaderHidden())
        original = profile.Name, profile.Label, profile.ID
        undo = self.doc.UndoCount
        for accepted in (False, True):
            tree.setCurrentItem(self.item(profile))
            QtTest.QTest.keyClick(tree, QtCore.Qt.Key_F2)
            field = tree.findChild(QtWidgets.QLineEdit, 'HistoryNicknameEditor')
            self.assertTrue(field.isVisible())
            field.setText('Terminal housing')
            QtTest.QTest.keyClick(field, QtCore.Qt.Key_Return if accepted else QtCore.Qt.Key_Escape)
            settle()
            self.assertEqual(self.item(profile).text(tree.FEATURE_NAME), 'Sketch_01')
            self.assertEqual(self.item(profile).text(nick), 'Terminal housing' if accepted else original[1])
            self.assertEqual(self.doc.UndoCount, undo + int(accepted))
        self.doc.undo(); settle()
        self.assertEqual(self.item(profile).text(nick), original[1])
        self.doc.redo(); settle()
        self.assertEqual(self.item(profile).text(nick), 'Terminal housing')
        tree.setCurrentItem(self.item(profile))
        QtTest.QTest.keyClick(tree, QtCore.Qt.Key_F2)
        field = tree.findChild(QtWidgets.QLineEdit, 'HistoryNicknameEditor')
        field.clear()
        QtTest.QTest.keyClick(field, QtCore.Qt.Key_Return)
        settle()
        self.assertEqual(self.item(profile).text(nick), 'Sketch_01')
        self.assertEqual((profile.Name, profile.Label, profile.ID), (original[0], 'Sketch_01', original[2]))

    def test_save_reopen_keeps_raw_labels_and_derived_presentation(self):
        features, _ = self.fixture(); names = [o.Name for o in features]
        operations.set_nickname(features[0], 'Insulating housing', self.item(features[0]).text(panel.HistoryTree.FEATURE_NAME))
        expected = [(o.Label, o.ID, o.Shape.Volume) for o in features]
        path = Path(os.environ['PLUS_TEST_DIR']) / 'HistoryOperations.cadprt'
        document.save_document(self.doc, path); App.closeDocument(self.doc.Name)
        self.doc = document.open_document(path); self.owner = document.validate(self.doc).Definitions[0]
        self.panel = panel.show_panel(); self.panel.tabs.setCurrentIndex(2); self.panel.refresh(); settle()
        reopened = [self.doc.getObject(name) for name in names]
        self.assertEqual(expected, [(o.Label, o.ID, o.Shape.Volume) for o in reopened])
        self.assertEqual([self.item(o).text(panel.HistoryTree.FEATURE_NAME) for o in reopened],
                         ['Extrude_01_(new_body)', 'Extrude_02_(add)', 'Extrude_03_(subtract)'])
        self.assertEqual(self.item(reopened[0]).text(panel.HistoryTree.NICKNAME), 'Insulating housing')
        self.assertEqual(self.doc.UndoCount, 0)

    def test_supported_engine_schema_sheet_and_unknown_settings(self):
        obj = self.owner.newObject('Part::Feature', 'SchemaFixture')
        obj.Shape = Part.makePlane(10, 10)
        for engine in ('Extrude', 'Revolve', 'Loft', 'Thicken'):
            version = 'Plus' + engine + 'Version'; mode = engine + '_operation'; output = engine + '_output'
            obj.addProperty('App::PropertyInteger', version); setattr(obj, version, 1)
            obj.addProperty('App::PropertyString', mode); obj.addProperty('App::PropertyString', output)
            setattr(obj, output, 'Solid')
            for value, suffix in (('New Solid', 'new body'), ('Add', 'add'), ('Subtract', 'subtract')):
                setattr(obj, mode, value); self.assertEqual(operations.describe(obj), (value, suffix))
            setattr(obj, mode, 'New Solid'); setattr(obj, output, 'Sheet')
            self.assertEqual(operations.describe(obj), ('New Solid', 'new surface'))
            setattr(obj, mode, 'Subtract'); self.assertIsNone(operations.describe(obj))
            setattr(obj, version, 99); self.assertIsNone(operations.describe(obj))
            for prop in (version, mode, output):obj.removeProperty(prop)
        obj.Label = 'Extrude Add Subtract (new body)'
        self.assertIsNone(operations.describe(obj))
        icon = obj.ViewObject.Icon; text, unchanged = operations.presentation(obj, obj.Label, icon)
        self.assertEqual(text, obj.Label); self.assertEqual(unchanged.cacheKey(), icon.cacheKey())

    def test_native_additive_predecessor_subtractive_and_surface(self):
        body = self.owner.newObject('PartDesign::Body', 'NativeBody')
        first = body.newObject('PartDesign::AdditiveBox', 'FirstBox')
        first.Length = 10; first.Width = 10; first.Height = 10; self.doc.recompute()
        self.assertEqual(operations.describe(first), ('New Solid', 'new body'))
        second = body.newObject('PartDesign::AdditiveBox', 'SecondBox')
        second.Length = 12; second.Width = 10; second.Height = 10; self.doc.recompute()
        self.assertEqual(second.BaseFeature, first)
        self.assertEqual(operations.describe(second), ('Add', 'add'))
        cut = body.newObject('PartDesign::SubtractiveBox', 'CutBox')
        self.assertEqual(operations.describe(cut), ('Subtract', 'subtract'))
        sheet = self.owner.newObject('Part::Extrusion', 'NativeExtrusion'); sheet.Solid = False
        self.assertEqual(operations.describe(sheet), ('New Solid', 'new surface'))
        sheet.Solid = True; self.assertEqual(operations.describe(sheet), ('New Solid', 'new body'))
        unknown = self.owner.newObject('Part::Feature', 'Unknown')
        second.BaseFeature = unknown
        self.assertIsNone(operations.describe(second))

    def test_icon_cache_and_untouched_coordinate_and_sketch_rows(self):
        profile = self.circle(5); self.panel.refresh(); settle()
        self.assertEqual(self.item(profile).text(panel.HistoryTree.FEATURE_NAME), 'Sketch_01')
        self.assertEqual(self.item(profile).text(panel.HistoryTree.NICKNAME), 'Sketch_01')
        self.assertIsNone(operations.describe(profile))
        for obj in self.owner.Origin.OriginFeatures:self.assertIsNone(operations.describe(obj))
        icon = Gui.getIcon('PartDesign_Pad'); original = icon.pixmap(32, 32).toImage()
        new = operations.colored(icon, 'New Solid'); add = operations.colored(icon, 'Add')
        self.assertEqual(new.cacheKey(), add.cacheKey())
        self.assertNotEqual(new.pixmap(32, 32).toImage(), operations.colored(icon, 'Subtract').pixmap(32, 32).toImage())
        self.assertEqual(original, icon.pixmap(32, 32).toImage())
        self.assertLessEqual(len(operations._icons), 256)
        # Bright yellow highlights can exceed an 8-bit channel after shading.
        # Check the renderer's diagnostics, not just final pixel similarity.
        image = QtGui.QImage(16, 16, QtGui.QImage.Format_ARGB32)
        image.fill(QtGui.QColor(254, 250, 224))
        messages = []; previous = QtCore.qInstallMessageHandler(lambda kind, context, text: messages.append(text))
        try:
            bright = operations.colored(QtGui.QIcon(QtGui.QPixmap.fromImage(image)), 'New Solid')
            pixel = bright.pixmap(16, 16).toImage().pixelColor(0, 0)
        finally:
            QtCore.qInstallMessageHandler(previous)
        self.assertEqual(messages, []); self.assertEqual(pixel.red(), 255)
        self.assertEqual(pixel.alpha(), 255)
