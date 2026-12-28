# SPDX-License-Identifier: LGPL-2.1-or-later
"""Bodies Only: real native picking, shared contexts and persisted authored state."""
import json
from pathlib import Path
import unittest
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtTest, QtWidgets, QtOpenGLWidgets
from freecad_plus import document, display, editing, hierarchy, panel, isolation
import TestComponentPanel as fixtures
from TestUnusedModels import visibility, TestUnusedModels

settle = fixtures.settle


def content(owner):
    doc = owner.Document
    wire = doc.addObject('Part::Feature', 'DisplayCurve')
    wire.Shape = Part.makeLine(App.Vector(8, -2, 1), App.Vector(8, 2, 1))
    owner.addObject(wire)
    face = doc.addObject('Part::Feature', 'DisplaySheet')
    face.Shape = Part.makePlane(2, 2, App.Vector(12, 0, 1))
    owner.addObject(face)
    solid = doc.addObject('Part::Feature', 'DisplaySolid')
    solid.Shape = Part.makeBox(2, 2, 2, App.Vector(16, 0, 0))
    owner.addObject(solid)
    doc.recompute()
    return wire, face, solid


def hit(view, x, y=0):
    return view.getObjectInfoRay(App.Vector(x, y, 30), App.Vector(0, 0, -1))


