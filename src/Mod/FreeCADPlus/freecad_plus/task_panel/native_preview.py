# SPDX-License-Identifier: LGPL-2.1-or-later
"""Opt-in native Coin/BRep presentation. Never writes document appearance."""
import FreeCAD as App
from pivy import coin
from .handles import DimensionHandle
from .resources import ResourceScope


def geometry(shape, mode):
    source = coin.SoInput()
    source.setBuffer(shape.writeInventor(Mode=mode))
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
    node.addChild(curves)
    return node


class LinearHandle:
    """A real native one-axis dragger bound to a shared dimension controller."""
    def __init__(self, task, *, read, write, editable, position, scale=1.):
        self.task = task; self.position = position; self.scale = scale
        self.closed = False; self.dragging = False; self.ignore = False
        self.resources = ResourceScope()
        self.node = coin.SoAnnotation(); self.transform = coin.SoTransform(); self.node.addChild(self.transform)
        self.dragger = coin.SoTranslate1Dragger(); self.node.addChild(self.dragger)
        for name in ('translator', 'translatorActive'):
            visual = coin.SoSeparator()
            light = coin.SoLightModel(); light.model = coin.SoLightModel.BASE_COLOR; visual.addChild(light)
            material = coin.SoMaterial(); material.diffuseColor = (1., 0., 0.); material.setOverride(True); visual.addChild(material)
            orient = coin.SoRotation(); orient.rotation = tuple(App.Rotation(App.Vector(0,1,0),App.Vector(1,0,0)).Q); visual.addChild(orient)
            rod = coin.SoCylinder(); rod.radius = .3; rod.height = 5; visual.addChild(rod)
            tip = coin.SoTranslation(); tip.translation = (0,3.5,0); visual.addChild(tip)
            cone = coin.SoCone(); cone.bottomRadius = 1.; cone.height = 2.; visual.addChild(cone)
            self.dragger.setPart(name, visual)
        self.binding = DimensionHandle(read=read, write_draft=write, editable=editable,
                                       position=position, draw=self.draw, release=self.release)
        for event, callback in (('Start', self.start), ('Motion', self.move), ('Finish', self.finish)):
            task.view.addDraggerCallback(self.dragger, 'add'+event+'Callback', callback)
            self.resources.add(lambda event=event, callback=callback: None if task.document_closing else task.view.removeDraggerCallback(
                self.dragger, 'add'+event+'Callback', callback))
        task.scene.addChild(self.node)
        self.resources.add(lambda: task.scene.removeChild(self.node) if task.scene.findChild(self.node)>=0 else None)
        self.binding.refresh()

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
        if self.closed or self.ignore:return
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
