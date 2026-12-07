# SPDX-License-Identifier: LGPL-2.1-or-later
"""Headless native geometry evidence; no GUI, installed edits or app startup."""
import os,sys,json,math,time,traceback,hashlib,subprocess,io,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
root=Path(__file__).resolve().parents[3];out=Path(os.environ['SMOOTH_OUT']);app=Path(os.environ['SMOOTH_APP'])
dlls=[os.add_dll_directory(str(app/'bin')),os.add_dll_directory(str(app/'lib'))]
sys.path.insert(0,str(app/'lib'))
import FreeCAD as App,Part,numpy as np
import network_experiment as ex

baseline=root/'src/Mod/FreeCADPlus/freecad_plus/loft_guides.py'
report={'ok':True,'production_integrated':False,'gui_started':False,'baseline':'ed78ee09a6056e42eef5f8ee83d56e0c891369f6',
        'baseline_solver_sha256':hashlib.sha256(baseline.read_bytes()).hexdigest(),'runtime':{'freecad':App.Version(),'occt':Part.OCC_VERSION},'checks':{}}
artifacts={}

def record(name,function):
    (out/'progress.json').write_text(json.dumps({'running':name,'time':time.time()}));start=time.monotonic()
    try:result=function();result['passed']=True
    except Exception:result={'passed':False,'error':traceback.format_exc()};report['ok']=False
    result['seconds']=time.monotonic()-start;report['checks'][name]=result
    (out/'results.json').write_text(json.dumps(report,indent=2));print(name, 'PASS' if result['passed'] else result['error'],flush=True)

def validate(surface,network):
    face=surface.toShape();assert face.isValid();face.check(True)
    error=ex.boundary_error(surface,*network);angle=ex.split_seam_angles(surface,network[2],network[3]);jacobian=ex.sampled_min_jacobian(surface)
    assert error<1e-7,error
    assert angle<1e-6,angle
    assert jacobian>1e-6,jacobian
    return dict(max_sampled_curve_error_mm=error,max_split_seam_angle_deg=angle,min_sampled_jacobian=jacobian,
                degrees=[surface.UDegree,surface.VDegree],poles=[surface.NbUPoles,surface.NbVPoles],native_bop_check=True)

def compatible():
    network=ex.polynomial_network();surface=ex.build(*network);result=validate(surface,network)
    cells,angle=ex.baseline_grid(*network,baseline)
    assert angle>1,angle
    result['current_coons_max_seam_angle_deg']=angle
    artifacts.update(surface=surface,network=network,cells=cells)
    surface.toShape().exportBrep(str(out/'smooth-sheet.brep'))
    Part.makeCompound([s.toShape() for s in cells.values()]).exportBrep(str(out/'current-coons-sheet.brep'))
    Part.makeCompound([c.toShape() for c in network[0]+network[1]]).exportBrep(str(out/'input-network.brep'))
    return result

def nonuniform():
    network=ex.polynomial_network((0.,.18,.63,1.),(0.,.3,.8,1.));s=ex.build(*network)
    return validate(s,network)

def transformation():
    network=ex.polynomial_network();s=ex.build(*network)
    transform=App.Placement(App.Vector(80,-40,25),App.Rotation(App.Vector(1,2,3),41))
    curves=[]
    for c in network[0]+network[1]:
        shape=c.toShape();shape.transformShape(transform.toMatrix(),True);curves.append(shape.Edges[0].Curve)
    other=ex.build(curves[:3],curves[3:],network[2],network[3]);error=0.
    for u in np.linspace(0,1,21):
        for v in np.linspace(0,1,21):error=max(error,(other.value(float(u),float(v))-transform.multVec(s.value(float(u),float(v)))).Length)
    assert error<1e-7,error
    return dict(max_transform_error_mm=error)

def circles(extra=False):
    nodes=[0.,.5,1.];samples=[0.,.25,.5,.75,1.]
    def radius(v):return 10+8*v*(1-v)+(12*v*(v-.5)*(v-1) if extra else 0)
    rails=[ex.interpolate([(radius(v)*math.cos(q*math.pi/2),radius(v)*math.sin(q*math.pi/2),20*v) for v in samples],samples) for q in range(4)]
    surfaces=[];error=0.
    for q in range(4):
        profiles=[ex.normalized(Part.makeCircle(radius(v),App.Vector(0,0,20*v),App.Vector(0,0,1),90*q,90*(q+1)).toNurbs().Edges[0].Curve) for v in nodes]
        network=(profiles,[rails[q],rails[(q+1)%4]],[0.,1.],nodes)
        s=ex.build(*network);error=max(error,ex.boundary_error(s,*network));surfaces.append(s)
    lateral=max(ex.angle(s.normal(1,float(t)),surfaces[(q+1)%4].normal(0,float(t))) for q,s in enumerate(surfaces) for t in np.linspace(.01,.99,51))
    row=max(ex.split_seam_angles(s,[0.,1.],nodes) for s in surfaces)
    return surfaces,dict(max_sampled_curve_error_mm=error,max_around_guides_angle_deg=lateral,max_across_profiles_angle_deg=row),radius

