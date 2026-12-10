# SPDX-License-Identifier: LGPL-2.1-or-later
"""Every native joint type through Plus creation, editing and persistence."""
import math
from pathlib import Path
import unittest
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtTest
import JointObject
import UtilsAssembly
from freecad_plus import constraints, document, hierarchy, panel
import TestAssemblyConstraints as baseline

ref = baseline.ref


class TestAssemblyConstraintTypes(unittest.TestCase):
    def setUp(self):
        baseline.TestAssemblyConstraints.setUp(self)
        self.body = self.child.newObject('Part::Feature', 'Geometry')
        self.body.Shape = Part.makeBox(3, 4, 5)
        self.doc.recompute()
        Gui.activateWorkbench('AssemblyWorkbench')
        self.geometry = self.body.Shape.copy()

    def tearDown(self):
        baseline.TestAssemblyConstraints.tearDown(self)

    def fixture(self, kind):
        if kind not in ('RackPinion', 'Screw', 'Gears', 'Belt'):
            return [ref(self.owner.Origin), ref(self.link)]
        other = hierarchy.add_instance(self.owner, self.grand)
        first_frame = self.owner.Origin
        second_frame = self.owner.Origin
        if kind == 'RackPinion':
            first_frame = self.owner.newObject('Part::Feature', 'RackFrame')
            first_frame.Placement = App.Placement(App.Vector(), App.Rotation(App.Vector(0, 1, 0), 90))
        if kind in ('Gears', 'Belt'):
            second_frame = self.owner.newObject('Part::Feature', 'SecondAxle')
            second_frame.Placement = App.Placement(App.Vector(30, 0, 0), App.Rotation())
        if kind in ('RackPinion', 'Screw'):
            constraints.create(self.owner, 'Slider', [ref(first_frame), ref(self.link)])
        else:
            constraints.create(self.owner, 'Revolute', [ref(self.owner.Origin), ref(self.link)])
        constraints.create(self.owner, 'Revolute', [ref(second_frame), ref(other)])
        return [ref(self.link), ref(other)]

    def configure(self, task, kind):
        if kind == 'Angle':
            task.jForm.angleSpinbox.setProperty('rawValue', 35)
        if kind in ('Distance', 'RackPinion', 'Screw', 'Gears', 'Belt'):
            task.jForm.distanceSpinbox.setProperty('rawValue', 10 if kind != 'Screw' else 4)
        if kind in ('Gears', 'Belt'):
            task.jForm.distanceSpinbox2.setProperty('rawValue', 20)
        for editor in task.shared_panel.editors.values():
            editor.reload()

    def check_relation(self, joint):
        solver = constraints.solver_for(self.owner)
        self.assertEqual(solver.solve(), 0, joint.JointType)
        a = UtilsAssembly.getJcsGlobalPlc(joint.Placement1, joint.Reference1, solver)
        b = UtilsAssembly.getJcsGlobalPlc(joint.Placement2, joint.Reference2, solver)
        z = App.Vector(0, 0, 1)
        az, bz = a.Rotation.multVec(z), b.Rotation.multVec(z)
        kind = joint.JointType
        delta = b.Base - a.Base
        if kind == 'Fixed':
            self.assertTrue(a.isSame(b, 1e-6))
        elif kind in ('Revolute', 'Ball'):
            self.assertLess(delta.Length, 1e-6)
        elif kind in ('Cylindrical', 'Slider'):
            self.assertLess(delta.cross(az).Length, 1e-6)
        elif kind == 'Distance':
            # Whole-component references use the native planar distance mode.
            self.assertAlmostEqual(delta.dot(az), joint.Distance.Value, places=5)
        elif kind == 'Parallel':
            self.assertAlmostEqual(abs(az.dot(bz)), 1, places=6)
        elif kind == 'Perpendicular':
            self.assertAlmostEqual(az.dot(bz), 0, places=6)
        elif kind == 'Angle':
            self.assertAlmostEqual(math.degrees(az.getAngle(bz)), joint.Angle.Value, places=5)
        if kind in ('Revolute', 'Cylindrical', 'Slider'):
            self.assertAlmostEqual(az.dot(bz), 1, places=6)
        self.assertTrue(all(math.isfinite(value) for link in self.owner.Group
                            if link.TypeId == 'App::Link' for value in link.Placement.Base))

    def lifecycle(self, kind):
        refs = self.fixture(kind)
        existing = len(constraints.joints(self.owner))
        Gui.Selection.clearSelection()
        Gui.runCommand('Assembly_CreateJoint' + kind, 0)
        task = JointObject.activeTask
        self.assertIsNotNone(task)
        self.assertFalse(task.apply(), 'Incomplete references must not commit')
        self.configure(task, kind)
        task.refs = refs
        task.updateJoint()
        self.assertIsNone(task.error)
        task.names.field.setText('Test ' + kind)
        self.assertTrue(task.apply(), task.status.text())
        QtTest.QTest.qWait(100)
        # Apply leaves a new draft; cancelling it must retain the accepted joint.
        JointObject.activeTask.reject()
        joint = constraints.joints(self.owner)[-1]
        self.assertEqual(len(constraints.joints(self.owner)), existing + 1)
        self.assertEqual(joint.JointType, kind)
        self.check_relation(joint)
        name, identity = joint.Name, joint.ID
        self.doc.undo(); self.doc.recompute()
        self.assertEqual(len(constraints.joints(self.owner)), existing)
        self.doc.redo(); self.doc.recompute()
        joint = self.doc.getObject(name)
        self.assertEqual(joint.ID, identity)
        self.check_relation(joint)
        task = constraints.open_task(joint=joint)
        self.assertEqual(task.joint.ID, identity)
        task.names.field.setText('Cancelled name')
        task.reject()
        self.assertEqual(joint.Label, 'Test ' + kind)
        task = constraints.open_task(joint=joint)
        task.names.field.setText('Edited ' + kind)
        accepted = task.accept()
        self.assertTrue(accepted, task.status.text() if not accepted else '')
        self.assertEqual(joint.ID, identity)
        self.assertEqual(joint.Label, 'Edited ' + kind)
        # Native tessellation can update BRep bookkeeping without changing geometry.
        shape = self.body.Shape
        self.assertEqual((len(shape.Faces), len(shape.Edges), len(shape.Vertexes)),
                         (len(self.geometry.Faces), len(self.geometry.Edges), len(self.geometry.Vertexes)))
        self.assertAlmostEqual(shape.Volume, self.geometry.Volume, places=8)
        self.assertAlmostEqual(shape.Area, self.geometry.Area, places=8)
        for vertex, original in zip(shape.Vertexes, self.geometry.Vertexes):
            self.assertLess((vertex.Point - original.Point).Length, 1e-8)
        path = self.output / (kind + '.cadprt')
        document.save_document(self.doc, path)
        owner_name = self.owner.Name
        App.closeDocument(self.doc.Name)
        self.doc = document.open_document(path)
        self.owner = self.doc.getObject(owner_name)
        joint = self.doc.getObject(name)
        self.assertEqual(joint.JointType, kind)
        self.check_relation(joint)
        constraints.remove(joint)
        self.assertEqual(len(constraints.joints(self.owner)), existing)
        self.doc.undo(); self.doc.recompute()
        self.assertEqual(self.doc.getObject(name).ID, identity)
        self.check_relation(self.doc.getObject(name))

    def test_large_assembly_preselection_highlight_lifetime(self):
        # Export exceeds small-object allocator buffers, exposing borrowed-memory
        # bugs which simple box fixtures can hide.
        self.body.Shape = Part.makeCompound([
            Part.makeBox(2, 3, 4, App.Vector(i * 3, j * 4, 0))
            for i in range(20) for j in range(20)])
        self.doc.recompute()
        self.assertGreater(len(self.body.Shape.writeInventor()), 100000)
        for kind in JointObject.JointTypes:
            Gui.Selection.addSelection(self.link)
            task = constraints.open_task(JointObject.JointTypes.index(kind))
            QtTest.QTest.qWait(100)
            self.assertIsNotNone(task._input_selection.node, kind)
            self.assertFalse(task.apply(), kind)
            task.reject()
            QtTest.QTest.qWait(60)
            self.assertIsNone(JointObject.activeTask)

    def coincident_axes(self, kind):
        other = hierarchy.add_instance(self.owner, self.grand)
        constraints.create(self.owner, 'Revolute', [ref(self.owner.Origin), ref(self.link)])
        constraints.create(self.owner, 'Revolute', [ref(self.owner.Origin), ref(other)])
        task = constraints.open_task(JointObject.JointTypes.index(kind))
        self.configure(task, kind)
        task.refs = [ref(self.link), ref(other)]
        task.updateJoint()
        self.assertIsNotNone(task.error)
        self.assertFalse(task.apply())
        task.reject()
        self.assertEqual(len(constraints.joints(self.owner)), 2)

    def test_coincident_gears_axes_rejected(self):
        self.coincident_axes('Gears')

    def test_coincident_belt_axes_rejected(self):
        self.coincident_axes('Belt')

    def test_distance_between_vertices(self):
        anchor = self.owner.newObject('Part::Feature', 'Anchor')
        anchor.Shape = Part.makeBox(2, 2, 2)
        self.doc.recompute()
        task = constraints.open_task(JointObject.JointTypes.index('Distance'))
        self.configure(task, 'Distance')
        task.refs = [ref(anchor, 'Vertex1'), ref(self.link, self.body.Name + '.Vertex1')]
        task.updateJoint()
        self.assertIsNone(task.error)
        accepted = task.accept()
        self.assertTrue(accepted)
        joint = constraints.joints(self.owner)[-1]
        solver = constraints.solver_for(self.owner)
        self.assertEqual(solver.solve(), 0)
        a = UtilsAssembly.getJcsGlobalPlc(joint.Placement1, joint.Reference1, solver)
        b = UtilsAssembly.getJcsGlobalPlc(joint.Placement2, joint.Reference2, solver)
        self.assertAlmostEqual((b.Base - a.Base).Length, 10, places=6)

    def test_zero_radius_mechanical_inputs_rejected(self):
        refs = self.fixture('Gears')
        objects = {o.Name: o.ID for o in self.doc.Objects}
        for kind in ('Gears', 'Belt'):
            # Direct/native callers bypass the UI's positive-radius minimum.
            with self.assertRaises(ValueError):
                constraints.create(self.owner, kind, refs)
            self.assertEqual({o.Name: o.ID for o in self.doc.Objects}, objects)
            self.assertEqual(len(constraints.joints(self.owner)), 2)

    def test_remaining_motion_matches_joint_type(self):
        for kind in ('Revolute', 'Cylindrical', 'Slider', 'Ball'):
            joint = constraints.create(self.owner, kind, [ref(self.owner.Origin), ref(self.link)])
            rotation = App.Rotation(App.Vector(0, 0, 1), 32)
            if kind == 'Ball':
                rotation = App.Rotation(App.Vector(1, 1, 0), 32)
            self.link.LinkPlacement = App.Placement(App.Vector(3, 4, 7), rotation)
            self.doc.recompute()
            solver = constraints.solver_for(self.owner)
            self.assertEqual(solver.solve(), 0)
            pose = self.link.LinkPlacement
            if kind in ('Revolute', 'Ball'):
                self.assertLess(pose.Base.Length, 1e-6)
            else:
                self.assertAlmostEqual(pose.Base.z, 7, places=6)
                self.assertLess(App.Vector(pose.Base.x, pose.Base.y, 0).Length, 1e-6)
            if kind == 'Slider':
                self.assertAlmostEqual(pose.Rotation.Angle, 0, places=6)
            else:
                self.assertAlmostEqual(pose.Rotation.Angle, rotation.Angle, places=6)
            constraints.remove(joint)


def _case(kind):
    def test(self):
        self.lifecycle(kind)
    return test


for _kind in JointObject.JointTypes:
    setattr(TestAssemblyConstraintTypes, 'test_' + _kind + '_lifecycle', _case(_kind))
