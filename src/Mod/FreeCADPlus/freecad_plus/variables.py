# SPDX-License-Identifier: LGPL-2.1-or-later
"""Variable identities and deferred edits over native VarSet properties/expressions."""
import copy
import json
import math
import re
import uuid
import FreeCAD as App

META='PlusVariableRegistry'
PENDING='@variables:'
# Preserve strings/quoted object labels; only whole identifier paths are translated.
TOKENS=re.compile(r'<<.*?>>|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[A-Za-z_][A-Za-z_0-9]*(?:\.[A-Za-z_][A-Za-z_0-9]*)*')
NAME=re.compile(r'[A-Za-z_][A-Za-z_0-9]*\Z')
LOCAL_DIMENSION_ID=re.compile(r'[A-Za-z][0-9]+\Z')
# A presentation unit may contain unit products/powers, never scalar arithmetic.
_UNIT=r'''[A-Za-zµ°'"][A-Za-z0-9µ°'"]*(?:\s*\^\s*[+-]?\d+)?'''
LITERAL=re.compile(r'\s*[+-]?(?:\d+(?:[.,]\d*)?|[.,]\d+)(?:[eE][+-]?\d+)?\s*('
                   +_UNIT+r'(?:\s*(?:[*/]|\s)\s*'+_UNIT+r')*)\s*\Z')


def metadata(obj):return json.loads(getattr(obj,META,'{}'))


def identity(obj,prop):
    return metadata(obj).get(prop,{}).get('id') or str(uuid.uuid5(uuid.NAMESPACE_URL,str(obj.Document.Uid)+'/'+obj.Name+'/'+prop))


def as_quantity(value):
    q=value if isinstance(value,App.Units.Quantity) else App.Units.Quantity(value)
    if not math.isfinite(q.Value):raise ValueError('Enter a finite variable value.')
    return q


def literal(q,unit=None):
    q=as_quantity(q)
    if q.Unit==App.Units.Unit():return format(q.Value,'.17g')
    if not unit:
        unit='*'.join(symbol+(('^'+str(power)) if power!=1 else '') for symbol,power in zip(('mm','kg','s','A','K','mol','cd','deg'),q.Unit.Signature) if power)
    return format(q.Value/App.Units.Quantity('1 '+unit).Value,'.15g')+' '+unit


def rows(doc):
    result=[]
    for obj in doc.Objects:
        if obj.isDerivedFrom('Sketcher::SketchObject'):
            from .reference_dimensions import rows as measured_rows
            offset=len(result)
            result.extend(dict(row,order=offset+i) for i,row in enumerate(measured_rows(obj)))
        if obj.TypeId!='App::VarSet':continue
        registry=metadata(obj);expressions=dict(obj.ExpressionEngine)
        for prop in obj.PropertiesList:
            if prop in ('Label','Label2','ExpressionEngine',META):continue
            value=getattr(obj,prop)
            if not isinstance(value,(App.Units.Quantity,float,int)) or isinstance(value,bool):continue
            info=registry.get(prop,{})
            q=as_quantity(value)
            text=expressions.get(prop) or info.get('text')
            if not text or not expressions.get(prop) and info.get('value')!=q.Value:text=literal(q,info.get('unit'))
            result.append(dict(id=identity(obj,prop),object=obj.Name,property=prop,name=info.get('name',prop),order=info.get('order',len(result)),
                               value=text,notes=info.get('notes',obj.getDocumentationOfProperty(prop) or ''),unit=info.get('unit','')))
    result.sort(key=lambda row:row['order'])
    for row in result:row.pop('order')
    mapping={r['object']+'.'+r['property']:r['name'] for r in result}
    for row in result:
        local={r['property']:r['name'] for r in result if r['object']==row['object']}
        row['value']=translate(row['value'],{**mapping,**local})
    return result


def translate(text,mapping):
    return TOKENS.sub(lambda m:mapping.get(m[0],m[0]) if not (m.start() and text[m.start()-1] in '.#') else m[0],text)


def canonical_rows(text,records):
    return translate(text,{r['name']:r['object']+'.'+r['property'] for r in records})


def renamed(before,after):
    names={r['id']:r['name'] for r in after}
    return {r['name']:names[r['id']] for r in before if r['id'] in names and r['name']!=names[r['id']]}


