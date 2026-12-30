# SPDX-License-Identifier: LGPL-2.1-or-later
"""Per-feature edit scenes, independent of geometry dependencies and preview masks.

References are local object names plus native IDs, never links (which would add
dependency cycles). Only owned geometry is visited; linked definitions are not
traversed. Normal document visibility is restored before a modeling transaction.
"""
import json
from functools import wraps
import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore
from . import document
from .sketch_visibility import temporary_visibility

PROPERTY = 'PlusEditVisibility'
_active = None


def objects(owner):
    result = []
    def visit(parent):
        for obj in document.owned_children(parent):
            if obj not in result:
                result.append(obj)
                visit(obj)
    visit(owner)
    return result


def snapshot(owner):
    return {obj: bool(obj.Visibility) for obj in objects(owner) if hasattr(obj, 'Visibility')}


def read(feature, owner):
    try:
        data = json.loads(getattr(feature, PROPERTY, '') or '{}')
        if data.get('version') != 1:
            return {}
        members = {obj.Name: obj for obj in objects(owner)}
        return {members[name]: bool(record['visible']) for name, record in data['objects'].items()
                if name in members and members[name].ID == record['id'] and members[name] != feature}
    except (ValueError, KeyError, TypeError):
        return {}  # Missing/unknown metadata never guesses an old scene.


def write(feature, states):
    members = {}
    for obj, shown in states.items():
        try:
            # A pattern edit can retire a body during sketch exit. Its
            # undoable native object may still exist without a document name.
            if (obj != feature and obj.Document == feature.Document and obj.Name
                    and feature.Document.getObject(obj.Name) == obj):
                members[obj.Name] = dict(id=obj.ID, visible=shown)
        except (ReferenceError, RuntimeError):
            pass
    text = json.dumps(dict(version=1, objects=members), sort_keys=True)
    if getattr(feature, PROPERTY, '') == text:
        return
    if PROPERTY not in feature.PropertiesList:
        # Output metadata must not make the feature depend on its later history.
        feature.addProperty('App::PropertyString', PROPERTY, 'Plus', '', 8)
        feature.setEditorMode(PROPERTY, 2)
    setattr(feature, PROPERTY, text)


def remap(old, new, mapping):
    if PROPERTY not in old.PropertiesList:
        return
    try:
        data = json.loads(getattr(old, PROPERTY) or '{}')
        records = {}
        for name, record in data.get('objects', {}).items():
            source = old.Document.getObject(name)
            copied = mapping.get(source)
            if copied is not None and source.ID == record['id']:
                records[copied.Name] = dict(id=copied.ID, visible=record['visible'])
        setattr(new, PROPERTY, json.dumps(dict(version=1, objects=records), sort_keys=True))
    except (ValueError, KeyError, TypeError):
        setattr(new, PROPERTY, '')


