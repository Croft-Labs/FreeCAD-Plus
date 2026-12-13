# SPDX-License-Identifier: LGPL-2.1-or-later
"""Associative planar lettering. The stored Shape contains only closed wires."""
import copy
import json
import math
from functools import lru_cache
import os
from pathlib import Path

import FreeCAD as App
import Part
from PySide6 import QtGui

from . import document, modeling, planes, quantity_links, result_names

FONTS = {'Arial': 'arial.ttf', 'Arial Bold': 'arialbd.ttf', 'Consolas': 'consola.ttf',
         'Georgia': 'georgia.ttf', 'Impact': 'impact.ttf', 'osifont': 'osifont-lgpl3fe.ttf',
         'Segoe UI Symbol': 'seguisym.ttf'}
DEFAULTS = dict(text='', font='Arial Bold', height=8., spacing=12., alignment=1,
                anchor=(.5, .5), custom=False, x=0., y=0., rotation=0.)
DIMENSIONS = ('height', 'spacing', 'x', 'y', 'rotation')
V = App.Vector


def is_text(obj):
    return getattr(obj, 'PlusTextVersion', 0) == 1


def font_path(name):
    if name not in FONTS:
        raise ValueError('Choose a supported font.')
    folder = (Path(App.getResourceDir()) / 'examples' if name == 'osifont'
              else Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts')
    return folder / FONTS[name]


def font_file(name):
    file = font_path(name)
    if not file.is_file():
        raise ValueError(f'{name} is unavailable. Restore this font or choose another.')
    return str(file)


def canonical(owner, ref):
    from .extrusion import profile_reference
    # Store the selected Body's current feature. A live link to the container
    # would create a cycle if the lettering were later cut into that Body.
    obj, sub = profile_reference(planes.canonical(owner, [ref])[0])
    if obj.TypeId in ('App::Plane', 'PartDesign::Plane', 'Part::DatumPlane') or planes.is_plane(obj):
        return obj, ''
    return obj, sub


def frame(owner, ref):
    if not ref or ref[0] is None:
        raise ValueError('Select a plane or planar face.')
    obj, sub = ref
    if 'Invalid' in obj.State or getattr(obj, 'PlaneError', ''):
        raise ValueError('Repair the support or select another plane.')
    if not sub and (obj.TypeId in ('App::Plane', 'PartDesign::Plane', 'Part::DatumPlane')
                    or planes.is_plane(obj)):
        return owner.getGlobalPlacement().inverse().multiply(obj.getGlobalPlacement())
    if not Part.splitSubname(sub)[2].startswith('Face'):
        raise ValueError('Select a plane or planar face.')
    face = planes.shape(owner, ref)
    if face.ShapeType != 'Face' or not isinstance(face.Surface, Part.Plane):
        raise ValueError('Select a planar face.')
    # Follow rotations about the face normal as well as changes in its position.
    normal = face.normalAt(0, 0)
    x = face.tangentAt(0, 0)[0]
    return App.Placement(face.CenterOfMass, App.Rotation(x, normal.cross(x), normal, 'ZXY'))


def _missing(char, name, line, col):
    choices = [other for other in FONTS if other != name and font_path(other).is_file()
               and QtGui.QRawFont(font_file(other), 64).supportsCharacter(ord(char))]
    hint = 'Choose ' + ' or '.join(choices[:2]) + '.' if choices else 'Replace this character.'
    raise ValueError(f'Line {line}, character {col}: {name} has no glyph for {char!r}. {hint}')


def _glyph(wires, scale):
    if not wires or not all(w.isClosed() and w.isValid() for w in wires):
        raise ValueError('Open or missing outline.')
    glyph = Part.makeFace(wires, 'Part::FaceMakerBullseye')
    glyph.scale(scale)
    faces = glyph.Faces
    if not faces or len(glyph.Wires) != len(wires) or not glyph.isValid():
        raise ValueError('Invalid outline or hole.')
    # Some fonts draw a diacritic with a separate contour overlapping the
    # letter (e.g. Arial A with ring). Union only pieces of this one glyph.
    if any(a.BoundBox.intersect(b.BoundBox) and a.distToShape(b)[0] <= 1e-7
           for i, a in enumerate(faces) for b in faces[:i]):
        glyph = faces[0].fuse(faces[1:]).removeSplitter()
        if not glyph.Faces or not glyph.isValid() or not all(w.isClosed() for w in glyph.Wires):
            raise ValueError('Cannot join the overlapping parts of this character.')
    return glyph


@lru_cache(maxsize=2048)
def _check_extrusion(path, stamp, char, scale):
    """Cache successful kernel checks by font revision, character and physical height."""
    wires = Part.makeWireString(char, path, 8., 0.)[0]
    glyph = _glyph(wires, scale)
    trial = glyph.extrude(V(0, 0, 1))
    if (not trial.isValid() or len(trial.Solids) != len(glyph.Faces)
            or any(not s.isClosed() or s.Volume <= 0 for s in trial.Solids)
            or not math.isclose(trial.Volume, glyph.Area, rel_tol=1e-5)):
        raise ValueError('This character cannot be extruded.')


def lettering(cfg):
    """Return validated faces in block coordinates and the block dimensions."""
    height, spacing = cfg['height'], cfg['spacing']
    if not all(math.isfinite(cfg[k]) for k in DIMENSIONS) or min(height, spacing) <= 0:
        raise ValueError('Use positive cap height and line spacing and finite dimensions.')
    text = cfg['text'].replace('\r\n', '\n').replace('\r', '\n')
    if not text.strip():
        raise ValueError('Enter text.')
    if not QtGui.QGuiApplication.instance():
        raise ValueError('Open the document in FreeCAD to validate the selected font.')
    path = font_file(cfg['font'])
    stamp = Path(path).stat().st_mtime_ns
    raw = QtGui.QRawFont(path, 64)
    if not raw.isValid():
        raise ValueError('Cannot read the selected font.')
    # Draft ShapeString uses the cap M. Generate at a fixed size for small lettering.
    scale = height / Part.makeCompound(Part.makeWireString('M', path, 8., 0.)[0]).BoundBox.YMax
    space = (Part.makeWireString(' M', path, 8., 0.)[1][0].BoundBox.XMin -
             Part.makeWireString('M', path, 8., 0.)[0][0].BoundBox.XMin) * scale
    rows = []
    lines = text.expandtabs(4).split('\n')
    for line, string in enumerate(lines, 1):
        if not string.strip():
            continue
        for col, char in enumerate(string, 1):
            if not char.isprintable() or not raw.supportsCharacter(ord(char)):
                _missing(char, cfg['font'], line, col)
        groups = Part.makeWireString(string, path, 8., 0.)
        if len(groups) != len(string):
            raise ValueError(f'Line {line}: the font did not produce one outline group per character.')
        faces = []
        for col, (char, wires) in enumerate(zip(string, groups), 1):
            if char == ' ':
                continue
            try:
                glyph = _glyph(wires, scale)
                _check_extrusion(path, stamp, char, scale)
                faces.extend(glyph.Faces)
            except Exception as exc:
                raise ValueError(f'Line {line}, character {col} ({char}): {exc} Change font or size.') from exc
        row = Part.makeCompound(faces)
        box = row.BoundBox
        left = space * (len(string) - len(string.lstrip()))
        right = space * (len(string) - len(string.rstrip()))
        row.translate(V(left - box.XMin, -(line - 1) * spacing, 0))
        rows.append((row, left + box.XLength + right))
    width = max(length for _, length in rows)
    for row, length in rows:
        row.translate(V((width - length) * cfg['alignment'] / 2, 0, 0))
    block = Part.makeCompound([row for row, _ in rows])
    # A compound can be valid even when two independently valid letters collide.
    active = []
    for face in sorted(block.Faces, key=lambda f: f.BoundBox.XMin):
        bounds = face.BoundBox
        active = [f for f in active if f.BoundBox.XMax >= bounds.XMin - 1e-7]
        for prior in active:
            if prior.BoundBox.intersect(bounds) and prior.distToShape(face)[0] <= 1e-7:
                raise ValueError('Letters touch or overlap. Increase line spacing or change font.')
        active.append(face)
    bounds = block.BoundBox
    first = next(i for i, line in enumerate(lines) if line.strip())
    last = next(i for i, line in enumerate(reversed(lines)) if line.strip())
    top = bounds.YMax + first * spacing
    bottom = bounds.YMin - last * spacing
    u, v = cfg['anchor']
    if not (0 <= u <= 1 and 0 <= v <= 1):
        raise ValueError('Choose an anchor inside the text block.')
    block.translate(V(-width * u, -bottom - (top - bottom) * v, 0))
    return block, (width, top - bottom)


def placement(owner, ref, cfg):
    return frame(owner, ref).multiply(App.Placement(V(cfg['x'], cfg['y'], 0),
                                                   App.Rotation(V(0, 0, 1), cfg['rotation'])))


def solve(owner, ref, cfg):
    position = placement(owner, ref, cfg)
    shape, size = lettering(cfg)
    shape.Placement = position.multiply(shape.Placement)
    return shape, size


def settings(obj):
    return quantity_links.recipe(obj, json.loads(obj.TextSettings))


def support(obj):
    value = obj.TextSupport
    return (value[0], value[1][0] if value[1] else '') if value else None


class Text:
    def __init__(self, obj):
        for kind, key in [('Integer', 'PlusTextVersion'), ('LinkSubGlobal', 'TextSupport'),
                          ('String', 'TextSettings'), ('String', 'TextError')]:
            obj.addProperty('App::Property' + kind, key, 'Text')
            obj.setEditorMode(key, 1 if key == 'TextError' else 2)
        obj.PlusTextVersion = 1
        obj.Proxy = self

    def execute(self, obj):
        try:
            owner = obj.getParentGeoFeatureGroup()
            cfg = settings(obj)
            position = placement(owner, support(obj), cfg)
            block, _ = lettering(cfg)
            shape = Part.makeCompound(block.Wires)
            shape.Placement = position
            obj.Shape = shape
            obj.Placement = position
            obj.TextError = ''
        except Exception as exc:
            obj.Shape = Part.Shape()
            obj.TextError = str(exc)
            raise

    def dumps(self): return None
    def loads(self, state): pass


class ViewText:
    def __init__(self, view): view.Proxy = self
    def getIcon(self): return ':/icons/Draft_ShapeString.svg'
    def doubleClicked(self, view):
        from . import text_task
        text_task.show(view.Object)
        return True
    def dumps(self): return None
    def loads(self, state): pass


def save(doc, ref, cfg, feature=None, name=None, metadata=None):
    owner, _ = modeling._context(doc)
    ref = canonical(owner, ref)
    if feature is not None:
        if not is_text(feature) or feature not in owner.Group:
            raise ValueError('Edit text in the active component.')
        if ref[0] == feature or ref[0] in feature.InListRecursive:
            raise ValueError('Text cannot use its own result as support.')
    document.require_predecessors(owner, feature, [ref])
    frame(owner, ref)
    previous = json.loads(feature.TextSettings) if feature else None
    with document.transaction(owner.Document, 'Edit Text' if feature else 'Create Text'):
        if feature is None:
            feature = owner.newObject('Part::FeaturePython', 'Text001')
            Text(feature)
            ViewText(feature.ViewObject)
        feature.TextSupport = (ref[0], [ref[1]])
        feature.TextSettings = json.dumps(cfg, ensure_ascii=False)
        values = copy.deepcopy(metadata or {})
        quantity_links.apply(feature, values, paths={k: [k] for k in DIMENSIONS})
        if 'QuantityPresentationUnits' not in feature.PropertiesList:
            feature.addProperty('App::PropertyMap', 'QuantityPresentationUnits', 'Units')
            feature.setEditorMode('QuantityPresentationUnits', 2)
        feature.QuantityPresentationUnits = values
        result_names.assign(feature, name)
        feature.touch()
        # A text edit can change the number of disconnected letters. Reconcile
        # dependent New extrusions before closing the same Undo transaction.
        from . import extrusion, extrude_outputs
        dependents = [f for f in feature.InList if extrusion.is_extrusion(f)
                      and f.Extrude_operation == 'New Solid' and f.Extrude_output == 'Solid']
        if dependents:
            feature.recompute()
            if feature.TextError:
                raise ValueError(feature.TextError)
            for f in dependents:
                result, _, _ = f.Proxy.evaluated(f, owner)
                changed = any(previous[key] != cfg[key] for key in ('font', 'text'))
                extrude_outputs.plan(f, len(result.Solids), remapping=changed)
        owner.Document.recompute()
        for f in dependents:
            if f.ExtrudeError:
                raise ValueError(f.ExtrudeError)
            extrude_outputs.check(f)
        if feature.TextError or feature.Shape.isNull():
            raise ValueError(feature.TextError or 'Text could not be generated.')
    return feature
