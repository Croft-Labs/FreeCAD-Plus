# SPDX-License-Identifier: LGPL-2.1-or-later
"""Transient endpoint cues for task collectors that accept vertices."""
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore
from pivy import coin


def endpoints(info):
    """Return real subelement paths and world positions, including occurrences."""
    root = info.get('ParentObject')
    if root is None:
        root = App.getDocument(info['Document']).getObject(info['Object'])
    path = info.get('SubName',info['Component'])
    prefix, _, element = Part.splitSubname(path)
    if not element.startswith(('Edge','Vertex')):return []
    edge = Part.getShape(root,path,needSubElement=True)
    if edge.ShapeType=='Vertex':
        return [(root,path,edge.Point)]
    if edge.ShapeType!='Edge' or edge.isClosed():return []
    owner = root.getSubObject(prefix,1) if prefix else root
    if owner is None or not hasattr(owner,'Shape'):return []
    # Use topology, not a nearest point on a discretized curve. A native
    # vertex index must be valid for the original selection route.
    native = owner.Shape
    local = native.getElement(element)
    found = []
    for end in local.Vertexes:
        index = next((i for i,p in enumerate(native.Vertexes,1) if p.isSame(end)),None)
        if index is None:continue
        sub = prefix+'Vertex'+str(index)
        point = Part.getShape(root,sub,needSubElement=True).Point
        if any((point-v.Point).Length<1e-6 for v in edge.Vertexes):
            found.append((root,sub,point))
    return found


def markers(points, ratio):
    node = coin.SoAnnotation()
    pick = coin.SoPickStyle();pick.style=coin.SoPickStyle.UNPICKABLE;node.addChild(pick)
    light = coin.SoLightModel();light.model=coin.SoLightModel.BASE_COLOR;node.addChild(light)
    coords=coin.SoCoordinate3()
    coords.point.setValues(0,len(points),[tuple(pt) for _,_,pt in points])
    node.addChild(coords)
    for size,rgb in ((15,(.08,.11,.15)),(11,(1.,.75,.14))):
        layer = coin.SoSeparator()
        color = coin.SoBaseColor()
        color.rgb = rgb
        color.setOverride(True)
        layer.addChild(color)
        style = coin.SoDrawStyle()
        style.pointSize = size*ratio
        layer.addChild(style)
        dots = coin.SoPointSet()
        dots.numPoints = len(points)
        layer.addChild(dots)
        node.addChild(layer)
    return node


class Hints(QtCore.QObject):
    def __init__(self, task, view, parent):
        super().__init__(parent)
        self.task = task
        self.view = view
        self.scene=view.getSceneGraph()
        self.viewport=view.graphicsView().viewport()
        self.node=None
        self.key=None
        self.points=[]
        self.consumed=False
        self.viewport.installEventFilter(self)

    def clear(self):
        if self.node is not None and self.scene.findChild(self.node)>=0:
            self.scene.removeChild(self.node)
        self.node = self.key = None
        self.points = []

    def move(self, xy):
        info=self.view.getObjectInfo(xy)
        if not info or not info.get('Component','').startswith(('Edge','Vertex')):
            self.clear()
            return
        key=(info['Document'],info['Object'],info.get('SubName',info['Component']))
        if self.key==key:return
        if info['Component'].startswith('Vertex') and any(
                (obj.Document.Name,obj.Name,sub)==key for obj,sub,_ in self.points):
            return
        self.clear()
        self.points=endpoints(info)
        self.key=key
        if self.points:
            self.node=markers(self.points,self.viewport.devicePixelRatioF())
            self.scene.addChild(self.node)

    def nearest(self, xy):
        if not self.task.accepts_vertices():return None
        ratio = self.viewport.devicePixelRatioF()
        for root,sub,pt in self.points:
            x,y = self.view.getPointOnScreen(pt)
            if (x-xy[0])**2+(y-xy[1])**2 <= (7*ratio)**2:
                return root,sub,pt
        return None

    def eventFilter(self, watched, event):
        kind=event.type()
        if kind not in (QtCore.QEvent.MouseMove,QtCore.QEvent.Leave,QtCore.QEvent.MouseButtonPress,
                        QtCore.QEvent.MouseButtonRelease,QtCore.QEvent.Wheel):return False
        try:
            if self.consumed and kind==QtCore.QEvent.MouseButtonRelease and event.button()==QtCore.Qt.LeftButton:
                self.consumed=False
                return True
            if (kind in (QtCore.QEvent.Leave,QtCore.QEvent.Wheel) or self.task.closed
                    or not self.task.accepts_vertices() or Gui.activeDocument() is None
                    or Gui.activeDocument().activeView()!=self.view):
                self.clear()
                return False
            pos=event.position()
            ratio=watched.devicePixelRatioF()
            xy=round(pos.x()*ratio),round((watched.height()-1-pos.y())*ratio)
            if kind==QtCore.QEvent.MouseMove:
                if event.buttons():self.clear()
                else:self.move(xy)
            elif kind==QtCore.QEvent.MouseButtonPress and event.button()==QtCore.Qt.LeftButton:
                # Enlarge only the visible marker's hit area. Normal edge picks
                # and native selection gates still belong to the active task.
                hit = self.nearest(xy)
                if hit:
                    root,sub,pt = hit
                    self.clear()
                    from .selection_list import pick_intent
                    with pick_intent(bool(event.modifiers() & QtCore.Qt.ShiftModifier)):
                        Gui.Selection.addSelection(root.Document.Name,root.Name,sub,*tuple(pt))
                    self.consumed=True
                    return True
        except (RuntimeError,ValueError,AttributeError,ReferenceError,Part.OCCError):
            self.clear()
        return False

    def close(self):
        try:
            self.viewport.removeEventFilter(self)
            self.clear()
        except (RuntimeError,ReferenceError):
            pass  # Native document destruction may already have removed the viewer.
        self.deleteLater()