class Session:
    def __init__(self, token, owner, feature=None, native=False, saved=None):
        self.token, self.owner, self.feature = token, owner, feature
        self.document = owner.Document
        self.host = Gui.activeDocument().Document
        self.native = native
        self.saved = snapshot(owner) if saved is None else dict(saved)
        self.desired = dict(self.saved)
        restored = read(feature, owner)
        if restored and native and feature.isDerivedFrom('Sketcher::SketchObject'):
            # Later sketches and reference planes belong to the modeling view
            # until explicitly shown in this saved sketch scene.
            for obj in self.saved:
                if obj != feature and obj not in restored and (
                        obj.isDerivedFrom('Sketcher::SketchObject') or obj.TypeId == 'Image::ImagePlane'):
                    restored[obj] = False
        self.desired.update(restored)
        self.choices = {obj for obj, shown in restored.items() if not shown}
        self.history_group_visibility = None
        self.busy = False
        self.closed = False
        self.entered = not native
        self.committing = 0
        self.cancelled = False
        self.native_saved = False
        self.initial_scene = dict(self.desired)
        self.transient = []
        self.pending = set()
        App.addDocumentObserver(self)
        Gui.addDocumentObserver(self)

    def presentation(self):
        return None if self.native else getattr(self.token, 'presentation', None)

    def apply(self):
        self.busy = True
        try:
            presentation = self.presentation()
            if presentation is not None:
                presentation.desired.update(self.desired)
                presentation.manual.update(obj for obj in self.choices if obj != self.feature)
                presentation.apply()
            else:
                for obj, shown in self.desired.items():
                    if self.native and obj == self.feature:
                        continue
                    try: temporary_visibility(obj, shown)
                    except (ReferenceError, RuntimeError, NameError): pass
                origins = getattr(self.token, 'origin_visibility', None) if not self.native else None
                if origins is not None:
                    origins.apply()
        finally:
            self.busy = False

    def restore(self):
        self.busy = True
        try:
            for obj, shown in self.saved.items():
                try: temporary_visibility(obj, shown)
                except (ReferenceError, RuntimeError, NameError): pass
        finally:
            self.busy = False

    def toggle(self, routes, shown):
        changed = dict.fromkeys(obj for route in routes for obj in (route if shown else route[-1:]))
        for obj in changed:
            if self.native and obj == self.feature:
                continue
            if obj in self.saved:
                self.pending.discard(obj)
                self.desired[obj] = shown
                self.choices.add(obj)
                origins = getattr(self.token, 'origin_visibility', None) if not self.native else None
                if origins is not None and obj in origins.saved:
                    origins.manual.add(obj)
        self.apply()

    def slotChangedObject(self, obj, prop):
        if self.closed or self.busy or prop != 'Visibility':return
        provider = obj
        try:obj = getattr(provider, 'Object', provider)
        except (RuntimeError, ReferenceError):return  # Native view provider teardown.
        if obj not in self.desired:
            return
        # Native teardown has already cleared editDocument; ignore TempoVis's
        # restoration. Explicit eyes/Space still update the edit scene live.
        if self.native and (not self.entered or not Gui.editDocument()):
            return
        if 'NoModify' not in provider.getPropertyStatus('Visibility'):
            if self.native:
                # TempoVis restores on the resetEdit call stack. Sample user
                # visibility changes after the event, never that teardown.
                if not self.pending:
                    QtCore.QTimer.singleShot(0, self.flush_visibility)
                self.pending.add(obj)
                return
            self.desired[obj] = bool(obj.Visibility)
            self.choices.add(obj)
            presentation = self.presentation()
            if presentation is not None:
                presentation.desired[obj] = self.desired[obj]
                presentation.manual.add(obj)

    def flush_visibility(self):
        pending, self.pending = self.pending, set()
        if self.closed or self.busy or not Gui.editDocument():
            return
        for obj in pending:
            try:
                if obj != self.feature:
                    self.desired[obj] = bool(obj.Visibility)
                    self.choices.add(obj)
            except (ReferenceError, RuntimeError, NameError):
                pass

    def close(self):
        if self.closed:
            return
        self.closed = True
        from . import task_selection
        task_selection.end(self)
        App.removeDocumentObserver(self)
        Gui.removeDocumentObserver(self)
        try:
            self.restore()
        finally:
            for provider, prop in self.transient:
                try:
                    provider.setPropertyStatus(prop, '-NoModify')
                except (ReferenceError, RuntimeError):
                    pass  # The native edit may have deleted the sketch.

    def slotInEdit(self, view):
        native_enter(view.Object)

    def slotResetEdit(self, view):
        native_end(view.Object)

    def slotDeletedDocument(self, doc):
        if not self.closed and doc in (self.document, self.host):
            end(self.token)

    def slotAbortTransaction(self, doc):
        if self.native and doc == self.owner.Document and not self.feature.isDerivedFrom('Sketcher::SketchObject'):
            self.cancelled = True

    def slotBeforeCloseTransaction(self, abort):
        # Join the native commit. Sketch commands also close transactions
        # while drawing, so wait for the final recompute during resetEdit.
        if (self.native and self.entered and not self.closed and not abort
                and (not self.feature.isDerivedFrom('Sketcher::SketchObject') or not Gui.editDocument())
                and self.feature.Document.HasPendingTransaction):
            if self.desired != self.initial_scene:
                write(self.feature, self.desired)
            self.native_saved = True

    def slotStartSaveDocument(self, doc, *args):
        if doc == self.owner.Document and not self.closed:
            self.restore()

    def slotFinishSaveDocument(self, doc, *args):
        if doc == self.owner.Document and not self.closed:
            self.apply()


def begin(task, owner=None, saved=None):
    global _active
    if _active is not None:
        return _active if _active.token is task else None
    owner = owner or getattr(task, 'owner', None) or getattr(task, 'definition', None)
    # Sketch subtools share the native sketch session, never replace it.
    if owner is None or not (hasattr(task, 'feature') or hasattr(task, 'existing')):
        return None
    _active = Session(task, owner, getattr(task, 'feature', getattr(task, 'existing', None)), saved=saved)
    if _active.feature is not None:
        _active.apply()
    return _active


