# SPDX-License-Identifier: LGPL-2.1-or-later
"""Automatic History names, native labels and native glyphs."""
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
# Legacy file data is kept intact for recovery. Only Label participates in editing.
NICKNAME = 'PlusHistoryNickname'


def family(obj):
    """Read operation identities from the feature, never from an editable label."""
    if getattr(obj, 'DerivedOperation', ''):
        return obj.DerivedOperation
    if obj.TypeId.startswith('Measure::'):
        return 'Measurement'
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
    stem = 'Private_Plane' if getattr(obj, 'PlusLocalPlane', False) else feature_stem(family(obj))
    counts[stem] = counts.get(stem, 0) + 1
    return f'{stem}_{counts[stem]:02d}'


def nickname(obj, technical):
    """History and Properties read the same native label, including older files."""
    return obj.Label or technical


def feature_name(obj, owner):
    """Use the same History sequence for tasks, including grouped features."""
    from . import document
    counts = {}
    sequence = (document.history(owner.Document, owner) if getattr(obj, 'PlusLocalPlane', False)
                else document.history_rows(owner.Document, owner))
    for feature in sequence:
        name = automatic_name(feature, counts)
        if feature == obj:
            return name
    return obj.Name


def selection_label(obj, owner):
    return obj.Label or feature_name(obj, owner)


def set_nickname(obj, text, technical):
    """Use the native label transaction so Properties, tasks and Undo agree."""
    from . import document
    text = text.strip() or technical
    if any(ord(c) < 32 for c in text):
        raise ValueError('Use a single line for the label.')
    if text == obj.Label:
        return False
    with document.transaction(obj.Document, 'Rename feature'):
        obj.Label = text
        if obj.Label != text:
            raise ValueError('Choose a unique label for this feature.')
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
