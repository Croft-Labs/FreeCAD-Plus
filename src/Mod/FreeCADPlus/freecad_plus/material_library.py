# SPDX-License-Identifier: LGPL-2.1-or-later
"""Persist custom cards in the current profile and transfer native material values."""
import json
import math
import FreeCAD as App
from . import physical_material as pm

PREFS='User parameter:BaseApp/Preferences/Mod/FreeCADPlus/PhysicalMaterials'


def records():
    return json.loads(App.ParamGet(PREFS).GetString('Library','{}'))


def save(data):
    items=records()
    name=data['grade'].strip()
    if not name or name=='User defined':raise ValueError('Give this custom material a name.')
    pm.persistent_card(data)
    items[name]=data
    App.ParamGet(PREFS).SetString('Library',json.dumps(items,allow_nan=False))


def transfer(owner,targets,cam):
    if len(targets)!=1:raise ValueError('Choose one material source body.')
    target=targets[0]
    data=pm.assignment(target)
    if not data:raise ValueError('Assign a material with a known density first.')
    native=pm.persistent_card(data) if hasattr(target,'PlusPhysicalMaterial') or pm.sources(target) or pm.frozen(target) else target.ShapeMaterial
    from . import planes
    shape=planes.shape(owner,(target,''))
    if not shape.Solids:raise ValueError('Choose a solid for this operation.')
    properties=None if cam else fem_values(native)
    # Keep native analysis and job objects outside the managed part's ownership tree.
    import FreeCADGui as Gui
    previous=App.ActiveDocument
    doc=App.newDocument('CAMJob' if cam else 'FEMStudy')
    try:
        model=doc.addObject('Part::Feature','Model')
        model.Label=target.Label
        model.Shape=shape.copy()
        model.ShapeMaterial=native
        pm.put(model,"PlusPhysicalMaterial",data)
        doc.recompute()
        if cam:
            from Path.Main.Gui import Job
            job=Job.Create([model],openTaskPanel=False)
            if not job or not job.Stock:raise ValueError('CAM could not initialize the stock.')
            result=job.Stock
            result.ShapeMaterial=native
        else:
            import ObjectsFem
            analysis=ObjectsFem.makeAnalysis(doc)
            result=ObjectsFem.makeMaterialSolid(doc)
            result.Material=properties
            result.References=[(model,'')]
            analysis.addObject(result)
        pm.put(result,'PlusPhysicalMaterial',data)
        doc.recompute()
        Gui.getDocument(doc.Name).activeView().fitAll()
        return result
    except Exception:
        App.closeDocument(doc.Name)
        raise
    finally:
        if previous:App.setActiveDocument(previous.Name)


def fem_values(native):
    properties={'Name':native.Name}
    for k in ('Density','YoungsModulus','PoissonRatio','YieldStrength','ThermalConductivity','SpecificHeat',
          'ThermalExpansionCoefficient'):
        if native.hasPhysicalProperty(k):
            value=native.getPhysicalValue(k)
            if value is None:continue
            try:numeric=float(getattr(value,'Value',value))
            except (ValueError,TypeError):continue
            if math.isfinite(numeric):properties[k]=str(value)
    for key in ('Density','YoungsModulus','PoissonRatio'):
        if key not in properties:raise ValueError('FEM requires '+key+'. Complete the material card first.')
    return properties


def source_card(obj):
    obj=pm.obj_tip(obj)
    if obj is None or not hasattr(obj,'ShapeMaterial'):return None
    data=pm.assignment(obj)
    if not data:return None
    native=obj.ShapeMaterial
    if not hasattr(obj,'PlusPhysicalMaterial') and (pm.sources(obj) or pm.frozen(obj)):
        native=pm.persistent_card(data)
    return native,{k:v for k,v in data.items() if k!='original'}


def initialize(obj,selection):
    # Only initialize new, unassigned native jobs and analyses. Never insert
    # job/analysis objects into the managed component ownership tree.
    doc=obj.Document
    if obj.TypeId=='Fem::FemAnalysis':
        if any(hasattr(o,'Material') for o in obj.Group):return
        candidates=[o for o in selection or doc.Objects
                    if hasattr(o,'Shape') and o.isDerivedFrom('Part::Feature')
                    and not o.Shape.isNull() and o.Shape.Solids and
                    (selection or (o.Visibility and getattr(o.getParentGeoFeatureGroup(),'TypeId','')!='PartDesign::Body'))]
        if len(candidates)!=1:return
        base=candidates[0]
        info=source_card(base)
        if not info:return
        native,data=info
        try:values=fem_values(native)
        except ValueError as e:
            App.Console.PrintMessage(f'FEM material left unassigned. {e}\n')
            return
        import ObjectsFem
        result=ObjectsFem.makeMaterialSolid(doc)
        try:
            result.Material=values
            result.References=[(base,'')]
            pm.put(result,'PlusPhysicalMaterial',data)
            obj.addObject(result)
        except Exception:
            doc.removeObject(result.Name)
            raise
    else:
        stock=getattr(obj,'Stock',None)
        if not stock or not hasattr(stock,'ShapeMaterial') or not hasattr(obj.Proxy,'baseObjects'):return
        if getattr(stock,'PlusPhysicalMaterial','') or stock.ShapeMaterial.UUID not in ('','7f9fd73b-50c9-41d8-b7b2-575a030c1eeb'):return
        cards=[source_card(o) for o in obj.Proxy.baseObjects(obj)]
        if not cards or not all(cards):return
        native,data=cards[0]
        if any(mat.UUID!=native.UUID or item!=data for mat,item in cards[1:]):return
        stock.ShapeMaterial=native
        pm.put(stock,'PlusPhysicalMaterial',data)
    doc.recompute()


class Setup:
    def slotCreatedObject(self,obj):
        if obj.TypeId not in ('Path::FeaturePython','Fem::FemAnalysis'):return
        doc=obj.Document
        if doc.Restoring or doc.Transacting or App.isRestoring() or hasattr(doc.getObject('File'),'Definitions'):return
        from PySide6 import QtCore
        import FreeCADGui as Gui
        selection=list(Gui.Selection.getSelection(doc.Name)) if obj.TypeId=='Fem::FemAnalysis' else []
        # Factories assign the model, stock or template after addObject.
        def ready():
            try:
                if not obj.isValid() or doc.Transacting or doc.Restoring:return
                initialize(obj,selection)
            except ReferenceError:return  # document or object closed during creation
            except Exception as error:
                from . import diagnostics
                diagnostics.report(error,event='material_setup_error',operation='Read assigned material')
        QtCore.QTimer.singleShot(0,ready)


_setup=None


def install():
    global _setup
    if _setup is None:
        _setup=Setup()
        App.addDocumentObserver(_setup)
