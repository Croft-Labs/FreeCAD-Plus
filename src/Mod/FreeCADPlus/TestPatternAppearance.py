# SPDX-License-Identifier: LGPL-2.1-or-later
"""Pattern placements and authored materials through copy, union, edit and reopen."""
import os
import unittest
from pathlib import Path
import FreeCAD as App, FreeCADGui as Gui, Part
from freecad_plus import appearance, document, editing, planes, transforms
from TestShapeTransforms import TestShapeTransforms


class TestPatternAppearance(unittest.TestCase):
    setUp = TestShapeTransforms.setUp
    tearDown = TestShapeTransforms.tearDown

    def paint(self, obj, uniform=False):
        values = []
        for i, face in enumerate(obj.Shape.Faces):
            color = (.12, .56, .32) if uniform else (.15 + .1*(i % 5), .25, .7 - .05*(i % 5))
            values.append(App.Material(DiffuseColor=color, Transparency=.25,
                AmbientColor=(.12,.13,.14), SpecularColor=(.5,.4,.3),
                EmissiveColor=(.01,.02,.03), Shininess=.6))
        obj.ViewObject.ShapeAppearance = values
        obj.ViewObject.LineColor = (.3,.2,.1)
        obj.ViewObject.LineWidth = 3
        return self.materials(obj)

    def materials(self, obj):
        return [tuple(tuple(round(c,5) for c in value) if isinstance(value,tuple) else round(value,5)
                      for value in (getattr(mat,key) for key in appearance.FIELDS))
                for mat in appearance.materials(obj)]

    def steps(self):
        linear = dict(kind='Linear pattern',axis=0,count=3,value=14)
        polar = dict(kind='Polar pattern',axis=2,count=4,value=360,center=[20,0,0])
        mirror = dict(kind='Mirror',axis=2,offset=16)
        return ([linear], [polar], [mirror], [dict(linear,count=2),dict(mirror,axis=1,offset=15)])

    def assert_shape(self, actual, expected):
        self.assertTrue(actual.isValid())
        def center(shape):
            return sum((face.CenterOfMass*face.Area for face in shape.Faces),App.Vector())/shape.Area
        self.assertLess((center(actual)-center(expected)).Length,1e-7)
        self.assertAlmostEqual(actual.Volume,expected.Volume,places=6)
        self.assertEqual(len(actual.Faces),len(expected.Faces))
        for axis in 'XYZ':
            for suffix in ('Min','Max'):
                self.assertAlmostEqual(getattr(actual.BoundBox,axis+suffix),getattr(expected.BoundBox,axis+suffix),places=6)

    def test_separate_all_kinds_keep_placements_and_face_materials(self):
        wanted=self.paint(self.source)
        for steps in self.steps():
            with self.subTest(steps=steps):
                expected=transforms.evaluate(self.owner,self.refs,steps,False)
                outputs=transforms.save(self.doc,self.refs,steps,False)
                self.assertEqual(len(outputs),len(expected))
                for output, shape in zip(outputs,expected):
                    self.assert_shape(planes.shape(self.owner,(output,'')),shape)
                    self.assertEqual(self.materials(output),wanted)
                    self.assertEqual(output.ViewObject.LineColor,self.source.ViewObject.LineColor)
                    self.assertEqual(output.ViewObject.LineWidth,3)
                    self.assertTrue(any(isinstance(f.Surface,Part.Cylinder) for f in output.Shape.Faces))

    def test_uniform_touching_union_stays_refined(self):
        wanted=self.paint(self.source,True)[0]
        step=dict(kind='Linear pattern',axis=0,count=3,value=10)
        expected=transforms.evaluate(self.owner,self.refs,[step],True)[0]
        output=transforms.save(self.doc,self.refs,[step],True)[0]
        self.assert_shape(planes.shape(self.owner,(output,'')),expected)
        self.assertEqual(len(output.Shape.Solids),1)
        self.assertEqual(len(output.Shape.Faces),9)
        self.assertEqual(self.materials(output),[wanted]*9)

    def test_merged_faces_follow_planes_and_cylinders(self):
        blue=(.12,.28,.62);gold=(.94,.59,.09)
        for i,face in enumerate(self.source.Shape.Faces):
            appearance.apply(self.owner,[(self.source,i+1)],gold if isinstance(face.Surface,Part.Cylinder) or abs(face.CenterOfMass.z-6)<1e-7 else blue,35)
        for steps in self.steps():
            with self.subTest(steps=steps):
                output=transforms.save(self.doc,self.refs,steps,True)[0]
                for face,material in zip(planes.shape(self.owner,(output,'')).Faces,appearance.materials(output)):
                    wanted=gold if isinstance(face.Surface,Part.Cylinder) or abs(face.CenterOfMass.z-6)<1e-7 else blue
                    self.assertEqual(tuple(round(c,2) for c in material.DiffuseColor[:3]),wanted)
                    self.assertAlmostEqual(material.Transparency,.35)

    def test_multiple_sources_repeat_in_input_order(self):
        other=self.owner.newObject('Part::Feature','Other')
        other.Shape=Part.makeBox(5,4,3,App.Vector(0,20,0));self.doc.recompute()
        first=self.paint(self.source);second=self.paint(other,True)
        refs=self.refs+[(other,'')]
        for steps in self.steps():
            outputs=transforms.save(self.doc,refs,steps,False)
            for index,output in enumerate(outputs):
                self.assertEqual(self.materials(output),(first,second)[index%2])

    def test_merged_conflicting_face_uses_largest_area_and_stable_tie(self):
        self.source.Shape=Part.makeBox(6,8,6)
        other=self.owner.newObject('Part::Feature','Other');other.Shape=Part.makeBox(4,8,6,App.Vector(6,0,0))
        self.doc.recompute();appearance.apply(self.owner,[(self.source,None)],(.8,.1,.2))
        appearance.apply(self.owner,[(other,None)],(.1,.7,.2))
        step=dict(kind='Linear pattern',axis=0,count=2,value=10)
        refs=self.refs+[(other,'')]
        output=transforms.save(self.doc,refs,[step],True)[0]
        self.assertEqual(len(output.Shape.Solids),1);self.assertEqual(len(output.Shape.Faces),6)
        top=next(m for face,m in zip(output.Shape.Faces,appearance.materials(output)) if abs(face.CenterOfMass.z-6)<1e-7)
        self.assertEqual(tuple(round(v,2) for v in top.DiffuseColor[:3]),(.8,.1,.2))
        self.source.Shape=Part.makeBox(5,8,6);other.Shape=Part.makeBox(5,8,6,App.Vector(5,0,0));self.doc.recompute()
        output=transforms.save(self.doc,list(reversed(refs)),[step],True)[0]
        top=next(m for face,m in zip(output.Shape.Faces,appearance.materials(output)) if abs(face.CenterOfMass.z-6)<1e-7)
        self.assertEqual(tuple(round(v,2) for v in top.DiffuseColor[:3]),(.1,.7,.2))

    def test_rotated_owner_body_and_sheet(self):
        self.owner.Placement=App.Placement(App.Vector(30,20,10),App.Rotation(App.Vector(0,0,1),35))
        body=self.owner.newObject('PartDesign::Body','InputBody')
        body.Placement=App.Placement(App.Vector(5,3,2),App.Rotation(App.Vector(1,0,0),20))
        feature=body.newObject('PartDesign::Feature','Input');feature.Shape=self.source.Shape.copy();self.doc.recompute()
        for source in (feature,self.sheet):
            wanted=self.paint(source);refs=[(source,'')]
            steps=[dict(kind='Linear pattern',axis=2,count=3,value=12)]
            expected=transforms.evaluate(self.owner,refs,steps,False)
            outputs=transforms.save(self.doc,refs,steps,False)
            for obj,shape in zip(outputs,expected):
                self.assert_shape(planes.shape(self.owner,(obj,'')),shape)
                self.assertEqual(self.materials(obj),wanted)

    def test_edit_keeps_authored_results_and_new_copies_inherit(self):
        self.paint(self.source)
        step=dict(kind='Linear pattern',axis=0,count=2,value=14)
        outputs=transforms.save(self.doc,self.refs,[step],False)
        appearance.apply(self.owner,[(outputs[0],None)],(.9,.2,.1),60)
        before=[self.materials(obj) for obj in outputs];ids=[obj.ID for obj in outputs]
        appearance.apply(self.owner,[(self.source,None)],(.2,.8,.3),10)
        expected=self.materials(self.source)
        outputs=transforms.save(self.doc,self.refs,[dict(step,count=3,value=18)],False,feature=outputs[0])
        self.assertEqual([obj.ID for obj in outputs[:2]],ids)
        self.assertEqual([self.materials(obj) for obj in outputs[:2]],before)
        self.assertEqual(self.materials(outputs[2]),expected)
        self.source.touch();self.doc.recompute()
        self.assertEqual([self.materials(obj) for obj in outputs[:2]],before)

    def test_undo_redo_save_reopen_recompute(self):
        self.paint(self.source);undo=self.doc.UndoCount
        steps=self.steps()[1];outputs=transforms.save(self.doc,self.refs,steps,False)
        names=[obj.Name for obj in outputs];ids=[obj.ID for obj in outputs]
        values=[self.materials(obj) for obj in outputs]
        shapes=transforms.evaluate(self.owner,self.refs,steps,False)
        self.assertEqual(self.doc.UndoCount,undo+1)
        self.doc.undo();self.assertTrue(all(self.doc.getObject(name) is None for name in names))
        self.doc.redo();self.doc.recompute()
        self.assertEqual([self.materials(self.doc.getObject(name)) for name in names],values)
        path=Path(os.environ['PLUS_TEST_DIR'])/'pattern-appearance.cadprt'
        document.save_document(self.doc,path);App.closeDocument(self.doc.Name)
        self.doc=document.open_document(path);self.owner=document.validate(self.doc).Definitions[0]
        for name,identity,wanted,shape in zip(names,ids,values,shapes):
            obj=self.doc.getObject(name);obj.touch();self.doc.recompute()
            self.assertEqual(obj.ID,identity);self.assert_shape(planes.shape(self.owner,(obj,'')),shape)
            for actual,expected in zip(self.materials(obj),wanted):
                for a,b in zip(actual,expected):
                    for x,y in zip(a if isinstance(a,tuple) else (a,),b if isinstance(b,tuple) else (b,)):
                        self.assertAlmostEqual(x,y,delta=1/255)

    def test_merged_count_edit_keeps_authored_faces_and_colors_new_faces(self):
        for i,face in enumerate(self.source.Shape.Faces):
            appearance.apply(self.owner,[(self.source,i+1)],(.9,.6,.1) if isinstance(face.Surface,Part.Cylinder) else (.1,.3,.7))
        step=dict(kind='Linear pattern',axis=0,count=2,value=10)
        output=transforms.save(self.doc,self.refs,[step],True)[0]
        top=next(i+1 for i,face in enumerate(output.Shape.Faces) if abs(face.CenterOfMass.z-6)<1e-7)
        appearance.apply(self.owner,[(output,top)],(.7,.1,.8),40)
        identity=output.ID
        output=transforms.save(self.doc,self.refs,[dict(step,count=3)],True,feature=output)[0]
        self.assertEqual(output.ID,identity);self.assertEqual(len(output.Shape.Solids),1)
        self.assertEqual(len(output.Shape.Faces),9)
        for face,material in zip(output.Shape.Faces,appearance.materials(output)):
            wanted=(.9,.6,.1) if isinstance(face.Surface,Part.Cylinder) else (.7,.1,.8) if abs(face.CenterOfMass.z-6)<1e-7 else (.1,.3,.7)
            self.assertEqual(tuple(round(c,2) for c in material.DiffuseColor[:3]),wanted)
            if abs(face.CenterOfMass.z-6)<1e-7:self.assertAlmostEqual(material.Transparency,.4)
        saved=self.materials(output);name=output.Name
        self.doc.undo();self.doc.recompute()
        self.assertEqual(len(self.doc.getObject(name).Shape.Faces),8)
        self.doc.redo();self.doc.recompute()
        self.assertEqual(self.materials(self.doc.getObject(name)),saved)
