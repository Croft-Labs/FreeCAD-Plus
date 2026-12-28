# SPDX-License-Identifier: LGPL-2.1-or-later
"""Shade pinned PLM geometry for thumbnails and the read-only camera."""
from dataclasses import dataclass
from hashlib import sha256
from os import replace
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import BadZipFile

import FreeCAD as App
import numpy as np
from PySide6 import QtCore as C, QtGui as G, QtOpenGL as GL, QtOpenGLWidgets as GW

from . import appearance, diagnostics, display, document, plm_work


@dataclass
class Mesh:
    points: np.ndarray
    faces: np.ndarray
    normals: np.ndarray
    colors: np.ndarray


def thumbnail_directory():
    return Path(App.getUserAppDataDir()) / "FreeCADPlus" / "thumbnails" / "v2"


def thumbnail_path(library, row, *, directory=None):
    # A revision ID fixes assembly dependencies even if its own file hash was reused.
    identity = sha256(f"{library.catalog.workspace}:{row['id']}:{row['sha256']}".encode()).hexdigest()
    return (thumbnail_directory() if directory is None else directory) / (identity + ".jpg")


def mesh_path(library, row, *, thumbnail_dir=None):
    image = thumbnail_path(library, row, directory=thumbnail_dir)
    return image.parent.parent / "mesh-v1" / (image.stem + ".npz")


def cached_mesh(path):
    try:
        with np.load(path, allow_pickle=False) as saved:
            points, faces, normals, colors = (saved[key] for key in
                                               ("points", "faces", "normals", "colors"))
            count = int(saved["count"].item())
        if (points.ndim != 2 or points.shape[1] != 3 or
                normals.shape != points.shape or colors.shape != points.shape or
                faces.ndim != 2 or faces.shape[1] != 3 or not faces.size or
                faces.dtype.kind not in "iu" or faces.min() < 0 or
                faces.max() >= len(points) or count < 0):
            raise ValueError("Invalid saved mesh")
        return Mesh(points, faces, normals, colors), count
    except FileNotFoundError:
        return None
    except (OSError, ValueError, TypeError, OverflowError, KeyError, BadZipFile, EOFError) as error:
        diagnostics.report(f"Croft PLM preview cache read failed: {error}",
                           event="plm_preview_cache", level="warning")
        return None


def save_mesh(path, mesh, count):
    temporary = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=path.parent, suffix=".npz", delete=False) as stream:
            temporary = Path(stream.name)
            np.savez(stream, points=mesh.points, faces=mesh.faces, normals=mesh.normals,
                     colors=mesh.colors, count=count)
        replace(temporary, path)
        return True
    except OSError as error:
        diagnostics.report(f"Croft PLM preview cache write failed: {error}",
                           event="plm_preview_cache", level="warning")
        return False
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass


def cached_thumbnail(library, row, *, directory=None):
    path = thumbnail_path(library, row, directory=directory)
    for candidate, format_name in ((path, "JPEG"), (path.with_suffix(".png"), "PNG")):
        try:
            if candidate.is_file():
                saved = G.QPixmap(str(candidate), format_name)
                if not saved.isNull():
                    return saved
        except OSError:
            continue
    return None


