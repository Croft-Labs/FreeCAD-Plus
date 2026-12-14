# SPDX-License-Identifier: LGPL-2.1-or-later
"""Test in an isolated FreeCAD Plus GUI profile with synthetic rasters."""
import math
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore, QtGui, QtTest
from freecad_plus import (document, editing, extrude_outputs, extrusion, image_trace as trace,
                          reference_image as images, trace_task)
from TestFeatureCenteredModeling import TestFeatureCenteredModeling


def raster(blur=0, extra=False, slots=False):
    import cv2 as cv
    import numpy as np
    a = np.full((160,240),255,np.uint8)
    a[20:140,20:180] = 0
    if slots:
        for n in range(1,6):
            a[50:100,25*n:25*n+n] = 255
    else:
        cv.circle(a,(100,80),28,255,-1)
    if extra:
        a[55:105,200:230] = 0
    if blur:
        a = cv.GaussianBlur(a,(0,0),blur)
    return QtGui.QImage(a.data,240,160,240,QtGui.QImage.Format_Grayscale8).copy()


def curved_raster(kind):
    """Analytical silhouettes sampled at 8 px per mm on a 120 × 80 mm field."""
    import cv2 as cv
    import numpy as np
    y,x = np.mgrid[:640,:960]
    x=(x-479.5)/8
    y=(319.5-y)/8
    if kind=='ellipse':
        c,s = math.cos(.5),math.sin(.5)
        f = np.hypot((c*x+s*y)/35, (-s*x+c*y)/15)-1
    elif kind=='slot':
        f = np.hypot(x-np.clip(x,-24,24),y)-11
    elif kind=='rounded':
        x=np.abs(x)-23
        y=np.abs(y)-13
        f=np.hypot(np.maximum(x,0),np.maximum(y,0))-6
    elif kind=='organic':
        t = np.arctan2(y,x)
        f = np.hypot(x,y)-25-3*np.cos(3*t)-2*np.sin(5*t)
    elif kind=='circle':
        f = np.hypot(x,y)-22
    else:
        raise ValueError(kind)
    arr = cv.GaussianBlur((f>0).astype(np.uint8)*255,(0,0),2.)
    return QtGui.QImage(arr.data,960,640,960,QtGui.QImage.Format_Grayscale8).copy()


