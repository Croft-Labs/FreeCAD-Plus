# SPDX-License-Identifier: LGPL-2.1-or-later
"""Opt-in native Coin/BRep presentation. Never writes document appearance."""
import math
import FreeCAD as App
from pivy import coin
from PySide6 import QtCore
from .handles import DimensionHandle
from .resources import ResourceScope


def units_per_pixel(view, position):
    camera = view.getCameraOrientation()  # GUI view remains the owner.
    node = view.getCameraNode()
    viewport = view.graphicsView().viewport()
    height = max(1, viewport.height())
    if node.isOfType(coin.SoOrthographicCamera.getClassTypeId()):
        span = node.height.getValue()
    else:
        eye = App.Vector(*node.position.getValue().getValue())
        forward = camera.multVec(App.Vector(0,0,-1))
        depth = abs((position-eye).dot(forward))
        span = 2 * depth * math.tan(node.heightAngle.getValue()/2)
    # Coin expands the rendered view volume for portrait ADJUST_CAMERA views.
    # camera.height alone (and FreeCAD's getPointOnScreen helper) omits this.
    if node.viewportMapping.getValue()==coin.SoCamera.ADJUST_CAMERA:
        span *= max(1.,height/max(1,viewport.width()))
    return max(1e-9, span/height)


def geometry(shape, mode):
    source = coin.SoInput()
    # SoInput borrows the buffer; keep the Python string alive until readAll completes.
    buffer = shape.writeInventor(Mode=mode)
    source.setBuffer(buffer)
    return coin.SoDB.readAll(source)


def branch(shape, world, face, edge, *, transparency=0., overlay=False, edges_only=False):
    """Use Part's native Inventor export, including actual BRep boundary curves."""
    node = coin.SoAnnotation() if overlay else coin.SoSeparator()
    pick = coin.SoPickStyle(); pick.style = coin.SoPickStyle.UNPICKABLE; node.addChild(pick)
    shape = shape.copy(); shape.Placement = world.multiply(shape.Placement)
    if not edges_only and shape.Faces:
        surface = coin.SoSeparator()
        material = coin.SoMaterial(); material.diffuseColor = face
        material.transparency = transparency; material.setOverride(True); surface.addChild(material)
        # Constant depth bias avoids coincident source-face flicker without pulling sloped faces over their edges.
        offset = coin.SoPolygonOffset(); offset.factor = 0; offset.units = -1; surface.addChild(offset)
        surface.addChild(geometry(shape, 0)); node.addChild(surface)
    curves = coin.SoSeparator()
    # Put coincident boundary curves just ahead of the tinted surface while retaining occlusion.
    depth = coin.SoDepthBuffer(); depth.range = (0., .9999)
    depth.test = not (overlay or edges_only); depth.write = False; curves.addChild(depth)
    light = coin.SoLightModel(); light.model = coin.SoLightModel.BASE_COLOR; curves.addChild(light)
    material = coin.SoMaterial(); material.diffuseColor = edge; material.transparency = 0
    material.setOverride(True); curves.addChild(material)
    color = coin.SoBaseColor(); color.rgb = edge; color.setOverride(True); curves.addChild(color)
    style = coin.SoDrawStyle(); style.lineWidth = 3 if edges_only else 2; curves.addChild(style)
    # Keep face adjacency: native edge export uses its supporting face triangulation.
    if shape.Edges:curves.addChild(geometry(shape, 1))
    elif shape.ShapeType=='Vertex':
        style.pointSize=5
        coords=coin.SoCoordinate3();coords.point.setValues(0,1,[tuple(shape.Point)]);curves.addChild(coords)
        point=coin.SoPointSet();point.numPoints=1;curves.addChild(point)
    node.addChild(curves)
    return node


