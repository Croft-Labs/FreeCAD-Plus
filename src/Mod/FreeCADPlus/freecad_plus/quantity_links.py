# SPDX-License-Identifier: LGPL-2.1-or-later
"""Explicit quantity references: native expressions and recipe input properties."""
import json
import math
import FreeCAD as App

PREFIX='@reference:'


def quantity(obj,prop):
    if obj.isDerivedFrom('Sketcher::SketchObject') and prop.startswith('Constraints.'):
        from .reference_dimensions import constraint_index
        index=constraint_index(obj,prop)
        if index is None:raise ValueError('The measured reference dimension no longer exists.')
        return obj.getDatum(index)
    if prop.endswith('.Base.x') or prop.endswith('.Base.y') or prop.endswith('.Base.z'):
        value=obj.evalExpression(prop)
        return App.Units.Quantity(value.Value if isinstance(value,App.Units.Quantity) else value,App.Units.Length)
    if prop.endswith('.Rotation.Angle'):
        # Native expression paths expose angles in degrees (Python Rotation.Angle is radians).
        value=obj.evalExpression(prop)
        return App.Units.Quantity(value.Value if isinstance(value,App.Units.Quantity) else value,App.Units.Angle)
    parts=prop.split('.');value=getattr(obj,parts[0])
    for part in parts[1:]:value=getattr(value,part)
    if len(parts)==2 and parts[0] in ('Position','Result') and parts[1] in ('x','y','z'):
        value=App.Units.Quantity(value,App.Units.Length)
    return value


def reference(obj,prop):
    if prop in ('X','Y','Z') and prop not in obj.PropertiesList:
        prop=('Position' if 'Position' in obj.PropertiesList else 'Result')+'.'+prop.lower()
    value=quantity(obj,prop)
    if not isinstance(value,App.Units.Quantity):raise ValueError('Choose a dimensioned variable or measurement result.')
    return dict(document=str(obj.Document.Uid),object=obj.Name,property=prop)


def resolve(ref,doc=None,consumer=None):
    if doc is None:
        from .document import reference_document
        doc=reference_document(ref['document'],App.ActiveDocument)
    if doc is None or str(doc.Uid)!=ref['document']:raise ValueError('The reference document is not available.')
    if 'expression' in ref:
        from . import variables
        context=consumer or doc.getObject(ref.get('context',''))
        if context is None:raise ValueError('The expression context is no longer available.')
        for token in variables.TOKENS.findall(ref['expression']):
            source=doc.getObject(token.split('.')[0]) if '.' in token else None
            if source and consumer and source!=consumer and source in consumer.InListRecursive:
                raise ValueError('This expression would create a circular dependency.')
        return context,None,variables.as_quantity(context.evalExpression(ref['expression']))
    obj=doc.getObject(ref['object']);prop=ref['property']
    if obj is None or prop.split('.')[0] not in obj.PropertiesList:raise ValueError('The selected variable or measurement no longer exists.')
    from .reference_dimensions import is_reference
    if consumer is not None and (obj==consumer or obj in consumer.InListRecursive) and not (obj==consumer and is_reference(obj,prop)):
        raise ValueError('This reference would create a circular dependency.')
    if 'Invalid' in obj.State:raise ValueError('The selected source has an invalid result.')
    if obj.isDerivedFrom('Measure::MeasureBase'):
        from .measurements import results
        results(obj)
    value=quantity(obj,prop)
    if not isinstance(value,App.Units.Quantity) or not math.isfinite(value.Value):raise ValueError('Select a valid dimensioned value.')
    return obj,prop,value


def export(fields):
    result={}
    for key,field in fields.items():
        controller=getattr(field,'_formula_controller',None)
        if controller:controller.prepare()
        ref=getattr(field,'_quantity_reference',None)
        if ref:result[PREFIX+key]=json.dumps(ref,sort_keys=True)
        pending=getattr(field,'_pending_measurement',None)
        if pending:result['@measurement:'+key]=json.dumps(pending,sort_keys=True)
        pending_variables=getattr(field,'_pending_variables',None)
        if pending_variables:result['@variables:'+key]=json.dumps(pending_variables,sort_keys=True)
    return result


