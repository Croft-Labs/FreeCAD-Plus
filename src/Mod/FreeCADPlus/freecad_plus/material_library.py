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
    native=pm.persistent_card(data) if hasattr(target,'PlusPhysicalMaterial') or pm.sources(target) else target.ShapeMaterial
    from . import planes
    shape=planes.shape(owner,(target,''))
    if not shape.Solids:raise ValueError('Choose a solid for this operation.')
    properties={'Name':native.Name}
    if not cam:
        for k in ('Density','YoungsModulus','PoissonRatio','YieldStrength','ThermalConductivity','SpecificHeat'):
            if native.hasPhysicalProperty(k):
                value=native.getPhysicalValue(k)
                if value is None:continue
                try:numeric=float(getattr(value,'Value',value))
                except (ValueError,TypeError):continue
                if math.isfinite(numeric):properties[k]=str(value)
        for key in ('Density','YoungsModulus','PoissonRatio'):
            if key not in properties:raise ValueError('FEM requires '+key+'. Complete the material card first.')
    # Keep native analysis and job objects outside the managed part's ownership tree.
    import FreeCADGui as Gui
    previous=App.ActiveDocument
    doc=App.newDocument('CAMJob' if cam else 'FEMStudy')
    try:
        model=doc.addObject('Part::Feature','Model')
        model.Label=target.Label
        model.Shape=shape.copy()
        model.ShapeMaterial=native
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
        doc.recompute()
        Gui.getDocument(doc.Name).activeView().fitAll()
        return result
    except Exception:
        App.closeDocument(doc.Name)
        raise
    finally:
        if previous:App.setActiveDocument(previous.Name)
