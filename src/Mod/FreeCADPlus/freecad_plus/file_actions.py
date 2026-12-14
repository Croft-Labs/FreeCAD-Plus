# SPDX-License-Identifier: LGPL-2.1-or-later
"""Explicit Parts file operations; preserve sources and existing placements."""
import os
import tempfile
from pathlib import Path
import FreeCAD as App
from . import document, external, file_contract, hierarchy, naming, split_storage


def unique_labels(host, definitions):
    used=naming.reserved(host); labels=[]
    for part in definitions:
        base=part.Label if hasattr(part,'Label') else str(part)
        name=base; suffix=2
        while naming.key(name) in used:
            name=f'{base} ({suffix})';suffix+=1
        used.add(naming.key(name));labels.append(name)
    return labels


def create_linked_file(host, filename, *, owner=None):
    """Publish a new file exclusively. Split hosts need an explicit placement owner."""
    external._saved(host)
    parent = document.validate(host)
    split = parent.PlusSchema == file_contract.SPLIT_SCHEMA
    if split and owner not in parent.Definitions:
        raise ValueError("Choose the assembly definition for the new part")
    if not split and owner is not None:
        raise ValueError("A placement owner requires a split assembly")
    return _create_file(filename, host, owner, split)


def create_part(filename):
    """Create a saved schema 11 part without adding it to any assembly or collection."""
    return _create_file(filename, None, None, True)


def _create_file(filename, host, owner, split):
    if (host and host.HasPendingTransaction) or App.getActiveTransaction():
        raise ValueError('Finish the current operation first')
    requested=Path(filename).expanduser()
    if requested.is_symlink():
        raise ValueError('Choose a new filename; existing links are not replaced')
    path=requested.resolve()
    if path.suffix.lower()!='.cadprt':raise ValueError('Choose a .cadprt filename')
    if path.exists():raise ValueError('Choose a new filename; existing files are not replaced')
    if split:
        document.check_open_paths([path])
    if not path.parent.is_dir():raise ValueError('Choose an existing folder')
    previous=App.ActiveDocument;source=None;published=False
    try:
        with tempfile.TemporaryDirectory(prefix='.new-part-',dir=path.parent) as temporary:
            staged=Path(temporary)/path.name
            source=App.newDocument('NewPartFile',path.stem,hidden=True);source.UndoMode=1
            with document.transaction(source,'Create part file'):
                root=document.create_file_root(source, split=split)
                label=unique_labels(host,[path.stem])[0] if host else path.stem
                part=hierarchy._create_definition(root,label)
                if split and part.Label != label:
                    raise ValueError("The native document could not retain the requested part name")
                hierarchy._place_instance(root,part)
                if split:
                    split_storage.initialize(root,part)
            document.save_document(source,staged)
            created = staged.stat()
            if os.name=='nt':os.rename(staged,path)
            else:os.link(staged,path)
            published=True;source.FileName=str(path)
            if owner is not None:
                hierarchy.add_child(owner,part)
            elif host is not None:
                external.import_file(host,source)
        return source
    except Exception:
        if source is not None and not source.InList:
            App.closeDocument(source.Name)
            if published and path.is_file() and not path.is_symlink():
                current = path.stat()
                if (os.path.samestat(created, current) and created.st_size == current.st_size
                        and created.st_mtime_ns == current.st_mtime_ns):
                    path.unlink()
        raise
    finally:
        if previous and previous.Name in App.listDocuments():App.setActiveDocument(previous.Name)


def collect(definitions):
    """Follow native dependencies as well as nested component links."""
    selected=tuple(dict.fromkeys(definitions))
    if not selected:raise ValueError('This file has no parts to copy')
    pending=list(selected);found=[];seen=set();catalogs={}
    while pending:
        part=pending.pop(0)
        if part in seen:continue
        doc=part.Document
        if doc.HasPendingTransaction:raise ValueError('Finish source operations before copying')
        catalogs.setdefault(doc,tuple(document.validate(doc).Definitions))
        if part not in catalogs[doc]:raise ValueError('Choose component definitions')
        seen.add(part);found.append(part)
        for obj in (part,*part.OutListRecursive):
            source=obj.Document
            catalogs.setdefault(source,tuple(document.validate(source).Definitions))
            for owner in catalogs[source]:
                if owner not in seen and (obj==owner or document.owned_path(owner,obj) is not None):
                    pending.append(owner)
    return selected,found


def dependencies(definitions):
    selected,all_parts=collect(definitions)
    primary={part.Document for part in selected}
    return sorted({part.Document.FileName or part.Document.Label for part in all_parts if part.Document not in primary})


