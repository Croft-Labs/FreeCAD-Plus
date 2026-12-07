# SPDX-License-Identifier: LGPL-2.1-or-later
import json, os, unittest
from pathlib import Path
import FreeCAD as App, FreeCADGui as Gui, Part
from PySide6 import QtCore,QtWidgets,QtTest
from freecad_plus import document, editing, curve3d, curve3d_task, result_names, modeling, sketch_placement


class TestCurve3D(unittest.TestCase):
    def setUp(self):
        self.doc=document.new_document('CurveTests');self.owner=document.validate(self.doc).Definitions[0]
        editing.edit((document.validate(self.doc).Group[0],));Gui.Selection.clearSelection()
    def tearDown(self):
        if curve3d_task._active:curve3d_task._active.reject()
        if Gui.Control.activeDialog():Gui.Control.closeDialog()
        if self.doc and App.getDocument(self.doc.Name):App.closeDocument(self.doc.Name)
        QtTest.QTest.qWait(50)
    def points(self):
        cfg=curve3d.defaults();cfg['points']=[dict(id=str(i),kind='Coordinates',xyz=p) for i,p in enumerate(((0,0,0),(20,12,20),(8,26,40),(25,9,60)))];return cfg
    def sketch(self,points,rotation=None):
        obj=self.owner.newObject('Sketcher::SketchObject','Sketch001');c=Part.BSplineCurve();c.interpolate([App.Vector(*p) for p in points]);obj.addGeometry(c,False)
        if rotation:obj.Placement.Rotation=rotation
        self.doc.recompute();return obj
    def pair(self):
        a=self.sketch(((0,0,0),(20,12,0),(40,0,0)))
        b=self.sketch(((0,0,0),(20,20,0),(40,10,0)),App.Rotation(App.Vector(1,0,0),90))
        cfg=curve3d.defaults();cfg.update(method=curve3d.METHODS[1],sketches=[0,1]);return [(a,'Edge1'),(b,'Edge1')],cfg
    def depth(self,rational=False):
        if rational:
            a=self.owner.newObject('Sketcher::SketchObject','Sketch001');a.addGeometry(Part.Arc(App.Vector(0,0,0),App.Vector(10,10,0),App.Vector(20,0,0)),False);self.doc.recompute()
        else:a=self.sketch(((0,0,0),(20,12,0),(40,0,0)))
        cfg=curve3d.defaults();cfg.update(method=curve3d.METHODS[2],sketches=[0],depths=[dict(id=str(i),kind='Depth value',position=f,depth=d) for i,(f,d) in enumerate(((0,0),(.5,30),(1,10)))])
        return [(a,'Edge1')],cfg
    def test_through_points_and_straight(self):
        cfg=self.points();smooth=curve3d.solve(self.owner,[],cfg)
        for row in cfg['points']:self.assertLess(Part.Vertex(App.Vector(*row['xyz'])).distToShape(smooth)[0],1e-7)
        cfg['smooth']=False;straight=curve3d.solve(self.owner,[],cfg);self.assertEqual(len(straight.Edges),3)
        self.assertGreater(abs(smooth.Length-straight.Length),.1)
        cfg['closed']=True;self.assertTrue(curve3d.solve(self.owner,[],cfg).isClosed())
    def test_duplicates_and_missing_references_rejected(self):
        cfg=self.points();cfg['points'][1]['xyz']=cfg['points'][0]['xyz']
        with self.assertRaisesRegex(ValueError,'distinct'):curve3d.solve(self.owner,[],cfg)
        cfg=self.points();cfg['points'][1]=dict(kind='Linked vertex',source=None)
        with self.assertRaisesRegex(ValueError,'missing'):curve3d.solve(self.owner,[],cfg)
    def test_linked_points_recompute_and_undo(self):
        source=self.owner.newObject('Part::Feature','Source');source.Shape=Part.makeLine(App.Vector(),App.Vector(20,10,30));self.doc.recompute()
        cfg=curve3d.defaults();cfg['points']=[dict(kind='Linked vertex',source=0),dict(kind='Linked vertex',source=1)]
        f=curve3d.save(self.doc,[(source,'Vertex1'),(source,'Vertex2')],cfg);name=f.Name;self.assertEqual(f.Label,'3D Curve001')
        with document.transaction(self.doc,'Move source'):source.Placement.Base.z=10;self.doc.recompute()
        self.assertAlmostEqual(f.Shape.Vertexes[0].Point.z,10)
        self.doc.undo();self.doc.recompute();self.assertAlmostEqual(f.Shape.Vertexes[0].Point.z,0)
        self.doc.redo();self.doc.recompute();self.assertAlmostEqual(f.Shape.Vertexes[0].Point.z,10)
        self.assertEqual(f.Name,name)
    def test_point_on_curve_uses_arc_length_and_orientation(self):
        edge=Part.makeCircle(10,App.Vector(),App.Vector(0,0,1),0,90)
        p=curve3d.edge_point(edge,.5);self.assertAlmostEqual(p.x,10/2**.5,places=6);self.assertAlmostEqual(p.y,p.x)
        edge.reverse();q=curve3d.edge_point(edge,.25);self.assertLess(q.x,q.y)
    def test_two_sketches_and_segment_bound(self):
        refs,cfg=self.pair();smooth=curve3d.solve(self.owner,refs,cfg);self.assertTrue(smooth.isValid())
        cfg['smooth']=False;cfg['tolerance']=.1;straight=curve3d.solve(self.owner,refs,cfg)
        for edge in smooth.Edges:
            for p in edge.discretize(300):self.assertLessEqual(Part.Vertex(p).distToShape(straight)[0],.100001)
    def test_parallel_sketches_rejected(self):
        refs,cfg=self.pair();refs[1][0].Placement.Rotation=App.Rotation();self.doc.recompute()
        with self.assertRaisesRegex(ValueError,'nonparallel'):curve3d.solve(self.owner,refs,cfg)
    def test_depth_preserves_footprint_and_depth_stations(self):
        for rational in (False,True):
            refs,cfg=self.depth(rational);shape=curve3d.solve(self.owner,refs,cfg);base=refs[0][0].Shape.Edges[0]
            for p in shape.discretize(200):self.assertLess(Part.Vertex(App.Vector(p.x,p.y,0)).distToShape(base)[0],1e-6)
            for row in cfg['depths']:
                p=curve3d.edge_point(base,row['position'])+App.Vector(0,0,row['depth']);self.assertLess(Part.Vertex(p).distToShape(shape)[0],1e-6)
    def test_depth_straight_and_signed_depth(self):
        refs,cfg=self.depth();cfg['depths'][1]['depth']=-30;cfg['smooth']=False;shape=curve3d.solve(self.owner,refs,cfg)
        self.assertLess(shape.BoundBox.ZMin,-29.9)
        self.assertTrue(all(isinstance(e.Curve,Part.Line) for e in shape.Edges))
    def test_save_reopen_all_methods_and_names(self):
        values=[([],self.points()),self.pair(),self.depth(True)];saved=[]
        for refs,cfg in values:
            obj=curve3d.save(self.doc,refs,cfg);saved.append((obj.Name,obj.Shape.Length,obj.Label))
        self.assertEqual([v[2] for v in saved],['3D Curve001','3D Curve002','3D Curve003'])
        path=Path(os.environ['PLUS_TEST_DIR'])/'curves.cadprt';document.save_document(self.doc,path);name=self.doc.Name;App.closeDocument(name);self.doc=None;self.doc=document.open_document(path);self.doc.recompute()
        for name,length,label in saved:
            obj=self.doc.getObject(name);self.assertEqual(obj.Label,label);self.assertFalse(obj.CurveError);self.assertAlmostEqual(obj.Shape.Length,length)
    def test_custom_names_and_existing_names_preserved(self):
        a=curve3d.save(self.doc,[],self.points(),name='Guide rail');identity=a.Name
        b=curve3d.save(self.doc,[],self.points());self.assertEqual(b.Label,'3D Curve001')
        curve3d.save(self.doc,[],self.points(),a,name='Guide rail edited');self.assertEqual(a.Name,identity)
        old=self.owner.newObject('Sketcher::SketchObject','Sketch');self.assertEqual(old.Label,'Sketch')
        self.assertEqual(result_names.defaults(self.owner,['Sketch','Plane','Extrude']),['Sketch001','Plane','Extrude'])
        one=modeling.new_sketch(self.doc);two=modeling.new_sketch(self.doc);self.assertEqual([one.Label,two.Label],['Sketch001','Sketch002']);self.assertEqual(old.Label,'Sketch')
    def test_coordinate_expression_recompute(self):
        cfg=self.points();variable=self.owner.newObject('Part::Feature','Dimensions');variable.Shape=Part.Vertex(App.Vector());variable.addProperty('App::PropertyLength','Lift').Lift=40
        ref=dict(document=str(self.doc.Uid),object=variable.Name,property='Lift');meta={'z':'mm','@reference:z':json.dumps(ref)}
        obj=curve3d.save(self.doc,[],cfg,metadata=meta,paths={'z':['points',2,'xyz',2]})
        variable.Lift=55;self.doc.recompute();self.assertAlmostEqual(curve3d.settings(obj)['points'][2]['xyz'][2],55)
        self.assertLess(Part.Vertex(App.Vector(8,26,55)).distToShape(obj.Shape)[0],1e-6)
    def test_panel_radio_selection_apply_cancel_and_edit(self):
        task=curve3d_task.show();self.assertEqual(task.names.value(),'3D Curve001')
        for r in self.points()['points']:task.add_point('Coordinates',record=r)
        task.render(force=True);self.assertTrue(task.valid,task.status.text())
        task.methods[1].click();self.assertTrue(task.points_section.isHidden());task.methods[2].click();self.assertFalse(task.depth_section.isHidden());task.methods[0].click();self.assertEqual(len(task.point_rows),4)
        task.straight.click();task.render(force=True);self.assertTrue(task.apply(),task.status.text());obj=task.result
        self.assertEqual(obj.Label,'3D Curve001');self.assertEqual(len(obj.Shape.Edges),3);self.assertEqual(task.names.value(),'3D Curve002')
        task.reject();self.assertIsNotNone(self.doc.getObject(obj.Name))
        task=curve3d_task.show(obj);self.assertEqual(len(task.point_rows),4);task.names.field.setText('Discard name');task.reject();self.assertEqual(obj.Label,'3D Curve001')
    def test_panel_failure_keeps_draft_and_prevents_creation(self):
        task=curve3d_task.show();task.add_point('Coordinates');task.add_point('Coordinates');before=len(self.doc.Objects)
        self.assertFalse(task.accept());self.assertEqual(len(task.point_rows),2);self.assertEqual(len(self.doc.Objects),before);task.reject()
    def test_panel_linked_picking_and_manual_preview(self):
        source=self.owner.newObject('Part::Feature','Source');source.Shape=Part.makeLine(App.Vector(),App.Vector(20,10,30));self.doc.recompute()
        task=curve3d_task.show();task.addSelection(self.doc.Name,source.Name,'Vertex1');task.addSelection(self.doc.Name,source.Name,'Vertex2');task.render(force=True)
        self.assertEqual(len(task.point_rows),2);self.assertTrue(task.valid,task.status.text());self.assertEqual(task.shared.backend.input_count,2)
        task.shared.automatic.setChecked(False);source.Placement.Base.z=12;self.doc.recompute();task.render(automatic=False);self.assertTrue(task.shared.preview.pending)
        task.render(force=True);self.assertFalse(task.shared.preview.pending);self.assertTrue(task.accept())

    def test_panel_sketch_methods_create_and_edit(self):
        for method in (1,2):
            refs,cfg=self.pair() if method==1 else self.depth(True)
            task=curve3d_task.show();task.methods[method].click()
            for ref in refs:
                task.addSelection(self.doc.Name,ref[0].Name,ref[1])
            if method==2:
                task.clear_points(True)
                for row in cfg['depths']:task.add_point('Depth value',True,row)
            task.render(force=True);self.assertTrue(task.valid,task.status.text());self.assertTrue(task.apply(),task.status.text());obj=task.result
            self.assertEqual(curve3d.settings(obj)['method'],curve3d.METHODS[method]);self.assertTrue(task.accept())
            task=curve3d_task.show(obj);task.render(force=True);self.assertTrue(task.valid,task.status.text());self.assertEqual(task.method_group.checkedId(),method);task.reject()

    def test_preselection_and_cleanup(self):
        source=self.owner.newObject('Part::Feature','Source');source.Shape=Part.makeLine(App.Vector(),App.Vector(20,10,30));self.doc.recompute()
        Gui.Selection.addSelection(source,'Vertex1');Gui.Selection.addSelection(source,'Vertex2');scene=Gui.activeDocument().activeView().getSceneGraph();count=scene.getNumChildren()
        task=curve3d_task.show();self.assertEqual(len(task.point_rows),2);task.render(force=True);self.assertTrue(task.valid)
        task.reject();self.assertEqual(scene.getNumChildren(),count)

    def test_shared_enter_completes_curve(self):
        task=curve3d_task.show()
        for row in self.points()['points']:task.add_point('Coordinates',record=row)
        task.render(force=True);Gui.getMainWindow().activateWindow();QtWidgets.QApplication.setActiveWindow(Gui.getMainWindow())
        task.names.field.setFocus();QtTest.QTest.qWait(100);QtTest.QTest.keyClick(task.names.field,QtCore.Qt.Key_Return);QtTest.QTest.qWait(100)
        self.assertTrue(task.closed);self.assertTrue(task.result.Shape.isValid())

    def test_linked_depth_and_transformed_sketch(self):
        refs,cfg=self.depth(True);sketch=refs[0][0];sketch.Placement=App.Placement(App.Vector(10,20,30),App.Rotation(App.Vector(1,0,0),35));self.doc.recompute()
        edge,normal=curve3d.sketch_edge(self.owner,refs,0);p=curve3d.edge_point(edge,.5)+normal*30
        source=self.owner.newObject('Part::Feature','DepthPoint');source.Shape=Part.Vertex(p);self.doc.recompute();refs.append((source,'Vertex1'));cfg['depths'][1]=dict(kind='Linked 3D point',source=1)
        shape=curve3d.solve(self.owner,refs,cfg);self.assertLess(Part.Vertex(p).distToShape(shape)[0],1e-6)
        source.Shape=Part.Vertex(p+App.Vector(1,0,0));self.doc.recompute()
        with self.assertRaisesRegex(ValueError,'does not project'):curve3d.solve(self.owner,refs,cfg)

    def test_missing_end_depth_and_cycle_rejected(self):
        refs,cfg=self.depth();cfg['depths']=cfg['depths'][1:]
        with self.assertRaisesRegex(ValueError,'both the start'):curve3d.solve(self.owner,refs,cfg)
        obj=curve3d.save(self.doc,[],self.points());cfg=curve3d.defaults();cfg['points']=[dict(kind='Linked vertex',source=0),dict(kind='Coordinates',xyz=[0,0,10])]
        with self.assertRaisesRegex(ValueError,'itself'):curve3d.save(self.doc,[(obj,'Vertex1')],cfg,obj)

    def test_panel_formula_metadata_survives_row_switch_and_edit(self):
        variable=self.owner.newObject('Part::Feature','Dimensions');variable.Shape=Part.Vertex(App.Vector());variable.addProperty('App::PropertyLength','Lift').Lift=40
        task=curve3d_task.show()
        for row in self.points()['points']:task.add_point('Coordinates',record=row)
        field=task.point_rows[2].fields['Z'];field._quantity_reference=dict(document=str(self.doc.Uid),object=variable.Name,property='Lift');task.shared.editors[field].reload()
        task.points.setCurrentRow(0);task.methods[2].click();task.methods[0].click();task.render(force=True);self.assertTrue(task.apply(),task.status.text());obj=task.result;task.reject()
        variable.Lift=65;self.doc.recompute();self.assertAlmostEqual(curve3d.settings(obj)['points'][2]['xyz'][2],65)
        task=curve3d_task.show(obj);self.assertIsNotNone(task.point_rows[2].fields['Z']._quantity_reference);task.reject()

    def test_deleted_source_retains_reference_slots_and_recovers(self):
        sources=[]
        for i in range(3):
            obj=self.owner.newObject('Part::Feature','Point');obj.Shape=Part.Vertex(App.Vector(i*10,i*i,0));sources.append(obj)
        self.doc.recompute();cfg=curve3d.defaults();cfg['points']=[dict(kind='Linked vertex',source=i) for i in range(3)]
        obj=curve3d.save(self.doc,[(s,'Vertex1') for s in sources],cfg)
        with document.transaction(self.doc,'Remove source'):self.doc.removeObject(sources[1].Name);self.doc.recompute()
        self.assertIsNone(curve3d.references(obj)[1][0]);self.assertEqual(curve3d.references(obj)[2][0],sources[2]);self.assertTrue(obj.CurveError);self.assertTrue(obj.Shape.isNull())
        task=curve3d_task.show(obj);self.assertEqual(len(task.point_rows),3);self.assertFalse(task.point_rows[1].source.collector.references);task.reject()
        self.doc.undo();self.doc.recompute();self.assertFalse(obj.CurveError);self.assertTrue(obj.Shape.isValid())


def verify_reopen(path):
    doc=document.open_document(Path(path)/'curves.cadprt');doc.recompute()
    features=[o for o in doc.Objects if curve3d.is_curve(o)]
    assert len(features)==3
    for obj in features:assert not obj.CurveError and obj.Shape.isValid()
    App.closeDocument(doc.Name)
