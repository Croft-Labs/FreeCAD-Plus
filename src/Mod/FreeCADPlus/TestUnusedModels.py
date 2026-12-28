# SPDX-License-Identifier: LGPL-2.1-or-later
"""Unused-definition editing, transient display and save/recovery acceptance."""
import json
import os
from pathlib import Path
import unittest

import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore, QtTest, QtWidgets, QtOpenGLWidgets
from pivy import coin
from freecad_plus import document, hierarchy, editing, external, panel, isolation, display
import TestComponentPanel as panel_tests
from TestComponentPanel import settle


def visibility(doc):
    return {obj.Name: bool(obj.Visibility) for obj in doc.Objects if hasattr(obj, 'Visibility')}


class TestUnusedModels(unittest.TestCase):
    setUp = panel_tests.TestComponentPanel.setUp
    tearDown = panel_tests.TestComponentPanel.tearDown
    rows = panel_tests.TestComponentPanel.rows
    model = panel_tests.TestComponentPanel.model
    occurrence = panel_tests.TestComponentPanel.occurrence
    click = panel_tests.TestComponentPanel.click

    def activate(self):
        self.click(0, self.model(self.unused), double=True)
        self.assertEqual(editing.context_path(self.doc), (self.unused, ()))
        return isolation.current(Gui.activeDocument().activeView())

    def geometry(self):
        sketch = editing.new_sketch(self.doc)
        sketch.addGeometry(Part.Circle(App.Vector(), App.Vector(0, 0, 1), 3), False)
        sketch.Document.recompute()
        pad = editing.pad(self.doc, sketch, 7)
        settle()
        return sketch, pad

    def test_editing_unused_keeps_assembly_root_and_restores_display(self):
        original = visibility(self.doc)
        ids = {o.Name: o.ID for o in self.doc.Objects}
        undo = self.doc.UndoCount
        assembly_ref = self.widget.trees[1].topLevelItem(0).data(0, panel._ROLE).ref
        session = self.activate()
        self.assertIsNotNone(session)
        rows = self.rows(1)
        temp = [(item, row) for item, row in rows if row.kind == 'unused']
        self.assertEqual(len(temp), 0)
        item = self.widget.trees[1].topLevelItem(0)
        # The December activation rule makes an edited catalog definition
        # the assembly root too. It still creates no placement in the host.
        self.assertNotEqual(assembly_ref, panel.identity(self.unused))
        self.assertEqual(item.data(0, panel._ROLE).ref, panel.identity(self.unused))
        self.assertFalse(item.flags() & QtCore.Qt.ItemIsDragEnabled)
        self.assertEqual(self.widget.trees[1].topLevelItemCount(), 1)
        for other, other_row in rows:
            if other_row.kind in ('file', 'occurrence'):
                self.assertTrue(other.flags() & QtCore.Qt.ItemIsSelectable)
                self.assertNotEqual(other.foreground(0).style(), QtCore.Qt.NoBrush)
        self.assertEqual({o.Name: o.ID for o in self.doc.Objects}, ids)
        self.assertEqual(visibility(self.doc), original)
        self.assertEqual(self.doc.UndoCount, undo)
        self.assertTrue(all(switch.whichChild.getValue() == coin.SO_SWITCH_NONE for _, switch in session.hidden))
        # Native show/selection cannot bypass the view's assembly-hiding switch.
        self.first.Visibility = False; self.first.Visibility = original[self.first.Name]
        self.click(1, self.occurrence((self.first,)))
        self.assertEqual(editing.context_path(self.doc), (self.unused, ()))
        self.assertTrue(all(switch.whichChild.getValue() == coin.SO_SWITCH_NONE for _, switch in session.hidden))
        self.click(1, self.occurrence((self.first,)), double=True)
        self.assertTrue(session.closed)
        self.assertIsNone(isolation.current(Gui.activeDocument().activeView()))
        self.assertFalse(any(r.kind == 'unused' for _, r in self.rows(1)))
        self.assertEqual(visibility(self.doc), original)
        # View-local component display may wrap the native object group again
        # after isolation. Verify each provider survives under its new parent.
        for node, switch in session.hidden:
            self.assertLess(session.scene.findChild(switch), 0)
            search = coin.SoSearchAction()
            search.setNode(node)
            search.setSearchingAll(True)
            search.apply(session.scene)
            self.assertIsNotNone(search.getPath(), str(node.getName()))

    def test_modeling_undo_and_save_during_isolation(self):
        original = visibility(self.doc)
        links = [o.Name for o in self.doc.Objects if o.TypeId == 'App::Link']
        self.activate()
        sketch, pad = self.geometry()
        self.assertEqual(pad.Document, self.doc)
        self.assertAlmostEqual(pad.Shape.Volume, 63 * 3.141592653589793)
        self.assertEqual(pad.getParentGeoFeatureGroup().Tip, pad)
        self.assertEqual(document.history(self.doc, self.unused), [sketch, pad])
        self.assertEqual([o.Name for o in self.doc.Objects if o.TypeId == 'App::Link'], links)
        name = pad.Name
        self.doc.undo(); self.doc.recompute(); settle()
        self.assertIsNone(self.doc.getObject(name))
        self.doc.redo(); self.doc.recompute(); settle()
        pad = self.doc.getObject(name)
        saved = document.save_document(self.doc, self.output/'Unused.cadprt')
        self.assertIsNotNone(isolation.current(Gui.activeDocument().activeView()))
        self.assertEqual({name: visibility(self.doc)[name] for name in original}, original)
        expected = {'ids': {o.Name:o.ID for o in self.doc.Objects}, 'visibility': visibility(self.doc),
                    'definition': self.unused.Name, 'pad': pad.Name, 'links': links}
        (self.output/'expected.json').write_text(json.dumps(expected))
        self.widget.close(); App.closeDocument(self.doc.Name)
        self.doc = document.open_document(saved)
        self.widget = panel.show_panel(); settle()
        self.assertEqual(visibility(self.doc), expected['visibility'])
        self.assertEqual({o.Name:o.ID for o in self.doc.Objects}, expected['ids'])
        self.assertFalse(any(r.kind == 'unused' for _, r in self.rows(1)))

    def external_fixture(self):
        if not hasattr(Gui.activeDocument().activeView(), 'setDocumentContext'):
            self.skipTest('Requires the native document-context build')
        document.save_document(self.doc, self.output/'Assembly.cadprt')
        source = document.new_document('Hardware')
        document.validate(source).Definitions[0].Label = 'Hardware assembly'
        definition = hierarchy.create_definition(source, 'Unused screw')
        document.save_document(source, self.output/'Hardware.cadprt')
        external.import_file(self.doc, source)
        document.save_document(self.doc)
        App.setActiveDocument(self.doc.Name); settle()
        return source, definition

    def test_external_unused_selection_edit_undo_save(self):
        source, definition = self.external_fixture()
        original = visibility(source)
        ids = {o.Name:o.ID for o in self.doc.Objects}
        undo = self.doc.UndoCount
        before = editing.context_path(self.doc)
        prefs = App.ParamGet('User parameter:BaseApp/Preferences/TreeView')
        sync = prefs.GetBool('SyncView', True)
        self.click(0, self.model(definition))
        QtTest.QTest.qWait(350)  # Native tree selection synchronization is deferred.
        self.assertEqual(App.ActiveDocument, self.doc)
        self.assertEqual(editing.context_path(self.doc), before)
        self.click(0, self.model(definition), double=True)
        QtTest.QTest.qWait(350)
        self.assertEqual(editing.context_path(self.doc), (definition, ()))
        self.assertEqual(self.widget.trees[2].topLevelItem(0).text(0), 'Unused screw (Hardware)')
        self.assertFalse(any(r.kind == 'unused' for _, r in self.rows(1)))
        self.assertEqual(self.doc.UndoCount, undo)
        sketch, pad = self.geometry()
        self.assertEqual(pad.Document, source)
        name = pad.Name
        source.undo(); source.recompute(); settle()
        self.assertIsNone(source.getObject(name))
        source.redo(); source.recompute(); settle()
        pad = source.getObject(name)
        self.assertAlmostEqual(pad.Shape.Volume, 63 * 3.141592653589793)
        view = Gui.activeDocument().activeView()
        # A pending native rotation can overwrite fitAll's camera/clipping range.
        # Make this test-owned camera deterministic without changing preferences.
        view.setAnimationEnabled(False)
        view.viewAxonometric(); view.fitAll(); QtTest.QTest.qWait(300)
        Gui.Selection.clearSelection()
        viewport = view.graphicsView().viewport()
        QtTest.QTest.mouseClick(viewport, QtCore.Qt.LeftButton, QtCore.Qt.NoModifier, viewport.rect().center())
        QtTest.QTest.qWait(350)
        self.assertTrue(Gui.Selection.getSelectionEx(source.Name), 'The isolated external geometry must remain selectable')
        self.assertEqual(App.ActiveDocument, self.doc)
        self.assertEqual({o.Name:o.ID for o in self.doc.Objects}, ids)
        self.assertEqual({name:visibility(source)[name] for name in original}, original)
        external.save_definition(definition)
        document.save_document(self.doc)
        expected = {'assembly': ids, 'source': {o.Name:o.ID for o in source.Objects},
                    'definition': definition.Name, 'pad': pad.Name, 'source_uid': str(source.Uid)}
        (self.output/'external-expected.json').write_text(json.dumps(expected))
        self.assertEqual(prefs.GetBool('SyncView', True), sync)
        self.assertEqual(App.ActiveDocument, self.doc)
        editing.edit_file(self.doc); settle()
        self.assertFalse(isolation._sessions)

    def test_external_history_native_editors_and_context_guards(self):
        source, definition = self.external_fixture()
        self.widget.edit_row(self.model(definition).data(0, panel._ROLE)); settle()
        sketch, pad = self.geometry()
        gui = Gui.getDocument(self.doc.Name)
        for feature in (sketch, pad):
            item = next(item for item,row in self.rows(2) if row.ref == panel.identity(feature))
            self.click(2, item, double=True)
            QtTest.QTest.qWait(250)
            self.assertIsNotNone(gui.getInEdit(), self.widget.message.text())
            self.assertEqual(gui.getInEdit().Object, feature)
            self.assertEqual(App.ActiveDocument, self.doc)
            with self.assertRaisesRegex(ValueError, 'Finish'):
                editing.edit_file(self.doc)
            if feature == pad:
                length = next(w for w in Gui.getMainWindow().findChildren(QtWidgets.QWidget)
                              if w.objectName() == 'lengthEdit' and w.isVisible())
                self.assertTrue(length.setProperty('rawValue', 9.0))
                buttons = [box.button(QtWidgets.QDialogButtonBox.Ok)
                           for box in Gui.getMainWindow().findChildren(QtWidgets.QDialogButtonBox)]
                ok = next(button for button in buttons if button and button.isVisible())
                QtTest.QTest.mouseClick(ok, QtCore.Qt.LeftButton); settle()
                self.assertIsNone(gui.getInEdit())
                self.assertEqual(pad.Length.Value, 9)
                source.undo(); source.recompute(); settle()
                self.assertEqual(pad.Length.Value, 7)
                source.redo(); source.recompute(); settle()
                self.assertEqual(pad.Length.Value, 9)
            else:
                gui.resetEdit(); settle()
            self.assertEqual(editing.context_path(self.doc), (definition, ()))
        self.assertTrue(pad.Shape.isValid())
        # Ordinary native external-parent calls remain refused without opt-in.
        editing.edit_file(self.doc); settle()
        body = pad.getParentGeoFeatureGroup()
        self.assertFalse(gui.setEdit(definition, 0, body.Name+'.'+sketch.Name+'.'))
        self.assertIsNone(gui.getInEdit())
        view = gui.activeView()
        with self.assertRaises(ValueError):
            view.setDocumentContext(document.validate(source), definition)
        other = document.new_document('Unrelated')
        App.setActiveDocument(self.doc.Name); settle()
        with self.assertRaises(ValueError):
            view.setDocumentContext(self.root, document.validate(other).Definitions[0])
        self.assertIsNone(view.getActiveObject('ExternalEditContext'))

    def test_external_isolation_close_source_and_panel_cleanup(self):
        source, definition = self.external_fixture()
        editing.edit_unused(self.doc, definition); settle()
        sketch, pad = self.geometry()
        view = Gui.activeDocument().activeView()
        session = isolation.current(view)
        editing.edit_feature(self.doc, sketch); settle()
        self.assertIsNotNone(Gui.getDocument(self.doc.Name).getInEdit())
        # Native beforeDelete must close the editor before deleting its source VP.
        App.closeDocument(source.Name); settle()
        self.assertIsNone(Gui.getDocument(self.doc.Name).getInEdit())
        self.assertTrue(session.closed)
        self.assertFalse(isolation._sessions)
        self.widget.close(); settle()
        self.assertIsNone(view.getActiveObject('SelectionContext'))
        self.assertIsNone(view.getActiveObject('ExternalEditContext'))
        self.widget = panel.show_panel()

    def test_external_context_is_per_view_and_rechecks_removed_import(self):
        source, definition = self.external_fixture()
        editing.edit_unused(self.doc, definition); settle()
        first = Gui.activeDocument().activeView()
        Gui.activeDocument().createView('Gui::View3DInventor'); settle()
        second = Gui.activeDocument().activeView()
        self.assertIsNone(second.getActiveObject('ExternalEditContext'))
        self.assertEqual(first.getActiveObject('ExternalEditContext'), definition)
        # Removing the catalog dependency invalidates the first view's context.
        with document.transaction(self.doc, 'Remove import'):
            self.root.Imports = []
            self.root.ImportIdentities = "[]"
        settle()
        self.assertFalse(isolation._sessions)
        self.assertIsNone(first.getActiveObject('ExternalEditContext'))
        self.doc.undo(); self.doc.recompute(); settle()
        self.assertIsNone(first.getActiveObject('ExternalEditContext'))
        self.widget.close(); settle()
        self.assertIsNone(first.getActiveObject('SelectionContext'))
        self.assertIsNone(second.getActiveObject('SelectionContext'))
        self.widget = panel.show_panel()

    def test_isolation_is_per_view_and_panel_close_cleans_up(self):
        first_view = Gui.activeDocument().activeView()
        session = self.activate()
        Gui.activeDocument().createView('Gui::View3DInventor')
        second_view = Gui.activeDocument().activeView()
        editing.edit((self.first,)); settle()
        self.assertIsNone(isolation.current(second_view))
        self.assertIs(isolation.current(first_view), session)
        scene = second_view.getSceneGraph()
        self.assertTrue(any(str(scene.getChild(i).getName()) == 'ObjectGroup' for i in range(scene.getNumChildren())))
        self.widget.close(); settle()
        self.assertTrue(session.closed)
        self.assertFalse(isolation._sessions)
        self.assertEqual(first_view.getActiveObject('PlusEdit'), self.root)
        self.widget = panel.show_panel()

    def test_native_sketch_editor_and_guarded_context_exit(self):
        session = self.activate()
        sketch, pad = self.geometry()
        gui = Gui.getDocument(self.doc.Name)
        body = pad.getParentGeoFeatureGroup()
        self.assertTrue(gui.setEdit(self.unused, 0, body.Name+'.'+sketch.Name+'.'))
        settle()
        self.assertEqual(gui.getInEdit().Object, sketch)
        with self.assertRaisesRegex(ValueError, 'Finish'):
            editing.edit_file(self.doc)
        self.assertFalse(session.closed)
        gui.resetEdit(); settle()
        self.assertEqual(editing.context_path(self.doc), (self.unused, ()))
        self.assertTrue(pad.Shape.isValid())
        editing.edit_file(self.doc); settle()
        self.assertTrue(session.closed)

    def test_removal_and_view_close_discard_transient_state(self):
        session = self.activate()
        name = self.unused.Name
        with document.transaction(self.doc, 'Remove unused definition'):
            self.root.Definitions = [d for d in self.root.Definitions if d != self.unused]
            self.doc.removeObject(name)
        settle()
        self.assertTrue(session.closed)
        self.assertFalse(any(r.kind == 'unused' for _, r in self.rows(1)))
        self.doc.undo(); self.doc.recompute(); settle()
        self.unused = self.doc.getObject(name)
        self.assertIsNotNone(self.unused)
        self.assertFalse(isolation._sessions)
        session = self.activate()
        # Closing the view/doc must detach observers and restore scene nodes safely.
        App.closeDocument(self.doc.Name); settle()
        self.assertTrue(session.closed)
        self.assertFalse(isolation._sessions)


    def test_saved_unused_display_reference_undo_and_persistence(self):
        direct=hierarchy.add_instance(self.unused,self.child)
        branch=hierarchy.add_instance(self.unused,self.parent,App.Placement(App.Vector(25,0,0),App.Rotation()))
        own=self.doc.addObject('Part::Feature','UnusedOwnGeometry')
        own.Shape=Part.makeBox(2,2,2,App.Vector(10,0,0));self.unused.addObject(own)
        self.doc.recompute()
        display.set_state(self.unused,direct,part_type='Reference')
        display.set_state(self.parent,self.nested,part_type='Reference')
        ids={o.Name:o.ID for o in self.doc.Objects};vis=visibility(self.doc)
        self.activate();view=Gui.activeDocument().activeView()
        hit=lambda x:view.getObjectInfoRay(App.Vector(x+.3,.2,20),App.Vector(0,0,-1))
        self.assertIsNotNone(hit(0));self.assertIsNone(hit(25));self.assertIsNotNone(hit(10))
        display.set_state(self.unused,direct,shown=False);settle();self.assertIsNone(hit(0))
        self.doc.undo();self.doc.recompute();settle();self.assertIsNotNone(hit(0))
        display.set_state(self.unused,shown=False);settle()
        self.assertIsNone(hit(0));self.assertIsNone(hit(10))
        display.set_state(self.unused,shown=True);settle();self.assertIsNotNone(hit(10))
        display.set_state(self.unused,direct,part_type='Empty');settle();self.assertIsNone(hit(0))
        with self.assertRaises(ValueError):view.setComponentPreviewHiddenPaths(self.unused,['Missing.'])
        self.assertIsNone(hit(0));self.assertIsNotNone(hit(10))
        self.assertEqual({o.Name:o.ID for o in self.doc.Objects},ids);self.assertEqual(visibility(self.doc),vis)
        document.save_document(self.doc,self.output/'UnusedDisplay.cadprt')
        (self.output/'display-expected.json').write_text(json.dumps({'ids':ids,'visibility':vis,'definition':self.unused.Name}))
        settle()  # Drain the save notification before measuring an idle interval.
        count=self.widget.refresh_count;QtTest.QTest.qWait(250);self.assertEqual(count,self.widget.refresh_count)
        editing.edit_file(self.doc);settle()
        # The shared parent's saved Reference child is excluded in File Edit.
        self.assertIsNone(hit(0));self.assertIsNone(hit(25));self.assertIsNone(hit(10))
        display.set_state(self.parent,self.nested,part_type='Full Component');settle()
        self.assertIsNotNone(hit(0));self.assertIsNotNone(hit(25))
        names=[str(view.getSceneGraph().getChild(i).getName()) for i in range(view.getSceneGraph().getNumChildren())]
        self.assertNotIn('PlusUnusedVisibilityContext',names);self.assertNotIn('PlusUnusedPreview',names)

    def test_unused_filters_do_not_leak_into_placed_view(self):
        direct=hierarchy.add_instance(self.unused,self.child)
        self.activate();view=Gui.activeDocument().activeView()
        other=self.widget.open_row(self.occurrence((self.first,)).data(0,panel._ROLE));settle()
        display.set_state(self.unused,direct,shown=False);settle()
        ray=(App.Vector(.3,.2,20),App.Vector(0,0,-1))
        self.assertIsNone(view.getObjectInfoRay(*ray));self.assertIsNotNone(other.getObjectInfoRay(*ray))
        self.widget.close();settle()
        self.assertIsNotNone(view.getObjectInfoRay(*ray));self.assertIsNotNone(other.getObjectInfoRay(*ray))

    def test_external_unused_saved_child_display(self):
        source,definition=self.external_fixture()
        child=hierarchy.create_definition(source,'External child')
        solid=source.addObject('Part::Feature','ExternalSolid');solid.Shape=Part.makeBox(2,2,2);child.addObject(solid)
        link=hierarchy.add_instance(definition,child);source.recompute()
        ids={o.Name:o.ID for o in self.doc.Objects};vis=visibility(source)
        editing.edit_unused(self.doc,definition);settle();view=Gui.activeDocument().activeView()
        ray=(App.Vector(.3,.2,20),App.Vector(0,0,-1))
        self.assertIsNotNone(view.getObjectInfoRay(*ray))
        undo=source.UndoCount
        display.set_state(definition,link,part_type='Empty');settle();self.assertIsNone(view.getObjectInfoRay(*ray))
        self.assertEqual(source.UndoCount,undo+1)
        # Native linked-document undo adds a mirrored assembly entry. The actual
        # display properties and reversal belong to the defining source document.
        self.assertTrue(any('-> Change component display setting' in name for name in self.doc.UndoNames))
        self.assertFalse(any(display.CHILD[0] in obj.PropertiesList for obj in self.doc.Objects))
        source.undo();source.recompute();settle();self.assertIsNotNone(view.getObjectInfoRay(*ray))
        self.assertEqual(display.state(link),('Bodies Only',True));self.assertEqual(visibility(source),vis)
        self.assertEqual({o.Name:o.ID for o in self.doc.Objects},ids)


