# SPDX-License-Identifier: LGPL-2.1-or-later
"""Task-owned input highlighting, separate from Sketcher's persistent selection."""
from contextlib import contextmanager
from functools import wraps
import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore

_generation = 0
_sketch_inputs = None


def generation():
    return _generation


def invalidate():
    global _generation
    _generation += 1


def snapshot():
    return [(e.DocumentName, e.ObjectName, sub) for e in Gui.Selection.getSelectionEx('*', 0)
            for sub in e.SubElementNames or ('',)]


@contextmanager
def guarded(task):
    # Clearing the native selection must not clear a stored origin/reference or
    # trigger a second collector delivery through synchronous notifications.
    saved = {}
    for key in ('busy', 'internal_selection', 'selecting', 'syncing'):
        if hasattr(task, key):
            saved[key] = getattr(task, key)
            setattr(task, key, True)
    try:
        yield
    finally:
        for key, value in saved.items():
            setattr(task, key, value)


def clear_native(task=None):
    with guarded(task):
        Gui.Selection.clearSelection()
        Gui.Selection.clearPreselection()


def changed(task):
    session = getattr(task, '_input_selection', None)
    if session is not None and not session.closed:
        session.refresh()


def picked(method):
    """Every delivered pick is consumed, including rejected and duplicate picks."""
    @wraps(method)
    def run(task, doc, name, sub, *args):
        if getattr(task, 'closed', False):return
        try:
            return method(task, doc, name, sub, *args)
        finally:
            with guarded(task):
                Gui.Selection.removeSelection(doc, name, sub)
            changed(task)
    return run


def consumed(method):
    """Deferred collectors read native selection before releasing their batch."""
    @wraps(method)
    def run(task, *args, **kwargs):
        if getattr(task, 'closed', False):return
        try:
            return method(task, *args, **kwargs)
        finally:
            clear_native(task)
            changed(task)
    return run


def completed(task):
    invalidate()
    timer = getattr(task, 'pick_timer', None)
    if timer is not None:
        timer.stop()
    pending = getattr(task, 'pending', None)
    if isinstance(pending, (list, set)):
        pending.clear()
    clear_native(task)
    changed(task)


def applied(method):
    @wraps(method)
    def run(task, *args, **kwargs):
        result = method(task, *args, **kwargs)
        if result is not False:
            completed(task)
        return result
    return run


def references(task):
    """Read accepted collector state, never infer eligibility from ambient picks."""
    module = type(task).__module__.rsplit('.', 1)[-1]
    if module == 'appearance_task':
        # Its established face overlay keeps its contrast/hover behavior.
        return [(obj, '') for obj, face in task.targets() if face is None]
    if hasattr(task, 'selection_references'):
        return list(dict.fromkeys(task.selection_references()))
    values = []
    def add(value):
        if isinstance(value, dict):
            for item in value.values():add(item)
        elif isinstance(value, (tuple, list)):
            if len(value) == 2 and hasattr(value[0], 'TypeId'):
                obj, sub = value
                if isinstance(sub, str):values.append((obj, sub))
                elif isinstance(sub, (tuple, list)):
                    for text in sub:
                        if isinstance(text, str):values.append((obj, text))
            else:
                for item in value:add(item)
    for key in ('refs', 'links', 'origin_refs', 'axis_refs', 'plane_ref'):
        add(getattr(task, key, ()))
    target = getattr(task, 'target', None)
    if hasattr(target, 'TypeId'):values.append((target, ''))
    else:add(target)
    for step in getattr(getattr(task, 'form', None), 'steps', ()):
        add(getattr(step, 'ref', None))
    if module == 'operation_task':add(task.selection)
    if module == 'movement':
        from . import document, hierarchy, panel
        root = document.validate(task.doc) if task.assembly_path else panel.lookup(task.assembly_ref)
        for path in task.paths:
            values.append((root, hierarchy.subname(tuple(panel.lookup(r) for r in (*task.assembly_path, *path)))))
    return list(dict.fromkeys(values))