def restore(fields,metadata):
    for key,field in fields.items():
        raw=metadata.get(PREFIX+key)
        pending=metadata.get('@measurement:'+key)
        field._pending_measurement=json.loads(pending) if pending else None
        field._pending_variables=json.loads(metadata['@variables:'+key]) if metadata.get('@variables:'+key) else None
        field._quantity_reference=json.loads(raw) if raw else None
        if raw:
            from .variables import reference_name
            field.setToolTip('Linked to '+reference_name(field._quantity_reference))
        controller=getattr(field,'_formula_controller',None)
        if controller:controller.reload()


def apply(feature,metadata,paths=None,preserve_other=False):
    """Bind native properties directly; recipe paths get typed native inputs.

    paths maps field keys to list paths in the recipe. FreeCAD owns dependency
    ordering, expression evaluation, Undo and persistence for these inputs.
    """
    materialize(feature,metadata)
    desired={key[len(PREFIX):]:json.loads(value) for key,value in metadata.items() if key.startswith(PREFIX)}
    old=json.loads(getattr(feature,'QuantityReferenceBindings','{}'))
    covered=set(metadata)|set(desired)
    new={key:entry for key,entry in old.items() if (paths is None and key not in covered) or (preserve_other and key not in paths)}
    for key,ref in desired.items():
        obj,prop,value=resolve(ref,feature.Document,feature)
        target=key if paths is None else old.get(key,{}).get('target')
        if paths is None and key.split('.')[0].split('[')[0] not in feature.PropertiesList:raise ValueError('This dimension does not support a saved reference: '+key)
        if paths is not None:
            if key not in paths:raise ValueError('This recipe cannot bind dimension '+key)
            if not target:
                i=0
                while 'PlusQuantity'+str(i) in feature.PropertiesList:i+=1
                target='PlusQuantity'+str(i)
                typ=next((kind for kind,unit in (('Length','mm'),('Angle','deg'),('Area','mm^2'),('Volume','mm^3')) if App.Units.Quantity('1 '+unit).Unit==value.Unit),None)
                if typ is None:raise ValueError('This dimension type cannot be linked.')
                feature.addProperty('App::Property'+typ,target,'Dimension references')
                setattr(feature,target,value);feature.setEditorMode(target,2)
        new[key]=dict(target=target,reference=ref,path=paths.get(key) if paths is not None else None)
        if paths is not None and feature.isDerivedFrom('Sketcher::SketchObject') and 'PatternDefinitions' in feature.PropertiesList:
            # Register recipe ownership before native expression validation.
            # The caller owns the surrounding transaction and rollback.
            if 'QuantityReferenceBindings' not in feature.PropertiesList:
                feature.addProperty('App::PropertyString','QuantityReferenceBindings','Dimension references');feature.setEditorMode('QuantityReferenceBindings',2)
            feature.QuantityReferenceBindings=json.dumps(new,sort_keys=True)
        feature.setExpression(target,ref.get('expression') or obj.Name+'.'+prop)
        if 'expression' in ref:
            ref['saved_expression']=dict(feature.ExpressionEngine).get(target,'')
            metadata[PREFIX+key]=json.dumps(ref,sort_keys=True)
        new[key]=dict(target=target,reference=ref,path=paths.get(key) if paths is not None else None)
    for key,entry in old.items():
        if key not in new:
            feature.setExpression(entry['target'],None)
            if entry['path'] is not None:feature.removeProperty(entry['target'])
    if desired or old:
        if 'QuantityReferenceBindings' not in feature.PropertiesList:
            feature.addProperty('App::PropertyString','QuantityReferenceBindings','Dimension references');feature.setEditorMode('QuantityReferenceBindings',2)
        feature.QuantityReferenceBindings=json.dumps(new,sort_keys=True)


