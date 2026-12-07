# SPDX-License-Identifier: LGPL-2.1-or-later
"""Native phase-two checks. Executes only in the isolated, bounded runner."""
import os, sys, json, time, traceback, math, subprocess, zipfile, io
import xml.etree.ElementTree as ET
from pathlib import Path

root = Path(__file__).resolve().parents[3]
out, app = Path(os.environ['SMOOTH_OUT']), Path(os.environ['SMOOTH_APP'])
dlls = [os.add_dll_directory(str(app / 'bin')), os.add_dll_directory(str(app / 'lib'))]
sys.path.insert(0, str(app / 'lib'))
import FreeCAD as App, Part, numpy as np
import exact_splines as xs
import curve_compatibility as compat
import closed_network as solver
import segmented_curve_fit as fitter
import network_experiment as old

report = dict(ok=True, production_integrated=False, gui_started=False,
    baseline='ed78ee09a6056e42eef5f8ee83d56e0c891369f6',
    runtime=dict(freecad=App.Version(), occt=Part.OCC_VERSION), checks={})
artifacts = {}


def record(name, function):
    (out / 'progress.json').write_text(json.dumps(dict(running=name, time=time.time())))
    started = time.monotonic()
    try:
        result = function(); result['passed'] = True
    except Exception:
        result = dict(passed=False, error=traceback.format_exc()); report['ok'] = False
    result['seconds'] = time.monotonic() - started
    report['checks'][name] = result
    (out / 'results.json').write_text(json.dumps(report, indent=2))
    print(name, 'PASS' if result['passed'] else result['error'], flush=True)


def oriented_angle(a, b):
    a, b = np.array(tuple(a)), np.array(tuple(b))
    return math.degrees(math.atan2(np.linalg.norm(np.cross(a, b)), np.dot(a, b)))


def seam_error(surface, closed):
    worst = 0.
    for axis, knots in enumerate((surface.getUKnots(), surface.getVKnots())):
        for k in knots[1:-1]:
            left, right = surface.copy(), surface.copy()
            if axis == 0:
                left.segment(0., k, 0., 1.); right.segment(k, 1., 0., 1.)
            else:
                left.segment(0., 1., 0., k); right.segment(0., 1., k, 1.)
            for t in np.linspace(0, 1, 31):
                uv = (k, float(t)) if axis == 0 else (float(t), k)
                worst = max(worst, oriented_angle(left.normal(*uv), right.normal(*uv)))
    wrap = max(oriented_angle(surface.normal(0., float(t)), surface.normal(1., float(t))) for t in np.linspace(0, 1, 101)) if closed else 0.
    return worst, wrap


def validate(surface, prepared, closed=False):
    profiles, guides, us, vs = prepared[:4]
    error = 0.
    for curves, nodes, axis in [(profiles, vs, 0), (guides, us, 1)]:
        for curve, fixed in zip(curves, nodes):
            samples = sorted(set(np.linspace(0, 1, 201)) | set(curve.knots))
            for t in samples:
                uv = (float(t), fixed) if axis == 0 else (fixed, float(t))
                error = max(error, np.linalg.norm(np.array(tuple(surface.value(*uv))) - xs.value(curve, t)))
    interior, wrap = seam_error(surface, closed)
    jacobian = old.sampled_min_jacobian(surface)
    assert error < 1e-7, error
    assert max(interior, wrap) < 1e-6, (interior, wrap)
    assert jacobian > 1e-6, jacobian
    faces = solver.native_faces(surface)
    face = Part.makeShell(faces); assert face.isValid(); face.check(True)
    return dict(max_sampled_curve_error_mm=error, max_all_internal_seam_angle_deg=interior,
        max_wraparound_angle_deg=wrap, min_sampled_jacobian=jacobian,
        degrees=[surface.UDegree, surface.VDegree], poles=[surface.NbUPoles, surface.NbVPoles],
        native_bop_check=True, native_faces=len(faces), **(prepared[4] if len(prepared) > 4 else {}))


def distort_parameterization(native, power):
    curve = xs.to_native(xs.from_native(native))
    curve.setKnots([t ** power for t in curve.getKnots()])
    return curve


