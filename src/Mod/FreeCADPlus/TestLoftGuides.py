# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native sketch/3D-curve guide geometry, associative persistence and task tests."""
import json, os, unittest
from pathlib import Path
import FreeCAD as App, FreeCADGui as Gui, Part
from PySide6 import QtTest,QtCore
from freecad_plus import document,editing,curve3d,loft,loft_guides,loft_task,extrude_task
from freecad_plus.selection_list import pick_intent


class TestLoftGuides(unittest.TestCase):
    def setUp(self):
        self.doc=document.new_document('GuideTests');self.owner=document.validate(self.doc).Definitions[0]
        editing.edit((document.validate(self.doc).Group[0],));Gui.Selection.clearSelection()
    def tearDown(self):
        if extrude_task._active:extrude_task._active.reject()
        if Gui.Control.activeDialog():Gui.Control.closeDialog()
        if self.doc and App.getDocument(self.doc.Name):App.closeDocument(self.doc.Name)
        QtTest.QTest.qWait(30)
    def sketch(self,points,placement=None,smooth=False):
        obj=self.owner.newObject('Sketcher::SketchObject','Sketch001')
        vectors=[App.Vector(*p) for p in points]
        if smooth:
            c=Part.BSplineCurve();c.interpolate(Points=vectors,Parameters=[i/(len(vectors)-1) for i in range(len(vectors))]);obj.addGeometry(c,False)
        else:
            for a,b in zip(vectors,vectors[1:]):obj.addGeometry(Part.LineSegment(a,b),False)
        if placement:obj.Placement=placement
        self.doc.recompute();return obj
    def curve(self,points,smooth=True):
        cfg=curve3d.defaults();cfg.update(smooth=smooth,parameterization=0.)
        cfg['points']=[dict(kind='Coordinates',xyz=p) for p in points]
        return curve3d.save(self.doc,[],cfg)
    def sheet(self,kind='mixed',smooth=True):
        refs=[(self.sketch([(-10,0,0),(10,0,0)],App.Placement(App.Vector(0,0,z),App.Rotation())), '') for z in (0,10,20)]
        guides=[]
        for i,x in enumerate((-10,0,10)):
            points=[(x,y,z) for y,z in ((0,0),(5,5),(0,10),(-2,15),(0,20))]
            if kind=='sketch' or (kind=='mixed' and i==0):
                # Sketch local XY maps to world YZ; the plane is x=constant.
                obj=self.sketch([(z,y,0) for _,y,z in points],App.Placement(App.Vector(x,0,0),App.Rotation(App.Vector(0,1,0),-90)),smooth)
            else:obj=self.curve(points,smooth)
            guides.append((obj,''))
        links={};loft_guides.replace(links,guides)
        return refs,links,dict(loft.DEFAULTS,output='Sheet')
    def solid(self,smooth=True):
        rings=[[(sx*w/2,sy*h/2,z) for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1))]
               for z,w,h in zip((0,5,10,15,20),(20,27,14,24,18),(16,20,10,19,14))]
        refs=[]
        for i in (0,2,4):
            points=[(x,y,0) for x,y,z in rings[i]];points.append(points[0])
            refs.append((self.sketch(points,App.Placement(App.Vector(0,0,rings[i][0][2]),App.Rotation())),''))
        guides=[(self.curve([r[k] for r in rings],smooth),'') for k in range(4)]
        links={};loft_guides.replace(links,guides);return refs,links,dict(loft.DEFAULTS)
    def assert_on_surface(self,refs,shape,tol=1e-6):
        shape=Part.makeCompound(shape.Faces)
        for obj,sub in refs:
            source=obj.Shape.getElement(sub) if sub else obj.Shape
            for group in Part.sortEdges(source.Edges):
                for p in Part.Wire(group).discretize(Number=41):self.assertLess(Part.Vertex(p).distToShape(shape)[0],tol,f'{obj.Name}, {p}, smooth={getattr(obj,"CurveSettings","")}')
    def test_guides_may_share_terminal_point_only(self):
        p = [App.Vector(x,y,0) for x,y in [(5,5),(-5,5),(-5,-5),(5,-5)]]
        tip = Part.Vertex(App.Vector(0,0,10))
        wire = Part.makePolygon(p+p[:1])
        guides = [Part.makeLine(a,tip.Point) for a in p]
        for pair in ([wire,tip], [tip,wire]):
            s=loft_guides.build([[q] for q in pair],guides,loft.DEFAULTS)
            self.assertTrue(s.isValid() and s.isClosed())
            self.assertAlmostEqual(s.Volume,1000/3)
        guides[0]=Part.makeLine(p[0],App.Vector(1,0,10))
        with self.assertRaisesRegex(ValueError,'end at'):
            loft_guides.build([[wire],[tip]],guides,loft.DEFAULTS)

    def test_tapered_wing_uses_corresponding_airfoil_seams(self):
        from freecad_plus import loft_sections
        def profile(y,c,x):
            curve=Part.BSplineCurve()
            pts=[App.Vector(x+c*u,y,c*z) for u,z in [(0,0),(.055,.035),(.25,.06),(.53,.045),
                (.94,.006),(1,0),(.94,-.006),(.53,-.039),(.25,-.045),(.055,-.028)]]
            curve.interpolate(pts,PeriodicFlag=True)
            return [Part.Wire(curve.toShape())]
        wing=[profile(*p) for p in [(-914.4,116,94),(-252,310,9),(0,330,0),(252,310,9),(914.4,116,94)]]
        result=loft_sections.build(wing,loft.DEFAULTS)
        self.assertTrue(result.isValid() and result.isClosed())
        span=[]
        for y in (-748,-579,-411,0,411,579,748):
            cut=result.section(Part.makePlane(1200,1200,App.Vector(-400,y,500),App.Vector(0,1,0),App.Vector(1,0,0)))
            x=[p.x for edge in cut.Edges for p in edge.discretize(Number=121)]
            span.append(round(max(x)-min(x),3))
        self.assertEqual(span,span[::-1])
        self.assertTrue(150<span[0]<span[1]<span[2]<span[3])
        from freecad_plus.section_twist import rotate_sections
        twisted = rotate_sections(wing, '[-6,-3,0,-3,-6]')
        rotated = loft_sections.build(twisted,loft.DEFAULTS)
        self.assertTrue(rotated.isValid() and rotated.isClosed())
        for section in twisted:
            for point in section[0].discretize(Number=21):
                self.assertLess(Part.Vertex(point).distToShape(rotated)[0], 1e-5)
        wing[1],wing[2]=wing[2],wing[1]
        with self.assertRaisesRegex(ValueError,'span order'):loft_sections.build(wing,loft.DEFAULTS)

    def test_sketch_and_3d_sheet_guides_exact_and_influential(self):
        for kind in ('sketch','3d','mixed'):
            refs,links,values=self.sheet(kind)
            result,_,_=loft.evaluate(self.owner,refs,links,values)
            self.assertTrue(result.isValid());self.assertFalse(result.Solids)
            self.assert_on_surface(refs+loft_guides.references(links),result)
            ordinary,_,_=loft.evaluate(self.owner,refs,{},values)
            guide=loft_guides.references(links)[0][0].Shape
            self.assertGreater(max(Part.Vertex(p).distToShape(ordinary)[0] for p in guide.Edges[0].discretize(Number=41)),4)
    def test_solid_smooth_and_straight_guides(self):
        for smooth in (True,False):
            refs,links,values=self.solid(smooth)
            result,_,_=loft.evaluate(self.owner,refs,links,values)
            self.assertTrue(result.isValid());self.assertTrue(result.isClosed());self.assertEqual(len(result.Solids),1)
            self.assert_on_surface(refs+loft_guides.references(links),result)
    def test_reversed_guides_and_profiles(self):
        refs,links,values=self.sheet('3d')
        a,_,_=loft.evaluate(self.owner,refs,links,values)
        for obj,_ in loft_guides.references(links):
            cfg=curve3d.settings(obj);cfg['points'].reverse();curve3d.save(self.doc,[],cfg,obj)
        b,_,_=loft.evaluate(self.owner,list(reversed(refs)),links,values)
        self.assertAlmostEqual(a.Area,b.Area,places=6)
        self.assert_on_surface(refs+loft_guides.references(links),b)
    def test_invalid_intersections_order_and_boundaries(self):
        refs,links,values=self.sheet()
        guides=loft_guides.references(links)
        with self.assertRaisesRegex(ValueError,'at least two'):loft.evaluate(self.owner,refs,{'guide:0':guides[0]},values)
        with self.assertRaisesRegex(ValueError,'endpoints'):loft.evaluate(self.owner,refs,{'guide:0':guides[0],'guide:1':guides[1]},values)
        with self.assertRaisesRegex(ValueError,'order'):loft.evaluate(self.owner,[refs[0],refs[2],refs[1]],links,values)
        for key in ('ruled','closed'):
            with self.assertRaisesRegex(ValueError,'Turn off'):loft.evaluate(self.owner,refs,links,dict(values,**{key:True}))
        guides[0][0].Placement.Base.y=1;self.doc.recompute()
        with self.assertRaisesRegex(ValueError,'Guide 1, profile 1'):loft.evaluate(self.owner,refs,links,values)
    def test_save_recompute_delete_undo_and_reopen(self):
        refs,links,values=self.solid();feature=loft.save(self.doc,refs,links,values);name=feature.Name
        volume=feature.Shape.Volume;source=loft_guides.references(links)[0][0];cfg=curve3d.settings(source)
        cfg['points'][1]['xyz'][0]-=3
        curve3d.save(self.doc,[],cfg,source);self.doc.recompute()
        self.assertFalse(feature.LoftError);self.assertNotAlmostEqual(volume,feature.Shape.Volume,places=4)
        with document.transaction(self.doc,'Delete guide'):self.doc.removeObject(source.Name)
        self.doc.recompute();self.assertTrue(feature.Shape.isNull());self.assertTrue(feature.LoftError)
        self.assertIsNone(loft.references(feature)['guide:0'][0]);self.assertIsNotNone(loft.references(feature)['guide:1'][0])
        task=loft_task.show(feature);task.render();self.assertFalse(task.valid);self.assertEqual(task.guides.count(),4)
        self.assertIn('Missing',task.guides.item(0).text());task.reject()
        self.doc.undo();self.doc.recompute();self.assertFalse(feature.LoftError);self.assertTrue(feature.Shape.isValid())
        file=Path(os.environ['PLUS_TEST_DIR'])/'guided-solid.cadprt';self.doc.saveAs(str(file))
        (file.with_suffix('.json')).write_text(json.dumps(dict(name=name,volume=feature.Shape.Volume)))
        App.closeDocument(self.doc.Name);self.doc=App.openDocument(str(file));self.doc.recompute()
        self.assertFalse(self.doc.getObject(name).LoftError)
    def test_boolean_add_and_subtract(self):
        refs,links,values=self.solid()
        body=self.owner.newObject('PartDesign::Body','Body');target=body.newObject('PartDesign::Feature','Target')
        target.Shape=Part.makeBox(8,8,15,App.Vector(-4,-4,-5));self.doc.recompute();links['target']=(target,'')
        for mode in ('Add','Subtract'):
            result,_,_=loft.evaluate(self.owner,refs,links,dict(values,operation=mode))
            self.assertTrue(result.isValid());self.assertEqual(len(result.Solids),1)
            self.assertGreater(result.Volume,target.Shape.Volume) if mode=='Add' else self.assertLess(result.Volume,target.Shape.Volume)
    def test_circular_profiles_and_rational_guides(self):
        refs=[]
        for z in (0,10,20):
            obj=self.owner.newObject('Sketcher::SketchObject','Sketch001')
            obj.addGeometry(Part.Circle(App.Vector(),App.Vector(0,0,1),10),False);obj.Placement.Base.z=z
            refs.append((obj,''))
        self.doc.recompute()
        rails=[(self.curve([(x,0,0),(x*1.25,0,5),(x,0,10),(x*.8,0,15),(x,0,20)]),'') for x in (-10,10)]
        links={};loft_guides.replace(links,rails)
        shape,_,_=loft.evaluate(self.owner,refs,links,loft.DEFAULTS)
        self.assertTrue(shape.isValid());self.assertEqual(len(shape.Solids),1);self.assert_on_surface(refs+rails,shape)
        # A rational quadratic guide pair (semicircle bulge in YZ).
        refs=[(self.sketch([(-10,0,0),(10,0,0)],App.Placement(App.Vector(0,0,z),App.Rotation())), '') for z in (0,20)]
        rails=[]
        for x in (-10,10):
            obj=self.owner.newObject('Sketcher::SketchObject','Sketch001')
            obj.addGeometry(Part.Arc(App.Vector(0,0,0),App.Vector(10,10,0),App.Vector(20,0,0)),False)
            obj.Placement=App.Placement(App.Vector(x,0,0),App.Rotation(App.Vector(0,1,0),-90));rails.append((obj,''))
        self.doc.recompute();loft_guides.replace(links,rails)
        shape,_,_=loft.evaluate(self.owner,refs,links,dict(loft.DEFAULTS,output='Sheet'))
        self.assert_on_surface(refs+rails,shape)
    def test_crossing_rails_repeated_crossings_and_overlaps(self):
        refs,links,values=self.sheet('3d');refs=[refs[0],refs[-1]]
        rails=[(self.curve([(x,0,0),(0,0,10),(x,0,20)],False),'') for x in (-10,10)]
        loft_guides.replace(links,rails)
        with self.assertRaisesRegex(ValueError,'cross or touch'):loft.evaluate(self.owner,refs,links,values)
        rails[0]=(self.curve([(-10,0,0),(-5,0,0),(-10,0,20)],False),'');loft_guides.replace(links,rails)
        with self.assertRaisesRegex(ValueError,'overlaps'):loft.evaluate(self.owner,refs,links,values)
        rails[0]=(self.curve([(-10,0,0),(-5,0,5),(-1,0,-5),(-10,0,20)],False),'');loft_guides.replace(links,rails)
        with self.assertRaisesRegex(ValueError,'more than once'):loft.evaluate(self.owner,refs,links,values)
    def test_component_transform_and_profile_reversal(self):
        refs,links,values=self.solid();shape,_,_=loft.evaluate(self.owner,refs,links,values)
        self.owner.Placement=App.Placement(App.Vector(120,-35,60),App.Rotation(App.Vector(1,1,1),35));self.doc.recompute()
        transformed,_,_=loft.evaluate(self.owner,refs,links,values)
        self.assertAlmostEqual(shape.Volume,transformed.Volume,places=6)
        # Reversed topology of a middle profile keeps the same rail correspondence.
        old=refs[1][0];obj=self.owner.newObject('Part::Feature','ReversedSection')
        obj.Shape=old.Shape.copy();obj.Shape=obj.Shape.reversed();refs[1]=(obj,'');self.doc.recompute()
        result,_,_=loft.evaluate(self.owner,refs,links,values)
        self.assertAlmostEqual(result.Volume,shape.Volume,places=6)
    def test_downstream_cap_reference_edit_and_undo(self):
        from freecad_plus import extrusion
        refs,links,values=self.solid();feature=loft.save(self.doc,refs,links,values);identity=feature.ID
        face=next('Face'+str(i+1) for i,f in enumerate(feature.Shape.Faces) if isinstance(f.Surface,Part.Plane) and f.CenterOfMass.z>19)
        downstream=extrusion.save(self.doc,[(feature,face)],{'target':(feature,'')},dict(extrusion.DEFAULTS,operation='Add',length=3))
        original=downstream.Shape.Volume;guide=loft_guides.references(links)[0][0];cfg=curve3d.settings(guide);cfg['points'][1]['xyz'][0]-=2
        curve3d.save(self.doc,[],cfg,guide);self.doc.recompute()
        self.assertFalse(feature.LoftError);self.assertFalse(downstream.ExtrudeError);self.assertTrue(downstream.Shape.isValid())
        self.assertNotAlmostEqual(downstream.Shape.Volume,original,places=4)
        self.doc.undo();self.doc.recompute();self.assertAlmostEqual(downstream.Shape.Volume,original,places=4)
        self.doc.redo();self.doc.recompute();self.assertEqual(feature.ID,identity);self.assertFalse(downstream.ExtrudeError)
    def test_two_sketch_and_depth_curve_guides(self):
        refs=[(self.sketch([(0,0,0),(0,20,0)],App.Placement(App.Vector(x,0,z),App.Rotation())), '') for x,z in ((0,0),(40,10))]
        base=self.sketch([(0,0,0),(20,12,0),(40,0,0)],smooth=True)
        other=self.sketch([(0,0,0),(20,20,0),(40,10,0)],App.Placement(App.Vector(),App.Rotation(App.Vector(1,0,0),90)),True)
        cfg=curve3d.defaults();cfg.update(method='From Two Sketches',sketches=[0,1])
        a=curve3d.save(self.doc,[(base,'Edge1'),(other,'Edge1')],cfg)
        base=self.sketch([(0,0,0),(20,12,0),(40,0,0)],App.Placement(App.Vector(0,20,0),App.Rotation()),True)
        cfg=curve3d.defaults();cfg.update(method='Sketch + Depth',sketches=[0],depths=[dict(kind='Depth value',position=0.,depth=0.),dict(kind='Depth value',position=.5,depth=20.),dict(kind='Depth value',position=1.,depth=10.)])
        b=curve3d.save(self.doc,[(base,'Edge1')],cfg);rails=[(a,''),(b,'')]
        links={};loft_guides.replace(links,rails)
        shape,_,_=loft.evaluate(self.owner,refs,links,dict(loft.DEFAULTS,output='Sheet'))
        self.assert_on_surface(refs+rails,shape)
    def test_shared_panel_picking_apply_edit_cancel(self):
        refs,links,values=self.sheet();task=loft_task.show()
        task.outputs['Sheet'].setChecked(True);task.refs=refs;task.refresh_fields()
        task.pick='guides'
        for obj,sub in loft_guides.references(links):
            with pick_intent(False):task.addSelection(self.doc.Name,obj.Name,sub)
        task.render();self.assertTrue(task.valid,task.status.text());self.assertEqual(task.guides.count(),3)
        self.assertEqual(task.backend.input_count,6);task.guides.setCurrentRow(0)
        self.assertIn('Profile 3: intersects',task.guide_detail.text())
        self.assertTrue(task.controller.apply(),str(task.controller.issues));feature=task.result
        self.assertEqual(feature.LoftGuideCount,3);self.assertEqual(task.guides.count(),0)
        self.assertTrue(task.controller.done())
        task=loft_task.show(feature);task.render();self.assertTrue(task.valid,task.status.text())
        task.pickers['guides'].clear();task.render();self.assertTrue(task.valid);task.reject()
        self.assertEqual(feature.LoftGuideCount,3)


def verify_reopen(out):
    filename=Path(out)/'guided-solid.cadprt';expected=json.loads(filename.with_suffix('.json').read_text())
    doc=App.openDocument(str(filename));doc.recompute();feature=doc.getObject(expected['name'])
    assert feature.Shape.isValid() and not feature.LoftError and feature.LoftGuideCount==4
    assert abs(feature.Shape.Volume-expected['volume'])<1e-5
    App.closeDocument(doc.Name)