class Session(QtCore.QObject):
    def __init__(self, task, highlight):
        super().__init__(Gui.getMainWindow())
        self.task = task
        gui = Gui.activeDocument()
        self.view = getattr(task, 'view', None) or (gui.activeView() if gui else None)
        self.scene = self.view.getSceneGraph() if self.view else None
        from .vertex_hover import Hints
        self.hints = (Hints(task, self.view, self) if hasattr(task, 'accepts_vertices')
                      and hasattr(self.view, 'graphicsView') else None)
        self.highlight = highlight
        self.node = None
        self.key = None
        self.closed = False
        self.dirty = True
        self.timer = QtCore.QTimer(self)
        self.timer.setInterval(100)
        self.timer.timeout.connect(self.refresh)
        App.addDocumentObserver(self)
        self.timer.start()

    def slotChangedObject(self, *args):self.dirty = True
    def slotRecomputedDocument(self, *args):self.dirty = True

    def clear(self):
        if self.node is not None:
            if self.scene.findChild(self.node) >= 0:self.scene.removeChild(self.node)
            self.node = None

    def refresh(self):
        if self.closed:return
        if getattr(self.task, 'closed', False):
            self.close();return
        if self.hints and self.hints.points and not self.task.accepts_vertices():
            self.hints.clear()
        if not self.highlight or self.scene is None:return
        try:
            from .appearance_highlight import preferences
            refs = references(self.task)
            selected, color, _, _ = preferences()
            key = (selected, color, tuple((o.Document.Name, o.Name, o.ID, sub) for o, sub in refs))
            if key == self.key and not self.dirty:return
            self.key = key;self.dirty = False
            self.clear()
            if not selected or not refs:return
            self.draw(refs, color)
        except (RuntimeError, ReferenceError, ValueError, AttributeError):
            self.clear()  # The task's validator reports stale/deleted inputs.

    def draw(self, refs, packed):
        import Part
        from pivy import coin
        from . import document, editing, planes, panel
        from .appearance_highlight import outline
        task = self.task
        owner = getattr(task, 'owner', getattr(task, 'definition', None))
        host = getattr(task, 'doc', getattr(task, 'host', App.ActiveDocument))
        try:
            current, path = editing.context_path(host, allow_native=True)
            if owner is None:owner = current
            frame = editing.world_placement(host, getattr(task, 'path', path))
        except (ValueError, RuntimeError):frame = App.Placement()
        draw_refs = [(obj, sub, None, None) for obj, sub in refs]
        if type(task).__module__.endswith('.appearance_task'):
            from .appearance_highlight import routes
            owner = panel.lookup(task.owner_ref)
            draw_refs = [(obj, sub, root, path) for obj, sub in refs
                         for root, path in routes(task, owner, obj, None)]
        node = coin.SoSeparator();node.setName('FreeCADPlusTaskInputs')
        pick = coin.SoPickStyle();pick.style = coin.SoPickStyle.UNPICKABLE;node.addChild(pick)
        light = coin.SoLightModel();light.model = coin.SoLightModel.BASE_COLOR;node.addChild(light)
        material = coin.SoMaterial();material.diffuseColor = tuple((packed >> s & 255)/255. for s in (24,16,8))
        material.transparency = 0;material.setOverride(True)
        style = coin.SoDrawStyle();style.lineWidth = 3;style.pointSize = 6;node.addChild(style)
        offset = coin.SoPolygonOffset();offset.factor = -1;offset.units = -1
        depth = coin.SoDepthBuffer();depth.write = False
        for obj, sub, occurrence, path in draw_refs:
            try:
                route = document.owned_path(owner, obj) if owner is not None else None
                if route and any(not child.Visibility for child in route):continue
                if not sub and obj.isDerivedFrom('Mesh::Feature'):
                    points, facets = obj.Mesh.Topology
                    transform = App.Placement()
                    if occurrence is not None:
                        transform = occurrence.getSubObject(path, 3).multiply(obj.Placement.inverse())
                    elif route:
                        local = owner.getSubObject(''.join(child.Name+'.' for child in route), 3)
                        transform = frame.multiply(owner.Placement.inverse()).multiply(local).multiply(obj.Placement.inverse())
                    branch = coin.SoSeparator();branch.addChild(material);branch.addChild(offset);branch.addChild(depth)
                    coords = coin.SoCoordinate3()
                    coords.point.setValues(0, len(points), [tuple(transform.multVec(p)) for p in points])
                    branch.addChild(coords)
                    triangles = coin.SoIndexedFaceSet()
                    indices = [index for face in facets for index in (*face, -1)]
                    triangles.coordIndex.setValues(0, len(indices), indices);branch.addChild(triangles)
                    node.addChild(branch);continue
                if occurrence is not None:
                    shape = Part.getShape(occurrence, path, needSubElement=True)
                elif route:
                    if len(route)==1 and obj.TypeId=='App::Link' and sub and obj.LinkedObject:
                        from .derived_geometry import linked_shape
                        shape=linked_shape(obj,sub)
                    else:
                        shape = planes.shape(owner, (obj, sub))
                    shape.Placement = frame.multiply(shape.Placement)
                else:
                    shape = Part.getShape(obj, sub, needSubElement=True)
                if shape.isNull() or shape.BoundBox.DiagonalLength > 1e6:continue
                branch = coin.SoSeparator()
                branch.addChild(material);branch.addChild(offset);branch.addChild(depth)
                # SoInput borrows this memory. Large assembly highlights can
                # release/reuse a temporary string before Coin finishes reading.
                buffer = shape.writeInventor()
                source = coin.SoInput();source.setBuffer(buffer)
                branch.addChild(coin.SoDB.readAll(source))
                node.addChild(branch)
                if shape.Faces:node.addChild(outline(shape, packed))
            except (RuntimeError, ReferenceError, ValueError, AttributeError, Part.OCCError):
                continue
        self.scene.addChild(node);self.node = node

    def close(self):
        if self.closed:return
        self.closed = True;self.timer.stop();self.clear()
        if self.hints is not None:self.hints.close()
        App.removeDocumentObserver(self)
        self.deleteLater()


def begin(task, *, highlight=None):
    if getattr(task, '_input_selection', None) is not None:return
    invalidate()
    # These established collectors already own profile/target/plane overlays.
    if highlight is None:
        from .extrude_task import ExtrudeTask
        from .plane_task import PlaneTask
        highlight = not isinstance(task, (ExtrudeTask, PlaneTask))
    task._input_selection = Session(task, highlight)
    clear_native(task)
    changed(task)


def end(task):
    session = getattr(task, '_input_selection', None)
    if session is None:return
    session.close()
    task._input_selection = None
    invalidate()
    clear_native(task)


def capture_sketch_inputs():
    """Called before ActivateHandler purges the old native sketch selection."""
    global _sketch_inputs
    gui = Gui.activeDocument();edit = gui.getInEdit() if gui else None
    _sketch_inputs = (edit.Object if edit else None, snapshot())


def take_sketch_inputs(sketch):
    global _sketch_inputs
    pending, _sketch_inputs = _sketch_inputs, None
    return pending[1] if pending is not None and pending[0] == sketch else snapshot()
