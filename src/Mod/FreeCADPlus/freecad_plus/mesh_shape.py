# SPDX-License-Identifier: LGPL-2.1-or-later
"""One associative mesh of owned solid/surface references."""
from . import result_names
import json
import math
import subprocess
import tempfile
from pathlib import Path
import FreeCAD as App
import Part,Mesh,MeshPart
from . import document,planes,modeling,derived_geometry


def source(owner,ref,consumer=None,*,stored=False):
    obj,sub=planes.canonical(owner,[ref],stored=stored)[0]
    if obj.TypeId=='PartDesign::Body':obj=obj.Tip
    if obj is None or derived_geometry.object_kind(obj) not in ('body','surface'):
        raise ValueError('Choose a solid, sheet or face, not a datum or sketch')
    route=document.owned_path(owner,obj)
    if not route or any(item.TypeId=='App::Link' for item in route):
        raise ValueError('Choose geometry owned by the active component')
    ref=(obj,sub);document.require_predecessors(owner,consumer,[ref])
    shape=planes.shape(owner,ref)
    if not shape.Faces or not shape.isValid():raise ValueError('Choose a valid solid, sheet or face')
    return ref


def covers(first,second):
    if first[0]!=second[0]:return False
    if not first[1] or first==second:return True
    outer=first[0].getSubObject(first[1]);inner=second[0].getSubObject(second[1]) if second[1] else second[0].Shape
    return bool(outer and inner and inner.Faces) and all(any(face.isSame(other) for other in outer.Faces) for face in inner.Faces)


def normalize(owner,refs,consumer=None,*,stored=False):
    result=[]
    for value in refs:
        ref=source(owner,value,consumer,stored=stored)
        if any(covers(old,ref) for old in result):continue
        covered=[index for index,old in enumerate(result) if covers(ref,old)]
        position=covered[0] if covered else len(result)
        result=[old for old in result if not covers(ref,old)];result.insert(position,ref)
    return result


def compute(owner,refs,settings,cancel=None,*,consumer=None,stored=False):
    refs=normalize(owner,refs,consumer,stored=stored)
    if not refs:raise ValueError('Select solids, sheets or faces to mesh')
    shapes=[];colors=[]
    from .appearance import materials
    for ref in refs:
        planes.canonical(owner,[ref],stored=stored);shape=planes.shape(owner,ref)
        if not shape.Faces or not shape.isValid():raise ValueError('Each input must have valid faces')
        shapes.append(shape)
        obj,sub=ref
        values=materials(obj.Tip if obj.TypeId=='PartDesign::Body' else obj)
        if sub:
            selected=obj.getSubObject(sub)
            for face in selected.Faces:
                index=next((i for i,full in enumerate(obj.Shape.Faces) if face.isSame(full)),None)
                if index is None:raise ValueError('The selected mesh face correspondence changed')
                colors.append(values[index].DiffuseColor)
        else:colors.extend(v.DiffuseColor for v in values)
    shape=shapes[0] if len(shapes)==1 else Part.makeCompound(shapes);method=settings['method']
    if method==3:
        mesh=gmsh(shape,settings,cancel)
    else:
        kwargs=dict(settings['parameters']);kwargs['Shape']=shape
        if settings.get('colors') and method==0:
            kwargs['Segments']=True
            if settings.get('group_colors'):
                kwargs['GroupColors']=colors
        if method in (1,2):
            # Native Mefisto/Netgen mesh one shape at a time. Merge their
            # kernels afterwards, preserving the one-result user operation.
            mesh=Mesh.Mesh()
            for item in shapes:
                kwargs['Shape']=item
                value=MeshPart.meshFromShape(**kwargs)
                if method == 2 and not value.CountFacets:
                    value = netgen_surface(item, settings['parameters'], cancel)
                if not value.CountFacets:raise ValueError('The mesher could not tessellate an input')
                mesh.addMesh(value)
        else:mesh=MeshPart.meshFromShape(**kwargs)
    if mesh.CountFacets==0:raise ValueError('Meshing produced no facets')
    return mesh,colors


