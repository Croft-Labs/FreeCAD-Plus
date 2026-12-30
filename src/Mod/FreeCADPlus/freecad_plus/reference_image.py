# SPDX-License-Identifier: LGPL-2.1-or-later
"""Embedded native image planes with versioned Plus task state and native attachment."""
from . import result_names
import json
import math
import tempfile
from functools import lru_cache
from pathlib import Path
import FreeCAD as App
from PySide6 import QtCore, QtGui
from . import document, modeling, planes


FULL_IMAGE = (0, 0, 0, 0)


def is_image(obj):
    return obj.TypeId == 'Image::ImagePlane' and 'PlusImageVersion' in obj.PropertiesList


def supports(owner, *, consumer=None, selected=None, include_local=False):
    result = [o for o in owner.Origin.OriginFeatures if o.TypeId == 'App::Plane']
    def visit(parent):
        for obj in document.owned_children(parent):
            if planes.is_plane(obj) or obj.TypeId in ('PartDesign::Plane', 'Part::DatumPlane'):
                if (include_local or not getattr(obj, 'PlusLocalPlane', False)
                        or obj == selected or consumer in obj.InList):
                    result.append(obj)
            if obj.TypeId == 'PartDesign::Body': visit(obj)
    visit(owner)
    return result


def defaults():
    return dict(anchor=[.5,.5], custom=False, position=[0.,0.,0.], rotation=[0.,0.,0.],
                flip=False, aspect=True)


def checked_state(state):
    state = dict(state)
    for key, count in (('anchor',2),('position',3),('rotation',3)):
        values = state.get(key)
        if not isinstance(values,(list,tuple)) or len(values)!=count or any(
                not isinstance(v,(int,float)) or not math.isfinite(v) for v in values):
            raise ValueError('Invalid reference image '+key)
    if any(v<0 or v>1 for v in state['anchor']): raise ValueError('Pick a point inside the image')
    for key in ('custom','flip','aspect'):
        if not isinstance(state.get(key),bool): raise ValueError('Invalid reference image '+key)
    for key in ('mirror_x', 'mirror_y'):
        if not isinstance(state.get(key, False), bool):
            raise ValueError('Invalid reference image mirror setting')
    return state


def mirrors(state):
    return state.get('mirror_x', False), state.get('mirror_y', False)


def settings(feature):
    if feature.PlusImageVersion!=1: raise ValueError('Unsupported reference image version')
    try:
        from .quantity_links import recipe
        state = checked_state(recipe(feature,json.loads(feature.ImageSettings)))
        if 'crop' in state:
            crop_rectangle(state['crop'], *state['source_pixels'])
        return state
    except (TypeError,KeyError,json.JSONDecodeError) as error:raise ValueError('Invalid reference image settings') from error


def read_image(filename):
    image = QtGui.QImage(str(filename))
    if image.isNull() or image.width()<1 or image.height()<1:
        raise ValueError('Choose a readable image file')
    return image


def source_file(feature):
    return str(getattr(feature, 'OriginalImageFile', '') or feature.ImageFile)


def crop_rectangle(margins, width, height):
    if (not isinstance(margins, (tuple, list)) or len(margins) != 4
            or any(type(value) is not int or value < 0 for value in margins)):
        raise ValueError('Enter nonnegative crop margins in pixels.')
    left, right, top, bottom = margins
    if left + right >= width or top + bottom >= height:
        raise ValueError('Leave at least one pixel in each direction.')
    return QtCore.QRect(left, top, width - left - right, height - top - bottom)


def crop_bounds(rectangle, width, height):
    left, top, kept_width, kept_height = rectangle.getRect()
    return left / width, 1. - (top + kept_height) / height, (left + kept_width) / width, 1. - top / height


def visible_bounds(filename):
    """Return the displayed raster's alpha bounds in bottom-left UV coordinates."""
    path = Path(filename)
    try:
        stamp = path.stat()
    except OSError:
        return None
    return _visible_bounds(str(path), stamp.st_mtime_ns, stamp.st_size)


@lru_cache(maxsize=32)
def _visible_bounds(filename, modified, size):
    image = read_image(filename)
    rect = alpha_rectangle(image)
    return crop_bounds(rect, image.width(), image.height()) if rect is not None else None


def alpha_rectangle(image):
    """Find the smallest source-pixel rectangle containing nontransparent pixels."""
    if not image.hasAlphaChannel():
        return image.rect()
    alpha = image.convertToFormat(QtGui.QImage.Format_Alpha8)
    width, height, stride = alpha.width(), alpha.height(), alpha.bytesPerLine()
    data = alpha.constBits()
    left, top, right, bottom = width, height, 0, 0
    for y in range(height):
        row = bytes(data[y * stride:y * stride + width])
        end = len(row.rstrip(b'\0'))
        if end:
            left = min(left, width - len(row.lstrip(b'\0')))
            top = min(top, y)
            right = max(right, end)
            bottom = y + 1
    if right == 0:
        return None
    return QtCore.QRect(left, top, right - left, bottom - top)