def _copy_material(source,target):
    if not App.GuiUp:return
    from . import appearance
    try:
        prop=appearance.material_property(target);values=appearance.materials(source)
        setattr(target.ViewObject,prop,values if prop=='ShapeAppearance' else values[0])
        for name in ('LineColor','PointColor','DisplayMode'):
            if name in source.ViewObject.PropertiesList and name in target.ViewObject.PropertiesList:
                setattr(target.ViewObject,name,getattr(source.ViewObject,name))
    except (AttributeError,ValueError,RuntimeError):
        pass


def _bake(source, destination, label):
    from . import appearance
    result=destination.addObject('App::Part','Component');result.Label=label
    def visit(part, transform, ancestry=()):
        if part in ancestry:raise ValueError('Circular component nesting')
        for obj in appearance.results(part):
            # Shapes carry the feature placement; replace it with the full owned
            # route so Body placement is included exactly once.
            route=document.owned_path(part,obj)
            sub=''.join(o.Name+'.' for o in route)
            local=App.Placement(part.getSubObject(sub,3))
            if obj.isDerivedFrom('Mesh::Feature'):
                target=destination.addObject('Mesh::Feature','Mesh');target.Mesh=obj.Mesh.copy()
            else:
                target=destination.addObject('Part::Feature','Shape');target.Shape=obj.Shape.copy()
            target.Placement=transform.multiply(local);target.Label=obj.Label
            result.addObject(target);_copy_material(obj,target)
        for link in part.Group:
            if link.TypeId=='App::Link':
                # Native subobject transform includes LinkTransform and source placement.
                frame=App.Placement(part.getSubObject(link.Name+'.',3))
                visit(link.LinkedObject,transform.multiply(frame),(*ancestry,part))
    visit(source,App.Placement())
    if App.GuiUp:result.Visibility=False
    return result


def copy_parts(host, definitions, *, bake=False, name=None):
    root=document.validate(host)
    if root.PlusSchema == file_contract.SPLIT_SCHEMA:
        raise ValueError("Use a separate part file for an independent copy")
    selected,all_parts=collect(definitions)
    originals=selected if bake else all_parts
    labels=unique_labels(host,originals)
    if name is not None:
        if len(selected)!=1 or bake:raise ValueError('Choose one editable part to copy')
        name=name.strip()
        if not name:raise ValueError('Enter a part name.')
        labels[0]=unique_labels(host,[name])[0]
        used=naming.reserved(host)|{naming.key(labels[0])}
        for i,part in enumerate(originals[1:],1):
            label=part.Label;suffix=2
            while naming.key(label) in used:label=f'{part.Label} ({suffix})';suffix+=1
            used.add(naming.key(label));labels[i]=label
    before=set(host.Objects)
    with document.transaction(host,'Copy part' if name is not None else 'Import independent parts'):
        if bake:
            copies=[_bake(part,host,label) for part,label in zip(originals,labels)]
        else:
            # Include every dependency explicitly to obtain a native source/copy map.
            graph=list(dict.fromkeys([*all_parts,*(obj for part in all_parts for obj in part.OutListRecursive)]))
            cloned=host.copyObject(graph,True)
            if len(cloned)!=len(graph):raise ValueError('Incomplete native dependency copy')
            copies=cloned[:len(all_parts)]
            from .part_copy import remap_metadata
            remap_metadata(dict(zip(graph,cloned)),host)
            for copied,label in zip(copies,labels):
                copied.Label=label
                if App.GuiUp:copied.Visibility=False
        created=set(host.Objects)-before
        if any(target not in created for obj in created for target in obj.OutList):
            raise ValueError('Copy retained an external dependency; no parts were imported')
        from . import part_identity
        for copied, label in zip(copies, labels):
            part_identity.initialize(copied, independent=True)
            part_identity.set_name(copied, name if name and copied == copies[0] else label)
        root.Definitions=[*root.Definitions,*copies]
        # Copying content into a multi-part archive must not switch its layout.
        root.PlusSchema=max(root.PlusSchema,*(min(document.SCHEMA,document.validate(p.Document).PlusSchema)
                                              for p in selected))
        host.recompute()
        invalid=[obj for obj in created if 'Invalid' in obj.State]
        if invalid:
            obj=invalid[0]
            detail=getattr(obj,'GeometryError','') or getattr(obj,'BooleanError','') or obj.getStatusString()
            raise ValueError('The copied feature '+obj.Label+' could not recompute: '+detail)
        if not bake:
            # Native recompute can initialize Body material from its Tip. Restore
            # authored materials afterward, containers before individual features.
            pairs=sorted(zip(graph,cloned),key=lambda pair:pair[0].TypeId!='PartDesign::Body')
            for source,target in pairs:_copy_material(source,target)
    return tuple(copies)