def thumbnail_image(mesh):
    """Keep the overall fit, with a local high-resolution view for slender parts."""
    if len(mesh.points) < 3:
        return images([mesh], size=(320, 210))[0]
    axes = camera_axes(orientation())
    points = mesh.points @ axes.T
    xy = points[:, :2]
    # Screen-aligned bounds miss diagonal strips. Measure along and across
    # the principal direction of the projected component.
    _, basis = np.linalg.eigh(np.cov(xy.T))
    across, along = (xy @ basis).T
    span = np.ptp(along)
    width = np.ptp(across)
    if span <= 1e-8 or width * 9 > span:
        return images([mesh], size=(320, 210))[0]

    # Pick a point on actual geometry near the middle, even across gaps.
    center = (xy.min(axis=0) + xy.max(axis=0)) / 2
    focus = xy[np.argmin(np.linalg.norm(xy - center, axis=1))]
    # A continuous strip can be tessellated with only four corner vertices.
    # Use the central cross-section when the nearest vertex is an endpoint.
    if np.linalg.norm(focus - center) > span / 6:
        focus = center
    normals = (mesh.normals @ axes.T)[mesh.faces].mean(axis=1)
    diffuse = .47 + .58 * np.maximum(normals @ np.array((-.36, .55, .75)), 0)
    shades = (255 * np.clip(mesh.colors[mesh.faces[:, 0]] * diffuse[:, None], 0, 1)).astype(np.uint8)

    def render(origin, scale, w, h):
        pixels = (xy - origin) * (scale, -scale) + (w / 2, h / 2)
        bounds = pixels[mesh.faces]
        mask = ((bounds.max(axis=1) >= 0) & (bounds.min(axis=1) < (w, h))).all(axis=1)
        img = raster(pixels, points[:, 2], mesh.faces[mask], shades[mask], w, h)
        return img.scaled(w // 2, h // 2, C.Qt.IgnoreAspectRatio, C.Qt.SmoothTransformation)

    fit = .83 * min(320 / max(np.ptp(xy[:, 0]), 1e-9), 126 / max(np.ptp(xy[:, 1]), 1e-9))
    detail = max(fit * 3, min(80 * fit, 49 / max(width, 1e-9)))
    image = G.QPixmap(320, 210)
    image.fill(G.QColor(242, 245, 248))
    painter = G.QPainter(image)
    try:
        painter.drawImage(0, 0, render(center, 2 * fit, 640, 252))
        painter.drawImage(16, 127, render(focus, 2 * detail, 576, 152))
        x, y = np.rint((focus - center) * (fit, -fit) + (160, 63)).astype(int)
        painter.setPen(G.QColor('#637c91'))
        painter.drawRect(int(x)-15, int(y)-6, 30, 12)
        painter.drawLine(int(x)+15, int(y)+6, int(x)+35, 126)
        painter.drawRect(15, 126, 289, 77)
    finally:
        painter.end()
    return image


def render_thumbnail(library, row, *, directory=None, mesh=None):
    path = thumbnail_path(library, row, directory=directory)
    if mesh is None:
        mesh = load_mesh(library, row["id"], thumbnail_dir=directory)
    image = thumbnail_image(mesh)
    save_thumbnail(path, image)
    return image


def save_thumbnail(path, image):
    path.parent.mkdir(parents=True, exist_ok=True)
    cache = C.QSaveFile(str(path))
    if not cache.open(C.QIODevice.WriteOnly) or not image.save(cache, "JPEG", 92) or not cache.commit():
        raise OSError(cache.errorString())


def orientation(name="Isometric"):
    if name == "Front":
        return App.Rotation(App.Vector(1, 0, 0), 90)
    if name == "Top":
        return App.Rotation()
    return App.Rotation(App.Vector(1, 1, 0), App.Vector(0, 0, 1),
                        App.Vector(1, -1, 1), "ZYX")


def camera_axes(rotation):
    view = rotation.inverted().toMatrix()
    return np.array(((view.A11, view.A12, view.A13), (view.A21, view.A22, view.A23),
                     (view.A31, view.A32, view.A33)))


def load_mesh(library, key, *, with_count=False, thumbnail_dir=None):
    row = library.catalog.revision(key)
    path = mesh_path(library, row, thumbnail_dir=thumbnail_dir)
    result = cached_mesh(path)
    if result is None:
        result = plm_work.inspect_revision(
            library, key, component_mesh, with_count=True,
            on_snapshot=lambda snapshot: save_mesh(path, *snapshot),
        )
    return result if with_count else result[0]


def component_mesh(part):
    points, faces, normals, colors = [], [], [], []
    vertex_count = 0
    default = (0.64, 0.69, 0.75)

    def add(vertices, triangles, color):
        nonlocal vertex_count
        if not triangles:
            return
        xyz = np.asarray([list(v) for v in vertices], dtype=np.float32)
        cells = np.asarray(triangles, dtype=np.int32)
        a, b, c = xyz[cells].transpose(1, 0, 2)
        face_normals = np.cross(b - a, c - a)
        smooth = np.zeros_like(xyz)
        np.add.at(smooth, cells.ravel(), np.repeat(face_normals, 3, axis=0))
        smooth /= np.maximum(np.linalg.norm(smooth, axis=1, keepdims=True), 1e-20)
        points.append(xyz)
        normals.append(smooth)
        faces.append(cells + vertex_count)
        colors.append(np.broadcast_to(np.asarray(color[:3], dtype=np.float32), xyz.shape))
        vertex_count += len(xyz)

    def visit(owner, transform, ancestors):
        if owner in ancestors:
            raise ValueError("Circular assembly nesting.")
        for obj in appearance.results(owner):
            route = "".join(entry.Name + "." for entry in document.owned_path(owner, obj))
            placement = transform.multiply(owner.getSubObject(route, 3))
            view = obj.ViewObject
            if obj.isDerivedFrom("Mesh::Feature"):
                vertices, triangles = obj.Mesh.Topology
                local = placement.multiply(obj.Placement.inverse())
                add([local.multVec(v) for v in vertices], triangles, getattr(view, "ShapeColor", default))
                continue
            shape = obj.Shape.copy()
            shape.Placement = placement
            materials = getattr(view, "ShapeAppearance", ())
            color = getattr(view, "ShapeColor", default)
            tolerance = max(0.005, shape.BoundBox.DiagonalLength / 2500)
            for i, face in enumerate(shape.Faces):
                finish = materials[i if i < len(materials) else 0].DiffuseColor if materials else color
                add(*face.tessellate(tolerance), finish)
        for link in owner.Group:
            if (link.TypeId == "App::Link" and link.LinkedObject is not None
                    and display.state(link)[0] not in ("Reference", "Excluded")):
                local = owner.getSubObject(link.Name + ".", 3)
                visit(link.LinkedObject, transform.multiply(local), (*ancestors, owner))

    visit(part, App.Placement(), ())
    if not faces:
        raise ValueError("This revision has no displayable geometry.")
    return Mesh(*(np.concatenate(group) for group in (points, faces, normals, colors)))


def images(meshes, rotation=None, size=(800, 520)):
    """Render antialiased images at a common orthographic scale."""
    if not meshes:
        return []
    width, height = (2 * n for n in size)
    axes = camera_axes(rotation or orientation())
    projected = [mesh.points @ axes.T for mesh in meshes]
    low = np.min([points[:, :2].min(axis=0) for points in projected], axis=0)
    high = np.max([points[:, :2].max(axis=0) for points in projected], axis=0)
    extent = np.maximum(high - low, 1e-9)
    scale = 0.83 * min(width / extent[0], height / extent[1])
    center = (low + high) / 2
    result = []
    for mesh, points in zip(meshes, projected):
        pixels = (points[:, :2] - center) * (scale, -scale) + (width / 2, height / 2)
        normals = (mesh.normals @ axes.T)[mesh.faces].mean(axis=1)
        light = np.array((-0.36, 0.55, 0.75))
        diffuse = 0.47 + 0.58 * np.maximum(normals @ light, 0)
        shades = np.clip(mesh.colors[mesh.faces[:, 0]] * diffuse[:, None], 0, 1)
        rendered = raster(pixels, points[:, 2], mesh.faces, (255 * shades).astype(np.uint8),
                          width, height)
        result.append(G.QPixmap.fromImage(rendered.scaled(*size, C.Qt.IgnoreAspectRatio,
                                                         C.Qt.SmoothTransformation)))
    return result


def raster(pixels, z, faces, shades, width, height):
    color = np.empty((height, width, 3), dtype=np.uint8)
    color[:] = (242, 245, 248)
    depth = np.full((height, width), -np.inf, dtype=np.float32)
    for triangle, shade in zip(faces, shades):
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
        za, zb, zc = z[triangle]
        values = za * first + zb * second + zc * third
        saved = depth[ly:hy, lx:hx]
        visible = (first >= -1e-6) & (second >= -1e-6) & (third >= -1e-6) & (values > saved)
        saved[visible] = values[visible]
        color[ly:hy, lx:hx][visible] = shade
    return G.QImage(color.data, width, height, color.strides[0], G.QImage.Format_RGB888).copy()


VERTEX = """#version 330 core
layout(location=0) in vec3 position;
layout(location=1) in vec3 normal;
layout(location=2) in vec3 color;
uniform mat3 camera;
uniform vec4 frame;
out vec3 surfaceNormal;
out vec3 materialColor;
void main() {
    vec3 p = camera * position;
    gl_Position = vec4(p.xy * frame.xy + frame.zw, -p.z * 0.5, 1.0);
    surfaceNormal = camera * normal;
    materialColor = color;
}
"""

FRAGMENT = """#version 330 core
in vec3 surfaceNormal;
in vec3 materialColor;
out vec4 pixel;
void main() {
    vec3 n = normalize(surfaceNormal);
    vec3 key = normalize(vec3(-0.4, 0.6, 0.85));
    vec3 fill = normalize(vec3(0.75, 0.2, 0.65));
    float light = 0.43 + 0.58 * max(0., dot(n, key)) + 0.16 * max(0., dot(n, fill));
    float sheen = 0.13 * pow(max(0., dot(n, normalize(key + vec3(0., 0., 1.)))), 24.);
    pixel = vec4(clamp(materialColor * light + sheen, 0., 1.), 1.);
}
"""


class View(GW.QOpenGLWidget):
    """Move the camera around pinned geometry without exposing document tools."""

    def __init__(self, parent=None):
        super().__init__(parent)
        fmt = G.QSurfaceFormat()
        fmt.setVersion(3, 3)
        fmt.setProfile(G.QSurfaceFormat.CoreProfile)
        fmt.setDepthBufferSize(24)
        fmt.setSamples(4)
        self.setFormat(fmt)
        self.setAccessibleName("Read-only 3D preview")
        self.setToolTip("Drag to rotate. Shift-drag or middle-drag to pan. Scroll to zoom.")
        self.setFocusPolicy(C.Qt.StrongFocus)
        self.camera = orientation()
        self.pan = C.QPointF()
        self.zoom = 1.0
        self.pan_mode = False
        self.drag = None
        self.vertices = None
        self.upload = True
        self.count = 0
        self.program = None
        self.error = ""

    def set_mesh(self, mesh):
        self.vertices = None
        if mesh is not None:
            low, high = mesh.points.min(axis=0), mesh.points.max(axis=0)
            center = (low + high) / 2
            radius = max(float(np.linalg.norm(high - center)), 1e-6)
            unit = (mesh.points - center) / radius
            self.vertices = np.column_stack((unit, mesh.normals, mesh.colors))[mesh.faces].reshape(-1, 9)
        self.upload = True
        self.fit()

    def set_orientation(self, name):
        self.camera = orientation(name)
        self.fit()

    def fit(self):
        self.zoom = 1.0
        self.pan = C.QPointF()
        self.update()

    def set_pan_mode(self, enabled):
        self.pan_mode = enabled

    def zoom_by(self, steps):
        self.zoom = min(12, max(0.2, self.zoom * 1.15 ** steps))
        self.update()

    def graphics_error(self, message):
        self.error = message
        diagnostics.report(message, event="plm_preview_graphics_error")

    def initializeGL(self):
        self.error = ""
        self.context().aboutToBeDestroyed.connect(self.release_graphics)
        self.program = GL.QOpenGLShaderProgram(self)
        for kind, source in ((GL.QOpenGLShader.Vertex, VERTEX), (GL.QOpenGLShader.Fragment, FRAGMENT)):
            if not self.program.addShaderFromSourceCode(kind, source):
                self.graphics_error(self.program.log() or "Saved revision shader compilation failed.")
                return
        if not self.program.link():
            self.graphics_error(self.program.log() or "Saved revision shader linking failed.")
            return
        self.buffer = GL.QOpenGLBuffer()
        self.array = GL.QOpenGLVertexArrayObject(self)
        if not self.buffer.create() or not self.array.create():
            self.graphics_error("Unable to allocate saved revision graphics buffers.")
        self.upload = True

    def release_graphics(self):
        self.makeCurrent()
        if hasattr(self, "array"):
            self.array.destroy()
            self.buffer.destroy()
        if self.program is not None:
            self.program.removeAllShaders()
            self.program.deleteLater()
            self.program = None
        self.doneCurrent()

    def paintGL(self):
        gl = self.context().functions()
        gl.glClearColor(0.949, 0.961, 0.973, 1.0)
        gl.glClear(0x4100)  # GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT
        if self.error:
            painter = G.QPainter(self)
            painter.drawText(self.rect(), C.Qt.AlignCenter,
                             "The graphics driver could not display this preview.")
            painter.end()
            return
        if self.vertices is None:
            return
        gl.glEnable(0x0B71)  # GL_DEPTH_TEST
        self.program.bind()
        self.array.bind()
        if self.upload:
            self.buffer.bind()
            data = self.vertices.tobytes()
            self.buffer.allocate(data, len(data))
            for i in range(3):
                self.program.enableAttributeArray(i)
                self.program.setAttributeBuffer(i, 0x1406, i * 12, 3, 36)  # GL_FLOAT
            self.count = len(self.vertices)
            self.buffer.release()
            self.upload = False
        axes = camera_axes(self.camera)
        camera = G.QMatrix4x4()
        for i, row in enumerate(axes):
            camera.setRow(i, G.QVector4D(*row, 0.0))
        self.program.setUniformValue("camera", camera.normalMatrix())
        width, height = max(self.width(), 1), max(self.height(), 1)
        side = 0.93 * min(width, height) * self.zoom
        self.program.setUniformValue("frame", G.QVector4D(
            side / width, side / height, self.pan.x() * 2 / width, -self.pan.y() * 2 / height))
        gl.glDrawArrays(0x0004, 0, self.count)  # GL_TRIANGLES
        self.array.release()
        self.program.release()

    def mousePressEvent(self, event):
        if event.button() in (C.Qt.LeftButton, C.Qt.MiddleButton):
            pan = (self.pan_mode or event.button() == C.Qt.MiddleButton
                   or bool(event.modifiers() & C.Qt.ShiftModifier))
            self.drag = (event.position(), pan)
            self.setCursor(C.Qt.ClosedHandCursor)
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.drag is None:
            return
        previous, pan = self.drag
        delta = event.position() - previous
        self.drag = (event.position(), pan)
        if pan:
            self.pan += delta
        else:
            turn = App.Rotation(App.Vector(0, 1, 0), delta.x() * -0.45)
            tilt = App.Rotation(App.Vector(1, 0, 0), -delta.y() * 0.45)
            self.camera = self.camera.multiply(turn).multiply(tilt)
        self.update()
        event.accept()

    def mouseReleaseEvent(self, event):
        self.drag = None
        self.unsetCursor()
        event.accept()

    def wheelEvent(self, event):
        self.zoom_by(event.angleDelta().y() / 120)
        event.accept()
