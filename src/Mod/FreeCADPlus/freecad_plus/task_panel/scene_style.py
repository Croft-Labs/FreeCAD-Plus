# SPDX-License-Identifier: LGPL-2.1-or-later
"""Shared styles on temporary preview nodes; saved view providers are never edited."""
from pivy import coin
from PySide6 import QtWidgets
from .preview import overlay_style
from .native_preview import branch


def selector(task, layout, refresh):
    field=QtWidgets.QComboBox();field.addItems(['Overlay','Show final result'])
    layout.addWidget(field);field.currentIndexChanged.connect(refresh)
    task.preview_display=field
    return field


def final(task):return hasattr(task,'preview_display') and task.preview_display.currentIndex()==1


def shape(task, geometry, world, operation):
    style=overlay_style(operation);result=final(task)
    return branch(geometry,world,(.65,.68,.70) if result else style.face,
                  (.15,.15,.15) if result else style.edge,transparency=0 if result else .3,overlay=not result)


def copied_tree(task, node, operation, *, placement=False):
    """Style a private native instance tree, preserving its transforms and geometry."""
    # Search actions own paths. Retain an unattached copied root until every
    # search path is released, before the caller inserts it into the scene.
    node.ref()
    try:return _style_tree(task,node,operation,placement)
    finally:node.unrefNoDelete()


def _style_tree(task,node,operation,placement=False):
    style=overlay_style(operation);result=final(task)
    search=coin.SoSearchAction();search.setType(coin.SoMaterial.getClassTypeId())
    search.setInterest(coin.SoSearchAction.ALL);search.setSearchingAll(True);search.apply(node)
    for path in search.getPaths():
        material=path.getTail();name=str(material.getName())
        if placement:
            # A copied instance retains its source palette and native draw style.
            if name == 'ShapeMaterial' and not result:
                alpha = material.transparency
                alpha.setValues(0, alpha.getNum(), [max(.5, float(a)) for a in alpha.getValues()])
            continue
        if name=='ShapeMaterial':
            if not result:material.diffuseColor.setValues(0,material.diffuseColor.getNum(),[style.face]*material.diffuseColor.getNum())
            material.transparency=0 if result else .3
        elif name in ('LineMaterial','PointMaterial') and not result:material.diffuseColor=style.edge
    if placement: return node
    # A preview always includes true edges even when the saved draw mode is shaded.
    search=coin.SoSearchAction();search.setType(coin.SoSwitch.getClassTypeId())
    search.setInterest(coin.SoSearchAction.ALL);search.setSearchingAll(True);search.apply(node)
    for path in search.getPaths():
        switch=path.getTail()
        for i in range(switch.getNumChildren()):
            # Native NormalRoot is "Flat Lines"; FlatRoot is shaded faces only.
            if str(switch.getChild(i).getName())=='NormalRoot':switch.whichChild=i;break
    return node
