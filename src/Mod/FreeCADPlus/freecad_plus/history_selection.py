# SPDX-License-Identifier: LGPL-2.1-or-later
"""Resolve native subelement picks and highlight the visible reference image bounds."""
import FreeCAD as App
from pivy import coin

from . import diagnostics, reference_image
from .appearance_highlight import preferences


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


def _rgb(packed):
    return tuple((packed >> shift & 255) / 255. for shift in (24, 16, 8))


def _lines(frames, packed):
    node = coin.SoSeparator()
    material = coin.SoMaterial()
    material.diffuseColor = _rgb(packed)
    node.addChild(material)
    coords = coin.SoCoordinate3()
    coords.point.setValues(0, sum(map(len, frames)), [point for frame in frames for point in frame])
    node.addChild(coords)
    lines = coin.SoLineSet()
    lines.numVertices.setValues(0, len(frames), [len(frame) for frame in frames])
    node.addChild(lines)
    return node

class ImageOutline:
    def __init__(self):
        self.view = self.scene = self.node = None
        self.frames = ()
        self.hover_frame = None
        self.colors = ()

    def clear(self):
        if self.scene is not None and self.node is not None:
            try:
                self.scene.removeChild(self.node)
            except (RuntimeError, ReferenceError):
                pass  # A view can be destroyed before its document observer runs.
        self.view = self.scene = self.node = None
        self.frames = ()
        self.hover_frame = None
        self.colors = ()

    @staticmethod
    def _image_geometry(pick):
        (_, _, sub), base, obj = pick
        if not reference_image.is_image(obj):
            return None
        bounds = reference_image.visible_bounds(str(obj.ImageFile))
        if bounds is None:
            return None
        placement = base.getSubObject(sub, 3) if sub else obj.getGlobalPlacement()
        if placement is None:
            return None
        left, bottom, right, top = bounds
        width, height = obj.XSize.Value, obj.YSize.Value
        points = [(left, bottom), (right, bottom), (right, top), (left, top), (left, bottom)]
        frame = tuple(tuple(placement.multVec(App.Vector((x - .5) * width, (y - .5) * height, 0)))
                     for x, y in points)
        return frame, points[:4]

    @staticmethod
    def _frame(pick):
        if not pick[2].Visibility:
            return None
        geometry = ImageOutline._image_geometry(pick)
        return geometry[0] if geometry else None

    def update(self, view, picks, preselection=None):
        try:
            selection, color, preselect, hover_color = preferences()
            frames = tuple(frame for pick in picks if (frame := self._frame(pick)) is not None) if selection else ()
            hover = next(resolved_picks((preselection,)), None) if preselect and preselection else None
            hover_frame = self._frame(hover) if hover is not None else None
            if hover_frame in frames:
                hover_frame = None
            colors = color, hover_color
            if self.view == view and (self.frames, self.hover_frame, self.colors) == (frames, hover_frame, colors):
                return
            self.clear()
            if not frames and hover_frame is None:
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
            draw = coin.SoDrawStyle()
            draw.lineWidth = 3.
            node.addChild(draw)
            if frames:
                node.addChild(_lines(frames, color))
            if hover_frame is not None:
                node.addChild(_lines((hover_frame,), hover_color))
            scene = view.getSceneGraph()
            scene.addChild(node)
            self.view, self.scene, self.node = view, scene, node
            self.frames, self.hover_frame, self.colors = frames, hover_frame, colors
        except (RuntimeError, ValueError, ReferenceError, AttributeError, TypeError) as error:
            self.clear()
            diagnostics.report(error, event='plus_reference_image_outline_error')


class HiddenPreview:
    """Draw selected History inputs without changing any saved visibility."""
    def __init__(self):
        self.scene = self.node = None
        self.key = None

    def clear(self):
        if self.node is not None:
            try:
                self.scene.removeChild(self.node)
            except (RuntimeError, ReferenceError):
                pass  # Native view teardown can precede the panel notification.
        self.scene = self.node = self.key = None

    @staticmethod
    def _sketch(branch, sketch, placement, color):
        # Shape alone omits construction geometry. Work in sketch coordinates
        # and apply the selected occurrence's transform exactly once.
        import Part
        paths = []
        dots = []
        for geometry in sketch.Geometry:
            try:
                shape = geometry.toShape()
                if shape.ShapeType == 'Vertex':
                    dots.append(tuple(placement.multVec(shape.Point)))
                elif shape.ShapeType == 'Edge':
                    tolerance = max(1e-5, shape.BoundBox.DiagonalLength * .0003)
                    paths.append([tuple(placement.multVec(pt)) for pt in shape.discretize(Deflection=tolerance)])
            except (Part.OCCError, ValueError, RuntimeError, AttributeError):
                continue
        if paths:
            branch.addChild(_lines(paths, color))
        if dots:
            coords = coin.SoCoordinate3()
            coords.point.setValues(0, len(dots), dots)
            branch.addChild(coords)
            branch.addChild(coin.SoPointSet())

    @staticmethod
    def _image(branch, pick, color):
        geometry = ImageOutline._image_geometry(pick)
        if geometry is None:
            return
        frame, points = geometry
        obj = pick[2]
        # The stored raster already includes crops and mirroring. Preserve
        # its alpha mask while tinting its content in the selection color.
        raster = coin.SoSeparator()
        texture = coin.SoTexture2()
        texture.filename = str(obj.ImageFile)
        texture.model = coin.SoTexture2.BLEND
        texture.blendColor = _rgb(color)
        raster.addChild(texture)
        material = coin.SoMaterial()
        material.diffuseColor = tuple(channel * .45 for channel in _rgb(color))
        raster.addChild(material)
        coords = coin.SoCoordinate3()
        coords.point.setValues(0, 4, frame[:4])
        raster.addChild(coords)
        uv = coin.SoTextureCoordinate2()
        uv.point.setValues(0, 4, points)
        raster.addChild(uv)
        face = coin.SoFaceSet()
        face.numVertices = 4
        raster.addChild(face)
        branch.addChild(raster)
        branch.addChild(_lines((frame,), color))

    def update(self, view, routes):
        try:
            enabled, color, _, _ = preferences()
            if not enabled or not routes:
                self.clear()
                return
            key = (view, color, tuple(routes))
            if self.key == key:
                return
            self.clear()
            node = coin.SoAnnotation()
            node.setName('PlusHiddenHistoryPreview')
            pick_style = coin.SoPickStyle()
            pick_style.style = coin.SoPickStyle.UNPICKABLE
            node.addChild(pick_style)
            light = coin.SoLightModel()
            light.model = coin.SoLightModel.BASE_COLOR
            node.addChild(light)
            style = coin.SoDrawStyle()
            style.lineWidth = 3.
            style.pointSize = 6.
            node.addChild(style)
            previews = coin.SoSeparator()
            for pick in resolved_picks(routes):
                (_, _, sub), base, obj = pick
                branch = coin.SoSeparator()
                if obj.isDerivedFrom('Sketcher::SketchObject'):
                    placement = base.getSubObject(sub, 3) if sub else obj.getGlobalPlacement()
                    self._sketch(branch, obj, placement, color)
                elif reference_image.is_image(obj):
                    self._image(branch, pick, color)
                if branch.getNumChildren():
                    previews.addChild(branch)
            if previews.getNumChildren():
                node.addChild(previews)
                scene = view.getSceneGraph()
                scene.addChild(node)
                self.scene, self.node, self.key = scene, node, key
        except (RuntimeError, ValueError, ReferenceError, AttributeError, TypeError) as error:
            self.clear()
            diagnostics.report(error, event='plus_history_preview_error')