class LinearHandle:
    """A real native one-axis dragger bound to a shared dimension controller."""
    def __init__(self, task, *, read, write, editable, position, scale=1.):
        self.task = task; self.position = position; self.scale = scale
        self.visual_sign = 1 if scale > 0 else -1
        self.visual_scales = []
        self.closed = False; self.dragging = False; self.ignore = False
        self.resources = ResourceScope()
        self.node = coin.SoAnnotation(); self.transform = coin.SoTransform(); self.node.addChild(self.transform)
        pick = coin.SoPickStyle(); pick.style = coin.SoPickStyle.SHAPE_ON_TOP; self.node.addChild(pick)
        self.dragger = coin.SoTranslate1Dragger(); self.node.addChild(self.dragger)
        for name in ('translator', 'translatorActive'):
            visual = coin.SoSeparator()
            light = coin.SoLightModel(); light.model = coin.SoLightModel.BASE_COLOR; visual.addChild(light)
            material = coin.SoMaterial(); material.diffuseColor = (1., 0., 0.); material.setOverride(True); visual.addChild(material)
            sizing = coin.SoScale(); visual.addChild(sizing); self.visual_scales.append(sizing)
            orient = coin.SoRotation(); orient.rotation = tuple(App.Rotation(App.Vector(0,1,0),App.Vector(self.visual_sign,0,0)).Q); visual.addChild(orient)
            rod = coin.SoCylinder(); rod.radius = .3; rod.height = 5; visual.addChild(rod)
            tip = coin.SoTranslation(); tip.translation = (0,3.5,0); visual.addChild(tip)
            cone = coin.SoCone(); cone.bottomRadius = 1.; cone.height = 2.; visual.addChild(cone)
            self.dragger.setPart(name, visual)
        self.connect(read,write,editable,position)

    def connect(self,read,write,editable,position):
        task=self.task
        self.binding = DimensionHandle(read=read, write_draft=write, editable=editable,
                                       position=position, draw=self.draw, release=self.release)
        for event, callback in (('Start', self.start), ('Motion', self.move), ('Finish', self.finish)):
            task.view.addDraggerCallback(self.dragger, 'add'+event+'Callback', callback)
            self.resources.add(lambda event=event, callback=callback: None if task.document_closing else task.view.removeDraggerCallback(
                self.dragger, 'add'+event+'Callback', callback))
        task.scene.addChild(self.node)
        self.resources.add(lambda: task.scene.removeChild(self.node) if task.scene.findChild(self.node)>=0 else None)
        self.binding.refresh()
        # Scale only the graphic, never the dragger coordinates or numeric mapping.
        # A task-owned timer handles both camera zoom and viewport resize, including
        # camera replacement. No document/view preferences or global sensors change.
        self.sizing_timer = QtCore.QTimer()
        self.sizing_timer.setInterval(100)
        self.sizing_timer.timeout.connect(self.resize_visual)
        self.sizing_timer.start()
        self.resources.add(self.sizing_timer.deleteLater)
        self.resources.add(self.sizing_timer.stop)
        self.resize_visual()

    def resize_visual(self):
        if self.closed or self.task.document_closing:return
        units = units_per_pixel(self.task.view, self.position()[0])
        if abs(getattr(self,'units_per_pixel',0)-units) <= units*1e-5:return
        self.units_per_pixel = units
        factor = self.units_per_pixel * 7  # 7 model graphic units per 49 logical pixels.
        for sizing in self.visual_scales:
            if abs(sizing.scaleFactor.getValue()[0]-factor) > factor*1e-5:
                sizing.scaleFactor = (factor,factor,factor)
        for coords in getattr(self,'arcs',()):
            sweep = min(1.2, 30*self.units_per_pixel/self.radius)
            points = [(self.radius*math.cos(a),self.radius*math.sin(a),0)
                      for a in [self.visual_sign*sweep*(i/24-1) for i in range(25)]]
            coords.point.setValues(0,len(points),points)

    def draw(self, position, value, color, enabled):
        if self.dragging:return
        point, direction = position
        self.ignore = True
        try:
            self.transform.translation = tuple(point)
            self.transform.rotation = tuple(App.Rotation(App.Vector(1,0,0), direction).Q)
            self.dragger.translation = (0,0,0)
        finally:self.ignore = False

    def start(self, *args):
        if self.closed or self.ignore or not self.binding.editable():return
        self.dragging = True; self.start_value = self.binding.read()

    def move(self, *args):
        if self.closed or self.ignore or not self.dragging:return
        self.task.check()
        distance = self.dragger.translation.getValue().getValue()[0]
        self.binding.drag(self.start_value + distance / self.scale)

    def finish(self, *args):
        if self.closed:return
        self.dragging = False
        self.task.scheduler.request()

    def release(self):
        if self.closed:return
        self.closed = True; self.resources.close()

    def close(self):self.binding.close()


