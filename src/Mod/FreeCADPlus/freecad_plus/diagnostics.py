# SPDX-License-Identifier: LGPL-2.1-or-later
"""Local, bounded diagnostics. Reporting never alters or validates model geometry."""
from collections import OrderedDict, deque
from datetime import datetime, timezone
from functools import wraps
import json
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import sys
import threading
import time
import traceback
import uuid

import FreeCAD as App

_service = None
_local = threading.local()
last_failure = ''
MAX_BYTES = 5 * 1024 * 1024
MAX_FILES = 20
ERROR_PROPERTIES = {'GeometryError', 'ExtrudeError', 'RevolveError', 'LoftError',
                    'SweepError', 'HelixError', 'BooleanError', 'PlaneError',
                    'DressUpError', 'ThickenError', 'MeasurementError', 'PatchError'}


def safe(function):
    @wraps(function)
    def guarded(*args, **kwargs):
        global last_failure
        try:
            return function(*args, **kwargs)
        except Exception as error:
            last_failure = str(error)[:1000]
            return None
    return guarded


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec='milliseconds')


@safe
def document_info(doc):
    if doc is None:
        return None
    return dict(name=doc.Name, label=doc.Label, uid=str(doc.Uid),
                file=doc.FileName or None, unsaved=not bool(doc.FileName))


@safe
def object_info(obj, detail=False):
    if obj is None:
        return None
    result = dict(name=obj.Name, label=obj.Label, type=obj.TypeId, id=obj.ID,
                  document=document_info(obj.Document))
    if detail:
        result['state'] = list(obj.State)
        proxy = getattr(obj, 'Proxy', None)
        result['implementation'] = type(proxy).__module__ + '.' + type(proxy).__name__
        result['inputs'] = [object_info(o) for o in obj.OutList[:20]]
        owner = obj.getParentGeoFeatureGroup()
        if owner is not None:
            result['owner'] = object_info(owner)
    return result


def caller_context():
    """Read only known context handles; never serialize frame locals or model data."""
    obj = doc = task = None
    source = None
    frame = sys._getframe(1)
    try:
        for _ in range(14):
            if frame is None:
                break
            module = frame.f_globals.get('__name__', '')
            if module.startswith('freecad_plus.') and module not in (
                    __name__, 'freecad_plus.task_status'):
                if source is None:
                    source = dict(module=module, function=frame.f_code.co_name,
                                  line=frame.f_lineno)
                values = frame.f_locals
                current = values.get('task', values.get('self'))
                if current is not None and task is None:
                    task = current
                if doc is None:
                    value = values.get('doc')
                    if value is not None and hasattr(value, 'FileName'):
                        doc = value
                if obj is None:
                    for key in ('obj', 'feature', 'sketch', 'definition', 'owner'):
                        value = values.get(key)
                        if value is not None and hasattr(value, 'TypeId') and hasattr(value, 'Document'):
                            obj = value
                            break
            frame = frame.f_back
    finally:
        del frame
    if task is not None:
        if obj is None:
            for key in ('feature', 'existing', 'sketch', 'obj', 'owner', 'definition'):
                value = getattr(task, key, None)
                if value is not None and hasattr(value, 'TypeId') and hasattr(value, 'Document'):
                    obj = value
                    break
        value = getattr(task, 'doc', None)
        if doc is None and value is not None and hasattr(value, 'FileName'):
            doc = value
    return obj, doc, source


class QuietHandler(RotatingFileHandler):
    def handleError(self, record):
        global last_failure
        last_failure = str(sys.exc_info()[1])[:1000]


