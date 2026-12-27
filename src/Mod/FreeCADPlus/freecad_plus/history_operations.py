# SPDX-License-Identifier: LGPL-2.1-or-later
"""Automatic History names, independent nickname overrides and native glyphs."""
from collections import OrderedDict
import json
import re
from PySide6 import QtGui

COLORS = {'New Solid': '#fce94f', 'Add': '#fce94f', 'Subtract': '#d63e3e'}
_ENGINES = ('Extrude', 'Revolve', 'Loft', 'Sweep', 'Helix', 'Thicken')
_PRIMITIVES = ('Box', 'Cylinder', 'Sphere', 'Cone', 'Ellipsoid', 'Torus', 'Prism', 'Wedge')
_ADDITIVE = frozenset(('PartDesign::Pad', 'PartDesign::Revolution',
                      'PartDesign::AdditiveLoft', 'PartDesign::AdditivePipe',
                      'PartDesign::AdditiveHelix') +
                     tuple('PartDesign::Additive' + name for name in _PRIMITIVES))
_SUBTRACTIVE = frozenset(('PartDesign::Pocket', 'PartDesign::Groove',
                         'PartDesign::SubtractiveLoft', 'PartDesign::SubtractivePipe',
                         'PartDesign::SubtractiveHelix') +
                        tuple('PartDesign::Subtractive' + name for name in _PRIMITIVES))
_PART_NEW = frozenset(('Part::Extrusion', 'Part::Revolution', 'Part::Loft', 'Part::Sweep'))
_icons = OrderedDict()
NICKNAME = 'PlusHistoryNickname'