class AngularHandle(LinearHandle):
    """Native rotation dragger; angular changes write the existing degree field draft."""
    def __init__(self,task,*,read,write,editable,position,radius,scale=1.):
        self.task=task;self.position=position;self.scale=scale;self.radius=radius
        self.visual_sign=1 if scale>0 else -1
        self.visual_scales=[];self.arcs=[]
        self.closed=False;self.dragging=False;self.ignore=False;self.resources=ResourceScope()
        self.node=coin.SoAnnotation();self.transform=coin.SoTransform();self.node.addChild(self.transform)
        pick=coin.SoPickStyle();pick.style=coin.SoPickStyle.SHAPE_ON_TOP;self.node.addChild(pick)
        self.dragger=coin.SoRotateDiscDragger();self.node.addChild(self.dragger)
        for name in ('rotator','rotatorActive'):
            visual=coin.SoSeparator();light=coin.SoLightModel();light.model=coin.SoLightModel.BASE_COLOR;visual.addChild(light)
            color=coin.SoBaseColor();color.rgb=(1.,0.,0.);visual.addChild(color)
            material=coin.SoMaterial();material.diffuseColor=(1.,0.,0.);material.setOverride(True);visual.addChild(material)
            style=coin.SoDrawStyle();style.lineWidth=4;visual.addChild(style)
            coords=coin.SoCoordinate3()
            points=[(radius*math.cos(a),radius*math.sin(a),0) for a in [(-.6+i*.025) for i in range(25)]]
            coords.point.setValues(0,len(points),points);visual.addChild(coords)
            line=coin.SoLineSet();line.numVertices=len(points);visual.addChild(line)
            self.arcs.append(coords)
            tip=coin.SoTranslation();tip.translation=(radius,0,0);visual.addChild(tip)
            sizing=coin.SoScale();visual.addChild(sizing);self.visual_scales.append(sizing)
            orient=coin.SoRotation();orient.rotation=tuple(App.Rotation(App.Vector(0,1,0),App.Vector(0,self.visual_sign,0)).Q);visual.addChild(orient)
            cone=coin.SoCone();cone.bottomRadius=.7;cone.height=2;visual.addChild(cone)
            self.dragger.setPart(name,visual)
        self.connect(read,write,editable,position)

    def draw(self,position,value,color,enabled):
        if self.dragging:return
        center,axis,radial=position
        self.ignore=True
        try:
            self.transform.translation=tuple(center)
            self.transform.rotation=tuple(App.Rotation(radial,axis.cross(radial),axis,'ZXY').Q)
            self.dragger.rotation=coin.SbRotation(coin.SbVec3f(0,0,1),0.)
        finally:self.ignore=False

    def start(self,*args):
        super().start(*args);self.last_angle=0.;self.accumulated_angle=0.

    def move(self,*args):
        if self.closed or self.ignore or not self.dragging:return
        self.task.check()
        rotation=self.dragger.rotation.getValue();vector,angle=rotation.getAxisAngle()
        current=math.degrees(angle)*(1 if vector[2]>=0 else -1)
        self.accumulated_angle+=(current-self.last_angle+180.)%360.-180.;self.last_angle=current
        self.binding.drag(self.start_value+self.accumulated_angle/self.scale)