def local_placement(width,height,state,attached):
    state=checked_state(state)
    if not all(math.isfinite(v) and v>0 for v in (width,height)):
        raise ValueError('Image width and height must be positive')
    x,y,z=state['rotation']
    rotation=App.Rotation(App.Vector(0,0,1),z) if attached else App.Rotation(z,y,x)
    if attached and state['flip']:rotation=rotation.multiply(App.Rotation(App.Vector(1,0,0),180))
    anchor=App.Vector((state['anchor'][0]-.5)*width,(state['anchor'][1]-.5)*height,0)
    return App.Placement(App.Vector(*state['position'])-rotation.multVec(anchor),rotation)


def plane_geometry(width, height, state, attached):
    """Return native size and placement of the retained rectangle."""
    full = local_placement(width, height, state, attached)
    if 'crop' not in state:
        return width, height, full
    pixels = state['source_pixels']
    rect = crop_rectangle(state['crop'], *pixels)
    x, y, kept_width, kept_height = rect.getRect()
    width_per_pixel, height_per_pixel = width / pixels[0], height / pixels[1]
    center = App.Vector((x + (kept_width - pixels[0]) / 2) * width_per_pixel,
                        ((pixels[1] - kept_height) / 2 - y) * height_per_pixel, 0)
    return (kept_width * width_per_pixel, kept_height * height_per_pixel,
            App.Placement(full.multVec(center), full.Rotation))


def source_dimensions(feature, state):
    """Dimensions of the full calibrated source, before cropping."""
    if 'calibration_scale' in state:
        return tuple(state['calibration_distance'] * scale for scale in state['calibration_scale'])
    return state.get('width', feature.XSize.Value), state.get('height', feature.YSize.Value)


def support_placement(owner,support):
    if support is None:return App.Placement()
    if support not in supports(owner, include_local=True):raise ValueError('Choose a fundamental or created plane in this component')
    if getattr(support,'PlaneError','') or 'Invalid' in support.State:
        raise ValueError('The selected plane is invalid; repair it or choose another plane')
    return owner.getGlobalPlacement().inverse().multiply(support.getGlobalPlacement())


def placement(owner,support,width,height,state):
    return support_placement(owner,support).multiply(local_placement(width,height,state,support is not None))


def anchor_position(placement,width,height,anchor):
    return placement.multVec(App.Vector((anchor[0]-.5)*width,(anchor[1]-.5)*height,0))


def structural_check(owner,feature):
    if not is_image(feature):raise ValueError('Use the Reference image task to add images to a component')
    state = settings(feature)
    if ('crop' in state or any(mirrors(state))) and not getattr(feature, 'OriginalImageFile', ''):
        raise ValueError('The embedded original reference image is missing.')
    if not feature.hasExtension('Part::AttachExtension'):
        raise ValueError('Reference image attachment data is missing')
    refs=feature.AttachmentSupport
    if feature.MapMode!='Deactivated':
        if feature.MapMode!='ObjectXY' or len(refs)>1:
            raise ValueError('Invalid reference image attachment mode')
        # A deleted support must not hide the entire Components panel. Keep the
        # native feature invalid and allow its task to choose a replacement.
        if refs and refs[0][0] is not None and refs[0][0] not in supports(owner, include_local=True):
            raise ValueError('Reference image support is outside its component')
        if refs and any(refs[0][1]):raise ValueError('Reference images attach to whole planes')


def _store_raster(feature, filename, image, rectangle, cropped, new_source):
    if cropped:
        if 'OriginalImageFile' not in feature.PropertiesList:
            feature.addProperty('App::PropertyFileIncluded', 'OriginalImageFile', 'Reference image')
            feature.setEditorMode('OriginalImageFile', 2)
        if not feature.OriginalImageFile or new_source:
            suffix = Path(filename).suffix
            feature.OriginalImageFile = (str(filename), f'{feature.Name}-source{suffix}')
        with tempfile.TemporaryDirectory(prefix='freecad-plus-crop-') as folder:
            path = Path(folder) / 'crop.png'
            if not image.copy(rectangle).save(str(path), 'PNG'):
                raise ValueError('Could not prepare the cropped reference image.')
            feature.ImageFile = (str(path), f'{feature.Name}-crop.png')
    else:
        if new_source:
            feature.ImageFile = str(filename)
        else:
            feature.ImageFile = (str(filename), Path(feature.ImageName).name or Path(filename).name)
        if 'OriginalImageFile' in feature.PropertiesList:
            feature.removeProperty('OriginalImageFile')
    if new_source:
        feature.ImageName = Path(filename).name


