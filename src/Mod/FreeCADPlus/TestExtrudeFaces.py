# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native geometry regression for coplanar Extrude sides and real draft creases."""
import math
import unittest
from types import SimpleNamespace

import FreeCAD as App
import Part
import Sketcher

from freecad_plus import document, extrusion, modeling
from TestFeatureCenteredModeling import TestFeatureCenteredModeling


class TestExtrudeFaces(unittest.TestCase):
    setUp = TestFeatureCenteredModeling.setUp
    tearDown = TestFeatureCenteredModeling.tearDown

    def test_dimension_edit_retains_native_map_unless_an_alias_is_added(self):
        # The native setter rebuilds child maps even for an equal dictionary.
        # A plain object lets us detect this write independently of OCC.
        current = {'top': 'Face6', 'bottom': 'Face5'}
        result = SimpleNamespace(ElementMap=current, Faces=range(6))
        previous = SimpleNamespace(isNull=lambda: False, Faces=range(6),
                                   ElementMap={'top': 'Face6', 'bottom': 'Face5'})
        extrusion.preserve_refinement_names(previous, result)
        self.assertIs(result.ElementMap, current)

        previous.ElementMap['savedTop'] = 'Face6'
        extrusion.preserve_refinement_names(previous, result)
        self.assertEqual(result.ElementMap, dict(current, savedTop='Face6'))

        # Never infer an alias from a matching face index alone.
        previous.ElementMap = {'unrelated': 'Face6'}
        extrusion.preserve_refinement_names(previous, result)
        self.assertNotIn('unrelated', result.ElementMap)

    def test_partial_history_match_does_not_flatten_native_map(self):
        face = 'PlusExtrude1_profile_Face6;:H,F'
        edge = 'PlusExtrude1_profile_Edge7;:H,E'
        current = {face: 'Face6', edge: 'Edge7'}
        result = SimpleNamespace(ElementMap=current, Faces=range(6))
        previous = SimpleNamespace(isNull=lambda: False, Faces=range(6),
                                   ElementMap={face + ';:H,F': 'Face6', edge + ';:H,E': 'Edge8'})
        extrusion.preserve_refinement_names(previous, result)
        self.assertIs(result.ElementMap, current)
        previous.ElementMap[edge + ';:H,E'] = 'Edge7'
        extrusion.preserve_refinement_names(previous, result)
        self.assertIsNot(result.ElementMap, current)
        self.assertEqual(result.ElementMap, current)

    def profile(self, kink=False, hole=False):
        sketch = modeling.new_sketch(self.doc)
        loops = [[(0, 0), (5, -.1 if kink else 0), (10, 0),
                  (20, 0), (20, 15), (0, 15)]]
        if hole:
            loops.append([(7, 5), (10, 5), (13, 5), (13, 10), (7, 10)])
        for points in loops:
            for a, b in zip(points, points[1:] + points[:1]):
                sketch.addGeometry(Part.LineSegment(App.Vector(*a, 0), App.Vector(*b, 0)), False)
        self.doc.recompute()
        return sketch

    def evaluate(self, sketch, **settings):
        return extrusion.evaluate(self.owner, [(sketch, '')], {},
                                  dict(extrusion.DEFAULTS, **settings))[0]

    def assert_no_coplanar_seams(self, shape):
        self.assertTrue(shape.isValid())
        for i, face in enumerate(shape.Faces):
            for other in shape.Faces[i + 1:]:
                adjacent = any(a.isSame(b) for a in face.Edges for b in other.Edges)
                self.assertFalse(adjacent and face.isCoplanar(other), 'Coplanar adjacent faces remain')

    def test_segmented_sides_and_continuous_two_direction_draft(self):
        sketch = self.profile()
        before = sketch.GeometryCount
        for output, count in (('Solid', 6), ('Sheet', 4)):
            for sides, taper, taper2 in [('One side', 0, 0), ('Two sides', 0, 0),
                                         ('Symmetric', 0, 0), ('One side', 5, 0),
                                         ('One side', -5, 0), ('Two sides', 5, -5),
                                         ('Two sides', -5, 5)]:
                with self.subTest(output=output, sides=sides, taper=taper):
                    shape = self.evaluate(sketch, output=output, sides=sides, taper=taper,
                                          taper2=taper2, length=5, length2=3)
                    self.assertEqual(len(shape.Faces), count)
                    self.assertTrue(all(isinstance(f.Surface, Part.Plane) for f in shape.Faces))
                    self.assert_no_coplanar_seams(shape)
                    self.assertEqual(bool(shape.Solids), output == 'Solid')
        self.assertEqual(sketch.GeometryCount, before)

    def test_real_draft_creases_and_profile_corners_remain(self):
        sketch = self.profile()
        for output, count in (('Solid', 10), ('Sheet', 8)):
            for sides in ('Two sides', 'Symmetric'):
                shape = self.evaluate(sketch, output=output, sides=sides,
                                      taper=5, taper2=5, length=5, length2=3)
                self.assertEqual(len(shape.Faces), count)
                self.assert_no_coplanar_seams(shape)
        kink = self.profile(kink=True)
        for taper in (0, 5):
            shape = self.evaluate(kink, taper=taper, length=5)
            self.assertEqual(len(shape.Faces), 8)
            self.assert_no_coplanar_seams(shape)

    def test_refine_off_retains_segments_without_changing_geometry(self):
        sketch = self.profile()
        for output in ('Solid', 'Sheet'):
            for taper in (0, 5):
                settings = dict(output=output, sides='Two sides', taper=taper,
                                taper2=-taper, length=5, length2=3)
                raw = self.evaluate(sketch, refine=False, **settings)
                refined = self.evaluate(sketch, **settings)
                self.assertGreater(len(raw.Faces), len(refined.Faces))
                self.assertAlmostEqual(raw.Area, refined.Area, places=6)
                if output == 'Solid':
                    self.assertAlmostEqual(raw.Volume, refined.Volume, places=6)
                    self.assertLess(raw.cut(refined).Volume + refined.cut(raw).Volume, 1e-6)
                self.assert_no_coplanar_seams(refined)

    def test_holes_and_curved_sides_are_preserved(self):
        sketch = self.profile(hole=True)
        shape = self.evaluate(sketch, sides='Two sides', taper=5, taper2=-5, length=4, length2=2)
        self.assertEqual(len(shape.Faces), 10)
        self.assert_no_coplanar_seams(shape)
        self.assertFalse(shape.isInside(App.Vector(10, 7, 1), 1e-7, True))
        circle = modeling.new_sketch(self.doc)
        circle.addGeometry(Part.Circle(App.Vector(), App.Vector(0, 0, 1), 5), False)
        self.doc.recompute()
        curved = self.evaluate(circle, taper=5, length=4)
        self.assertTrue(curved.isValid())
        self.assertEqual(len(curved.Faces), 3)
        self.assertTrue(any(not isinstance(f.Surface, Part.Plane) for f in curved.Faces))
        r = 5 + 4 * math.tan(math.radians(5))
        self.assertAlmostEqual(curved.Volume, math.pi * 4 / 3 * (25 + 5 * r + r * r), places=5)

    def test_disconnected_open_sheets_and_rotated_profiles(self):
        sketch = modeling.new_sketch(self.doc)
        for a, b in [((0, 0), (5, 0)), ((5, 0), (10, 0)), ((20, 0), (30, 0))]:
            sketch.addGeometry(Part.LineSegment(App.Vector(*a, 0), App.Vector(*b, 0)), False)
        self.doc.recompute()
        shape = self.evaluate(sketch, output='Sheet', sides='Two sides', length=5, length2=3)
        self.assertEqual(len(shape.Faces), 2)
        self.assertFalse(shape.Solids)
        self.assertAlmostEqual(shape.Area, 160)
        self.assert_no_coplanar_seams(shape)
        rectangle = self.profile()
        before = self.evaluate(rectangle, sides='Two sides', taper=5, taper2=-5, length=5, length2=3)
        rectangle.Placement = App.Placement(App.Vector(11, -4, 8), App.Rotation(App.Vector(1, 1, 0), 37))
        self.doc.recompute()
        after = self.evaluate(rectangle, sides='Two sides', taper=5, taper2=-5, length=5, length2=3)
        self.assertEqual(len(after.Faces), 6)
        self.assertAlmostEqual(before.Volume, after.Volume, places=6)
        self.assert_no_coplanar_seams(after)

    def test_saved_feature_recompute_undo_reopen_and_downstream_face(self):
        sketch = self.profile()
        settings = dict(extrusion.DEFAULTS, sides='Two sides', taper=5, taper2=-5, length=5, length2=3)
        feature = extrusion.save(self.doc, [(sketch, '')], {}, settings)
        name, identity = feature.Name, feature.ID
        self.assertEqual(len(feature.Shape.Faces), 6)
        face = next(f for f in feature.Shape.Faces if f.BoundBox.ZLength > 7)
        # The merged side is an actual support plane, not just a hidden edge.
        self.assertIsInstance(face.Surface, Part.Plane)
        self.assertGreater(feature.Shape.makeFillet(.2, [face.Edges[0]]).Volume, 0)
        extrusion.save(self.doc, [(sketch, '')], {}, dict(settings, length=7), feature)
        self.assertEqual(feature.ID, identity)
        self.assertEqual(len(feature.Shape.Faces), 6)
        self.doc.undo(); self.doc.recompute()
        self.assertAlmostEqual(feature.Shape.BoundBox.ZMax, 5)
        self.doc.redo(); self.doc.recompute()
        self.assertAlmostEqual(feature.Shape.BoundBox.ZMax, 7)
        path = self.output / 'Coplanar.cadprt'
        document.save_document(self.doc, path)
        App.closeDocument(self.doc.Name)
        self.doc = App.openDocument(str(path))
        feature = self.doc.getObject(name)
        feature.touch(); self.doc.recompute()
        self.assertEqual(feature.ID, identity)
        self.assertEqual(len(feature.Shape.Faces), 6)
        self.assert_no_coplanar_seams(feature.Shape)

    def test_offset_rounded_profile_merges_flat_and_conical_sides(self):
        sketch = modeling.new_sketch(self.doc)
        # Rounded triangle: tangent straight flanks, two arcs on the same circle,
        # and a segmented rear edge. Unequal extents put the seam near one cap.
        r, x, y = 5., 10., 30.
        q = x*x + y*y
        tx = (r*r*x + r*math.sqrt(q-r*r)*y)/q
        ty = (r*r*y - r*math.sqrt(q-r*r)*x)/q
        points = [(-x,y),(-8.,y),(0.,y),(8.,y),(x,y),(tx,ty)]
        for a,b in zip(points,points[1:]):
            sketch.addGeometry(Part.LineSegment(App.Vector(*a,0),App.Vector(*b,0)),False)
        angle = math.atan2(ty,tx)
        for start,end in ((-math.pi-angle,-math.pi/2),(-math.pi/2,angle)):
            sketch.addGeometry(Part.ArcOfCircle(Part.Circle(App.Vector(),App.Vector(0,0,1),r),start,end),False)
        sketch.addGeometry(Part.LineSegment(App.Vector(-tx,ty,0),App.Vector(-x,y,0)),False)
        sketch.Placement.Base = App.Vector(0,0,80)
        self.doc.recompute()
        for output,count in (('Solid',6),('Sheet',4)):
            options = dict(output=output,reverse=True,sides='Two sides',length=80,length2=1.9,taper=7.5,taper2=-7.5)
            raw = self.evaluate(sketch,refine=False,**options)
            result = self.evaluate(sketch,**options)
            self.assertTrue(result.isValid())
            self.assertEqual(len(result.Faces),count)
            self.assertEqual(sum(isinstance(f.Surface,Part.Cone) for f in result.Faces),1)
            self.assertAlmostEqual(result.Area,raw.Area,places=5)
            if output=='Solid':
                self.assertAlmostEqual(result.Volume,raw.Volume,places=5)
                self.assertLess(raw.cut(result).Volume+result.cut(raw).Volume,1e-6)
            self.assert_no_coplanar_seams(result)

    def test_bilinear_planarity_does_not_flatten_twisted_faces(self):
        origin = App.Vector(12.3,47.8,137.2)
        u, v = App.Vector(3.7,0,0), App.Vector(0,18.6,-137.2)
        normal = u.cross(v); normal.normalize()
        with extrusion.kernel_document() as scratch:
            a = scratch.addObject('Part::Feature','SectionA')
            b = scratch.addObject('Part::Feature','SectionB')
            a.Shape = Part.Wire([Part.makeLine(origin,origin+u)])
            loft = scratch.addObject('Part::Loft','PlanarityProbe')
            loft.Sections = [a,b]; loft.Solid = False; loft.Ruled = True
            for twist in (0.,.01):
                b.Shape = Part.Wire([Part.makeLine(origin+v,origin+v+u*7+normal*twist)])
                loft.Linearize = False; scratch.recompute()
                raw = loft.Shape.copy()
                loft.Linearize = True; scratch.recompute()
                result = loft.Shape
                self.assertTrue(result.isValid())
                self.assertEqual(isinstance(result.Faces[0].Surface,Part.Plane),twist==0)
                self.assertAlmostEqual(result.Area,raw.Area,places=6)
                self.assertEqual(len(result.Vertexes),len(raw.Vertexes))
                for vertex in result.Vertexes:
                    self.assertTrue(any(vertex.Point.isEqual(old.Point,1e-7) for old in raw.Vertexes))

    def test_dimension_edits_retain_new_face_support(self):
        profile = self.profile()
        settings = dict(extrusion.DEFAULTS, length=5, refine=True)
        feature = extrusion.save(self.doc, [(profile, '')], {}, settings)
        face = next('Face%d' % i for i, f in enumerate(feature.Shape.Faces, 1)
                    if f.BoundBox.ZMin > 4.99)
        attached = modeling.new_sketch(self.doc)
        attached.AttachmentSupport = (feature, [face])
        attached.MapMode = 'FlatFace'
        self.doc.recompute()
        for length in (8, 4):
            extrusion.save(self.doc, [(profile, '')], {}, dict(settings, length=length), feature)
            self.assertNotIn('Invalid', attached.State)
            self.assertEqual(attached.AttachmentSupport[0][1][0], face)
            self.assertAlmostEqual(attached.Placement.Base.z, length)

    def test_refinement_preserves_projection_names_through_edit_and_reopen(self):
        profile = self.profile()
        settings = dict(extrusion.DEFAULTS, length=5, refine=False)
        feature = extrusion.save(self.doc,[(profile,'')],{},settings)
        edge = next(i for i,e in enumerate(feature.Shape.Edges,1)
                    if abs(e.Length-20)<1e-7 and e.CenterOfMass.y>14 and e.CenterOfMass.z>4)
        projection = modeling.new_sketch(self.doc)
        projection.addExternal(feature.Name,'Edge'+str(edge),True,False)
        self.doc.recompute()
        def check():
            self.assertEqual(len(projection.ExternalGeo),3)
            facade = Sketcher.ExternalGeometryFacade(projection.ExternalGeo[2])
            self.assertFalse(facade.testFlag('Missing'))
            self.assertAlmostEqual(projection.ExternalGeo[2].length(),20,places=6)
            source, refs = projection.ExternalGeometry[0]
            self.assertEqual(source, feature)
            edge = source.Shape.getElement(refs[0])
            self.assertAlmostEqual(edge.CenterOfMass.y, 15)
            self.assertAlmostEqual(edge.CenterOfMass.z, feature.Shape.BoundBox.ZMax)
        check()
        extrusion.save(self.doc,[(profile,'')],{},dict(settings,refine=True),feature)
        self.assertEqual(len(feature.Shape.Faces),6)
        check()
        for length in (8,4):
            extrusion.save(self.doc,[(profile,'')],{},dict(settings,refine=True,length=length),feature)
            check()
        names = (feature.Name, projection.Name, profile.Name)
        path = self.output/'RefinedProjection.cadprt'
        document.save_document(self.doc,path)
        App.closeDocument(self.doc.Name)
        self.doc = App.openDocument(str(path))
        feature,projection,profile = [self.doc.getObject(n) for n in names]
        feature.touch(); self.doc.recompute(); check()
