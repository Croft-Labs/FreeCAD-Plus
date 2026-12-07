# SPDX-License-Identifier: LGPL-2.1-or-later
"""Loft profile grouping and contour admission; native loft solvers stay in loft.py."""
import json
import Part
from . import planes

CURVES = 'LoftCurveReferences'
CURVE_KEY = 'curve:'


class ProfileError(ValueError):
    def __init__(self, index, message):
        self.index = index
        super().__init__(f'Profile {index + 1}: {message}')


def groups(refs, links, encoded):
    if not encoded:return None  # Preserve existing saved whole-profile recipes.
    try:
        sizes=json.loads(encoded)
        if not isinstance(sizes,list) or len(sizes)!=len(refs):raise ValueError()
        if any(type(n) is not int or n<1 for n in sizes):raise ValueError()
        expected={CURVE_KEY+str(i) for i in range(sum(sizes))}
        if {key for key in links if key.startswith(CURVE_KEY)}!=expected:raise ValueError()
    except (ValueError,TypeError):raise ValueError('Select curves for every profile; the saved profile groups must be complete.') from None
    result=[];start=0
    for size in sizes:
        result.append([links[CURVE_KEY+str(i)] for i in range(start,start+size)]);start+=size
    return result


def available(definition, source):
    """Return source edges; native LinkSub properties map their names on save."""
    obj,sub=source;shape=obj.Shape.getElement(sub) if sub else obj.Shape
    if (not obj.isDerivedFrom('Part::Feature') or obj.TypeId.startswith('Part::Datum')
            or obj.TypeId in ('PartDesign::Plane','PartDesign::Line','PartDesign::Point')):
        raise ValueError('Select a sketch, profile face, curves or a vertex endpoint.')
    if shape.Solids or (shape.Faces and shape.ShapeType!='Face'):
        raise ValueError('Select a section face or curves, not an entire solid or sheet.')
    if shape.ShapeType=='Face' and not isinstance(shape.Surface,Part.Plane):
        raise ValueError('Loft section faces must be planar.')
    if shape.ShapeType=='Vertex':return [source]
    if not shape.Edges:raise ValueError('This profile has no curves.')
    all_shape=obj.Shape;result=[]
    for index,edge in enumerate(all_shape.Edges,1):
        if any(edge.isSame(member) for member in shape.Edges):
            name='Edge'+str(index)
            result.append((obj,name))
    if not result:raise ValueError('The profile curves could not be resolved on their source.')
    return result


def contour(definition, source, selected):
    if not selected:raise ValueError('Select at least one curve.')
    available(definition,source)  # Validate source type independently of its unused curves.
    source_shape=source[0].Shape.getElement(source[1]) if source[1] else source[0].Shape
    shapes=[planes.shape(definition,ref) for ref in selected]
    if source_shape.ShapeType=='Vertex' and len(shapes)==1 and selected[0]==source:
        return shapes[0]  # Native point endpoints remain supported.
    edges=[];members=[]
    for (obj,sub),shape in zip(selected,shapes):
        if obj!=source[0] or shape.ShapeType!='Edge':raise ValueError('Select curves from this profile source.')
        member=obj.Shape.getElement(sub)
        if not any(member.isSame(edge) for edge in source_shape.Edges):raise ValueError('A selected curve is no longer in this profile.')
        if any(member.isSame(edge) for edge in members):raise ValueError('A curve may only occur once in a profile.')
        members.append(member)
        edges.append(shape)
    nodes=[];degree=[]
    for edge in edges:
        if not edge.Vertexes:raise ValueError('A selected curve has no endpoints.')
        for vertex in (edge.Vertexes[0],edge.Vertexes[-1]):
            index=next((i for i,p in enumerate(nodes) if (p-vertex.Point).Length<=1e-7),None)
            if index is None:nodes.append(vertex.Point);degree.append(1)
            else:degree[index]+=1
    if any(n>2 for n in degree):raise ValueError('Selected curves branch. Select one non-branching contour.')
    chains=Part.sortEdges(edges)
    if len(chains)!=1:raise ValueError('Selected curves are disconnected. Select one connected contour.')
    wire=Part.Wire(chains[0])
    if not wire.isValid():raise ValueError('Selected curves do not form a valid contour.')
    return wire


def stored_links(feature):
    return {CURVE_KEY+str(i):ref for i,ref in enumerate(planes.flatten(getattr(feature,CURVES,[])))}


def store_links(feature, links):
    if CURVES not in feature.PropertiesList:
        feature.addProperty('App::PropertyLinkSubListGlobal',CURVES,'Loft');feature.setEditorMode(CURVES,2)
    if 'Loft_profile_sizes' not in feature.PropertiesList:
        feature.addProperty('App::PropertyString','Loft_profile_sizes','Loft');feature.setEditorMode('Loft_profile_sizes',2)
    refs=[links[key] for key in sorted((key for key in links if key.startswith(CURVE_KEY)),key=lambda key:int(key[len(CURVE_KEY):]))]
    setattr(feature,CURVES,planes.links(refs))