class Recorder:
    def __init__(self, directory, max_bytes=MAX_BYTES):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.session = uuid.uuid4().hex
        self.path = self.directory / ('errors-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')
                                      + '-' + str(os.getpid()) + '-' + self.session[:6] + '.jsonl')
        self.handler = QuietHandler(self.path, maxBytes=max_bytes, backupCount=2, encoding='utf-8')
        self.handler.setFormatter(logging.Formatter('%(message)s'))
        self.lock = threading.RLock()
        self.recent = deque(maxlen=15)
        self.seen = OrderedDict()
        self.failed_objects = {}
        self.missing_intersections = {}
        self.native_path = None
        self.native_offset = 0
        self.native_pending = ''
        self.native_message = ''
        self.native_level = None
        self.active_snapshot = document_info(App.ActiveDocument)
        self.report = None
        self.timer = None
        self.filter = None
        self.closed = False
        self.previous_hook = None
        self.previous_thread_hook = None
        self.prune()
        temporary = self.directory / ('latest-' + self.session + '.tmp')
        temporary.write_text(json.dumps(dict(log=str(self.path), session=self.session,
                                             pid=os.getpid(), started=stamp()), indent=2), encoding='utf-8')
        os.replace(temporary, self.directory/'latest.json')

    def prune(self):
        files = sorted(self.directory.glob('errors-*.jsonl*'), key=lambda p: p.stat().st_mtime, reverse=True)
        for path in files[MAX_FILES:]:
            if path == self.path:
                continue
            try:
                path.unlink()
            except OSError:
                pass  # Another process may still hold its active log open.

    @safe
    def record(self, event, message, *, level='error', obj=None, doc=None,
                operation=None, exc_info=None, infer=True, context=None, deduplicate=True):
        if self.closed or getattr(_local, 'writing', False):
            return
        _local.writing = True
        try:
            source = None
            main_thread = threading.current_thread() is threading.main_thread()
            if infer and main_thread:
                inferred_obj, inferred_doc, source = caller_context()
                obj = obj if obj is not None else inferred_obj
                doc = doc if doc is not None else inferred_doc
            if not main_thread:
                obj = doc = None  # Native document handles stay on the GUI thread.
            if obj is not None:
                doc = obj.Document
            if main_thread:
                self.active_snapshot = document_info(App.ActiveDocument)
            entry = dict(time=stamp(), session=self.session, pid=os.getpid(), event=event,
                         level=level, message=str(message)[:16000], operation=operation,
                         document=document_info(doc), feature=object_info(obj, True),
                         active_document=self.active_snapshot, source=source)
            # A native report has no reliable causal object. Label the active file
            # as capture context; never claim it owns a background error.
            entry['attribution'] = 'feature' if obj is not None else ('document' if doc is not None else 'active-context-only')
            if main_thread:
                import FreeCADGui as Gui
                try:
                    entry['workbench'] = Gui.activeWorkbench().name()
                    view = Gui.activeDocument().activeView() if Gui.activeDocument() else None
                    part = view.getActiveObject('part') if view else None
                    if part is not None:
                        entry['active_part'] = object_info(part)
                except Exception as error:
                    entry['gui_context_unavailable'] = str(error)[:500]
            if context:
                entry['context'] = context
            error = exc_info if exc_info is not None else sys.exc_info()
            if error[0] is not None:
                entry['exception'] = error[0].__name__
                entry['traceback'] = ''.join(traceback.format_exception(*error))[-24000:]
            with self.lock:
                if deduplicate:
                    key = (event, level, entry['message'], operation,
                           json.dumps(entry['document'], sort_keys=True), obj.Name if obj is not None else '',
                           json.dumps(source, sort_keys=True))
                    now = time.monotonic()
                    previous = self.seen.get(key)
                    if previous and now-previous[0] < 30:
                        self.seen[key] = (previous[0], previous[1]+1)
                        return
                    if previous and previous[1]:
                        entry['repeats_suppressed'] = previous[1]
                    self.seen[key] = (now, 0)
                    self.seen.move_to_end(key)
                    while len(self.seen) > 256:
                        self.seen.popitem(last=False)
                entry['recent_operations'] = list(self.recent)
                raw = logging.LogRecord('FreeCADPlusDiagnostics', logging.ERROR, '', 0,
                                        json.dumps(entry, ensure_ascii=False), (), None)
                self.handler.emit(raw)
        finally:
            _local.writing = False

    @safe
    def breadcrumb(self, operation, doc=None, obj=None):
        with self.lock:
            self.recent.append(dict(time=stamp(), operation=str(operation)[:250],
                                    document=document_info(doc), feature=object_info(obj)))

    @safe
    def slotChangedObject(self, obj, prop):
        if prop in ERROR_PROPERTIES and type(getattr(obj, prop, None)) is str:
            message = getattr(obj, prop)
            if message:
                self.record('plus_feature_error', message, obj=obj, operation=prop)

    @safe
    def check_intersections(self, obj):
        # Native Sketcher may retain the last computed point after its edge
        # disappears. Never interpret the placeholder as a new numbered edge.
        key = (str(obj.Document.Uid), obj.ID)
        lost = sorted({source.Label for source, subs in obj.PlusIntersectionSources
                       if any(sub.startswith('?') for sub in subs)})
        if not lost:
            self.missing_intersections.pop(key, None)
            return
        message = (f'{obj.Label} lost an intersection with {", ".join(lost)}. '
                   'The displayed intersection may be out of date. '
                   'Undo the deletion or reconnect the intersection before using this section.')
        if self.missing_intersections.get(key) != message:
            self.missing_intersections[key] = message
            self.record('missing_intersection', message, obj=obj, operation='PlusIntersectionSources',
                        level='warning', infer=False, deduplicate=False)
            App.Console.PrintWarning(message + '\n')

    @safe
    def slotFinishRestoreDocument(self, doc):
        for obj in doc.Objects:
            if hasattr(obj, 'PlusIntersectionSources'):
                self.check_intersections(obj)

    @safe
    def slotRecomputedDocument(self, doc):
        # Native state checking only: no shape validity tests, recursive graph
        # validation or additional recomputes are introduced by diagnostics.
        failed = {}
        for obj in doc.Objects:
            if hasattr(obj, 'PlusIntersectionSources'):
                self.check_intersections(obj)
            if 'Invalid' not in obj.State:
                continue
            key = (str(doc.Uid), obj.ID)
            message = obj.getStatusString()
            failed[key] = message
            if self.failed_objects.get(key) != message:
                self.record('recompute_error', message, obj=obj, doc=doc, infer=False)
        self.failed_objects = {key: value for key, value in self.failed_objects.items() if key[0] != str(doc.Uid)}
        self.failed_objects.update(failed)

    @safe
    def slotActivateDocument(self, doc):
        self.breadcrumb('Activate document', doc)

    @safe
    def slotOpenTransaction(self, doc, name):
        self.breadcrumb('Transaction: ' + str(name), doc)

    @safe
    def slotStartSaveDocument(self, doc, filename):
        self.breadcrumb('Save document', doc)

    @safe
    def slotDeletedDocument(self, doc):
        self.missing_intersections = {key: value for key, value in self.missing_intersections.items()
                                      if key[0] != str(doc.Uid)}
        self.failed_objects = {key: value for key, value in self.failed_objects.items() if key[0] != str(doc.Uid)}

    @safe
    def poll_native(self):
        if self.native_path is None or not self.native_path.exists():
            return
        size = self.native_path.stat().st_size
        if size < self.native_offset:
            self.flush_native()
            self.native_offset = 0
            self.native_pending = ''
        with self.native_path.open('rb') as stream:
            stream.seek(self.native_offset)
            value = stream.read(65536)
            self.native_offset = stream.tell()
        text = self.native_pending + value.decode('utf-8', errors='replace')
        lines = text.split('\n')
        self.native_pending = lines.pop()[-16000:]
        for line in lines:
            line = line.lstrip('\ufeff').rstrip('\r')
            prefix = next((p for p in ('Err:', 'Wrn:', 'Critical:', 'Msg:', 'Log:') if line.startswith(p)), None)
            if prefix:
                self.flush_native()
                self.native_level = {'Err:': 'error', 'Wrn:': 'warning', 'Critical:': 'critical'}.get(prefix)
                self.native_message = line if self.native_level else ''
            elif self.native_level:
                self.native_message = (self.native_message + '\n' + line)[-16000:]
        if self.native_offset >= size and not self.native_pending:
            self.flush_native()
        elif not value and self.native_pending:
            # PrintError need not end with a newline. Flush after one quiet poll.
            pending = self.native_pending
            self.native_pending = ''
            for prefix, level in (('Err:', 'error'), ('Wrn:', 'warning'), ('Critical:', 'critical')):
                if pending.startswith(prefix):
                    self.flush_native()
                    self.native_level = level
                    self.native_message = pending
                    break
            else:
                if self.native_level:
                    self.native_message += '\n' + pending
            self.flush_native()

    def flush_native(self):
        if self.native_level and self.native_message:
            self.record('native_console', self.native_message, level=self.native_level, infer=False,
                        context={'native_log': str(self.native_path), 'captured_by': 'log-tail'})
        self.native_message = ''
        self.native_level = None

    @safe
    def report_change(self, position, removed, added):
        if not added or self.report is None:
            return
        from PySide6 import QtGui
        cursor = QtGui.QTextCursor(self.report.document())
        cursor.setPosition(position)
        cursor.setPosition(min(position+added, position+16000), QtGui.QTextCursor.KeepAnchor)
        text = cursor.selectedText().replace('\u2029', '\n')
        if text.strip():
            self.record('native_report', text, level='report', infer=False,
                        context={'captured_by': 'report-view', 'severity': 'not-exposed'})

    @safe
    def attach_report(self):
        if self.native_path is not None or self.report is not None:
            return
        import FreeCADGui as Gui
        from PySide6 import QtWidgets
        for widget in Gui.getMainWindow().findChildren(QtWidgets.QTextEdit):
            if widget.inherits('Gui::DockWnd::ReportOutput'):
                self.report = widget
                widget.document().contentsChange.connect(self.report_change)
                break

    @safe
    def poll(self):
        self.active_snapshot = document_info(App.ActiveDocument)
        self.poll_native()
        self.attach_report()

    @safe
    def close(self):
        if self.closed:
            return
        self.poll_native()
        self.poll_native()  # Flush a final unterminated console message.
        self.flush_native()
        self.record('session_end', 'FreeCAD Plus diagnostics stopped', level='info', infer=False)
        self.closed = True
        if self.timer is not None:
            self.timer.stop()
        if self.report is not None:
            try:
                self.report.document().contentsChange.disconnect(self.report_change)
            except RuntimeError:
                pass
        if self.filter is not None:
            from PySide6 import QtWidgets
            QtWidgets.QApplication.instance().removeEventFilter(self.filter)
        try:
            App.removeDocumentObserver(self)
        except Exception:
            pass
        if sys.excepthook == self.exception_hook:
            sys.excepthook = self.previous_hook
        if threading.excepthook == self.thread_hook:
            threading.excepthook = self.previous_thread_hook
        self.handler.close()

    def exception_hook(self, kind, value, tb):
        self.record('unhandled_python', str(value), exc_info=(kind, value, tb))
        if self.previous_hook:
            self.previous_hook(kind, value, tb)

    def thread_hook(self, args):
        self.record('unhandled_thread', str(args.exc_value), infer=False,
                    exc_info=(args.exc_type, args.exc_value, args.exc_traceback))
        if self.previous_thread_hook:
            self.previous_thread_hook(args)


