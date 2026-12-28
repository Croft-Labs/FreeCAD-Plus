# SPDX-License-Identifier: LGPL-2.1-or-later
"""Associative component Sweep, using the native pipe-shell kernel."""
import math
import sys
import FreeCAD as App
import Part
from . import document, extrusion, loft, modeling, planes

NAME = 'Sweep'
VERSION = 'PlusSweepVersion'
PREFIX = 'Sweep_'
ERROR = 'SweepError'
LINKS = {'target': 'Target'}
PATHS = {'path': 'PathReferences', 'auxiliary': 'AuxiliaryReferences'}
ORIENTATIONS = ('Standard', 'Fixed', 'Frenet', 'Auxiliary', 'Binormal')
TRANSITIONS = ('Transformed', 'Right corner', 'Round corner')
DEFAULTS = dict(output='Solid', operation='New Solid', profile_mode='Constant',
                orientation='Standard', transition='Transformed', curvilinear=True,
                binormal_x=1., binormal_y=0., binormal_z=0., refine=True, twist='')
InvalidResult = extrusion.InvalidResult
owner = extrusion.owner
profile_reference = loft.profile_reference
path_reference = extrusion.profile_reference


def is_sweep(obj):return getattr(obj, VERSION, 0) == 1


def settings(feature):
    return {key: getattr(feature, PREFIX + key, default) for key, default in DEFAULTS.items()}


def path_references(links, role='path'):
    return [ref for key, ref in sorted(links.items(), key=lambda item:
            int(item[0].split(':')[1]) if item[0].startswith(role + ':') else -1)
            if key.startswith(role + ':')]


def set_path(links, refs, role='path'):
    for key in list(links):
        if key.startswith(role + ':'):del links[key]
    links.update({role + ':' + str(i): ref for i, ref in enumerate(refs)})


def references(feature):
    result = {'target': planes.flatten(feature.Target)[0]} if feature.Target else {}
    for role, prop in PATHS.items():set_path(result, planes.flatten(getattr(feature, prop)), role)
    return result


def store_links(feature, links):
    for role, prop in PATHS.items():setattr(feature, prop, planes.links(path_references(links, role)))


def consumed_inputs(refs, links):
    return refs + path_references(links) + path_references(links, 'auxiliary')


def section_shapes(definition, ref, output):
    try:shapes = loft.section_shapes(definition, ref, output)
    except ValueError as exc:raise ValueError(str(exc).replace('Loft', 'Sweep')) from exc
    if any(shape.ShapeType != 'Wire' for shape in shapes):
        raise ValueError('Sweep sections require curves, not vertex endpoints.')
    return shapes


def path_edges(definition, ref):
    shape = planes.shape(definition, ref)
    if shape.Faces or not shape.Edges:
        raise ValueError('Select path edges or a whole curve sketch, not faces or solids.')
    return shape.Edges


def path_wire(definition, refs, title='Sweep path'):
    if not refs:raise ValueError('Select the ' + title.lower() + '.')
    edges = []
    for ref in refs:
        for edge in path_edges(definition, ref):
            if any(edge.isSame(old) or edge.isEqual(old) for old in edges):
                raise ValueError(title + ' contains duplicate edges.')
            edges.append(edge)
    groups = Part.sortEdges(edges)
    if len(groups) != 1:raise ValueError(title + ' must be one connected, unbranched wire.')
    wire = Part.Wire(groups[0])
    # A connected branched graph may be returned as one sortEdges group by OCC.
    points = []
    for edge in edges:
        for vertex in (edge.firstVertex(), edge.lastVertex()):
            found = next((item for item in points if (item[0] - vertex.Point).Length < 1e-7), None)
            if found is None:points.append([vertex.Point, 1])
            else:found[1] += 1
    if any(count > 2 for _, count in points) or not wire.isValid() or wire.Length < 1e-9:
        raise ValueError(title + ' must be one valid, connected, unbranched wire.')
    return extrusion.kernel_snapshot(wire)


def validate(definition, refs, links, values, feature=None, *, stored=False):
    v = dict(DEFAULTS, **values)
    if (v['output'] not in ('Solid', 'Sheet') or v['operation'] not in extrusion.MODES
            or v['profile_mode'] not in ('Constant', 'Multisection')
            or v['orientation'] not in ORIENTATIONS or v['transition'] not in TRANSITIONS):
        raise ValueError('Unsupported Sweep option.')
    for axis in ('x', 'y', 'z'):
        key = 'binormal_' + axis
        v[key] = float(v[key])
        if not math.isfinite(v[key]):raise ValueError('Binormal direction values must be finite.')
    def canonical(items):
        if not stored:return planes.canonical(definition, items)
        if any(obj == definition or document.owned_path(definition, obj) is None for obj, _ in items):
            raise ValueError('Sweep references must belong to their component.')
        return items
    refs = [profile_reference(ref) for ref in canonical(refs)]
    if not refs:raise ValueError('Select a section profile.')
    if v['profile_mode'] == 'Constant' and len(refs) != 1:
        raise ValueError('Constant Sweep uses one section. Choose Multisection for multiple sections.')
    if v['profile_mode'] == 'Multisection' and len(refs) < 2:
        raise ValueError('Select at least two sections in path order.')
    if len(set(refs)) != len(refs):raise ValueError('Use each section once.')
    if feature is not None and (not is_sweep(feature) or owner(feature) != definition):
        raise ValueError('Edit a Sweep owned by this component.')
    for ref in refs:section_shapes(definition, ref, v['output'])
    links = {key: canonical([ref])[0] for key, ref in links.items()
             if key in LINKS or any(key.startswith(role + ':') for role in PATHS)}
    # Store the picked historical feature, never the Body whose Tip may become
    # this Sweep after an Add/Subtract. A Body link would introduce a cycle.
    links = {key: ref if key == 'target' else path_reference(ref) for key, ref in links.items()}
    path_wire(definition, path_references(links))
    if v['orientation'] == 'Auxiliary':path_wire(definition, path_references(links, 'auxiliary'), 'Auxiliary path')
    if v['orientation'] == 'Binormal' and App.Vector(v['binormal_x'], v['binormal_y'], v['binormal_z']).Length < 1e-9:
        raise ValueError('Binormal direction must be a nonzero vector.')
    if v['output'] == 'Sheet':v['operation'] = 'New Solid'
    if v['operation'] == 'New Solid':links.pop('target', None)
    else:
        target = links.get('target', (None, ''))[0]
        if target is None:raise ValueError('Select the target solid before selecting sections.')
        if target.TypeId == 'PartDesign::Body':target = target.Tip
        if feature and target == references(feature).get('target', (None, ''))[0]:
            if target.Shape.isNull() or not target.Shape.isValid() or len(target.Shape.Solids) != 1:
                raise ValueError('The saved target is no longer one valid solid.')
        else:modeling._target_body(definition, target)
        links['target'] = (target, '')
    document.require_predecessors(definition, feature, refs + list(links.values()))
    return refs, links, v