def save(doc,filename,support,width,height,state,transparency=0,feature=None,result_name=None):
    owner,path=modeling._context(doc)
    root=document.validate(owner.Document)
    image=read_image(filename);state=checked_state(state)
    if not isinstance(transparency,int) or not 0<=transparency<=100:raise ValueError('Transparency must be between 0 and 100')
    placement(owner,support,width,height,state)
    if feature is not None and (not is_image(feature) or feature not in owner.Group):
        raise ValueError('Edit an image owned by this component')
    margins = tuple(state.get('crop', FULL_IMAGE))
    pixels = image.width(), image.height()
    rectangle = crop_rectangle(margins, *pixels)
    cropped = margins != FULL_IMAGE
    if cropped:
        state.update(crop=list(margins), source_pixels=list(pixels), width=width, height=height)
    else:
        state.pop('crop', None)
        state.pop('source_pixels', None)
    previous = json.loads(feature.ImageSettings) if feature is not None else {}
    previous_crop = tuple(previous.get('crop', FULL_IMAGE))
    new_source = feature is None or str(filename) != source_file(feature)
    display_width, display_height, local = plane_geometry(width, height, state, support is not None)
    document.require_predecessors(owner,feature,[(support,'')] if support else [])
    with document.transaction(owner.Document,'Edit reference image' if feature else 'Create reference image'):
        root.PlusSchema=max(root.PlusSchema,9)
        if feature is None:
            feature=owner.newObject('Image::ImagePlane','ReferenceImage')
            feature.Label='Reference image'
            feature.addExtension('Part::AttachExtensionPython')
            feature.addProperty('App::PropertyInteger','PlusImageVersion','Reference image').PlusImageVersion=1
            feature.addProperty('App::PropertyString','ImageSettings','Reference image')
            feature.addProperty('App::PropertyString','ImageName','Reference image')
        result_names.assign(feature,result_name)
        if new_source or margins != previous_crop or mirrors(state) != mirrors(previous):
            if any(mirrors(state)):
                image = image.mirrored(*mirrors(state))
            _store_raster(feature, filename, image, rectangle, cropped or any(mirrors(state)), new_source)
        feature.XSize=display_width;feature.YSize=display_height
        feature.ImageSettings=json.dumps(state,sort_keys=True)
        feature.MapMode='Deactivated'
        feature.AttachmentSupport=[(support,[''])] if support else []
        feature.AttachmentOffset=local
        if support:
            feature.MapMode='ObjectXY';feature.positionBySupport()
        else:feature.Placement=local
        feature.ViewObject.Transparency=transparency
        feature.ViewObject.DisplayMode='No shading'
        from .quantity_links import apply as bind_quantities
        metadata=state.get('units',{})
        paths=dict(width=['width'],height=['height'],known=['calibration_distance'],angle=['rotation',2],
                   **{key:['position',i] for i,key in enumerate(('x','y','z'))},
                   **{key:['rotation',i] for i,key in enumerate(('rx','ry','rz'))})
        if any(key.startswith(('@reference:','@measurement:','@variables:')) for key in metadata):
            state['width']=width;state['height']=height;feature.ImageSettings=json.dumps(state,sort_keys=True)
        if any(prefix+'known' in metadata for prefix in ('@reference:','@measurement:','@variables:')):
            known=state.get('calibration_distance',0)
            if known<=0:raise ValueError('The calibration distance must be positive.')
            state['calibration_scale']=[width/known,height/known]
            feature.ImageSettings=json.dumps(state,sort_keys=True)
        bind_quantities(feature,metadata,paths)
        feature.ImageSettings=json.dumps(state,sort_keys=True)
        for name in ('PlusImageVersion','ImageSettings','ImageName'):feature.setEditorMode(name,2)
        for name in ('XSize','YSize','ImageFile','Placement','AttachmentOffset','AttachmentSupport','MapMode'):
            feature.setEditorMode(name,1)
        owner.Document.recompute()
        if 'Invalid' in feature.State:raise ValueError('The image attachment could not be recomputed')
    return feature


def remove(doc,feature):
    owner,path=modeling._context(doc)
    if feature not in owner.Group or not is_image(feature):raise ValueError('Choose an image in this component')
    consumers=[o for o in feature.InList if o!=owner]
    if consumers:raise ValueError('Remove dependent features before deleting this image')
    with document.transaction(owner.Document,'Delete reference image'):
        owner.Document.removeObject(feature.Name)