def open_compatibility():
    profiles, guides, _, _ = old.polynomial_network()
    profiles = [distort_parameterization(c, p) for c, p in zip(profiles, (.7, 1.4, 1.8))]
    guides = [distort_parameterization(c, p) for c, p in zip(guides, (1.2, .8, 1.6))]
    profiles[1].reverse(); guides[0].reverse()
    prepared = compat.prepare(profiles, guides)
    surface = solver.build(*prepared[:4]); result = validate(surface, prepared)
    Part.makeShell(solver.native_faces(surface)).exportBrep(str(out / 'aligned-open-network.brep'))
    result['crossing_grid'] = dict(u=prepared[2], v=prepared[3])
    return result


def circular_network(asymmetric=False, displaced_seam=False, warped=False):
    nodes = [0., .5, 1.]; samples = [0., .25, .5, .75, 1.]
    def radius(v): return 10 + 8 * v * (1 - v) + 12 * v * (v - .5) * (v - 1)
    angles = [.19, 1.3, 3., 4.8] if displaced_seam else [q * math.pi / 2 for q in range(4)]
    profiles = []
    for i, v in enumerate(nodes):
        shape = Part.makeCircle(radius(v), App.Vector(0, 0, 20 * v)).toNurbs()
        if asymmetric:
            m = App.Matrix(); m.A11 = 1 + .3 * v; m.A22 = .8 + .1 * v
            m.A12 = .2 * v; m.A14 = 2 * v; m.A24 = -v
            shape = shape.transformGeometry(m)
        c = shape.Edges[0].Curve
        profiles.append(distort_parameterization(c, .75 + i * .4) if warped else c)
    rails = []
    for j, a in enumerate(angles):
        points = []
        for v in samples:
            x, y = radius(v) * math.cos(a), radius(v) * math.sin(a)
            if asymmetric:
                x, y = (1 + .3 * v) * x + .2 * v * y + 2 * v, (.8 + .1 * v) * y - v
                x += (j - 1.5) * v * (v - .5) * (v - 1) * 5
            points.append((x, y, 20 * v))
        rail = old.interpolate(points, samples)
        rails.append(distort_parameterization(rail, .8 + .15 * j) if warped else rail)
    if warped:
        profiles[1].reverse(); rails[2].reverse()
    return profiles, rails, radius


def closed_case(asymmetric=False, displaced=False, warped=False):
    profiles, guides, radius = circular_network(asymmetric, displaced, warped)
    prepared = compat.prepare(profiles, guides, closed=True)
    surface = solver.build(*prepared[:4], closed=True)
    result = validate(surface, prepared, True)
    label = 'closed-asymmetric' if asymmetric else 'closed-radial'
    solver.native_shape(surface).exportBrep(str(out / (label + '-sheet.brep')))
    solid = solver.native_shape(surface, solid=True)
    assert solid.isValid() and solid.isClosed() and len(solid.Solids) == 1
    solid.check(True)
    cutter = Part.makeBox(4, 4, 30, App.Vector(-2, -2, -5))
    for operation in ('cut', 'fuse'):
        shape = getattr(solid, operation)(cutter)
        assert shape.isValid() and len(shape.Solids) == 1
        shape.check(True)
    path = out / (label + '-solid.brep'); solid.exportBrep(str(path))
    restored = Part.Shape(); restored.read(str(path))
    assert restored.isValid() and abs(restored.Volume - solid.Volume) < 1e-6
    result.update(valid_closed_solid=True, fuse_cut=True, brep_reopen=True, volume_mm3=solid.Volume,
                  displaced_seam=displaced, nonuniform_native_parameters=warped)
    if not asymmetric: artifacts.update(closed_surface=surface, closed_prepared=prepared)
    return result


