# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native regressions for the December 2026 handle audit, using disposable models."""
import math
import os
import unittest
from contextlib import contextmanager


def viewport_point(view,point):
    """Project with Coin's rendered volume, including portrait viewport adjustment.

    FreeCAD 1.1's getPointOnScreen uses the unadjusted volume; after a wide
    task panel narrows the viewport it can miss a correctly rendered handle.
    """
    from pivy import coin
    from PySide6 import QtCore
    width,height=view.getSize();camera=view.getCameraNode();aspect=width/height
    volume=camera.getViewVolume(aspect)
    if camera.viewportMapping.getValue()==coin.SoCamera.ADJUST_CAMERA and aspect<1:
        volume.scale(1/aspect)
    pixel=volume.projectToScreen(coin.SbVec3f(*point))
    ratio=view.graphicsView().viewport().devicePixelRatioF()
    return QtCore.QPoint(round(pixel[0]*width/ratio),round((height-1-pixel[1]*height)/ratio))


@unittest.skipUnless(os.environ.get('FREECADPLUS_TASK_PANEL_GUI_TESTS')=='1','Requires isolated native GUI')
class OperationHandleTests(unittest.TestCase):
    @contextmanager
    def fixture(self,kind='secondary'):
        global App,Gui,Part,QtCore,QtWidgets,QtTest,coin
        import FreeCAD as App,FreeCADGui as Gui,Part
        from PySide6 import QtCore,QtWidgets,QtTest
        from pivy import coin
        from TestSecondaryPanels import SecondaryPanelTests
        from TestExtrudePanel import ExtrudePanelTests
        from TestModelingPanels import ModelingPanelTests
        from TestConstructionPanels import TestConstructionPanels
        case={'secondary':SecondaryPanelTests,'extrude':ExtrudePanelTests,
              'main':ModelingPanelTests,'sketch':TestConstructionPanels}[kind]()
        case.setUp()
        try:yield case
        finally:case.tearDown()

    def refresh(self,t):
        if hasattr(t,'shared'):t.render(force=True)
        else:t.render()
        Gui.updateGui();QtTest.QTest.qWait(130)
        self.assertTrue(t.valid)
        return t.shared.handles if hasattr(t,'shared') else t.backend.handles

    def increasing_arrow(self,h):
        """Inspect the actual Coin visual transform, then move in its direction."""
        angular=hasattr(h,'radius')
        visual=h.dragger.getPart('rotator' if angular else 'translator',False)
        search=coin.SoSearchAction();search.setType(coin.SoRotation.getClassTypeId());search.apply(visual)
        self.assertIsNotNone(search.getPath())
        rotation=search.getPath().getTail().rotation.getValue()
        tip=rotation.multVec(coin.SbVec3f(0,1,0))
        sign=tip[1] if angular else tip[0]
        self.assertGreater(sign*h.scale,0)
        value=h.binding.read();h.start()
        if angular:h.dragger.rotation=coin.SbRotation(coin.SbVec3f(0,0,1),math.radians(sign*.2))
        else:h.dragger.translation=(sign*.2,0,0)
        h.move();self.assertGreater(h.binding.read(),value)
        h.binding.write_draft(value);h.finish()

    def test_dressup_face_direction_placement_and_all_edges(self):
        from freecad_plus.task_panel.handle_geometry import dressup_frame
        with self.fixture() as f:
            for kind in ('Fillet','Chamfer'):
                t=f.open(kind);hs=self.refresh(t);self.assertEqual(len(hs),1)
                point,first,second=dressup_frame(f.base.Shape,['Edge1'])
                self.assertLess(f.base.Shape.Edges[0].distToShape(Part.Vertex(point))[0],1e-7)
                self.assertTrue(f.base.Shape.isInside(point+first*.1+second*.1,1e-7,False))
                h=hs[0];p,d=h.position();value=h.binding.read()
                self.assertLess((p-point-d*value*h.scale).Length,1e-7)
                self.increasing_arrow(h);h.binding.write_draft(value+.1);hs=self.refresh(t)
                self.assertLess((hs[0].position()[0]-p-d*.1*h.scale).Length,1e-6)
                t.all_edges.setChecked(True);t.refs=[];hs=self.refresh(t)
                self.assertEqual(len(hs),1);self.increasing_arrow(hs[0])

    def test_curved_concave_and_nonorthogonal_geometry(self):
        from freecad_plus.task_panel.handle_geometry import dressup_frame,edge_frame
        with self.fixture() as f:
            t=f.open('Fillet')
            cylinder=Part.makeCylinder(10,20)
            edge=next(i+1 for i,e in enumerate(cylinder.Edges) if isinstance(e.Curve,Part.Circle))
            f.base.Shape=cylinder;f.doc.recompute();t.refs=[(f.base,'Edge'+str(edge))]
            self.assertEqual(len(self.refresh(t)),1)
            point,first,second=dressup_frame(cylinder,['Edge'+str(edge)])
            self.assertAlmostEqual(math.hypot(point.x,point.y),10)
            self.assertLess(cylinder.Edges[edge-1].distToShape(Part.Vertex(point))[0],1e-7)
            # Notch produces a concave edge; both local directions must follow its faces.
            concave=Part.makeBox(20,20,20).cut(Part.makeBox(10,10,20,App.Vector(10,10,0))).removeSplitter()
            index=next(i+1 for i,e in enumerate(concave.Edges) if abs(e.CenterOfMass.x-10)<1e-7
                       and abs(e.CenterOfMass.y-10)<1e-7 and abs(e.Length-20)<1e-7)
            p,a,b=dressup_frame(concave,['Edge'+str(index)])
            self.assertGreater(a.dot(App.Vector(1,1,0)),0);self.assertGreater(b.dot(App.Vector(1,1,0)),0)
            f.base.Shape=concave;f.doc.recompute();t.refs=[(f.base,'Edge'+str(index))]
            self.assertEqual(len(self.refresh(t)),1)
            triangle=Part.Face(Part.makePolygon([App.Vector(),App.Vector(20,0,0),App.Vector(10,20,0),App.Vector()])).extrude(App.Vector(0,0,20))
            index=next(i+1 for i,e in enumerate(triangle.Edges) if abs(e.CenterOfMass.x)<1e-7 and abs(e.CenterOfMass.y)<1e-7)
            f.base.Shape=triangle;f.doc.recompute();t.refs=[(f.base,'Edge'+str(index))]
            h=self.refresh(t)[0];p,a,b=dressup_frame(triangle,['Edge'+str(index)])
            self.assertAlmostEqual(h.scale,1/math.tan(a.getAngle(b)/2))
            self.assertGreater(abs(h.scale-1),.1);self.increasing_arrow(h)

    def test_chamfer_independent_controls_flip_and_angle(self):
        with self.fixture() as f:
            t=f.open('Chamfer');t.chamfer.setCurrentIndex(1);hs=self.refresh(t)
            self.assertEqual(len(hs),2);dirs=[h.position()[1] for h in hs]
            for h in hs:self.increasing_arrow(h)
            first=t.values[t.dimensions['distance']];second=t.values[t.dimensions['distance2']]
            hs[1].binding.drag(second+.1)
            self.assertEqual(t.values[t.dimensions['distance']],first)
            self.assertAlmostEqual(t.values[t.dimensions['distance2']],second+.1)
            t.flip.setChecked(True);hs=self.refresh(t)
            self.assertLess((hs[0].position()[1]-dirs[1]).Length,1e-7)
            self.assertLess((hs[1].position()[1]-dirs[0]).Length,1e-7)
            t.chamfer.setCurrentIndex(2);hs=self.refresh(t);self.assertEqual(len(hs),2)
            self.assertTrue(hasattr(hs[1],'radius'));self.increasing_arrow(hs[1])
            t.all_edges.setChecked(True);t.refs=[];hs=self.refresh(t);self.assertEqual(len(hs),2)
            field=t.dimensions['angle'];field._quantity_reference={'expression':'Some.Angle'}
            self.assertFalse(hs[1].binding.drag(40));self.assertEqual(len(self.refresh(t)),1)

    def test_continued_fillet_uses_profile_owner_in_either_selection_order(self):
        from TestFilletContinuation import stepped_shape,side_edges
        with self.fixture() as f:
            t=f.open('Fillet');f.base.Shape=stepped_shape();f.doc.recompute()
            low,high=side_edges(f.base.Shape);field=t.dimensions['radius']
            field.setValue(.5);t.values[field]=.5;frames=[];volumes=[]
            for names in ([low],[low,high],[high,low],[high]):
                t.refs=[(f.base,name) for name in names];hs=self.refresh(t)
                self.assertEqual(len(hs),1);frames.append(hs[0].position());volumes.append(t.result_shape.Volume)
                self.assertEqual([sub for _,sub in t.refs],names)
            for frame in frames[1:3]:
                self.assertLess((frame[0]-frames[0][0]).Length,1e-7)
                self.assertLess((frame[1]-frames[0][1]).Length,1e-7)
            self.assertAlmostEqual(volumes[0],volumes[2],places=7)
            self.assertGreater((frames[3][0]-frames[0][0]).Length,1)

    def test_extrude_length_and_taper_each_side(self):
        with self.fixture('extrude') as f:
            t=f.open()
            for sides,reverse in (('One side',False),('One side',True),('Two sides',False),('Symmetric',False)):
                t.sides.setCurrentText(sides);t.reverse.setChecked(reverse);hs=self.refresh(t)
                self.assertEqual(len(hs),4 if sides=='Two sides' else 2)
                for h in hs:self.increasing_arrow(h)
                self.refresh(t);f.assert_backend(t)
            t.sides.setCurrentText('Two sides');t.end1['length']._quantity_reference={'expression':'Some.Length'}
            hs=self.refresh(t);self.assertEqual(len(hs),3)
            self.assertEqual(sum(hasattr(h,'radius') for h in hs),2)
            t.taper.setValue(5);t.values[t.taper]=5;t.taper2.setValue(3);t.values[t.taper2]=3
            self.refresh(t);f.assert_backend(t)

    def test_revolve_and_body_pattern_signed_arrows(self):
        with self.fixture('main') as f:
            t=f.open('Revolve')
            for sides,reverse in (('One side',True),('Two sides',False),('Two sides',True),('Symmetric',True)):
                t.sides.setCurrentText(sides);t.reverse.setChecked(reverse)
                hs=self.refresh(t);self.assertTrue(hs)
                for h in hs:self.increasing_arrow(h)
        with self.fixture() as f:
            for kind in ('Linear pattern','Polar pattern'):
                t=f.open(kind);s=t.form.steps[0];s.count.setValue(4);s.value.setValue(30)
                for reverse in (False,True):
                    s.reverse.setChecked(reverse)
                    for h in self.refresh(t):self.increasing_arrow(h)

    def test_taper_arrow_agrees_with_existing_kernel_positive_angle(self):
        with self.fixture('extrude') as f:
            t=f.open()
            for output in ('Solid','Sheet'):
                t.outputs[output].setChecked(True)
                for reverse in (False,True):
                    t.reverse.setChecked(reverse);t.taper.setValue(0);t.values[t.taper]=0
                    h=next(h for h in self.refresh(t) if hasattr(h,'radius'))
                    _,axis,ray=h.position();tangent=axis.cross(ray)
                    before=t.tool_shape.BoundBox.YMin
                    t.taper.setValue(5);t.values[t.taper]=5;self.refresh(t)
                    change=t.tool_shape.BoundBox.YMin-before
                    self.assertGreater(abs(change),.001)
                    self.assertGreater(tangent.y*change,0,(output,reverse,tuple(tangent),change))

    def test_sketch_linear_circular_radial_signed_arrows(self):
        with self.fixture('sketch') as f:
            for circular in (False,True):
                t=f.pattern_task(circular)
                dimensions=[t.angular] if circular else [t.d1]
                if circular:
                    t.layout_mode.setCurrentIndex(1);t.activate_pick(t.radial.reference);t.pick(0,1);t.sync()
                    t.radial.value.setValue(.3);t.radial.count.setValue(3)
                    t.radial.value2.setValue(.2);t.radial.count2.setValue(3);dimensions.append(t.radial)
                for dimension in dimensions:
                    for reverse in (False,True):
                        for extent in (0,1,2):
                            dimension.reverse.setChecked(reverse);dimension.extent.setCurrentIndex(extent)
                            hs=self.refresh(t);self.assertTrue(hs)
                            count=f.sketch.GeometryCount
                            for h in hs:self.increasing_arrow(h)
                            self.assertEqual(f.sketch.GeometryCount,count)
                t.shared.controller.cancel();f.settle()

    def test_shell_thickness_direction_draft_lock_and_cleanup(self):
        with self.fixture() as f:
            from freecad_plus import shell_task
            t=f.open('Fillet');t.reject();Gui.Selection.clearSelection();Gui.Selection.addSelection(f.base,'Face6')
            t=f.task=shell_task.show();self.assertTrue(t.valid);self.assertEqual(len(t.handles),1)
            before=len(f.doc.Objects);d=t.handles[0].position()[1];self.increasing_arrow(t.handles[0])
            t.reverse.setChecked(False);t.render();self.assertEqual(len(t.handles),1)
            self.assertLess((t.handles[0].position()[1]+d).Length,1e-7)
            self.increasing_arrow(t.handles[0]);self.assertEqual(len(f.doc.Objects),before)
            h=t.handles[0];t.thickness._quantity_reference={'expression':'Some.Thickness'}
            self.assertFalse(h.binding.drag(5));t.render();self.assertFalse(t.handles);self.assertTrue(h.closed)
            t.reject();self.assertFalse(h.sizing_timer.isActive());self.assertTrue(t.scheduler.closed)

    def test_camera_sizing_and_callback_cleanup(self):
        with self.fixture() as f:
            t=f.open('Fillet');h=self.refresh(t)[0];view=t.view;view.setAnimationEnabled(False)
            view.setCameraType('Orthographic');view.viewTop();camera=view.getCameraNode();camera.height=60
            h.resize_visual();original=h.visual_scales[0].scaleFactor.getValue()[0]
            p,d=h.position()
            def pixel_length(scale):
                first=viewport_point(view,p-d*2.5*scale);last=viewport_point(view,p+d*4.5*scale)
                return math.hypot(last.x()-first.x(),last.y()-first.y())
            self.assertAlmostEqual(pixel_length(original),49,delta=2)
            camera.height=600;h.resize_visual();zoomed=h.visual_scales[0].scaleFactor.getValue()[0]
            self.assertAlmostEqual(zoomed/original,10,places=5)
            self.assertAlmostEqual(pixel_length(zoomed),49,delta=2)
            self.assertAlmostEqual(7*zoomed/h.units_per_pixel,49,places=5)
            del camera  # Do not retain a borrowed Coin node across camera replacement.
            view.setCameraType('Perspective');view.fitAll();h.resize_visual()
            self.assertGreater(h.units_per_pixel,0);self.increasing_arrow(h)
            view.setCameraType('Orthographic')
            t.reject();self.assertTrue(h.closed);self.assertFalse(h.sizing_timer.isActive())

    def test_actual_fillet_mouse_drag_increases_radius_inward(self):
        from PySide6 import QtGui
        with self.fixture() as f:
            t=f.open('Fillet');view=t.view;view.setAnimationEnabled(False);view.viewTop();view.fitAll()
            f.settle();h=self.refresh(t)[0];h.resize_visual();point,axis=h.position()
            widget=view.graphicsView().viewport();tip=3.5*h.visual_scales[0].scaleFactor.getValue()[0]
            def screen(p):
                return viewport_point(view,p)
            first,last=screen(point+axis*tip),screen(point+axis*(tip+.5));before=h.binding.read()
            win=Gui.getMainWindow();win.raise_();win.activateWindow();widget.setFocus()
            QtGui.QCursor.setPos(widget.mapToGlobal(first));f.settle()
            hover=QtGui.QMouseEvent(QtCore.QEvent.MouseMove,QtCore.QPointF(first),QtCore.QPointF(widget.mapToGlobal(first)),
                QtCore.Qt.NoButton,QtCore.Qt.NoButton,QtCore.Qt.NoModifier)
            QtWidgets.QApplication.sendEvent(widget,hover);f.settle()
            QtTest.QTest.mousePress(widget,QtCore.Qt.LeftButton,QtCore.Qt.NoModifier,first)
            try:
                self.assertTrue(h.dragging,('Native arrow not grabbed',tuple(point),tuple(axis),tip,h.closed))
                for step in range(1,6):
                    pos=first+(last-first)*(step/5)
                    event=QtGui.QMouseEvent(QtCore.QEvent.MouseMove,QtCore.QPointF(pos),QtCore.QPointF(widget.mapToGlobal(pos)),
                        QtCore.Qt.NoButton,QtCore.Qt.LeftButton,QtCore.Qt.NoModifier)
                    QtWidgets.QApplication.sendEvent(widget,event);QtTest.QTest.qWait(20)
            finally:QtTest.QTest.mouseRelease(widget,QtCore.Qt.LeftButton,QtCore.Qt.NoModifier,last)
            f.settle();self.assertGreater(t.values[t.dimensions['radius']],before+.2)
            self.assertTrue(t.valid)
