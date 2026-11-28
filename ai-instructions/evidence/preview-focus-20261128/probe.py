import json,os,time,traceback,unittest
from pathlib import Path
from unittest.mock import patch
from PySide6 import QtWidgets
from TestExtrudeWorkflow import TestExtrudeWorkflow
from freecad_plus import extrude_task,quantity_fields

class FocusProbe(unittest.TestCase):
    def test_original_with_focus_trace(self):
        method=os.environ.get('PLUS_FOCUS_CASE','test_shared_task_prefill_blur_manual_and_cancel')
        case=TestExtrudeWorkflow(method)
        events=[];start=time.monotonic()
        def name(obj):
            if obj is None:return None
            return obj.metaObject().className()+':'+obj.objectName()+':'+str(obj.property('text'))+':parent='+str(obj.parent().metaObject().className() if obj.parent() else None)
        def event(kind,**values):events.append(dict(ms=round((time.monotonic()-start)*1000,2),kind=kind,**values))
        def focus(old,new):event('focus',old=name(old),new=name(new))
        app=QtWidgets.QApplication.instance();app.focusChanged.connect(focus)
        render=extrude_task.ExtrudeTask.render;commit=extrude_task.ExtrudeTask.commit_numbers
        def traced_render(task,*args):
            event('render',revision=task.revisions,focus=name(app.focusWidget()),stack=traceback.format_stack(limit=9))
            return render(task,*args)
        def traced_commit(task,*args):
            event('commit',focus=name(app.focusWidget()),sender=name(task.sender()))
            return commit(task,*args)
        blur=quantity_fields.QuantityNumber.focusOutEvent
        def traced_blur(field,ev):
            event('blur',reason=str(ev.reason()),field=name(field),focus=name(app.focusWidget()),stack=traceback.format_stack(limit=7))
            return blur(field,ev)
        case.setUp()
        try:
            with patch.object(extrude_task.ExtrudeTask,'render',traced_render),patch.object(extrude_task.ExtrudeTask,'commit_numbers',traced_commit),patch.object(quantity_fields.QuantityNumber,'focusOutEvent',traced_blur):
                getattr(case,method)()
        finally:
            case.tearDown();app.focusChanged.disconnect(focus)
            (Path(os.environ['PLUS_TEST_DIR'])/'focus-trace.json').write_text(json.dumps(events,indent=2))
