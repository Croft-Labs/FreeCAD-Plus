# SPDX-License-Identifier: LGPL-2.1-or-later
"""Named measured constraints and acyclic, same-sketch expression dependencies."""
import json,math,re,uuid
import FreeCAD as App

PROPERTY='PlusReferenceVariables'

def registry(sketch):
    return {name:json.loads(raw) for name,raw in getattr(sketch,PROPERTY,{}).items()}

def write(sketch,records):
    if PROPERTY not in sketch.PropertiesList:
        sketch.addProperty('App::PropertyMap',PROPERTY,'Variables','Named measured sketch dimensions')
        sketch.setEditorMode(PROPERTY,2)
    setattr(sketch,PROPERTY,{name:json.dumps(info,sort_keys=True) for name,info in records.items()})

def rows(sketch):
    from . import variables
    result=[];records=registry(sketch)
    for i,c in enumerate(sketch.Constraints):
        info=records.get(c.Name)
        if not info or c.Driving:continue
        result.append(dict(id=info['id'],object=sketch.Name,property='Constraints.'+c.Name,
                           name=info['name'],value=variables.literal(sketch.getDatum(i),info.get('unit')),
                           notes=info['notes'],unit=info.get('unit',''),reference=True))
    return result

def publish(sketch,index,name,notes='',unit=''):
    from . import variables
    variables.check_name(name)
    c=sketch.Constraints[index]
    if c.Driving:raise ValueError('Only a reference dimension can publish a measured variable.')
    records=registry(sketch);info=records.get(c.Name)
    if any(r['name']==name and (not info or r['id']!=info['id']) for r in variables.rows(sketch.Document)):
        raise ValueError('Variable names must be unique: '+name)
    key=c.Name
    if not re.fullmatch(r'[A-Za-z_]\w*',key):
        key='Measured_'+uuid.uuid4().hex;sketch.renameConstraint(index,key)
    records[key]=dict(id=info['id'] if info else str(uuid.uuid4()),name=name,notes=notes,unit=unit)
    write(sketch,records)
    return next(r for r in rows(sketch) if r['property']=='Constraints.'+key)

def update_rows(doc,before,after):
    """Variable-grid edits change labels/notes; measurements stay native outputs."""
    for old in before:
        if not old.get('reference'):continue
        sketch=doc.getObject(old['object']);records=registry(sketch);key=old['property'].split('.',1)[1]
        new=next((r for r in after if r['id']==old['id']),None)
        if new:
            records[key].update(name=new['name'],notes=new['notes'])
        else:records.pop(key,None)
        write(sketch,records)

def is_reference(obj,prop):
    return any(r['property']==prop for r in rows(obj)) if obj.isDerivedFrom('Sketcher::SketchObject') else False

def source_changed(sketch,renamed,removed):
    records=registry(sketch);original=dict(records)
    def name(path):
        match=re.search(r'(?:^|\.)Constraints\.(\w+)$',path)
        return match[1] if match else None
    for old,new in renamed.items():
        a,b=name(old),name(new)
        if a in records and b:records[b]=records.pop(a)
    for path in removed:records.pop(name(path),None)
    if records!=original:write(sketch,records)

def display_expression(sketch,text):
    by_path={r['property']:r['name'] for r in rows(sketch)}
    for match,index in reversed(expression_refs(sketch,text)):
        if index is None:continue
        name=by_path.get('Constraints.'+sketch.Constraints[index].Name)
        if name:text=text[:match.start()]+name+text[match.end():]
    return text

def constraint_index(sketch,path):
    path=path.removeprefix(sketch.Name+'.').removeprefix('.')
    match=re.fullmatch(r'Constraints\[(\d+)\]',path)
    if match:return int(match[1])
    if path.startswith('Constraints.'):
        name=path[len('Constraints.'):]
        return next((i for i,c in enumerate(sketch.Constraints) if c.Name==name),None)
    return None

def expression_refs(sketch,text):
    # Published identifiers are deliberately parser-safe native constraint names.
    regex=re.compile(r'(?<![\w.])(?:(?:'+re.escape(sketch.Name)+r')?\.)?Constraints(?:\[\d+\]|\.[A-Za-z_]\w*)')
    return [(m, constraint_index(sketch,m[0])) for m in regex.finditer(text)]

def expressions(sketch,override=None):
    result={constraint_index(sketch,path):str(expr) for path,expr in sketch.ExpressionEngine
            if constraint_index(sketch,path) is not None}
    if override:result[constraint_index(sketch,override[0])]=override[1]
    return result

def dependencies(sketch,override=None):
    exprs=expressions(sketch,override);constraints=sketch.Constraints
    def refs(index,trail=()):
        if index in trail:raise ValueError('Circular dimension expression dependency.')
        result=set()
        for _,other in expression_refs(sketch,exprs.get(index,'')):
            if other is None or other>=len(constraints):raise ValueError('A dimension expression references a missing constraint.')
            if not constraints[other].Driving:result.add(other)
            else:result.update(refs(other,(*trail,index)))
        return result
    return {i:refs(i) for i in exprs}

def validate_expression(sketch,path,expression):
    from . import sketch_pattern_linked
    sketch_pattern_linked.plan(sketch,(path,expression))

def values(sketch,enabled,measured):
    """Evaluate native formulas using measurements from preceding solve phases."""
    from . import variables
    exprs=expressions(sketch);dependencies_=dependencies(sketch)
    def evaluate(index,trail=()):
        if index in trail:raise ValueError('Circular dimension expression dependency.')
        text=exprs[index]
        for match,other in reversed(expression_refs(sketch,text)):
            if other in exprs:q=evaluate(other,(*trail,index))
            else:
                q=sketch.getDatum(other)
                if other in measured:
                    value=measured[other]
                    if q.Unit==App.Units.Angle:value=math.degrees(value)
                    q=App.Units.Quantity(value,q.Unit)
            text=text[:match.start()]+'('+variables.literal(q)+')'+text[match.end():]
        return variables.as_quantity(sketch.evalExpression(text))
    result=[]
    for i in enabled:
        if not dependencies_.get(i):continue
        q=evaluate(i);expected=sketch.getDatum(i).Unit
        if q.Unit!=expected:raise ValueError('Use compatible units for this dimension.')
        result.append((i,math.radians(q.Value) if expected==App.Units.Angle else q.Value))
    return result
