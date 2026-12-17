# SPDX-License-Identifier: LGPL-2.1-or-later
"""Local procedural finishes. Reconstructible display nodes, never persisted mesh data."""
from functools import lru_cache
import math
import FreeCAD as App
from PySide6 import QtCore
from pivy import coin

NAME='FreeCADPlusNaturalTexture'
_observer=None


@lru_cache(maxsize=10)
def pixels(family, grade):
    rgb=bytearray()
    for y in range(64):
        for x in range(64):
            if family=='Carbon fiber':
                over=(x//8+y//8)%(4 if 'Twill' in grade else 2)
                warp=over<2 if 'Twill' in grade else not over
                if 'Unidirectional' in grade:warp=True
                v=x if warp else y
                a=round((50 if warp else 31)+19*math.sin(math.pi*(v%8)/8)+5*math.sin(pi2(v)/2))
                rgb.extend((a,a+2,a+5))
            elif family=='Wood':
                a=round(15*math.sin(pi2(y)/8+math.sin(pi2(x)/64)*2)+6*math.sin(pi2(y)/3.2))
                rgb.extend((207+a,159+a,98+a))
            elif family=='Aircraft foam':
                a=214+((x*137+y*667+x*y*13)%32)
                rgb.extend((a,a,a-6))
            else:
                a=166+(y*123+x*3)%38
                rgb.extend((a,a+6,a+11))
    return bytes(rgb)


def pi2(x):return 2*math.pi*x


def update(obj):
    from . import physical_material
    if not obj.ViewObject or not hasattr(obj,'Shape'):return
    root=obj.ViewObject.RootNode
    for i in reversed(range(root.getNumChildren())):
        if str(root.getChild(i).getName())==NAME:root.removeChild(i)
    if obj.Shape.isNull():return
    data=physical_material.assignment(obj)
    mask=set(getattr(obj,'PlusFinishOverrides',()))
    if (not data or not data.get('natural') or 0 in mask or data['family'] not in
            ('Carbon fiber','Wood','Aircraft foam','Aluminum','Steel','Titanium')):return
    # Scoped texture coordinates do not leak to the edges, axes or siblings.
    texture=coin.SoTexture2()
    texture.image.setValue(coin.SbVec2s(64,64),3,pixels(data['family'],data['grade']))
    texture.model=coin.SoTexture2.REPLACE
    layer=coin.SoSeparator()
    layer.setName(NAME)
    style=coin.SoPickStyle()
    style.style=coin.SoPickStyle.UNPICKABLE
    layer.addChild(style)
    layer.addChild(texture)
    offset=coin.SoPolygonOffset()
    offset.factor=-.6
    offset.units=-1.
    layer.addChild(offset)
    shape=obj.Shape.copy()
    shape.Placement=App.Placement()
    coords=[]
    uv=[]
    indices=[]
    for i,face in enumerate(shape.Faces,1):
        if i in mask:continue
        verts,tris=face.tessellate(.14)
        if not tris:continue
        u,v=face.Surface.parameter(face.CenterOfMass)
        n=face.normalAt(u,v)
        axis=max(range(3),key=lambda a:abs(n[a]))
        start=len(coords)
        coords.extend(tuple(v) for v in verts)
        uv.extend((v[(axis+1)%3]/15.,v[(axis+2)%3]/15.) for v in verts)
        for a,b,c in tris:indices.extend([a+start,b+start,c+start,-1])
    if not coords:return
    pts=coin.SoCoordinate3()
    pts.point.setValues(0,len(coords),coords)
    texcoords=coin.SoTextureCoordinate2()
    texcoords.point.setValues(0,len(uv),uv)
    faces=coin.SoIndexedFaceSet()
    faces.coordIndex.setValues(0,len(indices),indices)
    for node in (pts,texcoords,faces):layer.addChild(node)
    # Mirror the provider's live switch, including temporary task masks and
    # LinkVisibility changes which do not change the object's Visibility flag.
    native=obj.ViewObject.SwitchNode
    switch=coin.SoSwitch()
    switch.setName(NAME)
    modes=list(obj.ViewObject.listDisplayModes())
    for i in range(native.getNumChildren()):
        switch.addChild(coin.SoSeparator() if i<len(modes) and modes[i] in ('Wireframe','Points') else layer)
    switch.whichChild.connectFrom(native.whichChild)
    root.addChild(switch)


def candidate(obj):
    return (hasattr(obj,'PlusPhysicalMaterial') or hasattr(obj,'DerivedGeometryFormat')
            or hasattr(obj,'TransformSources') or getattr(obj,'BaseFeature',None)
            or hasattr(obj,'BooleanIndex'))


class Observer:
    def __init__(self):
        self.pending=set()
        self.timer=QtCore.QTimer()
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.rebuild)
    def rebuild(self):
        pending,self.pending=self.pending,set()
        for doc,name in pending:
            try:
                d=App.listDocuments().get(doc)
                obj=d.getObject(name) if d else None
                if obj:update(obj)
            except Exception as exc:App.Console.PrintWarning(f'Natural appearance on {name}: {exc}\n')
    def slotChangedObject(self,obj,prop):
        if prop in ('Shape','PlusPhysicalMaterial','PlusFinishOverrides','PlusFrozenMaterial') and candidate(obj):
            self.pending.add((obj.Document.Name,obj.Name))
            self.timer.start(100)
    def slotFinishRestoreDocument(self,doc):
        for obj in doc.Objects:
            if candidate(obj):
                self.pending.add((doc.Name,obj.Name))
        if self.pending:self.timer.start(100)


def install():
    global _observer
    if _observer is None:
        _observer=Observer()
        App.addDocumentObserver(_observer)