def saved_curves():
    archive_path = 'ai-instructions/evidence/curve3d-implementation-20261207/curve-examples.cadprt'
    payload = subprocess.check_output(['git', 'show', report['baseline'] + ':' + archive_path], cwd=root)
    archive = zipfile.ZipFile(io.BytesIO(payload)); document = ET.fromstring(archive.read('Document.xml'))
    checks = []
    for obj in document.findall('.//ObjectData/Object'):
        props = {p.attrib['name']: p for p in obj.findall('./Properties/Property')}
        if 'PlusCurve3DVersion' not in props: continue
        method = json.loads(props['CurveSettings'].find('String').attrib['value'])['method']
        path = out / ('audit-' + obj.attrib['name'] + '.brep')
        path.write_bytes(archive.read(props['Shape'].find('Part').attrib['file']))
        shape = Part.Shape(); shape.read(str(path)); native = shape.Edges[0].toNurbs().Edges[0].Curve
        if method == 'From Two Sketches':
            try: xs.from_native(native)
            except xs.CompatibilityError as error: checks.append(dict(method=method, rejected=True, reason=str(error)))
            else: raise AssertionError('Dense segmented guide was accepted without a budget check.')
            continue
        curve = xs.from_native(native)
        prepared, mapping = compat.reparameterize(curve, [0., .4, 1.], [0., .3, 1.])
        error = max(np.linalg.norm(xs.value(prepared, t) - xs.value(curve, float(mapping.at(t)[0]))) for t in np.linspace(0, 1, 501))
        assert error < 1e-7
        # Each admitted source is also used in an actual native sheet network.
        rail = xs.to_native(curve); shape = rail.toShape(); shape.translate(App.Vector(35, 13, 5))
        other = shape.Edges[0].Curve
        profiles = [Part.LineSegment(rail.value(t), other.value(t)).toShape().toNurbs().Edges[0].Curve for t in (0., .4, 1.)]
        network = compat.prepare(profiles, [rail, other])
        surface = solver.build(*network[:4]); result = validate(surface, network)
        result.update(method=method, rejected=False, max_composition_error_mm=error)
        checks.append(result)
    assert len(checks) == 3
    return dict(curves=checks, source_feature_recompute=False)


def rejection_cases():
    cases = []
    def reject(name, fn):
        try: fn()
        except xs.CompatibilityError as error: cases.append(dict(case=name, reason=str(error)))
        else: raise AssertionError(name + ' was accepted')
    profiles, guides, _, _ = old.polynomial_network()
    shifted = guides[1].toShape(); shifted.translate(App.Vector(200, 0, 0))
    reject('missing_intersection', lambda: compat.prepare(profiles, [guides[0], shifted.Edges[0].Curve, guides[2]]))
    reject('misordered_guides', lambda: compat.prepare(profiles, [guides[0], guides[2], guides[1]]))
    curve = xs.from_native(profiles[0])
    reject('repeated_crossing', lambda: compat.reparameterize(curve, [0., .5, 1.], [0., 0., 1.]))
    kink = Part.BSplineCurve(); kink.buildFromPolesMultsKnots([App.Vector(0,0,0),App.Vector(1,1,0),App.Vector(2,0,0)], [2,1,2], [0.,.5,1.], False,1)
    reject('real_kink', lambda: compat.reparameterize(xs.from_native(kink), [0.,1.], [0.,1.]))
    reject('degree_budget', lambda: xs.compose(np.ones((10,4)), np.ones((4,1))))
    return dict(rejections=cases)


def segmented_fit():
    path = out / 'audit-Curve3D002.brep'
    shape = Part.Shape(); shape.read(str(path)); source = shape.Edges[0].toNurbs().Edges[0].Curve
    before = (source.getKnots(), [tuple(p) for p in source.getPoles()])
    params = [0., .3, .7, 1.]
    fitted, result = fitter.approximate(source, params, tolerance_mm=.001)
    native = xs.to_native(fitted)
    a, b = source.FirstParameter, source.LastParameter
    residual = max((native.value(float(t)) - source.value(a + float(t) * (b - a))).Length for t in np.linspace(0, 1, 4001))
    required = max((native.value(t) - source.value(a + t * (b - a))).Length for t in params)
    assert residual <= result['control_hull_error_bound_mm'] and required < 1e-7
    assert before == (source.getKnots(), [tuple(p) for p in source.getPoles()])
    shifted = native.toShape(); shifted.translate(App.Vector(35,13,5)); other = shifted.Edges[0].Curve
    profiles = [Part.LineSegment(native.value(t), other.value(t)).toShape().toNurbs().Edges[0].Curve for t in params]
    network = compat.prepare(profiles, [native, other]); surface = solver.build(*network[:4])
    geometry = validate(surface, network)
    Part.makeShell(solver.native_faces(surface)).exportBrep(str(out / 'two-sketches-approximate-sheet.brep'))
    native.toShape().exportBrep(str(out / 'two-sketches-approximate-curve.brep'))
    result.update(max_dense_sampled_error_mm=residual, max_required_crossing_error_mm=required, surface=geometry)
    return result


