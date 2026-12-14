# SPDX-License-Identifier: LGPL-2.1-or-later
"""Raster level sets, bounded line/arc fitting and closed DXF polylines.

This module is loaded on first use. No optional numeric packages are imported
during workbench startup. Coordinates in the fitted paths are local mm, Y up.
"""
import math
from dataclasses import dataclass

import cv2 as cv
import numpy as np
import FreeCAD as App
import Part
from PySide6 import QtCore, QtGui

V = App.Vector


@dataclass
class Trace:
    shape: object
    paths: list
    regions: int
    threshold: int
    blur: int
    models: list

    @property
    def holes(self):
        return len(self.paths) - self.regions


def grayscale(image):
    # Composite alpha onto white, including fully transparent black pixels.
    gray = image.convertToFormat(QtGui.QImage.Format_RGBA8888)
    data = np.frombuffer(gray.constBits(), np.uint8).reshape(gray.height(), gray.width(), 4)
    values = cv.cvtColor(data, cv.COLOR_RGBA2GRAY)
    if image.hasAlphaChannel():
        values = 255 - cv.multiply(255-values, data[:, :, 3], scale=1/255)
    return values


def _cutoff(gray):
    # Center an empty histogram interval (Otsu returns its low endpoint).
    cut = int(cv.threshold(gray, 0, 255, cv.THRESH_BINARY | cv.THRESH_OTSU)[0])
    levels = np.flatnonzero(np.bincount(gray.ravel(), minlength=256))
    if len(levels) < 2:
        raise ValueError('The image is a single tone. Choose an image with contrasting edges.')
    upper = levels[levels > cut][0]
    return int((cut + upper + 1) // 2)


def _transition(gray, cut):
    # Estimate the characteristic transition width from brightness change per
    # pixel at crossings. Sample only real source pixels, never the padded rim.
    mask = gray >= cut
    samples = []
    for data, bits in ((gray, mask), (gray.T, mask.T)):
        y, x = np.nonzero(bits[:, 1:] != bits[:, :-1])
        if len(x) > 250000:
            raise ValueError('Too many edges. Crop the image or use a cleaner source.')
        if len(x):
            step = max(1, len(x)//8192)
            x, y = x[::step], y[::step]
            samples.extend(abs(data[y, x+1].astype(float)-data[y, x]))
    if not samples:
        raise ValueError('No closed outlines found. Adjust the threshold or invert black and white.')
    gradient = np.percentile(samples, 65)
    return max(0., float(gray.max()-gray.min()) / max(1., gradient) - 1.)


# Edges of a marching square are numbered clockwise from the top. At saddle
# points keep diagonally adjacent dark pixels separate (four-connectivity).
_PAIRS = ((), ((3,0),), ((0,1),), ((3,1),), ((1,2),), ((3,0),(1,2)),
          ((0,2),), ((3,2),), ((2,3),), ((2,0),), ((0,1),(2,3)),
          ((2,1),), ((1,3),), ((1,0),), ((0,3),), ())


def _rings(gray, threshold, invert, blur):
    # Extract exactly one level set, not both sides of a gradient band.
    # Retain local extrema to keep a narrow bright slot between dark pixels.
    tone = gray if not invert else 255-gray
    level = threshold - .5 if not invert else 255.5-threshold
    if blur:
        # Suppress small brightness fluctuations across a gradual transition,
        # including ones that crossed the cutoff. Limit the correction to a
        # fraction of the image contrast so narrow high-contrast ridges survive.
        sigma = min(2.5, .25 + .14*blur)
        smooth = cv.GaussianBlur(tone, (0,0), sigma)
        correction = max(1, round(.12*float(tone.max()-tone.min())))
        # Only move a crossing if a corresponding smoothed edge is still
        # nearby. A faint thin slot can disappear entirely in the blur.
        nearby = cv.morphologyEx((smooth < level).astype(np.uint8),
                                 cv.MORPH_GRADIENT, np.ones((3,3),np.uint8))
        original = cv.morphologyEx((tone < level).astype(np.uint8),
                                   cv.MORPH_GRADIENT, np.ones((3,3),np.uint8))
        supported = ((nearby & original) != 0) | ((smooth < level) == (tone < level))
        tone = np.where(supported & (cv.absdiff(smooth,tone) <= correction), smooth, tone)
    a = np.pad(tone, 1, constant_values=255)
    mask = (a < level).astype(np.uint8)
    codes = mask[:-1,:-1] + 2*mask[:-1,1:] + 4*mask[1:,1:] + 8*mask[1:,:-1]
    ys, xs = np.nonzero((codes != 0) & (codes != 15))
    if len(ys) > 350000:
        raise ValueError('Too many edges. Crop the image or use a cleaner source.')
    width = a.shape[1]
    adj = {}
    for y, x, code in zip(ys.tolist(), xs.tolist(), codes[ys,xs].tolist()):
        k = 2*(y*width+x)
        ids = (k, k+3, k+2*width, k+1)
        for i,j in _PAIRS[code]:
            adj.setdefault(ids[i], []).append(ids[j])
            adj.setdefault(ids[j], []).append(ids[i])
    # Iterate once even on scans with many small islands.
    for edge in list(adj):
        if edge not in adj:
            continue
        order = []
        while True:
            order.append(edge)
            left, right = adj.pop(edge)
            edge = left if left in adj else right
            if edge not in adj:
                break
        keys = np.asarray(order)
        y,x = np.divmod(keys//2, width)
        dy = keys % 2
        dx = 1-dy
        before = a[y,x].astype(float)
        t = (level-before)/(a[y+dy,x+dx]-before)
        # At an image border the sample covers its entire pixel.
        t[(x==0)|(y==0)|(x+dx==width-1)|(y+dy==a.shape[0]-1)] = .5
        yield np.column_stack((x-.5+t*dx, y-.5+t*dy))


def _circle(points, tolerance):
    if len(points) < 12 or tolerance <= 0:
        return None
    origin = points.mean(axis=0)
    q = points-origin
    center = np.linalg.lstsq(2*q, (q*q).sum(axis=1), rcond=None)[0] + origin
    delta = points-center
    distances = np.linalg.norm(delta, axis=1)
    radius = distances.mean()
    if max(abs(distances-radius)) > min(tolerance, radius*.08):
        return None
    # Do not snap a partial arc, elongated loop or folded contour to a circle.
    angles = np.unwrap(np.arctan2(delta[:,1], delta[:,0]))
    if abs(angles[-1]-angles[0]) < 5.5 or np.abs(np.diff(angles)).sum() > 6.4:
        return None
    return center, radius


def _segment(points, tol):
    """Return signed DXF bulge, zero for a straight fit, None to split."""
    if len(points) == 2:
        return 0.
    chord = points[-1]-points[0]
    length = np.linalg.norm(chord)
    if length < 1e-9:
        return None
    local = points-points[0]
    tangent = chord/length
    along = local @ tangent
    across = local @ np.array([-tangent[1], tangent[0]])
    if along.min() < -tol or along.max() > length+tol:
        return None
    if np.hypot(across, along-np.clip(along, 0, length)).max() <= tol:
        return 0.
    if len(points) < 7 or np.any(np.diff(along) < -tol):
        return None
    # Least-squares circle constrained to pass through both endpoints.
    denominator = 2*np.dot(across, across)
    if denominator < 1e-20:
        return None
    offset = np.dot(across, along*(along-length)+across**2) / denominator
    radius = math.hypot(length/2, offset)
    if abs(offset) < 1e-10 or np.max(abs(np.hypot(along-length/2, across-offset)-radius)) > tol:
        return None
    if np.max(across * math.copysign(1,offset)) > tol:
        return None
    return math.copysign(length/2 / (radius+abs(offset)), offset)


def _fit(points, tol, corners, scale, improve=True):
    """Each vertex stores its outgoing bulge. Fit between protected turns."""
    from . import trace_fit
    if corners and tol > 0:
        # A pixel corner produces two adjacent half-step crossings. For an
        # axis-aligned rectangular edge recover the actual four intersections.
        low, high = points.min(axis=0), points.max(axis=0)
        margin = min(tol, .8*scale, .15*min(high-low))
        edge_dist = np.minimum(points-low, high-points)
        if edge_dist.min(axis=1).max() <= margin:
            box = [(x,y,0.) for x,y in (low, (low[0],high[1]), high, (high[0],low[1]))]
            if all(np.linalg.norm(points-[x,y],axis=1).min() <= margin for x,y,_ in box):
                return box, None
    # Detect intentional corners at the pixel scale before larger smoothing.
    protected = set()
    if corners:
        coarse = cv.approxPolyDP(points.astype('f'), min(.65*scale, tol), True).reshape(-1,2)
        if len(coarse) >= 3:
            directions = coarse-np.roll(coarse,1,axis=0)
            directions /= np.maximum(np.linalg.norm(directions,axis=1,keepdims=True),1e-12)
            sharp = (directions*np.roll(directions,-1,axis=0)).sum(axis=1) < .65
            indices = {tuple(p): i for i,p in enumerate(points.astype('f'))}
            protected.update(indices[tuple(p)] for p in coarse[sharp])
    anchors = protected | {0}
    if len(anchors) == 1:
        circle = _circle(points, tol)
        if circle is not None:
            (x,y),r = circle
            model = ('circle', x, y, r) if improve and not protected else None
            return [(x+r,y,1.), (x-r,y,1.)], model
        if improve and not protected:
            model = trace_fit.ellipse(points,tol)
            if model:
                return _dxf_path(model,tol), model
    # Start with four spans so even high tolerances cannot erase a small loop.
    if len(anchors) < 3:
        anchors.update([len(points)//4, len(points)//2, 3*len(points)//4])
    stops = sorted(anchors) + [len(points)]
    closed = np.vstack((points, points[0]))
    stack = list(zip(stops,stops[1:]))[::-1]
    result = []
    while stack:
        i,j = stack.pop()
        span = closed[i:j+1]
        bulge = _segment(span,tol)
        if bulge is not None:
            result.append((i,bulge))
            continue
        chord = span[-1]-span[0]
        errors = abs((span-span[0]) @ np.array([-chord[1],chord[0]]))
        split = int(errors.argmax())
        if split < len(span)*.1 or split > len(span)*.9:
            split = len(span)//2
        stack.extend([(i+split,j),(i,i+split)])
    if improve and tol > 0:
        path = trace_fit.simplify(points, result, protected, tol)
        if not protected:
            model = trace_fit.periodic_spline(points,path,tol)
            if model:
                return _dxf_path(model,tol), model
        return path, None
    return [(*points[i],b) for i,b in result], None


def _whole_curve(model):
    if model[0] == 'circle':
        _,x,y,r = model
        return Part.makeCircle(r, V(x,y,0))
    if model[0] == 'ellipse':
        _,x,y,a,b,theta = model
        center = V(x,y,0)
        c, s = math.cos(theta), math.sin(theta)
        return Part.Ellipse(center+V(a*c,a*s,0), center+V(-b*s,b*c,0), center).toShape()
    poles = [V(x,y,0) for x,y in model[1]]
    curve = Part.BSplineCurve()
    count = len(poles)+1
    curve.buildFromPolesMultsKnots(poles, [1]*count, list(range(count)), True, 3)
    return curve.toShape()


def _dxf_path(model,tol):
    # Keep the closed LWPOLYLINE contract. Reserve part of the tolerance
    # for approximating a native ellipse or periodic spline by DXF arcs.
    from .trace_fit import dxf_arcs
    return dxf_arcs(_whole_curve(model), .15*tol)


def _wire(path,model=None):
    if model:
        return Part.Wire([_whole_curve(model)])
    edges = []
    for (x,y,b), (u,v,_) in zip(path, path[1:]+path[:1]):
        p,q = V(x,y,0), V(u,v,0)
        if b:
            mid = V((x+u+b*(v-y))/2, (y+v-b*(u-x))/2, 0)
            edges.append(Part.Arc(p, mid, q).toShape())
        else:
            edges.append(Part.makeLine(p,q))
    return Part.Wire(edges)


def _validated(paths,models=None):
    wires = [_wire(path,models[i] if models else None) for i,path in enumerate(paths)]
    if not all(w.isClosed() and w.isValid() for w in wires):
        raise ValueError('A contour is open or invalid. Adjust line smoothing.')
    # A compound alone can be valid even if two distinct loops intersect.
    active = []
    for wire in sorted(wires, key=lambda w: w.BoundBox.XMin):
        active = [w for w in active if w.BoundBox.XMax >= wire.BoundBox.XMin]
        if any(w.BoundBox.intersect(wire.BoundBox) and w.distToShape(wire)[0] < 1e-7 for w in active):
            raise ValueError('Contours intersect. Reduce line smoothing or adjust the threshold.')
        active.append(wire)
    filled = Part.makeFace(wires, 'Part::FaceMakerBullseye')
    if not filled.Faces or not filled.isValid() or len(filled.Wires)!=len(paths):
        raise ValueError('Cannot form closed regions. Reduce smoothing or change the threshold.')
    return Part.makeCompound(wires),len(filled.Faces)


def trace(image, cfg):
    width,height,tol = cfg['width'], cfg['height'], cfg['tolerance']
    if not all(math.isfinite(n) and n>0 for n in (width,height)) or not math.isfinite(tol) or tol < 0:
        raise ValueError('Use positive image dimensions and nonnegative line smoothing.')
    if image.isNull() or image.width()*image.height() > 16_000_000:
        raise ValueError('Choose a readable image up to 16 megapixels. Crop or resize larger images.')
    gray = grayscale(image)
    automatic = _cutoff(gray)
    threshold = automatic if cfg['auto_threshold'] else cfg['threshold']
    span = _transition(gray,threshold)
    blur = min(20, int(math.ceil(span))) if cfg['auto_blur'] else cfg['blur']
    if not cfg['auto_blur'] and span > blur+.5:
        raise ValueError(f'Edges span about {math.ceil(span)} px. Increase blur tolerance or choose Auto.')
    scale = np.array((width/image.width(), -height/image.height()))
    contours = []
    for ring in _rings(gray,threshold,cfg['invert'],blur):
        if abs(cv.contourArea(ring.astype('f'))) < cfg['specks']:
            continue
        contours.append(ring*scale - [width/2, -height/2])
        if len(contours) > 512:
            raise ValueError('Too many contours. Increase the minimum region area.')
    if not contours:
        raise ValueError('No closed outlines found. Adjust the threshold or minimum region area.')

    def build(improve):
        paths, models = [], []
        segments = 0
        for points in contours:
            path,model = _fit(points,tol,cfg['corners'],max(abs(scale)),improve)
            paths.append(path)
            models.append(model)
            segments += len(path)
            if segments > 6000:
                raise ValueError('Too many segments. Increase line smoothing or filter smaller regions.')
        shape, regions = _validated(paths,models)
        if any(model and model[0] != 'circle' for model in models):
            _, exported = _validated(paths)
            if regions != exported:
                raise ValueError('DXF regions differ from the traced profile.')
        return Trace(shape, paths, regions, threshold, blur, models)

    if cfg.get('fit_version',2) >= 2 and tol > 0:
        try:
            return build(True)
        except (ValueError, Part.OCCError, cv.error, np.linalg.LinAlgError):
            # If simplification would touch a neighboring hole or make an
            # invalid wire, keep the original validated line/arc fit instead.
            pass
    return build(False)


def export_dxf(filename, paths, unit):
    """One closed LWPOLYLINE per loop, preserving circular arcs via bulges."""
    if unit not in ('mm','in') or not paths:
        raise ValueError('Select valid contours and DXF units.')
    factor = 25.4 if unit=='in' else 1.
    lines = ['0','SECTION','2','HEADER','9','$ACADVER','1','AC1015','9','$INSUNITS',
             '70','1' if unit=='in' else '4','0','ENDSEC',
             '0','SECTION','2','TABLES','0','TABLE','2','LAYER','70','1',
             '0','LAYER','100','AcDbSymbolTableRecord','100','AcDbLayerTableRecord',
             '2','0','70','0','62','7','6','CONTINUOUS','0','ENDTAB','0','ENDSEC',
             '0','SECTION','2','ENTITIES']
    for index,path in enumerate(paths,1):
        lines.extend(('0','LWPOLYLINE','5',format(index,'X'),'100','AcDbEntity','8','0',
                      '100','AcDbPolyline','90',str(len(path)),'70','1'))
        for x,y,b in path:
            lines.extend(('10',format(x/factor,'.15g'),'20',format(y/factor,'.15g'),'42',format(b,'.15g')))
    lines.extend(('0','ENDSEC','0','EOF',''))
    data = '\r\n'.join(lines).encode('ascii')
    file = QtCore.QSaveFile(str(filename))
    if not file.open(QtCore.QIODevice.WriteOnly) or file.write(data)!=len(data) or not file.commit():
        raise ValueError('Could not save the DXF. ' + file.errorString())
