# SPDX-License-Identifier: LGPL-2.1-or-later
"""Direct-parent locks: pose, ownership, native solving and persistence."""
import unittest
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtTest, QtWidgets
from freecad_plus import fixed_parent as ground, constraints, document, hierarchy, panel
import TestAssemblyConstraints as baseline


class TestFixedToParent(unittest.TestCase):
    def setUp(self):
        baseline.TestAssemblyConstraints.setUp(self)
        ground.install()
        self.body = self.child.newObject('Part::Feature', 'GroundGeometry')
        self.body.Shape = Part.makeBox(3, 4, 5)
        self.link.LinkPlacement = App.Placement(App.Vector(23, -14, 7), App.Rotation(27, 13, 41))
        self.nested.LinkPlacement = App.Placement(App.Vector(-3, 5, 11), App.Rotation(12, 34, 19))
        self.doc.recompute()

    def tearDown(self):
        baseline.TestAssemblyConstraints.tearDown(self)

    def assert_pose(self, actual, expected):
        self.assertTrue(actual.isSame(expected, 1e-7), '%s != %s' % (actual, expected))

    def test_native_button_applies_without_task_or_movement(self):
        Gui.activateWorkbench('AssemblyWorkbench')
        pose = App.Placement(self.link.LinkPlacement)
        Gui.Selection.addSelection(self.doc.Name, self.root.Name,
                                   self.root.Group[0].Name + '.' + self.link.Name + '.')
        self.assertTrue(ground.Command().IsActive())
        Gui.runCommand(ground.COMMAND, 0)
        self.assertFalse(Gui.Control.activeDialog())
        joint, = constraints.joints(self.owner)
        self.assertTrue(ground.is_ground(joint))
        self.assertEqual(joint.ConstraintType, ground.TITLE)
        self.assert_pose(self.link.LinkPlacement, pose)
        self.assertEqual(constraints.solver_for(self.owner).solve(), 0)
        self.assert_pose(self.link.LinkPlacement, pose)
        self.assertIsNone(constraints.open_task(joint=joint))
        self.assertTrue(joint.ViewObject.Proxy.doubleClicked(joint.ViewObject))
        self.assertFalse(Gui.Control.activeDialog())
        self.assertAlmostEqual(self.body.Shape.Volume, 60)

    def test_multiple_children_atomic_undo_redo_and_idempotence(self):
        other = hierarchy.add_instance(self.owner, self.grand)
        other.LinkPlacement = App.Placement(App.Vector(-20, 9, 17), App.Rotation(42, -12, 8))
        poses = [App.Placement(o.LinkPlacement) for o in (self.link, other)]
        joints = ground.create([self.link, other, self.link])
        names = [j.Name for j in joints]
        self.assertEqual(len(joints), 2)
        self.assertEqual([j.Name for j in ground.create([self.link, other])], names)
        self.assertEqual(constraints.solver_for(self.owner).solve(), 0)
        for obj, pose in zip((self.link, other), poses): self.assert_pose(obj.LinkPlacement, pose)
        self.doc.undo(); self.doc.recompute()
        self.assertFalse(constraints.joints(self.owner))
        self.doc.redo(); self.doc.recompute()
        self.assertEqual([j.Name for j in constraints.joints(self.owner)], names)
        for obj, pose in zip((self.link, other), poses): self.assert_pose(obj.LinkPlacement, pose)

    def test_nested_selection_uses_direct_parent_not_active_ancestor(self):
        self.dock.activate_assembly(self.owner)
        path = self.root.Group[0].Name + '.' + self.link.Name + '.' + self.nested.Name + '.'
        Gui.Selection.addSelection(self.doc.Name, self.root.Name, path)
        self.assertEqual(ground.selected_links(), [self.nested])
        poses = [App.Placement(o.LinkPlacement) for o in (self.link, self.nested)]
        joints = ground.create([self.link, self.nested])
        self.assertEqual(joints[0].Reference1[0], self.owner.Origin)
        self.assertEqual(joints[1].Reference1[0], self.child.Origin)
        for owner in (self.owner, self.child): self.assertEqual(constraints.solver_for(owner).solve(), 0)
        for obj, pose in zip((self.link, self.nested), poses): self.assert_pose(obj.LinkPlacement, pose)
        self.doc.undo(); self.doc.recompute()
        self.assertFalse(constraints.joints(self.owner))
        self.assertFalse(constraints.joints(self.child))

    def test_parent_motion_and_solver_restore_local_pose(self):
        pose = App.Placement(self.nested.LinkPlacement)
        ground.create([self.nested])
        moved = App.Placement(App.Vector(100, 200, -50), App.Rotation(55, 25, 70))
        self.link.LinkPlacement = moved
        self.nested.LinkPlacement = App.Placement(App.Vector(-50, 4, 9), App.Rotation())
        self.doc.recompute()
        self.assertEqual(constraints.solver_for(self.child).solve(), 0)
        self.assert_pose(self.link.LinkPlacement, moved)
        self.assert_pose(self.nested.LinkPlacement, pose)
        self.assert_pose(self.link.LinkPlacement * self.nested.LinkPlacement, moved * pose)

    def test_repeated_parent_occurrences_share_definition_lock(self):
        other = hierarchy.add_instance(self.owner, self.child)
        other.LinkPlacement.Base = App.Vector(90, 0, 0)
        for link in (self.link, other):
            Gui.Selection.addSelection(self.doc.Name, self.root.Name,
                self.root.Group[0].Name + '.' + link.Name + '.' + self.nested.Name + '.')
        self.assertEqual(ground.selected_links(), [self.nested])
        ground.create(ground.selected_links())
        self.assertEqual(len(constraints.joints(self.child)), 1)
        self.assertFalse(constraints.joints(self.owner))

    def test_face_selection_resolves_component_not_geometry(self):
        Gui.Selection.addSelection(self.doc.Name, self.root.Name,
            self.root.Group[0].Name + '.' + self.link.Name + '.' + self.body.Name + '.Face1')
        self.assertEqual(ground.selected_links(), [self.link])

    def test_save_reopen_delete_and_undo(self):
        pose = App.Placement(self.link.LinkPlacement)
        joint, = ground.create([self.link])
        names = (self.owner.Name, self.link.Name, joint.Name)
        identity = joint.ID
        path = self.output / 'Grounded.cadprt'
        document.save_document(self.doc, path)
        App.closeDocument(self.doc.Name)
        self.doc = document.open_document(path)
        self.owner, self.link, joint = [self.doc.getObject(name) for name in names]
        self.assertTrue(ground.is_ground(joint))
        self.assertEqual(joint.ID, identity)
        self.assertEqual(joint.ViewObject.Proxy.getIcon(), ':/icons/Assembly_ToggleGrounded.svg')
        self.link.LinkPlacement = App.Placement()
        self.doc.recompute()
        self.assertEqual(constraints.solver_for(self.owner).solve(), 0)
        self.assert_pose(self.link.LinkPlacement, pose)
        constraints.remove(joint)
        self.assertFalse(constraints.joints(self.owner))
        self.doc.undo(); self.doc.recompute()
        self.assertEqual(self.doc.getObject(names[2]).ID, identity)

    def test_invalid_selection_is_atomic(self):
        before = {o.Name: o.ID for o in self.doc.Objects}
        for bad in (self.body, self.root.Group[0], self.child):
            with self.assertRaises(ValueError): ground.create([self.link, bad])
            self.assertEqual({o.Name: o.ID for o in self.doc.Objects}, before)
        self.assertFalse(ground.Command().IsActive())

    def test_creation_with_existing_constraints_preserves_pose(self):
        constraints.create(self.owner, 'Revolute',
                           [baseline.ref(self.owner.Origin), baseline.ref(self.link)])
        self.link.LinkPlacement = App.Placement(App.Vector(), App.Rotation(App.Vector(0,0,1), 32))
        self.doc.recompute()
        pose = App.Placement(self.link.LinkPlacement)
        ground.create([self.link])
        self.assert_pose(self.link.LinkPlacement, pose)
        self.assertEqual(constraints.solver_for(self.owner).solve(), 0)
        self.assert_pose(self.link.LinkPlacement, pose)

    def test_transformed_parent_definition_keeps_local_coordinates(self):
        self.child.Placement = App.Placement(App.Vector(35, -21, 9), App.Rotation(19, 44, 61))
        pose = App.Placement(self.nested.LinkPlacement)
        ground.create([self.nested])
        self.assertEqual(constraints.solver_for(self.child).solve(), 0)
        self.assert_pose(self.nested.LinkPlacement, pose)

    def test_multiple_documents_and_failed_batch_rollback(self):
        from unittest.mock import patch
        from freecad_plus import fixed_parent_feature
        other_doc = document.new_document('OtherGroundAssembly')
        other_owner = document.validate(other_doc).Definitions[0]
        definition = hierarchy.create_definition(other_doc, 'Other child')
        other = hierarchy.add_instance(other_owner, definition)
        other.LinkPlacement = App.Placement(App.Vector(16, 17, 18), App.Rotation(11, 22, 33))
        before = {doc.Name: {obj.Name: obj.ID for obj in doc.Objects} for doc in (self.doc, other_doc)}
        native = fixed_parent_feature.GroundJoint
        calls = []
        def fail_second(*args):
            calls.append(args)
            if len(calls) == 2: raise ValueError('Injected batch failure')
            return native(*args)
        with patch.object(fixed_parent_feature, 'GroundJoint', side_effect=fail_second):
            with self.assertRaisesRegex(ValueError, 'Injected batch failure'):
                ground.create([self.link, other])
        self.assertFalse(App.getActiveTransaction())
        for doc in (self.doc, other_doc):
            self.assertEqual({obj.Name: obj.ID for obj in doc.Objects}, before[doc.Name])
        joints = ground.create([self.link, other])
        self.assertEqual([j.Document for j in joints], [self.doc, other_doc])
        self.assertFalse(App.getActiveTransaction())
        for owner in (self.owner, other_owner):
            self.assertEqual(constraints.solver_for(owner).solve(), 0)
        other_doc.undo(); self.doc.undo()
        for owner in (self.owner, other_owner): self.assertFalse(constraints.joints(owner))

    def test_toolbar_matches_approved_single_button(self):
        from freecad_plus import toolbars, ui_modes
        Gui.activateWorkbench('AssemblyWorkbench')
        ui_modes.apply_modes()
        ribbon = toolbars._controller
        ribbon.apply(True); ribbon.refresh()
        Gui.Selection.addSelection(self.link)
        Gui.updateGui(); QtTest.QTest.qWait(150)
        buttons = ribbon.host.findChildren(QtWidgets.QToolButton, 'Plus_' + ground.COMMAND)
        self.assertEqual(len(buttons), 1)
        self.assertTrue(buttons[0].isVisible())
        self.assertEqual(buttons[0].defaultAction().text(), ground.TITLE)
        self.assertIsNone(buttons[0].menu())
        self.assertTrue(ribbon.host.grab().save(str(self.output / 'installed-toolbar.png')))
        buttons[0].click()
        self.assertEqual(len(constraints.joints(self.owner)), 1)
        self.assertFalse(Gui.Control.activeDialog())
