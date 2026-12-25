# SPDX-License-Identifier: LGPL-2.1-or-later
"""Resolve native subelement picks and draw selected reference image borders."""
import FreeCAD as App
from pivy import coin

from . import diagnostics, reference_image


def resolved_picks(selected):
    for docname, name, sub in selected:
        doc = App.listDocuments().get(docname)
        base = doc.getObject(name) if doc else None
        if base is None:
            continue
        obj = base.getSubObject(sub, 1) if sub else base
        if obj is None:
            continue
        yield (docname, name, sub), base, obj


def feature(obj):
    if obj.TypeId == 'PartDesign::Body':
        obj = obj.Tip
    return getattr(obj, 'ExtrudeSource', None) or obj


def matches(selection, ref, picks):
    """Match whole features and their subelements, retaining occurrence identity."""
    from .panel import identity
    for (docname, name, sub), base, obj in picks:
        if selection[:2] == (docname, name) and (
                selection[2] == sub or selection[2] and sub.startswith(selection[2])):
            return True
        target = feature(obj)
        if (target is not None and identity(target) == ref
                and (not selection[2] or base == obj or base.Name == selection[1])):
            return True
    return False


class ImageOutline:
    def __init__(self):
        self.view = self.scene = self.node = None
        self.frames = ()

    def clear(self):
        if self.scene is not None and self.node is not None:
            try:
                self.scene.removeChild(self.node)
            except (RuntimeError, ReferenceError):
                pass  # A view can be destroyed before its document observer runs.
        self.view = self.scene = self.node = None
        self.frames = ()

    def update(self, view, picks):
        frames = []
        try:
            for (_, _, sub), base, obj in picks:
                if not reference_image.is_image(obj) or not obj.Visibility:
                    continue
                placement = base.getSubObject(sub, 3) if sub else obj.getGlobalPlacement()
                if placement is None:
                    continue
                width, height = obj.XSize.Value / 2, obj.YSize.Value / 2
                points = [(-width, -height), (width, -height), (width, height), (-width, height), (-width, -height)]
                frames.append(tuple(tuple(placement.multVec(App.Vector(x, y, 0))) for x, y in points))
            if self.view == view and self.frames == tuple(frames):
                return
            self.clear()
            if not frames:
                return
            node = coin.SoAnnotation()
            node.setName('PlusReferenceImageSelection')
            style = coin.SoPickStyle()
            style.style = coin.SoPickStyle.UNPICKABLE
            node.addChild(style)
            node.addChild(coin.SoTexture2())
            light = coin.SoLightModel()
            light.model = coin.SoLightModel.BASE_COLOR
            node.addChild(light)
            material = coin.SoMaterial()
            material.diffuseColor = (1., .55, .17)
            material.transparency = 0.
            node.addChild(material)
            draw = coin.SoDrawStyle()
            draw.lineWidth = 3.
            node.addChild(draw)
            coords = coin.SoCoordinate3()
            coords.point.setValues(0, len(frames) * 5, [point for frame in frames for point in frame])
            node.addChild(coords)
            lines = coin.SoLineSet()
            lines.numVertices.setValues(0, len(frames), [5] * len(frames))
            node.addChild(lines)
            scene = view.getSceneGraph()
            scene.addChild(node)
            self.view, self.scene, self.node, self.frames = view, scene, node, tuple(frames)
        except (RuntimeError, ValueError, ReferenceError, AttributeError, TypeError) as error:
            self.clear()
            diagnostics.report(error, event='plus_reference_image_outline_error')
