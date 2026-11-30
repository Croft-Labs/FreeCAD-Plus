# SPDX-License-Identifier: LGPL-2.1-or-later
"""Projection operations own native external identities, not copied source shapes."""
import json
import uuid
import Sketcher
from . import document, planes, derived_geometry

PROPERTY='ProjectionDefinitions'
PREFIX='Projection:'


def records(sketch):
    return {key:json.loads(value) for key,value in getattr(sketch,PROPERTY,{}).items()}


def write(sketch,values):
    if PROPERTY not in sketch.PropertiesList:
        sketch.addProperty('App::PropertyMap',PROPERTY,'Projection','Saved external projection groups')
        sketch.setEditorMode(PROPERTY,2)
    setattr(sketch,PROPERTY,{key:json.dumps(value,sort_keys=True) for key,value in values.items()})


def identities(sketch):
    # Part.Point's Python geometry wrapper omits extensions. Read identities from
    # the native sketch instead of manufacturing a new facade ID for each point.
    return {tag:index for index,tag,ref in sketch.externalGeometryInfo()}


def members(sketch,record):
    """Include new outputs of a retained face/source without positional matching."""
    info=sketch.externalGeometryInfo()
    saved=set(record['members'])
    refs={ref for index,tag,ref in info if tag in saved and ref}
    return {tag for index,tag,ref in info if tag in saved or ref in refs}


def canonical(sketch,ref):
    owner=derived_geometry.owner(sketch)
    obj,sub=planes.canonical(owner,[ref])[0]
    history=document.history(owner.Document,owner)
    if obj==sketch or obj not in history or history.index(obj)>=history.index(sketch):
        raise ValueError('Choose geometry before this sketch in the edited component.')
    document.require_predecessors(owner,sketch,[(obj,sub)])
    if not sub and obj.TypeId not in ('App::Plane','App::Line','App::Point','PartDesign::Plane','PartDesign::Line','PartDesign::Point'):
        raise ValueError('Select a source edge, face or point.')
    return obj,sub


def sources(sketch,record):
    index=identities(sketch);result=[]
    for tag in sorted(members(sketch,record)):
        if tag not in index:continue
        obj,sub=sketch.externalSource(index[tag])
        if obj is not None and (obj,sub) not in result:result.append((obj,sub))
    return result


def guard(sketch,tags,*,release=False):
    if not tags:return
    index=identities(sketch);ids={index[t] for t in tags if t in index}
    if not release and any(g in ids for c in sketch.Constraints for g in (c.First,c.Second,c.Third)):
        raise ValueError('A projected curve is used by a constraint. Remove that dependency first.')
    # Persistent external references in pattern directions must not be orphaned.
    for value in getattr(sketch,'PatternDefinitions',{}).values():
        def uses(node):
            if isinstance(node,dict):return str(node.get('external_id','')) in tags or any(uses(v) for v in node.values())
            return isinstance(node,list) and any(uses(v) for v in node)
        if uses(json.loads(value)):raise ValueError('A pattern uses these projected curves. Edit its references first.')
    for obj in sketch.InList:
        for name in obj.PropertiesList:
            if 'LinkSub' not in obj.getTypeIdOfProperty(name):continue
            value=getattr(obj,name);links=[value] if isinstance(value,tuple) else value
            if any(isinstance(v,tuple) and len(v)==2 and v[0]==sketch and any(v[1]) for v in links or []):
                raise ValueError('A downstream feature references this sketch. Remove its element references before removing projection links.')


def remove_members(sketch,tags):
    while tags:
        index=identities(sketch);remaining=tags & index.keys()
        if not remaining:break
        sketch.delExternal(index[next(iter(remaining))])
        tags=tags & identities(sketch).keys()


def save(sketch,refs,group=None,defining=True):
    refs=list(dict.fromkeys(canonical(sketch,ref) for ref in refs))
    if not refs:raise ValueError('Select one or more source curves.')
    definitions=records(sketch);old=definitions.get(group)
    if group and not old:raise ValueError('The projection group no longer exists.')
    if old:defining=old.get('defining',defining)
    index=identities(sketch)
    keep=set()
    if old:
        for tag in members(sketch,old):
            if tag in index and sketch.externalSource(index[tag]) in refs:keep.add(tag)
    removed=members(sketch,old)-keep if old else set()
    guard(sketch,removed)
    retained=sources(sketch,dict(members=list(keep)))
    doc=sketch.Document;doc.openTransaction('Edit external projection' if old else 'External projection')
    try:
        remove_members(sketch,removed)
        saved_members=set(keep)
        for obj,sub in refs:
            if (obj,sub) in retained:continue
            if (obj,sub) in sources(sketch,dict(members=list(identities(sketch)))):
                raise ValueError('This source already has external geometry in the sketch. Edit its existing projection instead.')
            before=set(identities(sketch))
            sketch.addExternal(obj.Name,sub,defining,False)
            added=set(identities(sketch))-before
            if not added:raise ValueError('The source did not produce a projected curve or point.')
            saved_members.update(added)
        group=group or uuid.uuid4().hex
        numbers=[r.get('number',0) for r in definitions.values()]
        number=old.get('number',1) if old else max(numbers,default=0)+1
        definitions[group]=dict(version=1,number=number,label='External projection '+str(number),
                                members=sorted(saved_members,key=int),defining=defining,
                                visible=old.get('visible',True) if old else True)
        write(sketch,definitions)
        if sketch.solve()!=0:raise ValueError('The sketch could not solve this projection.')
        doc.recompute();doc.commitTransaction();return group
    except Exception:
        doc.abortTransaction();sketch.solve();raise


def delete_selection(sketch,names):
    """Called inside the native Delete transaction, just like pattern deletion."""
    groups={};other=[]
    for name in names:
        if name.startswith('PatternElements'+PREFIX):groups[name[len('PatternElements'+PREFIX):]]=True
        elif name.startswith('Pattern'+PREFIX):groups.setdefault(name[len('Pattern'+PREFIX):],False)
        else:other.append(name)
    if not groups:
        from .sketch_pattern_linked import delete_selection as delete_pattern
        return delete_pattern(sketch,names)
    # Preflight before mutating any group. Mixed relationship kinds are deliberately
    # handled separately so native geometry indices cannot silently change mid-delete.
    definitions=records(sketch)
    index=identities(sketch)
    owned={index[t] for key in groups if key in definitions for t in members(sketch,definitions[key]) if t in index}
    other=[name for name in other if not (name.startswith('ExternalEdge') and name[12:].isdigit()
           and -int(name[12:])-2 in owned)]
    if other:raise ValueError('Delete projection groups separately from other selected elements.')
    for key,remove in groups.items():
        if key not in definitions:raise ValueError('The projection no longer exists.')
        guard(sketch,members(sketch,definitions[key]),release=not remove)
    for key,remove in groups.items():
        tags=members(sketch,definitions[key]);index=identities(sketch)
        if remove:remove_members(sketch,tags)
        else:sketch.releaseExternal([index[t] for t in tags if t in index])
        definitions.pop(key)
    write(sketch,definitions)
    if sketch.solve()!=0:raise ValueError('The sketch could not solve after removing the projection.')
    sketch.Document.recompute();return True