def end(task):
    global _active
    if _active is not None and _active.token is task:
        session, _active = _active, None
        session.close()


def session_for(owner):
    return _active if _active is not None and _active.owner == owner else None


def toggle(owner, routes, shown):
    session = session_for(owner)
    if session is None:
        return False
    session.toggle(routes, shown)
    return True


def native_begin(owner, feature):
    global _active
    previous = _active
    inherited = None
    if previous is not None:
        if not getattr(previous.token, '_continue_history', False):
            return
        inherited = dict(previous.desired)
        end(previous.token)
    _active = Session(feature, owner, feature, native=True)
    if feature.isDerivedFrom('Sketcher::SketchObject'):
        # Entering Sketcher reveals the sketch, sets up clipping and
        # refreshes the solver's read-only result even without a geometry edit.
        for provider, prop in ((feature.ViewObject, 'TempoVis'), (feature.ViewObject, 'SectionView'),
                               (feature.ViewObject, 'Visibility'), (feature, 'Visibility'),
                               (feature, 'FullyConstrained')):
            if 'NoModify' not in provider.getPropertyStatus(prop):
                provider.setPropertyStatus(prop, 'NoModify')
                _active.transient.append((provider, prop))
    if inherited is not None:
        _active.desired.update(inherited)


def native_enter(feature):
    if _active is not None and _active.native and _active.feature == feature:
        _active.entered = True
        _active.apply()
        if not feature.isDerivedFrom('Sketcher::SketchObject'):
            from . import task_selection
            task_selection.begin(_active, highlight=False)


def native_create_prepare(task):
    session = _active
    if session is not None and session.token is task:
        session.restore()
        session.busy = True
        # Failed native validation also returns to the same edit scene.
        def resume():
            session.busy = False
            if not session.closed:
                session.apply()
        QtCore.QTimer.singleShot(0, resume)


def native_created(task, feature):
    session = _active
    if session is not None and session.token is task:
        write(feature, session.desired)
        session.saved = snapshot(session.owner)


def native_end(feature):
    session = _active
    if session is None or not session.native or session.feature != feature:
        return
    try:
        # Sketcher's Exit Sketch closes, rather than cancels, its native editor.
        if not session.cancelled and not session.native_saved and session.desired != session.initial_scene:
            with document.visibility_transaction(feature.Document, 'Save editing visibility'):
                write(feature, session.desired)
    finally:
        end(feature)


def before_transaction(doc):
    session = _active
    if (session is None or session.native or not session.committing
            or session.owner.Document != doc or session.busy):
        return None
    before = {obj.ID for obj in doc.Objects}
    context = dict(session.desired)
    session.restore()
    session.busy = True
    return session, before, context


def committing(method):
    """Only an explicit Done/Apply saves a scene, not intermediate field edits."""
    @wraps(method)
    def run(task, *args, **kwargs):
        session = _active if _active is not None and _active.token is task else None
        if session is not None:
            session.committing += 1
        from . import diagnostics
        operation = type(task).__name__ + '.' + method.__name__
        diagnostics.breadcrumb(operation, task)
        try:
            planes = getattr(task, 'plane_session', None)
            if planes and (planes.token is not None or planes.original):
                result = planes.commit(method, *args, **kwargs)
            else:
                result = method(task, *args, **kwargs)
            if result is False:
                diagnostics.report('Operation was not accepted; see its preceding validation error.',
                                   event='plus_apply_rejected', operation=operation, level='warning')
            else:
                from . import task_selection
                task_selection.completed(task)
            return result
        except Exception as error:
            diagnostics.report(error, event='plus_apply_exception', operation=operation)
            raise
        finally:
            if session is not None:
                session.committing -= 1
    return run


def save_transaction(token):
    if token is None:
        return
    session, before, context = token
    # Both halves of Trim/Slice and every pattern/derived result get the scene.
    outputs = [obj for obj in document.history(session.token.doc, session.owner) if obj.ID not in before]
    feature = getattr(session.token, 'feature', getattr(session.token, 'existing', None))
    if feature is not None and feature not in outputs:
        outputs.append(feature)
    for feature in outputs:
        write(feature, context)


def after_transaction(token, committed):
    if token is None:
        return
    session, before, context = token
    if committed:
        session.saved = snapshot(session.owner)
        presentation = session.presentation()
        if presentation is not None:
            presentation.saved = dict(session.saved)
    session.busy = False
    if not session.closed:
        session.apply()