def netgen_surface(shape, parameters, cancel):
    """Use the bundled OCC Netgen interface when the SMESH plugin returns no faces."""
    worker = Path(App.getHomePath()) / 'bin' / 'PlusNetgen.exe'
    if not worker.is_file():
        raise ValueError('Netgen returned no facets. The Netgen surface helper is unavailable.')
    presets = ((.7, .3, 1.), (.5, .5, 1.5), (.3, 1., 2.), (.2, 2., 3.), (.1, 3., 5.))
    if 'Fineness' in parameters:
        index = parameters['Fineness']
        if index not in range(len(presets)):
            raise ValueError('Invalid Netgen fineness')
        sizing = presets[index]
    else:
        sizing = (parameters['GrowthRate'], parameters['SegPerEdge'], parameters['SegPerRadius'])
    # A single edge across a planar face gives the bundled OCC plugin
    # insufficient boundary samples. Provide a scale-relative upper bound.
    maximum = parameters.get('MaxLength') or shape.BoundBox.DiagonalLength / 8
    limits = (maximum, parameters.get('MinLength', 0.))
    flags = (int(parameters.get('Optimize', True)), int(parameters.get('AllowQuad', False)),
             int(parameters.get('SecondOrder', False)))
    with tempfile.TemporaryDirectory(prefix='FreeCADPlus-Netgen-') as directory:
        root = Path(directory)
        if shape.ShapeType == 'Face':
            shape = Part.makeShell([shape])
        shape.exportBrep(str(root / 'source.brep'))
        args = [str(worker), *map(str, (*limits, *sizing, *flags))]
        return run_surface_mesher(args, root / 'surface.obj', 'Netgen', cancel)


def gmsh(shape,settings,cancel=None):
    algorithm=int(settings['algorithm']);minimum=float(settings['min_size']);maximum=float(settings['max_size'])
    if algorithm not in (1,2,5,6,7,8,9,11) or any(not math.isfinite(v) or v<0 for v in (minimum,maximum)):
        raise ValueError('Invalid Gmsh meshing settings')
    with tempfile.TemporaryDirectory(prefix='FreeCADPlus-mesh-') as directory:
        root=Path(directory);brep=root/'source.brep';geo=root/'mesh.geo';output=root/'mesh.stl'
        shape.exportBrep(str(brep))
        geo.write_text('Merge "'+brep.as_posix()+'";\n'+
                       'Mesh.CharacteristicLengthMax = '+str(maximum or 1e22)+';\n'+
                       'Mesh.CharacteristicLengthMin = '+str(minimum)+';\n'+
                       'Mesh.Algorithm = '+str(algorithm)+';\n'+
                       'Mesh.Optimize = 1;\nMesh.ElementOrder = 2;\nMesh.SecondOrderLinear = 1;\nGeometry.Tolerance = 1e-6;\nMesh 2;\nCoherence Mesh;\n')
        executable=settings.get('executable') or App.ParamGet('User parameter:BaseApp/Preferences/Mod/Mesh/Meshing').GetString('gmshExe') or 'gmsh'
        return run_surface_mesher([executable, '-', '-bin', '-2', str(geo), '-o', str(output)],
                                  output, 'Gmsh', cancel)