def rational_solid():
    surfaces,result,radius=circles()
    assert result['max_sampled_curve_error_mm']<1e-7
    assert result['max_around_guides_angle_deg']<1e-6,result
    assert result['max_across_profiles_angle_deg']<1e-6,result
    faces=[s.toShape() for s in surfaces]+[Part.Face(Part.Wire(Part.makeCircle(radius(v),App.Vector(0,0,20*v)))) for v in (0,1)]
    solid=Part.makeSolid(Part.makeShell(faces))
    if solid.Volume<0:solid.reverse()
    assert solid.isValid() and solid.isClosed();solid.check(True)
    box=Part.makeBox(5,5,15,App.Vector(-2.5,-2.5,-5))
    for op in ('fuse','cut'):
        shape=getattr(solid,op)(box);assert shape.isValid() and len(shape.Solids)==1;shape.check(True)
    solid.exportBrep(str(out/'smooth-rational-solid.brep'));restored=Part.Shape();restored.read(str(out/'smooth-rational-solid.brep'))
    assert restored.isValid() and abs(restored.Volume-solid.Volume)<1e-6
    result.update(volume_mm3=solid.Volume,solid_bop_check=True,fuse_cut=True,brep_reopen=True)
    return result

def detect_strip_limitation():
    surfaces,result,_=circles(extra=True)
    assert result['max_sampled_curve_error_mm']<1e-7
    assert result['max_across_profiles_angle_deg']<1e-6
    assert result['max_around_guides_angle_deg']>.01,result
    result['expected_rejection']='Independent smooth strips do not guarantee G1 around every guide. A global periodic/coupled solve is required.'
    return result

def negative_cases():
    rejected=[]
    network=ex.polynomial_network()
    for name,items in [('parameter_mismatch',(*network[:2],[0.,.4,1.],network[3])),('invalid_order',(*network[:2],[0.,1.,.5],network[3]))]:
        try:ex.build(*items)
        except ex.IncompatibleNetwork as error:rejected.append(dict(case=name,reason=str(error)))
        else:raise AssertionError(name+' was accepted')
    p=network[0][1];line=Part.BSplineCurve();line.buildFromPolesMultsKnots([p.value(t) for t in (0,.5,1)],[2,1,2],[0.,.5,1.],False,1)
    profiles=list(network[0]);profiles[1]=line
    try:ex.build(profiles,*network[1:])
    except ex.IncompatibleNetwork as error:rejected.append(dict(case='c0_curve',reason=str(error)))
    else:raise AssertionError('C0 input accepted as smooth')
    return dict(rejections=rejected)

def native_3d_curve_audit():
    path='ai-instructions/evidence/curve3d-implementation-20261207/curve-examples.cadprt'
    payload=subprocess.check_output(['git','show',report['baseline']+':'+path],cwd=root)
    archive=zipfile.ZipFile(io.BytesIO(payload));document=ET.fromstring(archive.read('Document.xml'))
    entries=[]
    for obj in document.findall('.//ObjectData/Object'):
        props={p.attrib['name']:p for p in obj.findall('./Properties/Property')}
        if 'PlusCurve3DVersion' not in props:continue
        recipe=json.loads(props['CurveSettings'].find('String').attrib['value'])
        member=props['Shape'].find('Part').attrib['file'];file=out/('audit-'+obj.attrib['name']+'.brep');file.write_bytes(archive.read(member))
        shape=Part.Shape();shape.read(str(file))
        splines=[]
        for edge in shape.Edges:
            c=edge.toNurbs().Edges[0].Curve;knots=c.getKnots();angles=[]
            indices=sorted(set(int(i) for i in np.linspace(1,len(knots)-2,min(101,len(knots)-2)))) if len(knots)>2 else []
            for i in indices:
                left=c.copy();right=c.copy();left.segment(knots[i-1],knots[i]);right.segment(knots[i],knots[i+1])
                angles.append(ex.angle(left.toShape().tangentAt(knots[i]),right.toShape().tangentAt(knots[i])))
            splines.append(dict(degree=c.Degree,poles=c.NbPoles,min_knot_continuity=ex.minimum_continuity(c),
                tested_internal_knots=len(indices),total_internal_knots=max(0,len(knots)-2),
                max_sampled_knot_tangent_angle_deg=max(angles or [0.])))
        entries.append(dict(name=obj.attrib['name'],method=recipe['method'],smooth=recipe['smooth'],edges=len(shape.Edges),splines=splines))
    assert {e['method'] for e in entries}=={'Through Points','From Two Sketches','Sketch + Depth'},entries
    return dict(source=path,archive_sha256=hashlib.sha256(payload).hexdigest(),curves=entries,scope='Saved native source-geometry audit, not integrated feature recompute.')


