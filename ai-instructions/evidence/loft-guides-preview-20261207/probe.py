"""Isolated capability experiment using unchanged upstream CurvesWB, not a Plus backend."""
import sys, json, traceback, time
from pathlib import Path
import FreeCAD as App, Part

root=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus/validation/loft-guides07')
sys.path.insert(0,str(root/'CurvesWB'))
import freecad
freecad.__path__.append(str(root/'CurvesWB/freecad'))
from freecad.Curves.gordon import InterpolateCurveNetwork, GordonSurfaceBuilder
V=App.Vector
report={'freecad':App.Version(),'occt':Part.OCC_VERSION,'tests':{},'production_integration':False,
        'initial_strict_accuracy_check':'Automatic fitting failed 0.0001 mm check: sheet 0.0010191518 mm, solid 0.0018796296 mm. Retained as a limitation, not accepted as strict tolerance compliance.'}

def spline(points):
    c=Part.BSplineCurve()
    c.interpolate(Points=points,Parameters=[i/(len(points)-1) for i in range(len(points))])
    return c

def line(a,b):
    curve=Part.makeLine(a,b).toNurbs().Edges[0].Curve
    curve.setKnots([0.,1.])
    return curve

def max_error(curves,shape):
    return max(Part.Vertex(c.value(c.FirstParameter+(c.LastParameter-c.FirstParameter)*i/40)).distToShape(shape)[0]
               for c in curves for i in range(41))

def test_sheet():
    profiles=[line(V(-10,0,z),V(10,0,z)) for z in (0,10,20)]
    guides=[spline([V(x,y*k,z) for y,z in ((0,0),(5,5),(0,10),(-2,15),(0,20))])
            for x,k in ((-10,1),(0,1.3),(10,.7))]
    surface=InterpolateCurveNetwork(profiles,guides,tol=1e-6).surface()
    face=surface.toShape()
    ordinary=Part.makeLoft([Part.Wire(c.toShape()) for c in profiles],False)
    error=max_error(profiles+guides,face)
    assert face.isValid() and len(face.Faces)==1 and not face.Solids
    exact=GordonSurfaceBuilder(profiles,guides,[0,.5,1],[0,.5,1],tol=1e-6).surface_gordon().toShape()
    exact_error=max_error(profiles+guides,exact)
    assert exact.isValid() and exact_error<1e-4,exact_error
    displacement=max_error(guides,ordinary)
    assert displacement>1,displacement
    face.exportBrep(str(root/'guided-sheet.brep'))
    Part.makeCompound([c.toShape() for c in profiles]).exportBrep(str(root/'sheet-profiles.brep'))
    Part.makeCompound([c.toShape() for c in guides]).exportBrep(str(root/'sheet-guides.brep'))
    ordinary.exportBrep(str(root/'ordinary-sheet.brep'))
    bad=guides[1].copy();bad.translate(V(0,2,0))
    gaps=[bad.toShape().distToShape(p.toShape())[0] for p in profiles]
    assert min(gaps)>1e-3,gaps
    report['tests']['sheet']={'passed':True,'profiles':3,'guides':3,'faces':len(face.Faces),
        'sampled_max_input_distance_mm':error,'automatic_fit_within_0_0001_mm':error<1e-4,
        'compatible_parameter_builder_error_mm':exact_error,'ordinary_loft_sampled_guide_distance_mm':displacement,
        'missed_guide_profile_gaps_mm':gaps}

def test_solid():
    zs=[0,5,10,15,20];ws=[20,27,14,24,18];hs=[16,20,10,19,14]
    rings=[[V(sx*w/2,sy*h/2,z) for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1))]
           for z,w,h in zip(zs,ws,hs)]
    rails=[spline([r[k] for r in rings]) for k in range(4)]
    faces=[];deviations=[];profiles=[]
    for k in range(4):
        sections=[line(rings[i][k],rings[i][(k+1)%4]) for i in (0,2,4)]
        face=InterpolateCurveNetwork(sections,[rails[k],rails[(k+1)%4]],tol=1e-6).surface().toShape()
        assert face.isValid()
        faces.append(face);profiles.extend(sections)
        deviations.append(max_error(sections+[rails[k],rails[(k+1)%4]],face))
    wires=[Part.makePolygon(rings[i]+[rings[i][0]]) for i in (0,2,4)]
    faces.extend([Part.Face(wires[0]),Part.Face(wires[-1])])
    shell=Part.makeShell(faces);shell.sewShape()
    solid=Part.makeSolid(shell)
    if solid.Volume<0:solid.reverse()
    assert solid.isValid() and solid.isClosed() and len(solid.Solids)==1
    ordinary=Part.makeLoft(wires,True)
    assert ordinary.isValid()
    box=Part.makeBox(8,8,30,V(-4,-4,-5))
    cut=solid.cut(box);union=solid.fuse(box)
    assert cut.isValid() and len(cut.Solids)==1 and cut.Volume<solid.Volume
    assert union.isValid() and len(union.Solids)==1 and union.Volume>solid.Volume
    solid.exportBrep(str(root/'guided-solid.brep'));ordinary.exportBrep(str(root/'ordinary-solid.brep'))
    Part.makeCompound(wires).exportBrep(str(root/'solid-profiles.brep'))
    Part.makeCompound([c.toShape() for c in rails]).exportBrep(str(root/'solid-guides.brep'))
    restored=Part.Shape();restored.read(str(root/'guided-solid.brep'))
    assert restored.isValid() and abs(restored.Volume-solid.Volume)<1e-5
    report['tests']['solid']={'passed':True,'profiles':3,'guides':4,'faces':len(solid.Faces),
        'sampled_max_input_distance_mm':max(deviations),'automatic_fit_within_0_0001_mm':max(deviations)<1e-4,'volume_mm3':solid.Volume,
        'ordinary_volume_mm3':ordinary.Volume,'cut_volume_mm3':cut.Volume,'union_volume_mm3':union.Volume,
        'brep_roundtrip':True,'parametric_save_reopen_tested':False}

for name,fn in [('sheet',test_sheet),('solid',test_solid)]:
    start=time.monotonic()
    try:fn()
    except Exception:report['tests'][name]={'passed':False,'error':traceback.format_exc()}
    report['tests'][name]['seconds']=time.monotonic()-start
    print(name,report['tests'][name],flush=True)
(root/'probe.json').write_text(json.dumps(report,indent=2))
sys.exit(0 if all(t['passed'] for t in report['tests'].values()) else 1)