def run_surface_mesher(args, output, engine, cancel):
    import time

    with (output.parent / 'output.log').open('w') as log:
        try:
            proc = subprocess.Popen(args, cwd=output.parent, stdout=log, stderr=subprocess.STDOUT,
                                    creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        except OSError as exc:
            if engine == 'Gmsh':
                raise ValueError('Choose a valid Gmsh executable in the meshing settings') from exc
            raise ValueError('Unable to start the Netgen surface mesher') from exc
        deadline = time.monotonic() + 180
        try:
            while proc.poll() is None:
                if cancel:
                    from PySide6 import QtWidgets
                    QtWidgets.QApplication.processEvents()
                    if cancel():
                        raise ValueError('Meshing cancelled')
                if time.monotonic() > deadline:
                    raise ValueError(f'{engine} did not finish within three minutes')
                time.sleep(.02)
            if proc.returncode or not output.exists():
                raise ValueError(f'{engine} failed. Check the geometry and meshing settings.')
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
    mesh = Mesh.Mesh(str(output))
    mesh.harmonizeNormals()
    return mesh


def linked_settings(obj):
    from .quantity_links import recipe
    settings=recipe(obj,json.loads(obj.MeshSettings));controls=settings.get('controls',{})
    if not getattr(obj,'QuantityReferenceBindings',''):return settings
    def value(key):return controls[key][1]
    if settings['method']==0:
        settings['parameters']['LinearDeflection']=value('spinSurfaceDeviation')
        settings['parameters']['AngularDeflection']=math.radians(value('spinAngularDeviation'))
    elif settings['method']==1 and settings['parameters'].get('MaxLength'):
        settings['parameters']['MaxLength']=value('spinMaximumEdgeLength')
    elif settings['method']==3:
        settings['min_size']=value('minSize');settings['max_size']=value('maxSize')
    return settings


class Meshed:
    def __init__(self,obj):
        obj.addProperty('App::PropertyLinkSubListGlobal','MeshSources','Meshing')
        obj.addProperty('App::PropertyString','MeshSettings','Meshing')
        obj.addProperty('App::PropertyString','GeometryError','Meshing')
        for name in ('MeshSources','MeshSettings'):obj.setEditorMode(name,2)
        obj.setEditorMode('GeometryError',1);obj.Proxy=self;self.pending=None
    def execute(self,obj):
        try:
            settings=linked_settings(obj)
            settings.pop('executable',None)  # A document must not choose a local executable.
            # Recompute follows the saved owner and sources, not the GUI's
            # active component. Interactive picks still use normal admission.
            value=self.pending or compute(derived_geometry.owner(obj),planes.flatten(obj.MeshSources),settings,
                                          consumer=obj,stored=True)
            self.pending=None;obj.Mesh=value[0];obj.GeometryError=''
            if settings.get('colors') and settings['method']==0:
                colors=list(dict.fromkeys(value[1])) if settings.get('group_colors') else value[1]
                if obj.Mesh.countSegments()==len(colors):
                    if 'FaceColors' not in obj.PropertiesList:obj.addProperty('App::PropertyColorList','FaceColors','Meshing')
                    faces=[(0.8,0.8,0.8)]*obj.Mesh.CountFacets
                    for index,color in enumerate(colors):
                        for facet in obj.Mesh.getSegment(index):faces[facet]=color
                    obj.FaceColors=faces
                    obj.ViewObject.Coloring=False;obj.ViewObject.Coloring=True
            elif 'FaceColors' in obj.PropertiesList:
                obj.ViewObject.Coloring=False
                obj.removeProperty('FaceColors')
        except Exception as exc:
            obj.Mesh=Mesh.Mesh();obj.GeometryError=str(exc);raise
    def dumps(self):return None
    def loads(self,state):self.pending=None


class ViewMeshed:
    def __init__(self,view):view.Proxy=self
    def getIcon(self):return ':/icons/Mesh_Mesh.svg'
    def doubleClicked(self,view):
        from .mesh_task import show
        show(view.Object);return True
    def dumps(self):return None
    def loads(self,state):pass


def save(doc,refs,settings,feature=None,cancel=None,result_name=None):
    import MeshGui  # Register the native mesh view provider before creation.
    owner,_=modeling._context(doc)
    if feature and derived_geometry.owner(feature)!=owner:raise ValueError('Edit a mesh in the active component')
    if feature is None and result_name is None:result_name=result_names.defaults(owner,['Mesh'],style='mesh')[0]
    refs=normalize(owner,refs,feature)
    document.require_predecessors(owner,feature,refs)
    value=compute(owner,refs,settings,cancel)
    current,_=modeling._context(doc)
    if current!=owner:raise ValueError('The active component changed; mesh was not added')
    with document.transaction(owner.Document,'Edit mesh' if feature else 'Mesh from shape'):
        root=document.validate(owner.Document);root.PlusSchema=max(root.PlusSchema,8)
        if feature is None:
            feature=owner.newObject('Mesh::FeaturePython','Mesh');Meshed(feature);ViewMeshed(feature.ViewObject)
        result_names.assign(feature,result_name)
        persisted=dict(settings);persisted.pop('executable',None)
        feature.MeshSources=planes.links(refs);feature.MeshSettings=json.dumps(persisted)
        from .quantity_links import apply as bind_quantities
        bind_quantities(feature,persisted.get('units',{}),{key:['controls',key,1] for key in persisted.get('controls',{})})
        feature.MeshSettings=json.dumps(persisted)
        feature.Proxy.pending=value;feature.touch();owner.Document.recompute()
        if feature.GeometryError or feature.Mesh.CountFacets==0:raise ValueError(feature.GeometryError or 'Mesh creation failed')
    return feature