class TraceTests(unittest.TestCase):
    def setUp(self):
        TestFeatureCenteredModeling.setUp(self)
        editing.edit((self.root.Group[0],))
        self.xy = next(p for p in self.owner.Origin.OriginFeatures if p.Role == 'XY_Plane')
        self.folder = Path(os.environ['PLUS_TEST_DIR'])
        self.path = self.folder/(self._testMethodName+'.png')
        self.assertTrue(raster().save(str(self.path)))

    def tearDown(self):
        from freecad_plus import extrude_task
        for task in (trace_task._active,extrude_task._active):
            if task and not task.closed:
                task.reject()
        TestFeatureCenteredModeling.tearDown(self)

    def make(self, ref=None, feature=None, **options):
        return trace.save(self.doc,ref,self.path,self.xy,dict(trace.DEFAULTS,**options),feature)

    def extrude(self, obj):
        return extrusion.save(self.doc,[(obj,'')],{},dict(extrusion.DEFAULTS))

    def assert_smooth_wire(self, wire):
        self.assertTrue(wire.isClosed() and wire.isValid())
        edges = wire.OrderedEdges
        for a,b in zip(edges,edges[1:]+edges[:1]):
            self.assertLess((a.valueAt(a.LastParameter)-b.valueAt(b.FirstParameter)).Length,1e-7)
            self.assertLess((a.tangentAt(a.LastParameter)-b.tangentAt(b.FirstParameter)).Length,1e-7)

    def test_native_whole_curves(self):
        for kind,curve in (('circle',Part.Circle), ('ellipse',Part.Ellipse),
                           ('organic',Part.BSplineCurve)):
            with self.subTest(kind=kind):
                result = trace.calculate(curved_raster(kind),trace.DEFAULTS)
                self.assertEqual(len(result.shape.Edges),1)
                edge = result.shape.Edges[0]
                self.assertIsInstance(edge.Curve,curve)
                if kind == 'ellipse':
                    self.assertAlmostEqual(edge.Curve.MajorRadius,35,delta=.1)
                    self.assertAlmostEqual(edge.Curve.MinorRadius,15,delta=.1)
                    self.assertAlmostEqual(abs(edge.Curve.XAxis.x),math.cos(.5),delta=.01)
                if kind == 'organic':
                    self.assertTrue(edge.Curve.isPeriodic())
                    self.assertEqual(edge.Curve.Degree,3)
                self.assert_smooth_wire(result.shape.Wires[0])
                face = Part.makeFace(result.shape.Wires,'Part::FaceMakerBullseye')
                self.assertTrue(face.extrude(App.Vector(0,0,5)).isValid())

    def test_merge_and_tangency(self):
        for kind, count in (('slot',4), ('rounded',8)):
            with self.subTest(kind=kind):
                image = curved_raster(kind)
                before = trace.calculate(image,dict(trace.DEFAULTS,fit_version=1))
                after = trace.calculate(image,trace.DEFAULTS)
                self.assertEqual(len(after.shape.Edges),count)
                if kind == 'slot':
                    self.assertGreater(len(before.shape.Edges),count)
                else:
                    self.assertGreater(sum(isinstance(e.Curve,Part.Circle)
                                           for e in before.shape.Edges),count//2)
                self.assertEqual(sum(isinstance(e.Curve,Part.Circle) for e in after.shape.Edges),count//2)
                self.assert_smooth_wire(after.shape.Wires[0])

    def test_merge_across_seam_and_protected_turns(self):
        import numpy as np
        from freecad_plus import trace_fit
        pts = np.array([(1,0),(2,0),(2,1),(0,1),(0,0)],dtype=float)
        path = trace_fit.simplify(pts,[(i,0.) for i in range(5)],{1,2,3,4},.02)
        self.assertEqual(len(path),4)
        self.assertEqual({(x,y) for x,y,b in path},set(map(tuple,pts[1:])))
        self.assertTrue(all(b==0 for x,y,b in path))
        # Two collinear spans separated by a protected point cannot merge.
        self.assertEqual(len(trace_fit.simplify(pts,[(i,0.) for i in range(5)],set(range(5)),.02)),5)

    def test_native_and_exported_deviation(self):
        from freecad_plus import trace_geometry as geometry
        for kind in ('ellipse','organic','slot','rounded'):
            with self.subTest(kind=kind):
                image = curved_raster(kind)
                result = trace.calculate(image,trace.DEFAULTS)
                gray = geometry.grayscale(image)
                ring, = geometry._rings(gray,result.threshold,False,result.blur)
                dxf = geometry._wire(result.paths[0])
                self.assert_smooth_wire(dxf)
                # Check against the original subpixel crossings using OCCT,
                # independently of the numerical fit's own residuals.
                for x,y in ring[::11]:
                    vertex = Part.Vertex(App.Vector(x/8-60,40-y/8,0))
                    for wire in (result.shape.Wires[0],dxf):
                        self.assertLessEqual(vertex.distToShape(wire)[0],trace.DEFAULTS['tolerance']+1e-7)

    def test_ellipse_spline_roundtrip(self):
        from freecad_plus.trace_geometry import export_dxf
        import Import
        for kind in ('ellipse','organic'):
            result = trace.calculate(curved_raster(kind),trace.DEFAULTS)
            for units in ('mm','in'):
                path = self.folder/(kind+'-'+units+'.dxf')
                export_dxf(path,result.paths,units)
                doc = App.newDocument('ImportedCurves')
                try:
                    Import.readDXF(str(path),doc.Name,False)
                    doc.recompute()
                    wire, = [w for obj in doc.Objects if hasattr(obj,'Shape') for w in obj.Shape.Wires]
                    self.assertTrue(wire.isClosed() and wire.isValid())
                    face = Part.makeFace([wire],'Part::FaceMakerBullseye')
                    self.assertTrue(face.extrude(App.Vector(0,0,5)).isValid())
                    original = Part.makeFace(result.shape.Wires,'Part::FaceMakerBullseye')
                    self.assertAlmostEqual(face.Area/original.Area,1.,delta=.001)
                finally:
                    App.closeDocument(doc.Name)

    def test_preserve_saved_profile(self):
        import json
        curved_raster('circle').save(str(self.path))
        obj = self.make(fit_version=1)
        f = self.extrude(obj)
        original = obj.TraceOutlineID
        saved = json.loads(obj.TraceSettings)
        del saved['fit_version']
        obj.TraceSettings = json.dumps(saved)
        obj.touch()
        self.doc.recompute()
        self.assertEqual(obj.TraceOutlineID,original)
        self.assertEqual(len(obj.Shape.Edges),2)
        self.assertFalse(f.ExtrudeError)
        task = editing.edit_feature(self.doc,obj)
        self.assertTrue(task.accept(),task.shared.controller.issues)
        self.assertEqual(len(obj.Shape.Edges),1)
        self.assertTrue(f.Shape.isValid())
        self.assertFalse(f.ExtrudeError)
        self.doc.undo()
        self.doc.recompute()
        self.assertEqual(obj.TraceOutlineID,original)
        self.assertEqual(len(obj.Shape.Edges),2)

    def test_curve_feature_extrude(self):
        for kind in ('ellipse','organic'):
            curved_raster(kind).save(str(self.path))
            obj = self.make()
            f = self.extrude(obj)
            self.assertTrue(f.Shape.isValid())
            self.assertEqual(len(f.Shape.Solids),1)
            self.assertEqual(len(obj.Shape.Edges),1)
            self.assertFalse(f.ExtrudeError)
        document.save_document(self.doc,self.folder/'TraceCurves.cadprt')

    def test_invalid_optimization_falls_back(self):
        from freecad_plus import trace_fit
        with patch.object(trace_fit,'simplify',return_value=[(0,0,0.),(1,0,0.),(0,0,0.)]):
            result = trace.calculate(curved_raster('slot'),trace.DEFAULTS)
        self.assertTrue(result.shape.Wires[0].isClosed())
        self.assertTrue(result.shape.isValid())
        self.assertGreater(len(result.shape.Edges),4)

    def test_model(self):
        raster(extra=True).save(str(self.path))
        obj = self.make(tolerance=.3)
        self.assertEqual(document.history(self.doc,self.owner),[obj])
        self.assertTrue(all(w.isClosed() for w in obj.Shape.Wires))
        self.assertEqual(len(obj.Shape.Wires),3)
        self.assertTrue(any(isinstance(e.Curve,Part.Circle) for e in obj.Shape.Edges))
        self.path.unlink()
        obj.touch()
        self.doc.recompute()
        self.assertFalse(obj.TraceError)
        f = self.extrude(obj)
        other, = extrude_outputs.others(f)
        self.assertTrue(all(p.Shape.isValid() and p.Shape.Volume>0 for p in (f,other)))
        self.assertEqual(document.history(self.doc,self.owner),[obj,f])
        document.save_document(self.doc,self.folder/'Trace.cadprt')

    def test_reference(self):
        ref = images.save(self.doc,str(self.path),self.xy,120,80,images.defaults())
        obj = self.make(ref)
        f = self.extrude(obj)
        volume = f.Shape.Volume
        images.save(self.doc,str(self.path),self.xy,60,40,dict(images.defaults(),position=[4,5,6]),feature=ref)
        self.assertAlmostEqual(obj.Placement.Base.z,6)
        self.assertAlmostEqual(f.Shape.Volume/volume,.25,delta=.01)

    def test_panel(self):
        task = trace_task.show()
        task.set_file(self.path)
        task.render(force=True)
        self.assertTrue(task.valid, task.status.text())
        self.assertEqual(task.traced.holes,1)
        self.assertTrue(task.accept(),task.shared.controller.issues)
        obj, = document.history(self.doc,self.owner)
        self.assertTrue(trace.is_trace(obj))
        task = trace_task.show(obj)
        task.numbers['x'].setValue(45)
        task.render(force=True)
        self.assertTrue(task.reject())
        self.assertAlmostEqual(obj.Placement.Base.x,0)

    def test_pick_reference(self):
        ref = images.save(self.doc,str(self.path),self.xy,120,80,images.defaults())
        task = trace_task.show()
        task.addSelection(ref.Document.Name,ref.Name,'')
        task.render(force=True)
        self.assertEqual(task.source_object(),ref,task.status.text())
        self.assertTrue(task.valid,task.status.text())
        self.assertTrue(task.apply(),task.shared.controller.issues)
        self.assertFalse(task.has_pending())
        self.assertTrue(task.accept())
        self.assertEqual(document.history(self.doc,self.owner),[ref,task.result])

    def test_dxf(self):
        import Import
        task = trace_task.show()
        task.set_file(self.path)
        task.export.setChecked(True)
        task.numbers['tolerance'].setValue(.3)
        path = self.folder/'export.dxf'
        task.choose_destination = lambda: str(path)
        self.assertTrue(task.accept(),task.shared.controller.issues)
        self.assertFalse(document.history(self.doc,self.owner))
        self.assertEqual(path.read_text().count('LWPOLYLINE'),2)
        doc = App.newDocument('ImportedTrace')
        try:
            Import.readDXF(str(path),doc.Name,False)
            doc.recompute()
            wires = [w for obj in doc.Objects if hasattr(obj,'Shape') for w in obj.Shape.Wires]
            self.assertEqual(len(wires),2,[(obj.Name,str(getattr(obj,'Shape',None))) for obj in doc.Objects])
            self.assertTrue(all(w.isClosed() for w in wires))
            self.assertAlmostEqual(max(w.BoundBox.XLength for w in wires),80,delta=.01)
        finally:
            App.closeDocument(doc.Name)

    def test_blur_threshold_smoothing(self):
        soft = raster(blur=3)
        result = trace.calculate(soft,trace.DEFAULTS)
        self.assertEqual((result.regions,result.holes),(1,1))
        self.assertGreater(result.blur,3)
        with self.assertRaisesRegex(ValueError,'blur tolerance'):
            trace.calculate(soft,dict(trace.DEFAULTS,auto_blur=False,blur=1))
        volumes = []
        for threshold in (85,155):
            cfg = dict(trace.DEFAULTS,auto_blur=False,blur=16,auto_threshold=False,
                       threshold=threshold,tolerance=.25)
            traced = trace.calculate(soft,cfg)
            self.assertEqual((traced.regions,traced.holes),(1,1))
            face = Part.makeFace(traced.shape.Wires,'Part::FaceMakerBullseye')
            solid = face.extrude(App.Vector(0,0,3))
            self.assertTrue(solid.isValid())
            volumes.append(solid.Volume)
        self.assertLess(volumes[0],volumes[1])
        rough = trace.calculate(soft,dict(trace.DEFAULTS,tolerance=.015))
        self.assertGreater(len(rough.shape.Edges),len(result.shape.Edges))

    def test_noise_on_soft_boundary(self):
        import cv2 as cv
        import numpy as np
        a = np.full((480,640),245,np.uint8)
        cv.circle(a,(320,240),195,40,-1)
        cv.circle(a,(320,240),105,245,-1)
        soft = cv.GaussianBlur(a,(0,0),6)
        noise = np.random.default_rng(123).normal(0,6,a.shape)
        a = np.clip(soft+noise,0,255).astype(np.uint8)
        image = QtGui.QImage(a.data,640,480,640,QtGui.QImage.Format_Grayscale8)
        cfg = dict(trace.DEFAULTS,width=80.,height=60.)
        result = trace.calculate(image,cfg)
        self.assertEqual((result.regions,result.holes),(1,1))
        self.assertLess(len(result.shape.Edges),24)
        for wire in result.shape.Wires:
            self.assertTrue(wire.isClosed())
        solid = Part.makeFace(result.shape.Wires,'Part::FaceMakerBullseye').extrude(App.Vector(0,0,2))
        self.assertTrue(solid.isValid())

    def test_faint_slot(self):
        image = QtGui.QImage(240,160,QtGui.QImage.Format_RGB32)
        image.fill(QtGui.QColor('white'))
        painter = QtGui.QPainter(image)
        painter.fillRect(10,10,220,140,QtGui.QColor(114,114,114))
        painter.fillRect(25,25,20,20,QtGui.QColor('black'))
        painter.fillRect(100,45,1,70,QtGui.QColor(139,139,139))
        painter.end()
        cfg = dict(trace.DEFAULTS,auto_threshold=False,threshold=128,auto_blur=False,blur=20)
        result = trace.calculate(image,cfg)
        self.assertEqual((result.regions,result.holes),(1,1))

    def test_slots(self):
        for blur in (0,.45):
            result = trace.calculate(raster(blur,slots=True),dict(trace.DEFAULTS,tolerance=.45))
            self.assertEqual((result.regions,result.holes),(1,5))
            self.assertTrue(all(w.isClosed() for w in result.shape.Wires))

    def test_filter_and_invert(self):
        image = raster()
        image.setPixelColor(3,4,QtGui.QColor('black'))
        image.invertPixels()
        opts = dict(trace.DEFAULTS,invert=True)
        self.assertEqual(trace.calculate(image,opts).regions,1)
        self.assertEqual(trace.calculate(image,dict(opts,specks=0)).regions,2)
        image.fill(255)
        with self.assertRaisesRegex(ValueError,'single tone'):
            trace.calculate(image,opts)
        with self.assertRaisesRegex(ValueError,'No closed outlines'):
            trace.calculate(raster(),dict(opts,specks=50000))

    def test_transparent_nested(self):
        image = QtGui.QImage(240,160,QtGui.QImage.Format_RGBA8888)
        image.fill(QtCore.Qt.transparent)
        painter = QtGui.QPainter(image)
        for margin,color in ((10,'black'),(30,'white'),(50,'black')):
            painter.fillRect(margin,margin,240-2*margin,160-2*margin,QtGui.QColor(color))
        painter.end()
        result = trace.calculate(image,dict(trace.DEFAULTS,tolerance=.5))
        self.assertEqual((result.regions,result.holes),(2,1))
        self.assertEqual([len(p) for p in result.paths],[4]*3)

    def test_edit_and_reconcile(self):
        obj = self.make()
        f = self.extrude(obj)
        other = self.folder/'more.png'
        raster(extra=True).save(str(other))
        trace.save(self.doc,None,other,self.xy,dict(trace.DEFAULTS,x=17,angle=45),obj)
        self.assertEqual(len(extrude_outputs.others(f)),1)
        self.assertAlmostEqual(obj.Placement.Base.x,17)
        self.doc.undo()
        self.doc.recompute()
        self.assertEqual(len(extrude_outputs.others(f)),0)
        self.assertAlmostEqual(obj.Placement.Base.x,0)
        self.doc.redo()
        self.doc.recompute()
        self.assertEqual(len(extrude_outputs.others(f)),1)
        self.make(feature=obj)
        self.assertEqual(len(extrude_outputs.others(f)),0)
        self.assertFalse(f.ExtrudeError)

    def test_replace_source(self):
        ref = images.save(self.doc,str(self.path),self.xy,100,60,images.defaults())
        obj = self.make()
        self.make(ref,obj)
        self.assertFalse(obj.TraceFile)
        self.assertEqual(obj.TraceSource,ref)
        self.make(feature=obj)
        self.assertTrue(obj.TraceFile)
        self.assertEqual(obj.TracePlane,self.xy)
        self.assertIsNone(obj.TraceSource)
        with self.assertRaises(ValueError):
            self.make(feature=obj,specks=99999)
        self.doc.recompute()
        self.assertFalse(obj.TraceError)
        self.assertTrue(obj.Shape.isValid())

    def test_booleans(self):
        plate = self.owner.newObject('PartDesign::Body','Body')
        base = plate.newObject('PartDesign::Feature','Plate')
        base.Shape = Part.makeBox(90,80,5,App.Vector(-55,-40,-5))
        self.doc.recompute()
        links = {'target':(base,'')}
        obj = self.make()
        add = dict(extrusion.DEFAULTS,operation='Add',length=2.)
        raised = extrusion.evaluate(self.owner,[(obj,'')],links,add)[0]
        self.assertGreater(raised.Volume,base.Shape.Volume)
        raster(extra=True).save(str(self.path))
        self.make(feature=obj)
        with self.assertRaises(ValueError):
            extrusion.evaluate(self.owner,[(obj,'')],links,add)
        subtract = dict(add,operation='Subtract',reverse=True)
        cut = extrusion.evaluate(self.owner,[(obj,'')],links,subtract)[0]
        self.assertAlmostEqual(raised.Volume-base.Shape.Volume,base.Shape.Volume-cut.Volume,places=4)
        self.make(feature=obj,x=200)
        with self.assertRaises(ValueError):
            extrusion.evaluate(self.owner,[(obj,'')],links,subtract)

    def test_controls_and_layers(self):
        task = trace_task.show()
        self.assertFalse(task.completion.done.isEnabled())
        task.set_file(self.path)
        task.numbers['width'].setValue(90)
        task.render(force=True)
        self.assertTrue(task.valid,task.status.text())
        self.assertAlmostEqual(task.numbers['height'].value(),60)
        self.assertTrue(task.source_layer.getNumChildren())
        ui = task.shared
        self.assertTrue(ui.backend.geometry.getNumChildren())
        ui.display.setCurrentIndex(2)
        self.assertFalse(ui.backend.geometry.getNumChildren())
        self.assertTrue(task.source_layer.getNumChildren())
        ui.display.setCurrentIndex(1)
        self.assertTrue(ui.backend.geometry.getNumChildren())
        self.assertFalse(task.source_layer.getNumChildren())
        ui.visible.setChecked(False)
        self.assertFalse(ui.backend.geometry.getNumChildren())
        ui.visible.setChecked(True)
        ui.automatic.setChecked(False)
        task.specks.setValue(99999)
        self.assertFalse(task.valid)
        self.assertFalse(task.accept())
        self.assertFalse(document.history(self.doc,self.owner))
        task.specks.setValue(10)
        ui.refresh_button.click()
        self.assertTrue(task.valid,task.status.text())
        task.anchor.grid.anchor.button(6).click()
        task.numbers['angle'].setValue(90)
        self.assertTrue(task.accept(),ui.controller.issues)
        self.assertAlmostEqual(task.result.Placement.Base.x,-30)
        self.assertAlmostEqual(task.result.Placement.Base.y,45)
        self.assertLess(task.scene.findChild(ui.backend.root),0)

    def test_calibration_anchor(self):
        task = trace_task.show()
        task.set_file(self.path)
        task.calibrate.click()
        self.assertEqual(task.picking,'calibrate')
        task.pick_world(App.Vector(0,0,0))
        with patch.object(trace_task.W.QInputDialog,'getText',return_value=('1 in',True)):
            task.pick_world(App.Vector(20,0,0))
        self.assertAlmostEqual(task.numbers['width'].value(),152.4)
        task.numbers['angle'].setValue(25)
        task.anchor.custom.click()
        task.anchor.pick.click()
        frame = task.anchor_frame()
        task.pick_world(frame.multVec(App.Vector(-38.1,0,0)))
        self.assertAlmostEqual(task.point[0],.25)
        self.assertAlmostEqual(task.point[1],.5)
        self.assertLess((task.anchor_frame().Base-frame.Base).Length,1e-5)
        self.assertTrue(task.accept(),task.shared.controller.issues)
        task = editing.edit_feature(self.doc,task.result)
        self.assertTrue(task.anchor.custom.isChecked())
        self.assertAlmostEqual(task.point[0],.25)
        task.reject()

    def test_preselection_and_keyboard(self):
        ref = images.save(self.doc,str(self.path),self.xy,120,80,images.defaults())
        Gui.Selection.addSelection(ref)
        task = trace_task.show()
        self.assertEqual(task.source_object(),ref)
        task.names.field.setFocus()
        QtTest.QTest.qWait(160)
        QtTest.QTest.keyClick(task.names.field,QtCore.Qt.Key_Return)
        self.assertTrue(task.closed,task.shared.controller.issues)
        obj = task.result
        from freecad_plus import extrude_task
        task = extrude_task.show()
        task.addSelection(self.doc.Name,obj.Name,'Edge1')
        task.render()
        self.assertEqual(task.refs,[(obj,'')])
        self.assertTrue(task.valid,task.status.text())
        self.assertTrue(task.accept())
        self.assertTrue(task.result.Shape.isValid())

    def test_export_cancel_and_inches(self):
        ref = images.save(self.doc,str(self.path),self.xy,120,80,images.defaults())
        task = trace_task.show()
        task.ref.setCurrentIndex(1)
        task.export.setChecked(True)
        task.units.setCurrentText('in')
        task.choose_destination = lambda: None
        self.assertFalse(task.accept())
        self.assertFalse(task.closed)
        path = self.folder/'inches.dxf'
        task.choose_destination = lambda: str(path)
        self.assertTrue(task.accept(),task.shared.controller.issues)
        self.assertEqual(document.history(self.doc,self.owner),[ref])
        data = path.read_text().splitlines()
        tags = list(zip(data[::2],data[1::2]))
        self.assertEqual(tags[tags.index(('9','$INSUNITS'))+1],('70','1'))
        xs = [float(v)*25.4 for k,v in tags if k=='10']
        self.assertAlmostEqual(max(xs)-min(xs),80,delta=.01)

    def test_viewport_pick(self):
        task = trace_task.show()
        task.set_file(self.path)
        task.anchor.custom.click()
        task.anchor.pick.click()
        self.assertEqual(task.picking,'anchor')
        view = task.view
        view.setAnimationEnabled(False)
        Gui.updateGui()
        QtTest.QTest.qWait(200)
        view.setCameraType('Orthographic')
        view.viewTop()
        view.fitAll()
        view.getCameraNode().height = 140.
        Gui.updateGui()
        QtTest.QTest.qWait(180)
        point = task.anchor_frame().multVec(App.Vector(-30,8,0))
        viewport = view.graphicsView().viewport()
        ratio = viewport.devicePixelRatioF()
        screen = view.getPointOnScreen(point)
        pixel = QtCore.QPoint(round(screen[0]/ratio),viewport.height()-1-round(screen[1]/ratio))
        QtTest.QTest.mouseClick(viewport,QtCore.Qt.LeftButton,QtCore.Qt.NoModifier,pixel)
        QtTest.QTest.qWait(120)
        self.assertFalse(task.picking,task.status.text())
        self.assertAlmostEqual(task.point[0],.25,delta=.02)
        self.assertAlmostEqual(task.point[1],.6,delta=.02)
        self.assertEqual(task.shared.display.currentIndex(),0)
        task.reject()
        self.assertFalse(document.history(self.doc,self.owner))

    def test_variable(self):
        var = self.owner.newObject('Part::Feature','Dimensions')
        var.Shape = Part.Vertex(App.Vector())
        var.addProperty('App::PropertyLength','Distance').Distance = 6
        task = trace_task.show()
        task.set_file(self.path)
        field = task.numbers['x']
        field._quantity_reference = dict(document=str(self.doc.Uid),object=var.Name,property='Distance')
        task.shared.editors[field].reload()
        self.assertTrue(task.apply(),task.shared.controller.issues)
        obj = task.result
        self.assertFalse(field._quantity_reference)
        task.reject()
        var.Distance = 12
        self.doc.recompute()
        self.assertAlmostEqual(obj.Placement.Base.x,12)
        edit = editing.edit_feature(self.doc,obj)
        self.assertTrue(edit.numbers['x']._quantity_reference)
        edit.reject()

    def test_other_plane(self):
        yz = next(p for p in self.owner.Origin.OriginFeatures if p.Role == 'YZ_Plane')
        obj = trace.save(self.doc,None,self.path,yz,dict(trace.DEFAULTS,z=5))
        self.assertLess(obj.Shape.BoundBox.XLength,1e-5)
        f = self.extrude(obj)
        self.assertAlmostEqual(f.Shape.BoundBox.XLength,extrusion.DEFAULTS['length'],places=5)
        self.assertTrue(f.Shape.isValid())

    def test_profile_rotation(self):
        from freecad_plus import revolution
        obj = self.make(x=100,tolerance=.3)
        result = revolution.evaluate(self.owner,[(obj,'')],{},
                                     dict(revolution.DEFAULTS,axis='Component Y axis'))[0]
        self.assertTrue(result.isValid())
        self.assertEqual(len(result.Solids),1)

    def test_reject_bad_input(self):
        from freecad_plus.trace_geometry import export_dxf
        image = raster()
        for cfg in (dict(width=0),dict(tolerance=-1.),dict(auto_threshold=False,threshold=0)):
            with self.assertRaises(ValueError):
                trace.calculate(image,dict(trace.DEFAULTS,**cfg))
        path = self.folder/'protected.dxf'
        path.write_text('keep')
        with self.assertRaises(ValueError):
            export_dxf(path,[],'mm')
        self.assertEqual(path.read_text(),'keep')
        task = trace_task.show()
        with self.assertRaises(ValueError):
            task.set_file(path)
        task.reject()

    def test_border_and_low_contrast(self):
        image = QtGui.QImage(240,160,QtGui.QImage.Format_RGB32)
        image.fill(QtGui.QColor(210,210,210))
        painter = QtGui.QPainter(image)
        painter.fillRect(0,0,100,120,QtGui.QColor(170,170,170))
        painter.end()
        result = trace.calculate(image,dict(trace.DEFAULTS,tolerance=.5))
        self.assertEqual(result.threshold,190)
        self.assertEqual((result.regions,result.holes),(1,0))
        self.assertAlmostEqual(result.shape.BoundBox.XMin,-60)
        self.assertAlmostEqual(result.shape.BoundBox.YMax,40)
        self.assertEqual(len(result.shape.Edges),4)


def reopen(folder):
    doc = App.openDocument(str(folder/'Trace.cadprt'))
    try:
        owner = document.validate(doc).Definitions[0]
        obj,feature = document.history(doc,owner)
        assert Path(obj.TraceFile).is_file()
        obj.touch()
        doc.recompute()
        assert not obj.TraceError and not feature.ExtrudeError
        parts = [feature,*extrude_outputs.others(feature)]
        assert len(parts)==2 and len(obj.Shape.Wires)==3
        assert all(not p.Shape.isNull() and p.Shape.isValid() and len(p.Shape.Solids)==1 for p in parts)
    finally:
        App.closeDocument(doc.Name)
    doc = App.openDocument(str(folder/'TraceCurves.cadprt'))
    try:
        owner = document.validate(doc).Definitions[0]
        ellipse, first, spline, second = document.history(doc,owner)
        for obj,f,kind in ((ellipse,first,Part.Ellipse),(spline,second,Part.BSplineCurve)):
            signature = obj.TraceOutlineID
            obj.touch()
            doc.recompute()
            assert obj.TraceOutlineID == signature
            assert isinstance(obj.Shape.Edges[0].Curve,kind)
            assert obj.Shape.Wires[0].isClosed() and not obj.TraceError
            assert not f.ExtrudeError and f.Shape.isValid() and len(f.Shape.Solids)==1
    finally:
        App.closeDocument(doc.Name)