def verify_fresh_process(output):
    folder = Path(output)/'test_modeling_undo_and_save_during_isolation'
    expected = json.loads((folder/'expected.json').read_text())
    doc = document.open_document(folder/'Unused.cadprt')
    widget = panel.show_panel(); settle()
    assert {o.Name:o.ID for o in doc.Objects} == expected['ids']
    assert visibility(doc) == expected['visibility']
    assert [o.Name for o in doc.Objects if o.TypeId == 'App::Link'] == expected['links']
    assert not isolation._sessions
    definition = doc.getObject(expected['definition'])
    editing.edit_unused(doc, definition)
    with document.transaction(doc, 'Fresh unused edit'): doc.getObject(expected['pad']).Length = 9
    doc.recompute(); settle()
    assert abs(doc.getObject(expected['pad']).Shape.Volume - 81*3.141592653589793) < 1e-8
    document.save_document(doc, folder/'Unused-edited.cadprt')
    widget.close(); App.closeDocument(doc.Name)


def verify_external_fresh_process(output):
    import hashlib
    folder = Path(output)/'test_external_unused_selection_edit_undo_save'
    expected = json.loads((folder/'external-expected.json').read_text())
    assembly = folder/'Assembly.cadprt'
    checksum = hashlib.sha256(assembly.read_bytes()).hexdigest()
    doc = document.open_document(assembly)
    source = next(d for d in App.listDocuments().values() if str(d.Uid) == expected['source_uid'])
    assert {o.Name:o.ID for o in doc.Objects} == expected['assembly']
    assert {o.Name:o.ID for o in source.Objects} == expected['source']
    definition = source.getObject(expected['definition'])
    widget = panel.show_panel(); settle()
    assert not isolation._sessions
    editing.edit_unused(doc, definition)
    with document.transaction(source, 'Fresh external unused edit'):
        source.getObject(expected['pad']).Length = 9
    source.recompute(); settle()
    assert abs(source.getObject(expected['pad']).Shape.Volume - 81*3.141592653589793) < 1e-8
    external.save_definition(definition)
    assert hashlib.sha256(assembly.read_bytes()).hexdigest() == checksum
    assert App.ActiveDocument == doc
    widget.close(); App.closeDocument(doc.Name); App.closeDocument(source.Name)
    doc = document.open_document(assembly)
    source = next(d for d in App.listDocuments().values() if str(d.Uid) == expected['source_uid'])
    assert source.getObject(expected['pad']).Length.Value == 9
    App.closeDocument(doc.Name); App.closeDocument(source.Name)