def materialize(feature,metadata):
    """Save pending popup measurements in the owning operation's transaction."""
    from . import measurements,document
    from . import variables
    for key,raw in list(metadata.items()):
        if not key.startswith(variables.PENDING):continue
        payload=json.loads(raw)
        if variables.rows(feature.Document)!=payload['rows']:
            variables.Draft(feature.Document,payload=payload).apply(feature)
        del metadata[key]
    for key,raw in list(metadata.items()):
        if not key.startswith('@measurement:'):continue
        pending=json.loads(raw);doc=feature.Document
        root=next((o for o in doc.Objects if 'PlusFormat' in o.PropertiesList),None)
        owner=next((o for o in root.Definitions if document.owned_path(o,feature) is not None),None) if root else None
        refs=[]
        for ref in pending['refs']:
            if ref['document']!=str(doc.Uid):raise ValueError('Save the measurement in the same document as the dimension.')
            obj=doc.getObject(ref['object'])
            if obj is None:raise ValueError('A measurement source was deleted.')
            if obj==feature or obj in feature.InListRecursive:raise ValueError('This measurement would create a circular dependency.')
            refs.append((obj,ref['sub']))
        mode=measurements.choose_mode(refs,pending['mode'])
        if owner:document.require_predecessors(owner,feature,refs)
        obj=measurements.new(doc,mode)
        if owner:owner.addObject(obj);root.PlusSchema=max(root.PlusSchema,10)
        if 'PlusMeasurementMode' not in obj.PropertiesList:obj.addProperty('App::PropertyString','PlusMeasurementMode','Measurement')
        obj.PlusMeasurementMode=mode
        if 'DisplayUnit' not in obj.PropertiesList:obj.addProperty('App::PropertyString','DisplayUnit','Measurement')
        points=[App.Vector(*p) for p in pending.get('points',[])] or None
        obj.DisplayUnit=pending['unit'];measurements.configure(obj,refs,mode,points);obj.Label=pending['name'] or mode
        if 'ShowDelta' in obj.ViewObject.PropertiesList:obj.ViewObject.ShowDelta=pending['delta']
        doc.recompute();measurements.results(obj)
        if pending['link']:metadata[PREFIX+key[len('@measurement:'):]]=json.dumps(reference(obj,pending['result']))
        del metadata[key]


def recipe(feature,values,measured=None):
    from . import reference_dimensions
    inputs=reference_dimensions.pattern_inputs(feature) if feature.isDerivedFrom('Sketcher::SketchObject') else {}
    for entry in json.loads(getattr(feature,'QuantityReferenceBindings','{}')).values():
        path=entry['path']
        if path is None:continue
        parent=values
        try:
            for key in path[:-1]:parent=parent[key]
        except (KeyError,IndexError):continue
        resolve(entry['reference'],feature.Document,feature)
        text=inputs.get(entry['target'],('', ''))[1]
        if text and reference_dimensions.expression_refs(feature,text):
            value=reference_dimensions.evaluate(feature,text,measured or {})
            if value.Unit!=getattr(feature,entry['target']).Unit:raise ValueError('Use compatible units for the pattern dimension.')
            parent[path[-1]]=value.Value
        else:parent[path[-1]]=getattr(feature,entry['target']).Value
    return values


class ImageReferences:
    busy=False
    def slotChangedObject(self,obj,prop):
        if self.busy or not getattr(obj,'QuantityReferenceBindings','') or 'ImageSettings' not in obj.PropertiesList:return
        if prop!='QuantityReferenceBindings' and not prop.startswith('PlusQuantity'):return
        from . import reference_image
        try:
            self.busy=True;state=recipe(obj,json.loads(obj.ImageSettings))
            width=state.get('width',obj.XSize.Value);height=state.get('height',obj.YSize.Value)
            if 'calibration_scale' in state:
                width,height=[state['calibration_distance']*scale for scale in state['calibration_scale']]
            obj.XSize=width;obj.YSize=height
            local=reference_image.local_placement(width,height,state,obj.MapMode!='Deactivated')
            obj.AttachmentOffset=local
            if obj.MapMode=='Deactivated':obj.Placement=local
            else:obj.positionBySupport()
        finally:self.busy=False


_observer=None
def install():
    global _observer
    if _observer is None:_observer=ImageReferences();App.addDocumentObserver(_observer)