def mixed_sketch_3d():
    # Actual Sketcher profiles with native geometry from the saved Through Points example.
    import Sketcher
    shape=Part.Shape();shape.read(str(out/'audit-Curve3D001.brep'))
    rail=ex.normalized(shape.Edges[0].toNurbs().Edges[0].Curve)
    offset=App.Vector(30,11,7);shift=rail.toShape();shift.translate(offset)
    other=ex.normalized(shift.Edges[0].Curve);nodes=[0.,.3,.7,1.]
    doc=App.newDocument('IsolatedSmoothnessProbe')
    try:
        profiles=[]
        for i,t in enumerate(nodes):
            a=rail.value(t);b=other.value(t)
            sketch=doc.addObject('Sketcher::SketchObject','Sketch%03d'%(i+1))
            sketch.Placement=App.Placement(a,App.Rotation(App.Vector(1,0,0),b-a))
            sketch.addGeometry(Part.LineSegment(App.Vector(),App.Vector((b-a).Length,0,0)),False)
            doc.recompute()
            profiles.append(ex.normalized(sketch.Shape.Edges[0].toNurbs().Edges[0].Curve))
        network=(profiles,[rail,other],[0.,1.],nodes)
        surface=ex.build(*network);result=validate(surface,network)
        surface.toShape().exportBrep(str(out/'mixed-sketch-3d-sheet.brep'))
        result.update(profile_source='Four native Sketcher line profiles',guide_source='Saved Through Points 3D curve and translated copy',feature_integration=False)
        return result
    finally:App.closeDocument(doc.Name)

def plot():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    s=artifacts['surface'];network=artifacts['network'];cells=artifacts['cells']
    fig=plt.figure(figsize=(13,5.5));fig.suptitle('Headless geometry experiment — same input curves; not an installed UI',fontsize=13)
    for k,label in enumerate(('Current patches: maximum seam angle 10.39°','Whole network: maximum seam angle < 1e-6°')):
        ax=fig.add_subplot(1,2,k+1,projection='3d')
        for patch in cells.values() if k==0 else [s]:
            grid=np.array([[tuple(patch.value(float(u),float(v))) for v in np.linspace(0,1,33)] for u in np.linspace(0,1,33)])
            ax.plot_surface(grid[:,:,0],grid[:,:,1],grid[:,:,2],color='#60a5fa',alpha=.8,linewidth=0)
        for c in network[0]+network[1]:
            points=np.array([tuple(c.value(float(t))) for t in np.linspace(0,1,101)]);ax.plot(*points.T,color='#c46b00',linewidth=1.4)
        ax.set(xlabel='X (mm)',ylabel='Y (mm)',zlabel='Z (mm)',title=label);ax.set_box_aspect((1,1,.45));ax.view_init(24,-55)
    fig.tight_layout();fig.savefig(out/'geometry-comparison.png',dpi=160);plt.close(fig)
    return dict(file='geometry-comparison.png',kind='Scientific plot of native B-spline surfaces, not a UI screenshot')

for name,fn in [('compatible_network',compatible),('nonuniform_network',nonuniform),('rigid_transform',transformation),
                ('rational_solid',rational_solid),('closed_strip_limitation',detect_strip_limitation),('negative_cases',negative_cases),('native_3d_curve_audit',native_3d_curve_audit),('mixed_sketch_3d',mixed_sketch_3d)]:record(name,fn)
if 'surface' in artifacts:record('geometry_plot',plot)
sys.exit(0 if report['ok'] else 1)
