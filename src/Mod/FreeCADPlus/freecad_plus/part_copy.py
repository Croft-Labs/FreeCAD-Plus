# SPDX-License-Identifier: LGPL-2.1-or-later
"""Independent part copies and remapping of Plus presentation identities."""
import json
import re
import uuid
import FreeCAD as App
from . import document, external, file_actions, naming, variables


def default_name(host, source):
    from .part_identity import name
    return file_actions.unique_labels(host,[name(source)+' copy'])[0]


def copy(host, source, name):
    if App.getActiveTransaction() or host.HasPendingTransaction:
        raise ValueError('Finish the current operation first')
    if source not in external.available_definitions(document.validate(host)):
        raise ValueError('Choose an available part from the Parts tab')
    return file_actions.copy_parts(host,[source],name=name)[0]


def remap_metadata(mapping, host):
    """Native copy owns geometry and expressions; rebase non-native saved references."""
    by_ref={(old.Document.Name,old.Name):new for old,new in mapping.items()}
    ids={};used={r['name'] for r in variables.rows(host) if host.getObject(r['object']) not in mapping.values()}
    for old,new in mapping.items():
        if old.TypeId!='App::VarSet':continue
        registry=variables.metadata(old)
        for row in (r for r in variables.rows(old.Document) if r['object']==old.Name):
            prop=row['property'];info=dict(registry.get(prop,{}));base=row['name'];name=base;suffix=1
            while name in used:name=base+'_copy'+(str(suffix) if suffix>1 else '');suffix+=1
            used.add(name);key=str(uuid.uuid4());ids[(old.Document.Name,row['id'])]=key
            info.update(id=key,name=name)
            info['text']=dict(new.ExpressionEngine).get(prop) or info.get('text',row['value'])
            registry[prop]=info
        if variables.META not in new.PropertiesList:
            new.addProperty('App::PropertyString',variables.META,'Variables');new.setEditorMode(variables.META,2)
        setattr(new,variables.META,json.dumps(registry,sort_keys=True))

    def expression(text, source):
        # Native bindings below supply the authoritative copied expression. This
        # handles saved nested pattern references and their presentation text.
        names={old.Name:new.Name for old,new in mapping.items() if old.Document==source}
        labels={old.Label:new.Name for old,new in mapping.items() if old.Document==source}
        return re.sub(r'<<([^>]+)>>(?=\.)|\b([A-Za-z_][A-Za-z_0-9]*)(?=\.)',
                      lambda m: labels.get(m[1],m[0]) if m[1] else names.get(m[2],m[0]),text)

    def reference(ref):
        uid=ref['document'];result=dict(ref)
        source=document.reference_document(uid,source_document)
        if source is None:raise ValueError('The copied reference document is no longer available')
        for key in ('object','context'):
            if key in ref:
                obj=by_ref.get((source.Name,ref[key]))
                if obj is None:raise ValueError('A saved dimension reference could not be copied independently')
                result[key]=obj.Name
        result['document']=str(host.Uid)
        if 'variable' in ref:
            key=(source.Name,ref['variable'])
            if key not in ids:raise ValueError('A variable identity could not be copied independently')
            result['variable']=ids[key]
        for key in ('expression','entered','saved_expression'):
            if key in ref:result[key]=expression(ref[key],source)
        return result

    def nested(value):
        if isinstance(value,dict):
            if 'document' in value and any(k in value for k in ('object','context','expression')):return reference(value)
            return {k:nested(v) for k,v in value.items()}
        if isinstance(value,list):return [nested(v) for v in value]
        if isinstance(value,str) and value.startswith('{'):
            try:return json.dumps(nested(json.loads(value)),sort_keys=True)
            except json.JSONDecodeError:return value
        return value

    groups={}
    for old,new in mapping.items():
        source_document=old.Document
        from . import feature_visibility
        feature_visibility.remap(old, new, mapping)
        for prop in ('TransformSteps','TrimSettings','MeshSettings','ImageSettings','Configuration'):
            if prop in new.PropertiesList and new.getTypeIdOfProperty(prop)=='App::PropertyString':
                raw=getattr(new,prop)
                if raw and raw[0] in '[{':setattr(new,prop,json.dumps(nested(json.loads(raw)),sort_keys=True))
        if 'TransformGroup' in new.PropertiesList:
            key=(old.Document.Name,old.TransformGroup)
            new.TransformGroup=groups.setdefault(key,str(uuid.uuid4()))
        if 'QuantityReferenceBindings' in new.PropertiesList:
            bindings=nested(json.loads(new.QuantityReferenceBindings or '{}'))
            for entry in bindings.values():
                ref=entry['reference'];expr=dict(new.ExpressionEngine).get(entry['target'])
                if 'expression' in ref and expr:ref.update(expression=expr,entered=expr,saved_expression=expr)
            new.QuantityReferenceBindings=json.dumps(bindings,sort_keys=True)
        if 'QuantityPresentationUnits' in new.PropertiesList:
            units=nested(dict(new.QuantityPresentationUnits))
            for key,raw in list(units.items()):
                if key.startswith('@variables:') or key.startswith('@measurement:'):
                    raise ValueError('Finish pending dimension edits before copying this part')
                if key.startswith('@reference:'):
                    ref=json.loads(raw);expr=dict(new.ExpressionEngine).get(key[len('@reference:'):])
                    if 'expression' in ref and expr:ref.update(expression=expr,entered=expr,saved_expression=expr)
                    units[key]=json.dumps(ref,sort_keys=True)
            new.QuantityPresentationUnits=units
        if 'PatternDefinitions' in new.PropertiesList:new.PatternDefinitions=nested(dict(new.PatternDefinitions))
        if 'BooleanVisibility' in new.PropertiesList:
            states={}
            for name,state in json.loads(old.BooleanVisibility or '{}').items():
                obj=by_ref.get((old.Document.Name,name))
                if obj is not None:states[obj.Name]=[obj.ID,*state[1:]]
            new.BooleanVisibility=json.dumps(states)


def show(panel, row):
    from .file_actions_ui import host_context
    from .panel import identity, _ROLE
    host=host_context(panel);binding=panel._binding
    if row.kind!='model':raise ValueError('Choose one part from the Parts tab')
    _,source=panel._checked(row)
    expected=identity(source)
    def guard():
        if host_context(panel)!=host or panel._current()!=binding:
            raise ValueError('The active file changed; reopen Copy part')
        _,current=panel._checked(row)
        if identity(current)!=expected or current not in external.available_definitions(document.validate(host)):
            raise ValueError('The selected part changed; reopen Copy part')
    guard()
    from .part_copy_ui import CopyPartDialog
    dialog=CopyPartDialog(host,source,guard,panel)
    try:
        if not dialog.exec():return None
        copied=dialog.copied
    finally:dialog.deleteLater()
    panel.refresh();panel.tabs.setCurrentIndex(0)
    tree=panel.trees[0]
    for item in panel._maps[0].values():
        candidate=item.data(0,_ROLE)
        if candidate.kind=='model' and candidate.ref==identity(copied):
            tree.setCurrentItem(item);tree.scrollToItem(item);break
    return copied