class TestComponentBodiesOnly(unittest.TestCase):
    def setUp(self):
        fixtures.TestComponentPanel.setUp(self)
        main = Gui.getMainWindow()
        main.hide(); main.showNormal(); QtTest.QTest.qWait(200)
        # The watchdog desktop can have a model view without an active MDI child.
        area = main.findChild(QtWidgets.QMdiArea)
        viewport = Gui.activeDocument().activeView().graphicsView()
        area.setActiveSubWindow(next(w for w in area.subWindowList() if w.isAncestorOf(viewport)))
        for definition in self.root.Definitions:
            definition.Origin.Visibility = False
        settle()
    tearDown = fixtures.TestComponentPanel.tearDown
    rows = fixtures.TestComponentPanel.rows
    occurrence = fixtures.TestComponentPanel.occurrence
    external_fixture = TestUnusedModels.external_fixture

    def test_drive_gearbox_shaft_child_matrix(self):
        from freecad_plus import planes
        import Sketcher
        editing.edit((self.first,))
        xy = next(p for p in self.parent.Origin.OriginFeatures if p.Role == 'XY_Plane')
        datum = planes.save(self.doc, [(xy, '')], 13.)
        wire, sheet, solid = content(self.parent)
        sketch = self.parent.newObject('Sketcher::SketchObject', 'GearboxLayout')
        sketch.addGeometry(Part.Circle(App.Vector(), App.Vector(0,0,1), 8), False)
        datum.Visibility = sketch.Visibility = True
        self.doc.recompute()
        self.assertTrue(datum.Shape.Faces)
        child_wire, child_sheet, child_solid = content(self.child)
        drive = hierarchy.create_definition(self.doc, 'Drive assembly')
        gearbox = hierarchy.add_instance(drive, self.parent)
        placement = hierarchy.add_instance(self.root, drive)
        top = (placement,)
        first = top + (gearbox,)
        route = first + (self.nested,)
        def hidden(path):
            return hierarchy.subname(path) in paths
        display.set_state(drive, gearbox, part_type='Bodies Only')
        for kind in display.TYPES:
            display.set_state(self.parent, self.nested, part_type=kind)
            for active, branch in ((drive, top), (self.parent, first)):
                editing.edit(branch)
                settle()
                paths = display.hidden_paths(self.doc, active, branch)
                self.assertEqual(display.state(self.nested)[0], kind)
                for item in (datum, sketch, wire):
                    self.assertEqual(hidden(first + (item,)), active == drive, (kind, item.Name, paths))
                for item in (sheet, solid):
                    self.assertFalse(hidden(first + (item,)))
                self.assertEqual(hidden(route), kind == 'Empty' or (kind == 'Reference' and active == drive))
                self.assertEqual(hidden(route + (child_wire,)), kind == 'Bodies Only')
                for item in (child_sheet, child_solid):
                    self.assertFalse(hidden(route + (item,)))
        # Use the original two routes for independent native picking below.
        editing.edit_file(self.doc)
        display.set_state(self.root, placement, part_type='Empty')
        # A native viewport ray over empty space intersects only the
        # face-backed datum, never the sheet at z=1 or a body.
        display.set_state(self.parent,self.nested,part_type='Full Component')
        editing.edit_file(self.doc); settle()
        view = Gui.activeDocument().activeView()
        self.assertIsNone(hit(view, 4, 4))
        self.assertIsNotNone(hit(view, 12.3, .3))
        self.assertIsNotNone(hit(view, 16.3, .3))
        display.set_state(self.root, self.first, part_type='Full Component'); settle()
        self.assertIsNotNone(hit(view, 4, 4))
        self.assertTrue(datum.Visibility and sketch.Visibility)

    def test_nested_edit_retains_ancestor_bodies_only_filter(self):
        wire, face, solid = content(self.parent)
        self.parent.Origin.Visibility=True
        self.child.Origin.Visibility=False
        editing.edit((self.first,self.nested));settle()
        view=Gui.activeDocument().activeView()
        paths=display.hidden_paths(self.doc,self.child,(self.first,self.nested))
        ancestor=hierarchy.subname((self.first,))
        self.assertIn(ancestor+self.parent.Origin.Name+'.',paths)
        self.assertIn(ancestor+wire.Name+'.',paths)
        self.assertIsNone(hit(view,8))
        self.assertIsNotNone(hit(view,16.3,.3))
        # Explicit Full Component on an ancestor remains an intentional choice.
        display.set_state(self.root,self.first,part_type='Full Component');settle()
        self.assertIsNotNone(hit(view,8))
        self.assertTrue(self.parent.Origin.Visibility)

    def test_shared_body_history_and_full_override(self):
        wire, face, solid = content(self.child)
        body = self.pad.getParentGeoFeatureGroup()
        sketch = self.doc.addObject('Sketcher::SketchObject', 'VisibleHistorySketch')
        body.addObject(sketch)
        sketch.addGeometry(Part.LineSegment(App.Vector(5, -2, 1), App.Vector(5, 2, 1)), False)
        body.Tip = self.pad
        self.doc.recompute(); sketch.Visibility = True
        editing.edit((self.first, self.nested)); settle()
        view = Gui.activeDocument().activeView()
        ids = {o.Name: o.ID for o in self.doc.Objects}; vis = visibility(self.doc)
        self.assertIsNotNone(hit(view, 8)); self.assertIsNotNone(hit(view, 5))
        self.assertIsNone(hit(view, 33)); self.assertIsNone(hit(view, 30))
        editing.edit((self.first,)); settle()
        display.set_state(self.parent, self.nested, part_type='Full Component'); settle()
        for x in (5, 8, 30, 33): self.assertIsNotNone(hit(view, x))
        display.set_state(self.parent, self.nested, part_type='Bodies Only'); settle()
        for x in (5, 8, 30, 33): self.assertIsNone(hit(view, x))
        for x in (.3, 12.3, 16.3, 25.3, 37.3, 41.3):
            self.assertIsNotNone(hit(view, x, .3))
        self.doc.undo(); self.doc.recompute(); settle()
        self.assertIsNotNone(hit(view, 8)); self.assertIsNotNone(hit(view, 5))
        # Undo restored the saved Full Component choice. Start both views
        # with the same saved filter and edit a different route in each.
        display.set_state(self.parent, self.nested, part_type='Bodies Only')
        editing.edit((self.first,self.nested)); settle()
        other = self.widget.open_row(self.occurrence((self.second, self.nested)).data(0, panel._ROLE)); settle()
        self.assertIsNotNone(hit(other, 33)); self.assertIsNone(hit(other, 8))
        self.assertIsNotNone(hit(view, 8)); self.assertIsNone(hit(view, 33))
        # An explicit nested Full Component choice survives a Bodies Only parent.
        display.set_state(self.parent, self.nested, part_type='Full Component')
        editing.edit_file(self.doc); settle()
        for x in (5, 8, 30, 33): self.assertIsNotNone(hit(other, x))
        self.pad.Length = 7; self.doc.recompute(); settle()
        self.assertIsNotNone(hit(other, .3, .3))
        self.assertEqual(body.Tip, self.pad)
        self.assertEqual(visibility(self.doc), vis)
        self.assertEqual({o.Name: o.ID for o in self.doc.Objects}, ids)
        self.assertEqual(self.widget.message.text(), '')

    def test_bodies_only_native_sketch_editor(self):
        editing.edit((self.first, self.nested))
        self.assertEqual(display.state(self.nested)[0], 'Bodies Only')
        gui = Gui.getDocument(self.doc.Name)
        path = hierarchy.subname((self.first, self.nested))
        body = self.pad.getParentGeoFeatureGroup()
        self.assertTrue(gui.setEdit(self.root, 0, path + body.Name + '.' + self.sketch.Name + '.'))
        try:
            settle()
            self.assertEqual(gui.getInEdit().Object, self.sketch)
            self.assertEqual(self.widget.message.text(), '')
        finally:
            gui.resetEdit(); settle()
        self.assertEqual(editing.context_path(self.doc), (self.child, (self.first, self.nested)))
        self.assertTrue(self.pad.Shape.isValid())
        self.assertEqual(self.widget.message.text(), '')

    def test_persistence_native_visibility_and_cleanup(self):
        wire, face, solid = content(self.child)
        editing.edit((self.first,)); settle()
        view = Gui.activeDocument().activeView()
        self.assertIsNone(hit(view, 8)); self.assertIsNotNone(hit(view, 16.3, .3))
        vis = visibility(self.doc); ids = {o.Name:o.ID for o in self.doc.Objects}
        document.save_document(self.doc, self.output/'Bodies.cadprt'); settle()
        expected = {'ids':ids, 'visibility':vis, 'child':self.child.Name,
                    'first':self.first.Name, 'nested':self.nested.Name}
        (self.output/'expected.json').write_text(json.dumps(expected))
        count = self.widget.refresh_count
        QtTest.QTest.qWait(250); self.assertEqual(self.widget.refresh_count, count)
        self.widget.dispose(); self.widget.close(); settle()
        self.assertIsNotNone(hit(view, 8)); self.assertIsNotNone(hit(view, 33))
        self.assertEqual(visibility(self.doc), vis)
        self.assertEqual({o.Name:o.ID for o in self.doc.Objects}, ids)

    def test_unused_self_nested_and_undo(self):
        content(self.unused)
        child = hierarchy.add_instance(self.unused, self.child,
            App.Placement(App.Vector(25, 0, 0), App.Rotation()))
        content(self.child)
        editing.edit_unused(self.doc, self.unused); settle()
        view = Gui.activeDocument().activeView(); vis = visibility(self.doc)
        self.assertIsNotNone(hit(view, 8)); self.assertIsNone(hit(view, 33))
        self.assertIsNotNone(hit(view, 25.3, .3))
        with self.assertRaisesRegex(ValueError, 'direct child'):
            display.set_state(self.unused, part_type='Bodies Only')
        display.set_state(self.unused, child, part_type='Full Component'); settle()
        self.assertIsNotNone(hit(view, 8)); self.assertIsNotNone(hit(view, 33))
        for x in (12.3, 16.3, 25.3, 37.3, 41.3): self.assertIsNotNone(hit(view, x, .3))
        self.doc.undo(); self.doc.recompute(); settle()
        self.assertIsNone(hit(view, 33))
        display.set_state(self.unused, child, part_type='Empty'); settle()
        self.assertIsNone(hit(view, 25.3, .3))
        display.set_state(self.unused, child, part_type='Reference'); settle()
        self.assertIsNotNone(hit(view, 33))
        self.assertEqual(visibility(self.doc), vis)
        self.assertIsNotNone(isolation.current(view))
        self.assertEqual(self.widget.message.text(), '')

    def test_external_unused_source_owned_filter(self):
        source, definition = self.external_fixture()
        content(definition)
        editing.edit_unused(self.doc, definition); settle()
        view = Gui.activeDocument().activeView(); vis = visibility(source)
        ids = {o.Name:o.ID for o in self.doc.Objects}
        self.assertIsNotNone(hit(view, 8))
        with self.assertRaisesRegex(ValueError, 'direct child'):
            display.set_state(definition, part_type='Bodies Only')
        self.assertIsNotNone(hit(view, 8))
        self.assertEqual(visibility(source), vis)
        self.assertEqual({o.Name:o.ID for o in self.doc.Objects}, ids)
        self.assertFalse(any('PlusSelfPartType' in o.PropertiesList for o in self.doc.Objects))
        self.assertIsNotNone(isolation.current(view))
        self.assertEqual(self.widget.message.text(), '')


