# SPDX-License-Identifier: LGPL-2.1-or-later
"""Render saved PLM geometry without creating a CAD document or viewer tab."""
from zipfile import BadZipFile, ZipFile

import FreeCAD as App
import numpy as np
from PySide6 import QtCore as C, QtGui as G, QtWidgets as W

from . import plm_work


def thumbnail(library, row):
    """Prefer the saved thumbnail, then render the pinned revision on demand."""
    pixmap = G.QPixmap()
    try:
        with ZipFile(library.catalog.vault.blob(row["sha256"])) as archive:
            name = "thumbnails/Thumbnail.png"
            if archive.getinfo(name).file_size < 2_000_000:
                pixmap.loadFromData(archive.read(name), "PNG")
    except (BadZipFile, KeyError, OSError):
        pass
    if not pixmap.isNull():
        image = pixmap.toImage().scaled(16, 16)
        corner = image.pixel(0, 0)
        if any(image.pixel(x, y) != corner for x in range(16) for y in range(16)):
            return pixmap.scaled(240, 160, C.Qt.KeepAspectRatio, C.Qt.SmoothTransformation)
    return images([load_mesh(library, row["id"])], size=(240, 160))[0]


def orientation(name="Isometric"):
    if name == "Front":
        return App.Rotation(App.Vector(1, 0, 0), 90).Q
    if name == "Top":
        return App.Rotation().Q
    return App.Rotation(App.Vector(1, 1, 0), App.Vector(0, 0, 1),
                        App.Vector(1, -1, 1), "ZYX").Q


def load_mesh(library, key, *, with_count=False):
    inspected = plm_work.inspect_shape(library, key, with_count=with_count)
    shape, count = inspected if with_count else (inspected, None)
    if shape is None:
        raise ValueError("This revision has no displayable geometry.")
    deflection = max(0.1, shape.BoundBox.DiagonalLength / 2400)
    points, faces = shape.tessellate(deflection)
    if not faces:
        raise ValueError("This revision has no displayable faces.")
    mesh = np.asarray([list(p) for p in points], dtype=float), np.asarray(faces, dtype=np.int32)
    return (mesh, count) if with_count else mesh


def images(meshes, rotation=None, size=(800, 520)):
    """Use one orthographic camera and a depth buffer for both comparison images."""
    if not meshes:
        return []
    width, height = size
    view = App.Rotation(*(rotation or orientation())).inverted().toMatrix()
    axes = np.array(((view.A11, view.A12, view.A13), (view.A21, view.A22, view.A23),
                     (view.A31, view.A32, view.A33)))
    projected = [(points @ axes.T, faces) for points, faces in meshes]
    low = np.min([points[:, :2].min(axis=0) for points, _ in projected], axis=0)
    high = np.max([points[:, :2].max(axis=0) for points, _ in projected], axis=0)
    extent = np.maximum(high - low, 1e-9)
    scale = 0.83 * min(width / extent[0], height / extent[1])
    center = (high + low) / 2
    sizes = np.array((width, height)) / 2
    result = []
    for points, faces in projected:
        pixels = (points[:, :2] - center) * (scale, -scale) + sizes
        result.append(raster(pixels, points, faces, width, height))
    return result


def raster(pixels, points, faces, width, height):
    # Rasterize the detached BRep tessellation on the CPU. It works in the
    # non-modeling document widget without a separate driver-dependent context.
    color = np.empty((height, width, 3), dtype=np.uint8)
    color[:] = (242, 245, 248)
    depth = np.full((height, width), -np.inf)
    corners = points[faces]
    normals = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    lengths = np.linalg.norm(normals, axis=1)
    light = np.asarray((0.22, 0.38, 0.90))
    dots = np.abs(normals @ light) / np.maximum(lengths, 1e-12)
    colors = np.around(48 + np.clip(0.44 + 0.53 * dots[:, None], 0, 1) *
                       np.array((63, 115, 151))).astype(np.uint8)
    for triangle, shade in zip(faces, colors):
        a, b, c = pixels[triangle]
        lx, ly = np.maximum(np.floor(np.minimum(np.minimum(a, b), c)), 0).astype(int)
        hx, hy = np.minimum(np.ceil(np.maximum(np.maximum(a, b), c)), (width, height)).astype(int)
        denominator = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if hx <= lx or hy <= ly or abs(denominator) < 1e-9:
            continue
        y, x = np.ogrid[ly:hy, lx:hx]
        x, y = x + .5 - c[0], y + .5 - c[1]
        first = ((b[1] - c[1]) * x + (c[0] - b[0]) * y) / denominator
        second = ((c[1] - a[1]) * x + (a[0] - c[0]) * y) / denominator
        third = 1 - first - second
        za, zb, zc = points[triangle, 2]
        values = za * first + zb * second + zc * third
        saved = depth[ly:hy, lx:hx]
        visible = (first >= -1e-6) & (second >= -1e-6) & (third >= -1e-6) & (values > saved)
        saved[visible] = values[visible]
        color[ly:hy, lx:hx][visible] = shade
    image = G.QImage(color.data, width, height, color.strides[0], G.QImage.Format_RGB888)
    return G.QPixmap.fromImage(image.copy())


class View(W.QGraphicsView):
    """Pan and zoom the embedded, read-only saved revision."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setScene(W.QGraphicsScene(self))
        self.setRenderHint(G.QPainter.SmoothPixmapTransform)
        self.setDragMode(W.QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(W.QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(W.QGraphicsView.AnchorViewCenter)
        self.setBackgroundBrush(G.QColor("#eef1f5"))
        self.zoomed = False

    def picture(self, pixmap):
        self.scene().clear()
        self.scene().addPixmap(pixmap)
        self.setSceneRect(C.QRectF(pixmap.rect()))
        self.fit()

    def fit(self):
        self.zoomed = False
        if not self.sceneRect().isEmpty():
            self.fitInView(self.sceneRect(), C.Qt.KeepAspectRatio)

    def wheelEvent(self, event):
        factor = 1.15 ** (event.angleDelta().y() / 120)
        scale = self.transform().m11() * factor
        if 0.04 < scale < 20:
            self.scale(factor, factor)
            self.zoomed = True
        event.accept()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if not self.zoomed:
            self.fit()