def check_name(name):
    if not NAME.fullmatch(name):raise ValueError('Use a variable name starting with a letter or underscore, followed by letters, numbers or underscores.')
    if LOCAL_DIMENSION_ID.fullmatch(name):raise ValueError('Names consisting of one letter followed by digits are reserved for local dimension IDs. Use a descriptive shared variable name, such as WingChord.')
    if len(name)<3:raise ValueError('Variable names must be at least 3 characters long.')
    # Use the expression parser: the legacy quantity parser is not safe for
    # arbitrary identifiers that happen to begin with a unit abbreviation.
    try:unit=as_quantity(App.DocumentObject.evalExpression('1 '+name)).Unit
    except Exception:unit=None
    if unit is not None and unit!=App.Units.Unit():raise ValueError('This name is reserved for a unit: '+name)
    try:App.DocumentObject.evalExpression(name)
    except Exception:return
    raise ValueError('This name is reserved by the expression engine: '+name)


def display_expression(doc,text):
    return translate(text,{r['object']+'.'+r['property']:r['name'] for r in rows(doc)})


def property_name(obj,path):
    """An optional UI alias for an exact native property path, never a binding."""
    from .ui_modes import modes
    if modes()[2]!='Plus':return ''
    if obj.TypeId=='App::VarSet':
        return metadata(obj).get(path,{}).get('name','') if path in obj.PropertiesList else ''
    if obj.isDerivedFrom('Sketcher::SketchObject'):
        from .reference_dimensions import constraint_index
        from .sketch_dimension import leader_names
        index=constraint_index(obj,path)
        if index is not None:
            names=leader_names(obj)
            if 0<=index<len(names):return names[index]
    return ''


def property_expression(context,text):
    """Native Properties presentation only; never used to write a binding."""
    from .ui_modes import modes
    if modes()[2]!='Plus':return text
    obj=context if hasattr(context,'Document') else None
    doc=obj.Document if obj else context
    text=display_expression(doc,text)
    if obj and obj.isDerivedFrom('Sketcher::SketchObject'):
        from .reference_dimensions import display_expression as measured_expression
        text=measured_expression(obj,text)
    elif obj and obj.TypeId=='App::VarSet':
        text=translate(text,{prop:info['name'] for prop,info in metadata(obj).items()
                             if prop in obj.PropertiesList})
    return text


def ref(row,doc):return dict(document=str(doc.Uid),object=row['object'],property=row['property'],variable=row['id'])


def reference_name(reference,doc=None):
    from .document import reference_document
    doc=reference_document(reference['document'],doc or App.ActiveDocument)
    if 'expression' in reference:
        text=reference.get('entered',reference['expression'])
        return display_expression(doc,text) if doc else text
    if doc:
        row=next((r for r in rows(doc) if r['object']==reference['object'] and r['property']==reference['property']),None)
        if row:return row['name']
    return reference['object']+'.'+reference['property']


def dimension_expression(draft,text,unit,dimension,context=None):
    """Keep authored text separate from its unit-qualified native expression.

    Only a dimensionless result takes the field unit: scalar factors in a
    dimensioned expression remain scalars. Store that unit in the expression so
    changing preferences cannot reinterpret a saved bare value.
    """
    from . import local_dimensions
    text=local_dimensions.canonical(context,text) if context else text
    value=draft.evaluate(text,context);entered=draft.canonical(text)
    if context and context.isDerivedFrom('Sketcher::SketchObject'):
        entered=entered.replace(context.Name+'.Constraints','Constraints')
    expression=entered
    if value.Unit==App.Units.Unit() and dimension!=App.Units.Unit():
        value=value*App.Units.Quantity('1 '+unit)
        expression='('+entered+') * 1 '+unit
    if value.Unit!=dimension:raise ValueError('Use compatible units for this dimension.')
    return value,expression,entered


def literal_unit(text,dimension):
    match=LITERAL.fullmatch(text)
    if match:
        unit=match[1].strip().replace('°','deg')
        try:
            if App.Units.Quantity('1 '+unit).Unit==dimension:return unit
        except Exception:pass
    return None