@safe
def task_issue(issue, operation):
    """The panel already filtered redraws. Never merge independent attempts or tasks."""
    if _service is None or not issue.message.strip():
        return
    pending = issue.pending and not issue.action
    _service.record('plus_task_input' if pending else 'plus_task_error', issue.message,
                    level='info' if pending else 'error', operation=operation,
                    context=dict(section=issue.section, field=issue.field, action=issue.action),
                    deduplicate=False)


@safe
def report(message, *, event='plus_error', obj=None, doc=None, operation=None, level='error', context=None):
    if _service is not None and str(message).strip():
        _service.record(event, message, obj=obj, doc=doc, operation=operation, level=level, context=context)


@safe
def breadcrumb(operation, task=None, doc=None):
    if _service is not None:
        feature = getattr(task, 'feature', getattr(task, 'sketch', None)) if task is not None else None
        _service.breadcrumb(operation, doc or getattr(task, 'doc', None), feature)


@safe
def install():
    global _service
    if _service is not None:
        return _service
    native = App.ConfigGet('LoggingFileName')
    directory = (Path(native).parent/'diagnostics' if native else
                 Path(App.getUserAppDataDir())/'FreeCADPlus'/'logs')
    service = Recorder(directory)
    _service = service
    service.previous_hook = sys.excepthook
    service.previous_thread_hook = threading.excepthook
    sys.excepthook = service.exception_hook
    threading.excepthook = service.thread_hook
    App.addDocumentObserver(service)
    from PySide6 import QtCore, QtWidgets
    class DialogObserver(QtCore.QObject):
        @safe
        def eventFilter(self, widget, event):
            if (event.type() == QtCore.QEvent.Show and isinstance(widget, QtWidgets.QMessageBox)
                    and widget.icon() in (QtWidgets.QMessageBox.Warning, QtWidgets.QMessageBox.Critical)):
                service.record('warning_dialog', widget.text() + '\n' + widget.informativeText(),
                               operation=widget.windowTitle(), level='warning')
            return False
    app = QtWidgets.QApplication.instance()
    service.filter = DialogObserver(app)
    app.installEventFilter(service.filter)
    if native and Path(native).is_file():
        service.native_path = Path(native)
        # Include a bounded startup tail, explicitly marked as capture context.
        service.native_offset = max(0, service.native_path.stat().st_size-65536)
    service.timer = QtCore.QTimer(app)
    service.timer.timeout.connect(service.poll)
    service.timer.start(1000)
    app.aboutToQuit.connect(service.close)
    service.record('session_start', 'FreeCAD Plus diagnostics started', level='info', infer=False,
                   context={'version': list(App.Version()), 'native_log': native or None,
                            'log': str(service.path), 'max_file_bytes': MAX_BYTES})
    service.poll()
    return service