def verify_fresh_process(output):
    folder = Path(output)/'test_persistence_native_visibility_and_cleanup'
    expected = json.loads((folder/'expected.json').read_text())
    doc = document.open_document(folder/'Bodies.cadprt')
    widget = panel.show_panel()
    try:
        assert {o.Name:o.ID for o in doc.Objects} == expected['ids']
        assert visibility(doc) == expected['visibility']
        editing.edit((doc.getObject(expected['first']),))
        settle(); view = Gui.activeDocument().activeView()
        assert hit(view, 8) is None and hit(view, 33) is None
        for x in (.3, 12.3, 16.3, 25.3): assert hit(view, x, .3) is not None
        # Inspect normal framebuffer images from the same settled view; no special grab.
        from TestComponentFading import capture
        view.setAnimationEnabled(False); view.viewTop(); view.fitAll()
        Gui.getMainWindow().hide(); Gui.getMainWindow().showNormal(); QtTest.QTest.qWait(200)
        capture(view, folder/'bodies_only.png')
        display.set_state(doc.getObject(expected['first']).LinkedObject, doc.getObject(expected['nested']),
                          part_type='Full Component'); settle()
        assert hit(view, 8) is not None and hit(view, 33) is not None
        capture(view, folder/'full_component.png')
        assert visibility(doc) == expected['visibility']
    finally:
        widget.close(); settle(); App.closeDocument(doc.Name)