def verify_display_fresh_process(output):
    folder=Path(output)/'test_saved_unused_display_reference_undo_and_persistence'
    expected=json.loads((folder/'display-expected.json').read_text())
    doc=document.open_document(folder/'UnusedDisplay.cadprt');widget=None
    try:
        assert {o.Name:o.ID for o in doc.Objects}==expected['ids']
        assert visibility(doc)==expected['visibility']
        widget=panel.show_panel();editing.edit_unused(doc,doc.getObject(expected['definition']));settle()
        view=Gui.activeDocument().activeView()
        for x in (0,25):assert view.getObjectInfoRay(App.Vector(x+.3,.2,20),App.Vector(0,0,-1)) is None
        assert view.getObjectInfoRay(App.Vector(10.3,.2,20),App.Vector(0,0,-1)) is not None
        assert {o.Name:o.ID for o in doc.Objects}==expected['ids']
    finally:
        if widget:widget.close()
        App.closeDocument(doc.Name)


def capture_display_fresh_process(output):
    folder=Path(output)/'test_saved_unused_display_reference_undo_and_persistence'
    expected=json.loads((folder/'display-expected.json').read_text())
    doc=document.open_document(folder/'UnusedDisplay.cadprt');widget=None
    try:
        widget=panel.show_panel();editing.edit_unused(doc,doc.getObject(expected['definition']));settle()
        view=Gui.activeDocument().activeView()
        view.setAnimationEnabled(False);view.viewTop();view.fitAll()
        main=Gui.getMainWindow();main.hide();main.showNormal();QtTest.QTest.qWait(200)
        from TestComponentFading import capture
        capture(view,folder/'unused_filtered_reopened.png')
    finally:
        if widget:widget.close()
        App.closeDocument(doc.Name)
