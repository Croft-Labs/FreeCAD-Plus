# SPDX-License-Identifier: LGPL-2.1-or-later
"""Integration checks in a temporary FreeCAD Plus GUI profile."""
import math
import os
from pathlib import Path
import unittest
import FreeCAD as App
import FreeCADGui as Gui
import Part
import Sketcher
from PySide6 import QtCore, QtTest
from freecad_plus import (document, editing, extrude_outputs, extrusion, modeling,
                          planes, text_profile as text)
from TestFeatureCenteredModeling import TestFeatureCenteredModeling

V = App.Vector


class TextTests(unittest.TestCase):
    def setUp(self):
        TestFeatureCenteredModeling.setUp(self)
        editing.edit((self.root.Group[0],))
        self.xy = next(p for p in self.owner.Origin.OriginFeatures if p.Role == 'XY_Plane')
        self.ref = (self.xy, '')

    def tearDown(self):
        from freecad_plus import extrude_task, text_task
        for task in (text_task._active, extrude_task._active):
            if task and not task.closed:
                task.reject()
        TestFeatureCenteredModeling.tearDown(self)

    def make(self, string='MOTOR\nA8', **options):
        return text.save(self.doc, self.ref, dict(text.DEFAULTS, text=string, **options))

    def extrude(self, obj, feature=None, **options):
        return extrusion.save(self.doc, [(obj, '')], {}, dict(extrusion.DEFAULTS, **options), feature)

    def test_text(self):
        obj = self.make()
        self.assertEqual(document.history(self.doc, self.owner), [obj])
        self.assertEqual(len(obj.Shape.Wires), 13)
        self.assertTrue(all(w.isClosed() for w in obj.Shape.Wires))
        self.assertLess(obj.Shape.BoundBox.Center.Length, 1e-5)
        f = self.extrude(obj)
        parts = [f, *extrude_outputs.others(f)]
        self.assertEqual(len(parts), 7)
        self.assertEqual(len({modeling._target_body(self.owner, p).Name for p in parts}), 7)
        self.assertEqual(document.history(self.doc, self.owner), [obj, f])
        self.assertAlmostEqual(sum(p.Shape.Volume for p in parts), 271.25409167715935*8/1.25, places=3)
        document.save_document(self.doc, Path(os.environ['PLUS_TEST_DIR']) / 'Text.cadprt')

    def test_sketch(self):
        sketch = modeling.new_sketch(self.doc)
        for x in (0, 16):
            sketch.addGeometry(Part.Circle(V(x,0,0), V(0,0,1), 3), False)
        self.doc.recompute()
        f = self.extrude(sketch)
        other, = extrude_outputs.others(f)
        ids = (f.ID, other.ID)
        self.assertAlmostEqual(other.Shape.Volume, 72*math.pi)
        self.assertAlmostEqual(abs(other.Shape.CenterOfMass.x - f.Shape.CenterOfMass.x), 16)
        self.extrude(sketch, f, length=11.)
        self.assertEqual(ids, (f.ID, extrude_outputs.others(f)[0].ID))
        self.assertAlmostEqual(other.Shape.Volume, 99*math.pi)
        self.doc.undo(); self.doc.recompute()
        self.assertAlmostEqual(other.Shape.Volume, 72*math.pi)
        self.doc.redo(); self.doc.recompute()
        self.assertAlmostEqual(other.Shape.Volume, 99*math.pi)
        self.assertEqual(document.history(self.doc, self.owner), [sketch, f])
        cut = modeling.new_sketch(self.doc)
        for x in (other.Shape.CenterOfMass.x, 45):
            cut.addGeometry(Part.Circle(V(x,0,0), V(0,0,1), 1), False)
        self.doc.recompute()
        links = dict(target=(other, ''))
        with self.assertRaises(ValueError):
            extrusion.evaluate(self.owner, [(cut, '')], links, dict(extrusion.DEFAULTS, operation='Add'))
        result = extrusion.save(self.doc, [(cut, '')], links, dict(extrusion.DEFAULTS, operation='Subtract'))
        self.assertAlmostEqual(result.Shape.Volume, 91*math.pi)
        self.assertAlmostEqual(f.Shape.Volume, 99*math.pi)
        self.assertEqual(document.history(self.doc, self.owner), [sketch, f, cut, result])

    def test_layout(self):
        for font in text.FONTS:
            shape, _ = text.lettering(dict(text.DEFAULTS, font=font, text='Oi8'))
            self.assertTrue(shape.extrude(V(0,0,1)).isValid())
        for i in range(9):
            u,v = i%3/2, i//3/2
            shape, (w,h) = text.lettering(dict(text.DEFAULTS, text='B8\nO', anchor=[u,v], alignment=i%3))
            self.assertAlmostEqual(shape.BoundBox.XMin, -w*u, places=5)
            self.assertAlmostEqual(shape.BoundBox.YMin, -h*v, places=5)
        for bad in ('   ', '😀', 'O\nO'):
            with self.assertRaises(ValueError):
                text.lettering(dict(text.DEFAULTS, text=bad, spacing=.1))

    def test_joined_marks(self):
        for font in ('Arial', 'Arial Bold'):
            obj = self.make('\u00c5\u00c7\u00e7', font=font)
            self.assertEqual(len(obj.Shape.Wires), 5)
            result = self.extrude(obj)
            self.assertEqual(len(extrude_outputs.others(result)), 2)
            self.assertTrue(all(p.Shape.isValid() for p in [result, *extrude_outputs.others(result)]))

    def test_change_body_count(self):
        from freecad_plus import appearance
        obj = self.make('O')
        f = self.extrude(obj)
        appearance.apply(self.owner, [(f, None)], (1., 1., 1.), 15)
        text.save(self.doc, self.ref, dict(text.settings(obj), text='Oi'), obj)
        self.assertEqual(len(extrude_outputs.others(f)), 2)
        for result in extrude_outputs.others(f):
            for material in appearance.materials(result):
                self.assertEqual(tuple(material.DiffuseColor[:3]), (1., 1., 1.))
                self.assertAlmostEqual(material.Transparency, .15, places=5)
        text.save(self.doc, self.ref, dict(text.settings(obj), text='8'), obj)
        self.assertEqual(len(extrude_outputs.others(f)), 0)
        self.assertEqual(len([b for b in self.owner.Group if b.TypeId=='PartDesign::Body']), 1)
        self.doc.undo(); self.doc.recompute()
        self.assertEqual(len(extrude_outputs.others(f)), 2)

    def test_panel(self):
        from freecad_plus import text_task, extrude_task
        task = text_task.show()
        task.addSelection(self.doc.Name, self.xy.Name, '')
        task.edit.setPlainText('MOTOR\nA8')
        task.render(force=True)
        self.assertTrue(task.valid, task.status.text())
        task.anchor.button(8).click()
        task.alignment.button(2).click()
        self.assertEqual(task.config()['anchor'], [1.,0.])
        self.assertTrue(task.apply(), task.status.text())
        obj = task.result
        self.assertFalse(task.input_references())
        self.assertEqual(task.edit.toPlainText(), '')
        self.assertTrue(task.reject())
        self.assertEqual(text.settings(obj)['alignment'], 2)
        task = editing.edit_feature(self.doc, obj)
        self.assertEqual(task.edit.toPlainText(), 'MOTOR\nA8')
        task.edit.setPlainText('X')
        task.reject()
        self.assertEqual(text.settings(obj)['text'], 'MOTOR\nA8')
        task = extrude_task.show()
        task.addSelection(self.doc.Name, obj.Name, 'Edge1')
        task.render()
        self.assertEqual(task.refs, [(obj, '')])
        self.assertTrue(task.valid, task.status.text())
        self.assertEqual(len(task.result_shape.Solids), 7)
        self.assertTrue(task.accept())
        self.assertEqual(len(extrude_outputs.others(task.result)), 6)

    def test_target_and_text_changes(self):
        plate = self.owner.newObject('PartDesign::Body', 'Body')
        base = plate.newObject('PartDesign::Feature', 'Plate')
        base.Shape = Part.makeBox(68,36,4,V(-34,-18,-4))
        self.doc.recompute()
        obj = text.save(self.doc, (plate, 'Face6'), dict(text.DEFAULTS, text='MOTOR\nA8'))
        self.assertEqual(text.support(obj)[0], base)
        links = {'target': (base, '')}
        raised = extrusion.evaluate(self.owner, [(obj,'')], links,
            dict(extrusion.DEFAULTS, operation='Add', length=1.25))[0]
        self.assertEqual(len(raised.Solids), 1)
        self.assertGreater(raised.Volume, base.Shape.Volume)
        cut = extrusion.save(self.doc, [(obj,'')], links,
            dict(extrusion.DEFAULTS, operation='Subtract', length=1.25, reverse=True))
        self.assertAlmostEqual(raised.Volume - base.Shape.Volume, base.Shape.Volume - cut.Shape.Volume)
        text.save(self.doc, (base, 'Face6'), dict(text.DEFAULTS, text='A'), obj)
        self.assertTrue(cut.Shape.isValid())
        self.assertFalse(cut.ExtrudeError)
        self.assertLess(base.Shape.Volume - cut.Shape.Volume, raised.Volume - base.Shape.Volume)

    def test_missing_all_cutters(self):
        sketch = modeling.new_sketch(self.doc)
        for x in (45,55):
            sketch.addGeometry(Part.Circle(V(x,0,0),V(0,0,1),2),False)
        body = self.owner.newObject('PartDesign::Body', 'Body')
        base = body.newObject('PartDesign::Feature', 'Plate')
        base.Shape = Part.makeBox(12,10,4)
        self.doc.recompute()
        with self.assertRaisesRegex(ValueError, 'material'):
            extrusion.save(self.doc, [(sketch,'')], {'target':(base,'')},
                           dict(extrusion.DEFAULTS, operation='Subtract'))
        self.assertEqual(body.Tip, base)

    def test_formula_and_recovery(self):
        from freecad_plus import text_task
        var = self.owner.newObject('Part::Feature','Dimensions')
        var.Shape = Part.Vertex(V())
        var.addProperty('App::PropertyLength','Cap').Cap = 6
        task = text_task.show()
        task.addSelection(self.doc.Name, self.xy.Name, '')
        task.edit.setPlainText('⌀')
        task.render(force=True)
        self.assertFalse(task.valid)
        task.fonts.setCurrentText('osifont')
        task.render(force=True)
        self.assertTrue(task.valid, task.shared.preview.error)
        field = task.numbers['height']
        field._quantity_reference = dict(document=str(self.doc.Uid),object=var.Name,property='Cap')
        task.shared.editors[field].reload()
        self.assertTrue(task.accept())
        obj = task.result
        var.Cap = 10
        self.doc.recompute()
        self.assertAlmostEqual(text.settings(obj)['height'],10)
        edit = editing.edit_feature(self.doc, obj)
        self.assertIsNotNone(edit.numbers['height']._quantity_reference)
        edit.reject()

    def test_protect_used_output(self):
        obj = self.make('OO')
        f = self.extrude(obj)
        other, = extrude_outputs.others(f)
        marker = self.owner.newObject('Part::Feature','Dependent')
        marker.Shape = Part.Vertex(V())
        marker.addProperty('App::PropertyLinkGlobal','Source').Source = other
        self.doc.recompute()
        with self.assertRaisesRegex(ValueError,'dependent'):
            text.save(self.doc,self.ref,dict(text.settings(obj),text='O'),obj)
        with self.assertRaisesRegex(ValueError, 'Dependent'):
            text.save(self.doc, self.ref, dict(text.settings(obj), text='A8'), obj)
        self.assertEqual(text.settings(obj)['text'], 'OO')
        self.assertEqual(marker.Source, other)
        self.assertTrue(other.Shape.isValid())

    def test_attachment_label(self):
        from freecad_plus.text_task import attachment_label
        plane = self.ref[0]
        self.assertEqual(attachment_label((plane, '')), plane.Label)
        for sub in ('Face10', ';PlusExtrude1_338_Whole_16_Face10;:H,F;:H,F.Face10'):
            self.assertEqual(attachment_label((plane, sub)), plane.Label + ' · Face10')

    def test_face_attachment(self):
        plate = self.owner.newObject('Part::Feature', 'Plate')
        plate.Shape = Part.makeBox(60, 40, 5)
        self.doc.recompute()
        obj = text.save(self.doc, (plate,'Face6'), dict(text.DEFAULTS, text='B8'))
        self.assertLess((obj.Shape.BoundBox.Center-V(30,20,5)).Length, 1e-5)
        plate.Placement.Base = V(4,2,1)
        self.doc.recompute()
        self.assertLess((obj.Shape.BoundBox.Center-V(34,22,6)).Length, 1e-5)

    def test_face_repair_after_drilling_and_renumbering(self):
        plate = self.owner.newObject('Part::Feature', 'PCB')
        plate.Shape = Part.makeBox(60, 40, 5)
        self.doc.recompute()
        cfg = dict(text.DEFAULTS, text='SDA', x=3., y=2., rotation=15.)
        obj = text.save(self.doc, (plate, 'Face6'), cfg)
        # A board edit invalidated the old topological identifier.
        plate.Shape = plate.Shape.cut(Part.makeCylinder(2, 7, V(30, 20, -1)))
        obj.TextSupport = (plate, ['Face999'])
        self.doc.recompute()
        self.assertFalse(obj.TextError)
        ref = text.support(obj)
        self.assertEqual(ref[0], plate)
        self.assertAlmostEqual(obj.Placement.Base.z, 5)
        self.assertAlmostEqual(obj.Placement.Base.x, 33)
        self.assertAlmostEqual(obj.Placement.Base.y, 22)
        self.assertAlmostEqual(obj.Placement.Rotation.Angle, math.radians(15))
        # Accepting an edit rebinds the native link to the recovered face.
        text.save(self.doc, ref, text.settings(obj), obj)
        self.assertNotIn('999', str(obj.TextSupport))
        self.assertFalse(obj.Shape.isNull())

    def test_face_recovery_for_previous_text_format(self):
        import json
        plate = self.owner.newObject('Part::Feature', 'PCB')
        plate.Shape = Part.makeBox(60, 40, 5)
        self.doc.recompute()
        cfg = dict(text.DEFAULTS, text='SCL', rotation=90., y=4.)
        obj = text.save(self.doc, (plate, 'Face6'), cfg)
        obj.TextSettings = json.dumps(cfg)
        obj.TextSupport = (plate, ['Face999'])
        self.doc.recompute()
        self.assertFalse(obj.TextError)
        self.assertEqual(text.support(obj), (plate, 'Face6'))
        self.assertAlmostEqual(obj.Placement.Base.z, 5.)

    def test_split_face_preserves_anchor_through_edit_and_reopen(self):
        from freecad_plus import text_task
        plate = self.owner.newObject('Part::Feature', 'PCB')
        plate.Shape = Part.makeBox(60, 40, 5)
        self.doc.recompute()
        cfg = dict(text.DEFAULTS, text='SCL', x=14., y=-3., rotation=20., height=2.)
        obj = text.save(self.doc, (plate, 'Face6'), cfg)
        expected = obj.Placement
        # The new slot divides the top face. The legend's anchor is on
        # the right, not at either new face's center of mass.
        plate.Shape = Part.makeCompound([Part.makeBox(25, 40, 5), Part.makeBox(25, 40, 5, V(35, 0, 0))])
        obj.TextSupport = (plate, ['Face999'])
        self.doc.recompute()
        self.assertFalse(obj.TextError)
        ref = text.support(obj)
        self.assertGreater(planes.shape(self.owner, ref).CenterOfMass.x, 35)
        self.assertTrue(obj.Placement.isSame(expected, 1e-7))
        task = text_task.show(obj)
        task.render(force=True)
        self.assertTrue(task.valid)
        self.assertTrue(task.anchor_frame().isSame(task.world.multiply(expected), 1e-7))
        self.assertTrue(task.accept())
        self.assertNotIn('999', str(obj.TextSupport))
        self.assertEqual(text.settings(obj)['x'], 14.)
        path = self.output / 'split.cadprt'
        name = obj.Name
        document.save_document(self.doc, path)
        App.closeDocument(self.doc.Name)
        self.doc = document.open_document(path)
        restored = self.doc.getObject(name)
        restored.touch()
        self.doc.recompute()
        self.assertFalse(restored.TextError)
        self.assertTrue(restored.Placement.isSame(expected, 1e-7))

    def test_split_face_with_existing_file_and_renumbered_plane(self):
        import json
        plate = self.owner.newObject('Part::Feature', 'PCB')
        plate.Shape = Part.makeBox(60, 40, 5)
        self.doc.recompute()
        cfg = dict(text.DEFAULTS, text='SDA', x=14., y=3., height=2.)
        older = text.save(self.doc, (plate, 'Face6'), cfg)
        older.TextSettings = json.dumps(cfg)
        current = text.save(self.doc, (plate, 'Face6'), dict(cfg, text='GND', y=-3.))
        old_pose = older.Placement
        pose = current.Placement
        plate.Shape = Part.makeCompound([Part.makeBox(25, 40, 5), Part.makeBox(25, 40, 5, V(35, 0, 0))])
        older.TextSupport = (plate, ['Face999'])
        # A still-valid Face6 now names the wrong side of the slot.
        current.TextSupport = (plate, ['Face6'])
        self.doc.recompute()
        for legend, expected in ((older, old_pose), (current, pose)):
            self.assertFalse(legend.TextError)
            ref = text.support(legend)
            self.assertGreater(planes.shape(self.owner, ref).CenterOfMass.x, 35)
            self.assertTrue(legend.Placement.isSame(expected, 1e-7))

    def test_missing_face_does_not_move_legend_to_unrelated_remnant(self):
        plate = self.owner.newObject('Part::Feature', 'PCB')
        plate.Shape = Part.makeBox(60, 40, 5)
        self.doc.recompute()
        obj = text.save(self.doc, (plate, 'Face6'), dict(text.DEFAULTS, text='VCC', x=14.))
        plate.Shape = Part.makeBox(25, 40, 5)
        obj.TextSupport = (plate, ['Face999'])
        self.doc.recompute()
        self.assertIsNone(text.support(obj))
        self.assertTrue(obj.Shape.isNull())
        self.assertIn('Edit Text', obj.TextError)

    def test_ambiguous_support_requires_explicit_repair(self):
        plate = self.owner.newObject('Part::Feature', 'PCB')
        plate.Shape = Part.makeBox(60, 40, 5)
        self.doc.recompute()
        obj = text.save(self.doc, (plate, 'Face6'), dict(text.DEFAULTS, text='GND'))
        plate.Shape = Part.makeCompound([Part.makeBox(25, 40, 5), Part.makeBox(25, 40, 5, V(35, 0, 0))])
        obj.TextSupport = (plate, ['Face999'])
        self.doc.recompute()
        self.assertIsNone(text.support(obj))
        self.assertTrue(obj.Shape.isNull())
        self.assertIn('Edit Text', obj.TextError)
        text.save(self.doc, (plate, 'Face6'), text.settings(obj), obj)
        self.assertFalse(obj.TextError)

    def test_other_profiles(self):
        from freecad_plus import revolution, loft
        obj = self.make('O', x=14)
        sections = loft.section_shapes(self.owner, (obj, ''), 'Solid')
        self.assertEqual(len(sections), 2)
        result = revolution.evaluate(self.owner, [(obj, '')], {},
            dict(revolution.DEFAULTS, axis='Component Y axis'))[0]
        self.assertTrue(result.isValid())
        self.assertEqual(len(result.Solids), 1)

    def test_change_operation(self):
        body = self.owner.newObject('PartDesign::Body', 'Body')
        base = body.newObject('PartDesign::Feature', 'Plate')
        base.Shape = Part.makeBox(60, 40, 5, V(-30, -20, -5))
        self.doc.recompute()
        obj = self.make('OO')
        feature = self.extrude(obj)
        self.assertEqual(len(extrude_outputs.others(feature)), 1)
        extrusion.save(self.doc, [(obj, '')], dict(target=(base, '')),
                       dict(extrusion.DEFAULTS, operation='Add'), feature)
        self.assertEqual(extrude_outputs.others(feature), [])
        self.assertEqual(body.Tip, feature)
        self.assertGreater(feature.Shape.Volume, base.Shape.Volume)
        self.extrude(obj, feature)
        self.assertEqual(body.Tip, base)
        self.assertEqual(len(extrude_outputs.others(feature)), 1)

    def test_live_offset_in_history_editor(self):
        from freecad_plus import text_task
        obj = self.make('1234', y=10.8)
        task = text_task.show(obj)
        task.scheduler.flush()
        previous = task.offsets.summary.text()
        editor = task.shared.editors[task.numbers['y']]
        editor.formula.setPlainText('13.5 mm')
        self.assertTrue(task.scheduler.timer.isActive())
        task.scheduler.flush()
        self.assertTrue(task.valid)
        self.assertNotEqual(previous, task.offsets.summary.text())
        self.assertAlmostEqual(task.config()['y'], 13.5)
        self.assertAlmostEqual(text.settings(obj)['y'], 10.8)
        self.assertTrue(task.accept())
        self.assertAlmostEqual(text.settings(obj)['y'], 13.5)

    def test_custom_anchor(self):
        from freecad_plus import text_task
        obj = self.make('A8', rotation=37, x=3, y=-1)
        before = [vertex.Point for vertex in obj.Shape.Vertexes]
        task = text_task.show(obj)
        task.picker.custom.click()
        task.picker.pick.click()
        self.assertTrue(task.picking)
        width, height = task.size
        frame = task.anchor_frame()
        with self.assertRaisesRegex(ValueError, 'inside'):
            task.pick_world(frame.multVec(V(2*width, height, 0)))
        picked = frame.multVec(V(-width/4, height/10, 0))
        task.pick_world(picked)
        self.assertFalse(task.picking)
        self.assertIn('25.00%', task.picker.coordinates.text())
        self.assertIn('60.00%', task.picker.coordinates.text())
        self.assertTrue(task.accept())
        self.assertEqual(task.result.ID, obj.ID)
        self.assertLess((obj.Placement.Base-picked).Length, 1e-7, text.settings(obj))
        self.assertEqual(len(before), len(obj.Shape.Vertexes))
        for original, vertex in zip(before, obj.Shape.Vertexes):
            self.assertLess((original - vertex.Point).Length, 1e-7)
        task = editing.edit_feature(self.doc, obj)
        self.assertTrue(task.picker.custom.isChecked())
        task.numbers['height'].setValue(10)
        task.numbers['rotation'].setValue(-25)
        task.render(force=True)
        self.assertLess((task.anchor_frame().Base-picked).Length,1e-6)
        self.assertTrue(task.accept())
        self.assertLess((obj.Placement.Base-picked).Length,1e-6)
        self.assertAlmostEqual(text.settings(obj)['anchor'][0],.25)

    def test_viewport_and_keyboard(self):
        from freecad_plus import text_task
        task = text_task.show()
        task.addSelection(self.doc.Name, self.xy.Name, '')
        task.edit.setFocus()
        QtTest.QTest.keyClicks(task.edit, 'B8')
        QtTest.QTest.keyClick(task.edit, QtCore.Qt.Key_Return, QtCore.Qt.ShiftModifier)
        QtTest.QTest.keyClicks(task.edit, 'O')
        self.assertEqual(task.edit.toPlainText(), 'B8\nO')
        task.picker.custom.click()
        task.picker.pick.click()
        self.assertTrue(task.picking)
        view = task.view
        view.setAnimationEnabled(False)
        # Wait for the task dock to finish laying out before projecting pixels.
        Gui.updateGui()
        QtTest.QTest.qWait(200)
        view.setCameraType('Orthographic')
        view.viewTop()
        view.fitAll()
        view.getCameraNode().height = 48.
        Gui.updateGui()
        QtTest.QTest.qWait(180)
        point = task.anchor_frame().multVec(V(-task.size[0]/4, task.size[1]/10, 0))
        viewport = view.graphicsView().viewport()
        ratio = viewport.devicePixelRatioF()
        screen = view.getPointOnScreen(point)
        pixel = QtCore.QPoint(round(screen[0]/ratio), viewport.height()-1-round(screen[1]/ratio))
        QtTest.QTest.mouseClick(viewport, QtCore.Qt.LeftButton, QtCore.Qt.NoModifier, pixel)
        QtTest.QTest.qWait(120)
        self.assertFalse(task.picking, (task.status.text(), task.sections['Placement'].status.text(),
                                        pixel, viewport.size(), view.getCamera()))
        self.assertAlmostEqual(task.custom_point[0], .25, delta=.02)
        self.assertAlmostEqual(task.custom_point[1], .6, delta=.02)
        task.edit.setFocus()
        QtTest.QTest.qWait(100)
        QtTest.QTest.keyClick(task.edit, QtCore.Qt.Key_Return)
        self.assertTrue(task.closed)
        self.assertTrue(text.settings(task.result)['custom'])

    def test_placement(self):
        obj = self.make('ABC', x=15, y=8, rotation=90)
        self.assertLess((obj.Shape.BoundBox.Center-V(15,8,0)).Length, 1e-5)
        f = self.extrude(obj)
        cfg = dict(text.settings(obj), x=19, height=7)
        text.save(self.doc, self.ref, cfg, obj)
        self.assertLess((obj.Shape.BoundBox.Center-V(19,8,0)).Length, 1e-5)
        self.assertEqual(len(extrude_outputs.others(f)), 2)
        self.assertFalse(f.ExtrudeError)


def reopen(folder):
    doc = App.openDocument(str(folder / 'Text.cadprt'))
    try:
        owner = document.validate(doc).Definitions[0]
        obj, feature = document.history(doc, owner)
        assert text.settings(obj)['text'] == 'MOTOR\nA8'
        obj.touch(); doc.recompute()
        assert not obj.TextError and not feature.ExtrudeError
        other = extrude_outputs.others(feature)
        assert len(other) == 6
        assert all(not p.Shape.isNull() and p.Shape.isValid() and len(p.Shape.Solids)==1
                   for p in [feature, *other])
    finally:
        App.closeDocument(doc.Name)