class Draft:
    def __init__(self,doc,owner=None,payload=None):
        self.doc=doc;self.owner=owner
        self.original=rows(doc);self.rows=copy.deepcopy(self.original)
        if payload:
            if payload['document']!=str(doc.Uid):raise ValueError('The variable document changed.')
            self.original=payload['original'];self.rows=payload['rows']
            self.owner=doc.getObject(payload['owner']) if payload.get('owner') else owner

    def payload(self):
        return dict(document=str(self.doc.Uid),owner=self.owner.Name if self.owner else None,original=self.original,rows=self.rows)

    def add(self,name='',value='0 mm',notes=''):
        sets=[o for o in (self.owner.Group if self.owner else self.doc.Objects) if o.TypeId=='App::VarSet']
        obj=sets[0].Name if sets else 'Variables'
        if not sets:
            i=1
            while self.doc.getObject(obj):obj='Variables'+str(i);i+=1
        key=str(uuid.uuid4());row=dict(id=key,object=obj,property='V_'+key.replace('-','')[:24],name=name,value=value,notes=notes,unit='')
        self.rows.append(row);return row

    def canonical(self,text):
        names={}
        for row in self.rows:
            if row['name'] in names:raise ValueError('Variable names must be unique: '+row['name'])
            names[row['name']]=row['object']+'.'+row['property']
        return translate(text,names)

    def evaluate(self,text,context=None,trail=()):
        paths={r['object']+'.'+r['property']:r for r in self.rows};canonical=self.canonical(text)
        def replace(match):
            row=paths.get(match[0])
            if row is None:return match[0]
            if row['id'] in trail:raise ValueError('Circular variable dependency involving '+row['name'])
            q=self.evaluate(row['value'],context,(*trail,row['id']))
            return '('+literal(q)+')'
        expanded=TOKENS.sub(replace,canonical)
        try:return as_quantity((context or self.owner or App.DocumentObject).evalExpression(expanded))
        except Exception as error:raise ValueError(str(error)) from error

    def rename(self,key,name):
        row=next(r for r in self.rows if r['id']==key)
        if row['name']==name:return
        check_name(name)
        if any(r['id']!=key and r['name']==name for r in self.rows):raise ValueError('Variable names must be unique: '+name)
        old=row['name'];row['name']=name
        for other in self.rows:other['value']=translate(other['value'],{old:name})

    def refresh_names(self):
        """Rebase only committed name changes, retaining local values and edits.

        A concurrent value/type/notes/add/delete change remains a stale-draft
        conflict. Names are compared and translated by immutable identity.
        """
        current=rows(self.doc)
        if current==self.original:return {}
        old={r['id']:r for r in self.original};new={r['id']:r for r in current}
        if old.keys()!=new.keys():return None
        for key,row in old.items():
            other=new[key]
            if any(row[k]!=other[k] for k in row if k not in ('name','value')):return None
            if canonical_rows(row['value'],self.original)!=canonical_rows(other['value'],current):return None
        updated=copy.deepcopy(self.rows)
        for row in updated:
            key=row['id']
            if key not in old:continue
            if row['name'] not in (old[key]['name'],new[key]['name']) and old[key]['name']!=new[key]['name']:return None
            if row['name']==old[key]['name']:row['name']=new[key]['name']
        if len({r['name'] for r in updated})!=len(updated):return None
        names={r['object']+'.'+r['property']:r['name'] for r in updated}
        for row in updated:row['value']=translate(canonical_rows(row['value'],self.rows),names)
        changes=renamed(self.rows,updated);self.rows=updated;self.original=current
        return changes

    def validate(self,consumer=None):
        self.refresh_names()
        current=rows(self.doc)
        if current!=self.original:raise ValueError('Variables changed elsewhere. Reopen this editor to avoid overwriting them.')
        for row in self.rows:
            # Legacy bindings remain canonical and usable until explicitly renamed.
            old=next((r for r in self.original if r['id']==row['id']),None)
            if not old or old['name']!=row['name']:check_name(row['name'])
        values={r['id']:self.evaluate(r['value'],consumer) for r in self.rows}
        remaining={r['id'] for r in self.rows}
        for old in self.original:
            if old['id'] not in remaining:
                path=old['object']+'.'+old['property']
                for obj in self.doc.Objects:
                    for prop,expr in obj.ExpressionEngine:
                        tokens=[m[0] for m in TOKENS.finditer(expr)]
                        if path in tokens or obj.Name==old['object'] and old['property'] in tokens:raise ValueError('Cannot remove '+old['name']+': it is used by '+obj.Label+'.')
                if any(path in self.canonical(r['value']) for r in self.rows):raise ValueError('This variable is still used by another variable.')
        for row in self.rows:
            if row.get('reference'):
                original=next(r for r in self.original if r['id']==row['id'])
                if row['value']!=original['value']:raise ValueError('A measured variable is controlled by its reference dimension.')
                continue
            obj=self.doc.getObject(row['object']);q=values[row['id']]
            unit=literal_unit(row['value'],q.Unit)
            if unit:row['unit']=unit
            if obj and row['property'] in obj.PropertiesList and as_quantity(getattr(obj,row['property'])).Unit!=q.Unit:
                raise ValueError('Keep the existing variable type; its units cannot change to a different dimension.')
            if obj and row['property'] in obj.PropertiesList and obj.getTypeIdOfProperty(row['property'])=='App::PropertyInteger' and q.Value!=int(q.Value):
                raise ValueError('This existing integer variable requires a whole number.')
            if consumer and obj and (obj==consumer or obj in consumer.InListRecursive):raise ValueError('This variable would create a circular dependency.')
            if consumer:
                for token in TOKENS.findall(self.canonical(row['value'])):
                    source=self.doc.getObject(token.split('.')[0])
                    if source and (source==consumer or source in consumer.InListRecursive):raise ValueError('A variable cannot depend on the dimension it drives.')
        return values

    def apply(self,consumer=None):
        values=self.validate(consumer);objects={};old={r['id']:r for r in self.original}
        from .reference_dimensions import update_rows
        update_rows(self.doc,self.original,self.rows)
        for row in self.rows:
            if row.get('reference'):continue
            obj=self.doc.getObject(row['object'])
            if obj is None:obj=self.doc.addObject('App::VarSet',row['object'])
            objects[obj.Name]=obj
            if self.owner and not obj.InList:self.owner.addObject(obj)
            if row['property'] not in obj.PropertiesList:
                q=values[row['id']]
                kind=next((k for k,u in [('Length','mm'),('Angle','deg'),('Area','mm^2'),('Volume','mm^3')] if App.Units.Quantity('1 '+u).Unit==q.Unit),'Float' if q.Unit==App.Units.Unit() else 'Quantity')
                obj.addProperty('App::Property'+kind,row['property'],'Variables',row['notes'])
                setattr(obj,row['property'],q.Value if kind=='Float' else q)
        for previous in self.original:
            if previous.get('reference'):continue
            if not any(r['id']==previous['id'] for r in self.rows):
                obj=self.doc.getObject(previous['object']);obj.setExpression(previous['property'],None);obj.removeProperty(previous['property']);objects[obj.Name]=obj
        for row in self.rows:
            if row.get('reference'):continue
            obj=objects[row['object']];prop=row['property'];q=values[row['id']]
            if row['id'] not in old or self.canonical(row['value'])!=canonical_rows(old[row['id']]['value'],self.original):
                expr=self.canonical(row['value'])
                # A simple literal is stored directly; all other arithmetic uses the native graph.
                try:plain=as_quantity(App.DocumentObject.evalExpression(expr))
                except Exception:plain=None
                obj.setExpression(prop,None)
                setattr(obj,prop,q.Value if obj.getTypeIdOfProperty(prop) in ('App::PropertyFloat','App::PropertyInteger') else q)
                if plain is None:obj.setExpression(prop,expr)
        for name,obj in objects.items():
            if META not in obj.PropertiesList:obj.addProperty('App::PropertyString',META,'Variables');obj.setEditorMode(META,2)
            registry={r['property']:dict(id=r['id'],name=r['name'],notes=r['notes'],text=self.canonical(r['value']),unit=r.get('unit',''),value=values[r['id']].Value,order=i) for i,r in enumerate(self.rows) if r['object']==name}
            setattr(obj,META,json.dumps(registry,sort_keys=True))
        if self.owner:
            root=next(o for o in self.doc.Objects if 'PlusFormat' in o.PropertiesList);root.PlusSchema=max(root.PlusSchema,10)
        self.doc.recompute()
        if any('Invalid' in obj.State for obj in objects.values()):raise ValueError('The variable expression could not be evaluated.')
        self.original=rows(self.doc);self.rows=copy.deepcopy(self.original)
        return values