def family(obj):
    """Read operation identities from the feature, never from an editable label."""
    if getattr(obj, 'DerivedOperation', ''):
        return obj.DerivedOperation
    if obj.TypeId == 'Image::ImagePlane':
        return 'Image Plane'
    if obj.TypeId.startswith('Sketcher::SketchObject'):
        return 'Sketch'
    for name in _ENGINES:
        if 'Plus' + name + 'Version' in obj.PropertiesList:
            return name
    for prop in ('TransformKind', 'DressUp_kind', 'Boolean_kind'):
        if getattr(obj, prop, ''):
            return getattr(obj, prop)
    if 'BooleanSource' in obj.PropertiesList:
        return 'Boolean result'
    if 'TrimSettings' in obj.PropertiesList or 'TrimSource' in obj.PropertiesList:
        return 'Trim'
    if getattr(obj, 'ImportFormat', ''):
        return 'Import'
    stem = obj.TypeId.split('::')[-1]
    if stem.endswith('Python') or stem in ('Feature', 'FeatureBase'):
        stem = re.sub(r'\d{3,}$', '', obj.Name).replace('_', ' ')
    return ' '.join(re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', stem).split()) or 'Feature'


def feature_stem(name):
    return 'Ref_Image' if name == 'Image Plane' else '_'.join(name.split())


def automatic_name(obj, counts):
    stem = feature_stem(family(obj))
    counts[stem] = counts.get(stem, 0) + 1
    return f'{stem}_{counts[stem]:02d}'


def nickname(obj, technical):
    if NICKNAME in obj.PropertiesList:
        return getattr(obj, NICKNAME) or technical
    # Existing projects used both native defaults and names such as
    # "Cut 02 - Screw recess". Reading a model must never rewrite either.
    label = obj.Label.strip()
    name = family(obj)
    choices = [name, re.sub(r'\d{3,}$', '', obj.Name)]
    if name == 'Image Plane':
        choices.extend(('Reference image', 'Reference Image', 'Ref_Image'))
    if name == 'Extrude':
        choices.append('Cut')
    if name in ('Chamfer', 'Fillet'):
        choices.append('Fillet & Chamfer')
    if name in ('Union', 'Subtract', 'Intersection'):
        choices.append('Boolean')
    if 'TransformKind' in obj.PropertiesList:
        choices.append('Pattern')
    if 'DerivedOperation' in obj.PropertiesList:
        from .derived_geometry import label_for
        choices.append(label_for(obj.GeometryKind, name))
    bases = '(?:' + '|'.join(re.escape(choice) for choice in choices) + ')'
    auto_stem = feature_stem(name)
    if (not label or label in (obj.Name, technical)
            or re.fullmatch(re.escape(auto_stem) + r'_\d+', label)
            or re.fullmatch(bases + r'(?:\d{3,}| \d+| \(\d+\))?', label)):
        return technical
    legacy = re.fullmatch(bases + r' \d+\s+[-–—]\s+(.+)', label, re.IGNORECASE)
    return legacy.group(1) if legacy else label


def feature_name(obj, owner):
    """Use the same History sequence for tasks, including grouped features."""
    from . import document
    from .measurements import is_measurement
    counts = {}
    for feature in document.history(owner.Document, owner):
        if not is_measurement(feature):
            name = automatic_name(feature, counts)
            if feature == obj:
                return name
    return obj.Name


def selection_label(obj, owner):
    """Show explicit History edits without changing the saved result or reference."""
    if NICKNAME not in obj.PropertiesList:
        return obj.Label
    if getattr(obj, NICKNAME):
        return getattr(obj, NICKNAME)
    # Clearing a nickname requests the current automatic name. Only that case
    # needs the owning part's ordered History, including features in other bodies.
    return feature_name(obj, owner)


def set_nickname(obj, text, technical):
    """Persist only explicit edits. An empty override follows the automatic name."""
    from . import document
    text = text.strip()
    if any(ord(c) < 32 for c in text):
        raise ValueError('Use a single line for the nickname.')
    if (text or technical) == nickname(obj, technical):
        return False
    with document.transaction(obj.Document, 'Edit feature nickname'):
        if NICKNAME not in obj.PropertiesList:
            obj.addProperty('App::PropertyString', NICKNAME, 'History')
            obj.setPropertyStatus(NICKNAME, 'NoRecompute')
            obj.setEditorMode(NICKNAME, 2)
        elif obj.getTypeIdOfProperty(NICKNAME) != 'App::PropertyString':
            raise ValueError('The feature has an incompatible nickname property.')
        setattr(obj, NICKNAME, '' if text == technical else text)
    return True


def describe(obj):
    """Read supported saved operation contracts, never infer from a display name."""
    if 'TrimSource' in obj.PropertiesList:return 'New Solid', 'new body'
    if 'TrimSettings' in obj.PropertiesList:
        if json.loads(obj.TrimSettings).get('keep_both',False):return 'New Solid', 'new body'
        return 'Subtract', 'subtract'
    if 'TransformKind' in obj.PropertiesList:
        return 'New Solid', 'new body' if obj.Shape.Solids else 'new surface'
    for name in _ENGINES:
        version = getattr(obj, 'Plus' + name + 'Version', None)
        if version is None:
            continue
        if version != 1:
            return None
        operation = getattr(obj, name + '_operation', None)
        output = getattr(obj, name + '_output', 'Solid')
        if operation not in COLORS or output not in ('Solid', 'Sheet'):
            return None
        if output == 'Sheet' and operation != 'New Solid':
            return None  # Unsupported/corrupt combination, not an invented Boolean mode.
        suffix = ('new surface' if output == 'Sheet' else 'new body') if operation == 'New Solid' else operation.lower()
        return operation, suffix
    if obj.TypeId in _SUBTRACTIVE:
        return 'Subtract', 'subtract'
    if obj.TypeId in _ADDITIVE:
        if 'BaseFeature' not in obj.PropertiesList:
            return None
        predecessor = obj.BaseFeature
        if predecessor is None:
            return 'New Solid', 'new body'
        shape = getattr(predecessor, 'Shape', None)
        if shape is not None and not shape.isNull() and shape.Solids:
            return 'Add', 'add'
        return None  # A broken predecessor must not be advertised as a new body.
    if obj.TypeId in _PART_NEW and 'Solid' in obj.PropertiesList:
        return 'New Solid', 'new body' if obj.Solid else 'new surface'
    return None


def colored(icon, operation):
    """Retain the approved native outline/shading; cache bounded, UI-only copies."""
    if icon.isNull():
        return icon
    key = (icon.cacheKey(), COLORS[operation])
    if key in _icons:
        _icons.move_to_end(key)
        return _icons[key]
    base = QtGui.QColor(COLORS[operation]); result = QtGui.QIcon()
    for size in (16, 20, 24, 32, 48, 64):
        image = icon.pixmap(size, size).toImage().convertToFormat(QtGui.QImage.Format_ARGB32)
        for y in range(image.height()):
            for x in range(image.width()):
                color = image.pixelColor(x, y)
                if not color.alpha():
                    continue
                channels = (color.red(), color.green(), color.blue())
                if max(channels) < 48 or (min(channels) > 225 and max(channels) - min(channels) < 20):
                    continue
                luminance = (.2126 * color.red() + .7152 * color.green() + .0722 * color.blue()) / 255.
                factor = .35 + .75 * luminance
                tinted = QtGui.QColor(min(255, round(base.red() * factor)),
                                     min(255, round(base.green() * factor)),
                                     min(255, round(base.blue() * factor)), color.alpha())
                image.setPixelColor(x, y, tinted)
        result.addPixmap(QtGui.QPixmap.fromImage(image))
    _icons[key] = result
    if len(_icons) > 256:
        _icons.popitem(last=False)
    return result


def presentation(obj, label, icon):
    if getattr(obj, 'ImportFormat', ''):
        tag = '_'.join(obj.ImportFormat.upper().split())
        return f'{label}_({tag}_import)', icon
    info = describe(obj)
    if info is None:
        return label, icon
    operation, suffix = info
    tag = '_'.join(suffix.split())
    return f'{label}_({tag})', colored(icon, operation)