def fit_rejections_and_line():
    line = Part.LineSegment(App.Vector(2,3,4), App.Vector(12,3,4)).toShape().toNurbs().Edges[0].Curve
    fitted, result = fitter.approximate(line, [0., .5, 1.], 1e-6)
    assert result['control_hull_error_bound_mm'] < 1e-6
    assert abs(result['min_derivative_magnitude'] - 10) < 1e-8
    shape = Part.Shape(); shape.read(str(out / 'audit-Curve3D002.brep'))
    source = shape.Edges[0].toNurbs().Edges[0].Curve
    failures = []
    for label, tolerance, budget in [('missing_tolerance', 0., 64), ('insufficient_budget', 1e-7, 2)]:
        try: fitter.approximate(source, [0.,1.], tolerance, budget)
        except xs.CompatibilityError as error: failures.append(dict(case=label, reason=str(error)))
        else: raise AssertionError(label + ' was accepted')
    return dict(straight_line_preserved=True, rejections=failures)


def sketch_and_saved_closed():
    import Sketcher
    shape = Part.Shape(); shape.read(str(out / 'audit-Curve3D001.brep'))
    rail = old.normalized(shape.Edges[0].toNurbs().Edges[0].Curve)
    axis = rail.value(1.) - rail.value(0.); axis.normalize()
    rotation = App.Rotation(App.Vector(0,0,1), axis)
    x, y = rotation.multVec(App.Vector(1,0,0)), rotation.multVec(App.Vector(0,1,0))
    guides = []
    for angle in (.23, 1.5, 3.2, 5.):
        shape = rail.toShape(); shape.translate(8 * (math.cos(angle) * x + math.sin(angle) * y))
        guides.append(shape.Edges[0].Curve)
    doc = App.newDocument('IsolatedClosedSketchProbe')
    try:
        profiles = []
        for i, t in enumerate((0., .35, .7, 1.)):
            sketch = doc.addObject('Sketcher::SketchObject', 'Sketch%03d' % (i + 1))
            sketch.Placement = App.Placement(rail.value(t), rotation)
            sketch.addGeometry(Part.Circle(App.Vector(), App.Vector(0,0,1), 8), False)
            doc.recompute(); profiles.append(sketch.Shape.Edges[0].toNurbs().Edges[0].Curve)
        prepared = compat.prepare(profiles, guides, closed=True)
        surface = solver.build(*prepared[:4], closed=True)
        result = validate(surface, prepared, True)
        solid = solver.native_shape(surface, solid=True); solid.check(True)
        solid.exportBrep(str(out / 'sketch-saved-3d-closed-solid.brep'))
        result.update(native_sketch_profiles=4, saved_through_points_guides=4, valid_closed_solid=True,
                      volume_mm3=solid.Volume, feature_integration=False)
        return result
    finally:
        App.closeDocument(doc.Name)


for name, fn in [('open_parameter_alignment', open_compatibility),
                 ('closed_radial_regression', closed_case),
                 ('closed_asymmetric_reversed_shifted', lambda: closed_case(True, True, True)),
                 ('saved_3d_curve_compatibility', saved_curves), ('structured_rejections', rejection_cases),
                 ('explicit_segmented_curve_approximation', segmented_fit),
                 ('approximation_limits_and_line', fit_rejections_and_line),
                 ('native_sketch_and_saved_3d_closed_solid', sketch_and_saved_closed)]:
    record(name, fn)
sys.exit(0 if report['ok'] else 1)
