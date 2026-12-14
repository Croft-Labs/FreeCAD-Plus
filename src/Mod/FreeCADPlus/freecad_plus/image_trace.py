# SPDX-License-Identifier: LGPL-2.1-or-later
"""Associative Image Trace profiles with embedded or linked image sources."""
import hashlib
import json
from pathlib import Path

import FreeCAD as App
import Part
from . import document, modeling, quantity_links, reference_image as images, result_names

DEFAULTS = dict(fit_version=2, width=120., height=80., aspect=True, anchor=[.5,.5], custom=False,
                x=0., y=0., z=0., angle=0., threshold=128, auto_threshold=True,
                blur=8, auto_blur=True, invert=False, specks=12, tolerance=.1, corners=True)
DIMENSIONS = ('width','height','x','y','z','angle','tolerance')


def is_trace(obj):
    return getattr(obj, 'PlusImageTraceVersion', 0) == 1


def settings(obj):
    return quantity_links.recipe(obj, json.loads(obj.TraceSettings))


def layout(owner, ref, plane, cfg):
    if cfg['linked']:
        if ref is None or not images.is_image(ref) or ref not in owner.Group or 'Invalid' in ref.State:
            raise ValueError('Select a valid reference image in the active component.')
        images.structural_check(owner, ref)
        if ref.MapMode != 'Deactivated' and not ref.AttachmentSupport:
            raise ValueError('Repair the reference image attachment.')
        place = owner.getGlobalPlacement().inverse().multiply(ref.getGlobalPlacement())
        return place, dict(cfg, width=ref.XSize.Value, height=ref.YSize.Value)
    if not plane:
        raise ValueError('Select a plane for the image.')
    state = dict(images.defaults(), anchor=cfg['anchor'], position=[cfg[k] for k in ('x','y','z')],
                 rotation=[0.,0.,cfg['angle']])
    return images.placement(owner,plane,cfg['width'],cfg['height'],state),cfg


def calculate(image, cfg):
    try:
        from .trace_geometry import trace
    except ImportError as exc:
        raise ValueError('Image Trace requires OpenCV and NumPy in FreeCAD.') from exc
    return trace(image, cfg)


class Profile:
    def __init__(self, obj):
        for kind,name in (('Integer','PlusImageTraceVersion'),('LinkGlobal','TraceSource'),
                          ('LinkGlobal','TracePlane'),('FileIncluded','TraceFile'),
                          ('String','TraceSettings'),('String','TraceFileName'),
                          ('String','TraceOutlineID'),('String','TraceError')):
            obj.addProperty('App::Property'+kind, name, 'Image Trace')
            obj.setEditorMode(name, 1 if name == 'TraceError' else 2)
        obj.PlusImageTraceVersion = 1
        obj.Proxy = self

    def execute(self, obj):
        try:
            owner = obj.getParentGeoFeatureGroup()
            place,cfg = layout(owner, obj.TraceSource, obj.TracePlane, settings(obj))
            # Saved first-generation profiles retain their topology and mapped
            # names on recompute. Explicit task edits opt into the new fitter.
            cfg.setdefault('fit_version',1)
            path = obj.TraceSource.ImageFile if cfg['linked'] else obj.TraceFile
            result = calculate(images.read_image(str(path)),cfg)
            result.shape.Placement = place
            obj.Shape = result.shape
            obj.Placement = place
            outline = (result.paths,result.models) if cfg['fit_version'] >= 2 else result.paths
            obj.TraceOutlineID = hashlib.sha256(json.dumps(outline).encode()).hexdigest()
            obj.TraceError = ''
        except Exception as exc:
            obj.Shape = Part.Shape()
            obj.TraceError = str(exc)
            raise

    def dumps(self): return None
    def loads(self, state): pass


class ViewProfile:
    def __init__(self, view): view.Proxy = self
    def getIcon(self): return ':/icons/Draft_Wire.svg'
    def doubleClicked(self, view):
        from . import trace_task
        trace_task.show(view.Object)
        return True
    def dumps(self): return None
    def loads(self, state): pass


def save(doc, ref, filename, plane, cfg, feature=None, name=None, metadata=None):
    from . import extrude_outputs, extrusion
    owner,_ = modeling._context(doc)
    if feature is not None and (not is_trace(feature) or feature not in owner.Group):
        raise ValueError('Edit Image Trace in its owning component.')
    if ref is not None:
        plane = None
    cfg = dict(DEFAULTS, **cfg)
    cfg['linked'] = ref is not None
    layout(owner,ref,plane,cfg)
    document.require_predecessors(owner,feature,[(ref if ref else plane,'')])
    previous = feature.TraceOutlineID if feature else None
    with document.transaction(owner.Document, 'Edit Image Trace' if feature else 'Create Image Trace'):
        if feature is None:
            feature = owner.newObject('Part::FeaturePython','ImageTrace')
            Profile(feature)
            ViewProfile(feature.ViewObject)
        feature.TraceSource = ref
        feature.TracePlane = plane
        if ref is None and str(filename) != str(feature.TraceFile):
            images.read_image(str(filename))
            feature.TraceFile = str(filename)
            feature.TraceFileName = Path(filename).name
        elif ref is not None and feature.TraceFile:
            # A FileIncluded property keeps its private copy on an empty assignment.
            feature.removeProperty('TraceFile')
            feature.addProperty('App::PropertyFileIncluded','TraceFile','Image Trace')
            feature.setEditorMode('TraceFile',2)
            feature.TraceFileName = ''
        feature.TraceSettings = json.dumps(cfg)
        units = dict(metadata or {})
        quantity_links.apply(feature,units,paths={k:[k] for k in DIMENSIONS})
        if 'QuantityPresentationUnits' not in feature.PropertiesList:
            feature.addProperty('App::PropertyMap','QuantityPresentationUnits','Units')
            feature.setEditorMode('QuantityPresentationUnits',2)
        feature.QuantityPresentationUnits = units
        result_names.assign(feature,name)
        feature.touch()
        feature.recompute()
        if feature.TraceError or feature.Shape.isNull():
            raise ValueError(feature.TraceError or 'Could not create a valid Image Trace.')
        # Reconcile disconnected regions only during an explicit, undoable edit.
        dependents = [f for f in feature.InList if extrusion.is_extrusion(f)
                      and f.Extrude_operation == 'New Solid' and f.Extrude_output == 'Solid']
        for f in dependents:
            result,_,_ = f.Proxy.evaluated(f,owner)
            extrude_outputs.plan(f,len(result.Solids),remapping=previous != feature.TraceOutlineID)
        owner.Document.recompute()
        for f in dependents:
            if f.ExtrudeError:
                raise ValueError(f.ExtrudeError)
            extrude_outputs.check(f)
    return feature
