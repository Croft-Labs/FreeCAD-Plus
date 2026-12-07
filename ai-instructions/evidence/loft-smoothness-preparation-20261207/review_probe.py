# SPDX-License-Identifier: LGPL-2.1-or-later
"""Independent native BRep reopen/seam audit and scientific comparison plot."""
import os, sys, json, time, traceback, zipfile, math
from pathlib import Path

folder = Path(__file__).resolve().parent
out, app = Path(os.environ['SMOOTH_OUT']), Path(os.environ['SMOOTH_APP'])
dlls = [os.add_dll_directory(str(app / 'bin')), os.add_dll_directory(str(app / 'lib'))]
sys.path.insert(0, str(app / 'lib'))
import FreeCAD as App, Part, numpy as np

report = dict(ok=True, independent_native_reopen=True, gui_started=False, checks={})
native_shapes, seam_samples = {}, {}


def record(name, function):
    (out / 'progress.json').write_text(json.dumps(dict(running=name, time=time.time())))
    started = time.monotonic()
    try: result = function(); result['passed'] = True
    except Exception: result = dict(passed=False, error=traceback.format_exc()); report['ok'] = False
    result['seconds'] = time.monotonic() - started; report['checks'][name] = result
    (out / 'results.json').write_text(json.dumps(report, indent=2))
    print(name, 'PASS' if result['passed'] else result['error'], flush=True)


def audit(name):
    # This check imports none of the compatibility, arithmetic or surface builders.
    with zipfile.ZipFile(folder / 'phase2/native-geometry.zip') as archive:
        path = out / name; path.write_bytes(archive.read(name))
    shape = Part.Shape(); shape.read(str(path)); shape.check(True)
    assert shape.isValid() and shape.isClosed() and len(shape.Solids) == 1 and shape.Volume > 0
    angles, residuals, samples = [], [], []
    seams = 0
    for edge in shape.Edges:
        faces = shape.ancestorsOfType(edge, Part.Face)
        if len(faces) != 2 or not all(isinstance(f.Surface, Part.BSplineSurface) for f in faces):
            continue  # End-cap transitions are intentionally not tangent constraints.
        seams += 1
        for f in (.17, .5, .83):
            t = edge.FirstParameter + f * (edge.LastParameter - edge.FirstParameter)
            point = edge.valueAt(t); normals = []
            for face in faces:
                u, v = face.Surface.parameter(point)
                residuals.append((face.Surface.value(u, v) - point).Length)
                normals.append(face.normalAt(u, v))
            a, b = normals
            angle = math.degrees(math.atan2(a.cross(b).Length, a.dot(b)))
            angles.append(angle); samples.append((point.z / 20, angle))
    assert seams > 0
    assert max(angles) < 1e-5, max(angles)
    assert max(residuals) < 1e-7, max(residuals)
    native_shapes[name] = shape; seam_samples[name] = samples
    return dict(file=name, volume_mm3=shape.Volume, faces=len(shape.Faces), shared_side_seams=seams,
        max_sampled_oriented_normal_angle_deg=max(angles), max_surface_projection_error_mm=max(residuals), native_bop_check=True)


def plot():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import network_experiment as previous
    nodes, ts = [0., .5, 1.], [0., .25, .5, .75, 1.]
    def radius(v): return 10 + 8*v*(1-v) + 12*v*(v-.5)*(v-1)
    guides = [previous.interpolate([(radius(v)*math.cos(q*math.pi/2), radius(v)*math.sin(q*math.pi/2),20*v) for v in ts], ts) for q in range(4)]
    strips = []
    for q in range(4):
        profiles = [previous.normalized(Part.makeCircle(radius(v),App.Vector(0,0,20*v),App.Vector(0,0,1),90*q,90*(q+1)).toNurbs().Edges[0].Curve) for v in nodes]
        strips.append(previous.build(profiles,[guides[q],guides[(q+1)%4]],[0.,1.],nodes))
    fig = plt.figure(figsize=(13,8)); fig.suptitle('Closed-loft geometry experiment — native results, not an installed UI', fontsize=14)
    for index, title in enumerate(('Earlier independent smooth strips', 'One coupled closed network')):
        ax = fig.add_subplot(2,2,index+1,projection='3d')
        patches = [(s,(0.,1.,0.,1.)) for s in strips] if index==0 else [(f.Surface,f.ParameterRange) for f in native_shapes['closed-radial-solid.brep'].Faces if isinstance(f.Surface,Part.BSplineSurface)]
        for surface, (a,b,c,d) in patches:
            grid = np.array([[tuple(surface.value(float(u),float(v))) for v in np.linspace(c,d,12)] for u in np.linspace(a,b,12)])
            ax.plot_surface(grid[:,:,0],grid[:,:,1],grid[:,:,2],color='#60a5fa',linewidth=0,alpha=.9)
        for curve in guides:
            xyz=np.array([tuple(curve.value(float(t))) for t in np.linspace(0,1,101)])
            ax.plot(*xyz.T,color='#b85d00',linewidth=1.8)
        ax.set(title=title,xlabel='X (mm)',ylabel='Y (mm)',zlabel='Z (mm)');ax.set_box_aspect((1,1,1));ax.view_init(20,-42)
    ax=fig.add_subplot(2,1,2)
    v=np.linspace(0,1,201)
    before=[max(previous.angle(s.normal(1,float(t)),strips[(q+1)%4].normal(0,float(t))) for q,s in enumerate(strips)) for t in v]
    samples=np.array(seam_samples['closed-radial-solid.brep'])
    ax.plot(v,before,color='#b85d00',label='Earlier strips: up to %.3f°'%max(before),linewidth=2)
    ax.scatter(samples[:,0],samples[:,1],color='#2563eb',s=10,label='Reopened coupled solid: below 1e-5°')
    ax.set(xlabel='Position along loft (normalized height)',ylabel='Seam normal angle (degrees)',ylim=(-.06,2.0))
    ax.grid(alpha=.2);ax.legend(loc='upper right');fig.tight_layout(rect=(0,0,1,.96))
    fig.savefig(out/'closed-smoothness-comparison.png',dpi=150);plt.close(fig)
    return dict(file='closed-smoothness-comparison.png',earlier_max_angle_deg=max(before),kind='Scientific rendering and measured native seam chart')


for filename in ('closed-radial-solid.brep','closed-asymmetric-solid.brep','sketch-saved-3d-closed-solid.brep'):
    record(filename, lambda name=filename: audit(name))
if 'closed-radial-solid.brep' in native_shapes:
    record('closed_comparison_plot',plot)
sys.exit(0 if report['ok'] else 1)