def evaluate(definition, refs, links, values, feature=None, *, stored=False):
    refs, links, v = validate(definition, refs, links, values, feature, stored=stored)
    sections = [section_shapes(definition, ref, v['output']) for ref in refs]
    count = len(sections[0])
    if any(len(section) != count for section in sections):
        raise ValueError('Sweep sections must have the same number of wires.')
    path = path_wire(definition, path_references(links))
    auxiliary = path_wire(definition, path_references(links, 'auxiliary'), 'Auxiliary path') if v['orientation'] == 'Auxiliary' else None
    from .section_twist import stations, twisted_sections
    twists = stations(v['twist'], path.Length)

    def pipe():
        api = Part.BRepOffsetAPI.MakePipeShell(path)
        if v['orientation'] == 'Fixed':api.setTrihedronMode(App.Vector(), App.Vector(0, 0, 1))
        elif v['orientation'] == 'Binormal':api.setBiNormalMode(App.Vector(v['binormal_x'], v['binormal_y'], v['binormal_z']))
        elif auxiliary is not None:api.setAuxiliarySpine(auxiliary, v['curvilinear'], 0)
        else:api.setFrenetMode(v['orientation'] == 'Frenet')
        api.setTransitionMode(TRANSITIONS.index(v['transition']))
        return api

    shapes = []
    for i in range(count):
        api = pipe()
        for section in sections:
            api.add(extrusion.kernel_snapshot(section[i]), False, False)
        if twists and any(angle for _, angle in twists):
            profiles = list(twisted_sections(api, path, twists))
            api = pipe()
            for wire in profiles:
                api.add(wire, False, False)
        api.build()
        if v['output'] == 'Solid' and not api.makeSolid():
            raise ValueError('Cannot cap this Sweep. Use closed sections or choose Sheet.')
        shapes.append(api.shape())
    tool = shapes[0]
    if v['output'] == 'Solid':
        for hole in shapes[1:]:tool = tool.cut(hole)
    elif count > 1:tool = Part.makeCompound(shapes)
    if (tool.isNull() or not tool.isValid() or not tool.Faces or tool.Area < 1e-9
            or (v['output'] == 'Solid' and (len(tool.Solids) != 1 or tool.Volume < 1e-9))
            or (v['output'] == 'Sheet' and tool.Solids)):
        raise ValueError('Cannot construct a valid ' + v['output'].lower() + ' Sweep. Check sections, path and intersections.')
    target = planes.shape(definition, links['target']) if 'target' in links else None
    inputs = refs + path_references(links) + (path_references(links, 'auxiliary') if auxiliary else [])
    namespace = 'PlusSweep1_' + '_'.join(str(obj.ID) for obj, _ in inputs)
    tool = extrusion.name_tool(tool, inputs, feature, target, namespace)
    try:
        result = tool if target is None else target.fuse(tool) if v['operation'] == 'Add' else target.cut(tool)
        if v['refine']:result = result.removeSplitter()
        if result.isNull() or not result.isValid() or (v['output'] == 'Solid' and len(result.Solids) != 1):
            raise ValueError('The operation must produce one valid solid. Check sweep and target contact.')
        if target is not None and abs(result.Volume - target.Volume) < max(1e-7, target.Volume * 1e-10):
            raise ValueError('The sweep must add or remove material from the target solid.')
    except Exception as exc:raise InvalidResult(str(exc), tool) from exc
    return result, tool, [edge for section in sections for wire in section for edge in wire.Edges]


class Sweep(extrusion.Extrude):
    @staticmethod
    def engine():return sys.modules[__name__]

    def __init__(self, obj):
        super().__init__(obj)
        for prop in PATHS.values():
            obj.addProperty('App::PropertyLinkSubListGlobal', prop, NAME)
            obj.setEditorMode(prop, 2)

    def evaluated(self, obj, definition):
        return evaluate(definition, planes.flatten(obj.ProfileReferences), references(obj), settings(obj), obj, stored=True)


class ViewSweep(extrusion.ViewExtrude):
    def getIcon(self):return ':/icons/PartDesign_AdditivePipe.svg'

    def doubleClicked(self, view):
        from . import sweep_task
        sweep_task.show(view.Object)
        return True


Feature = Sweep
ViewFeature = ViewSweep


def save(doc, refs, links, values, feature=None):
    return extrusion.save_feature(doc, refs, links, values, feature, sys.modules[__name__])
