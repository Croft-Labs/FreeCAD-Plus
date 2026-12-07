# SPDX-License-Identifier: LGPL-2.1-or-later
"""Shared joint controls; native solver, rollback and expression bindings remain authoritative."""
from PySide6 import QtCore, QtWidgets
from .native_panel import NativePanel
from .remaining import groups


def install(task):
    from .. import result_names, constraint_task
    native_commit=task.commit;native_cancel=task.reject
    accepted=[False]
    task.names=result_names.Names(task.form.layout(),task.owner,feature=task.joint,base='Constraint')
    task.jForm.jointType.currentIndexChanged.connect(
        lambda:task.names.sync([('result','Result name',task.joint.Label)]))
    def commit():
        label=task.names.value()
        previous=task.joint.Label
        task.joint.Label=label
        if native_commit() is not True:
            task.joint.Label=previous
            return False
        accepted[0]=True
        return True
    def close():
        if not accepted[0]:return native_cancel()
        task.deactivate()
        return True
    def reset():
        if not ui.finishing:
            index=task.jForm.jointType.currentIndex()
            # Native acceptance closes its transaction and dialog. Start a fresh
            # draft only after that close, so Cancel cannot undo the last Apply.
            def restart():
                if ui.closed:return
                task.deactivate();ui.closed=True
                constraint_task.open_task(index,after_apply=True)
            QtCore.QTimer.singleShot(0,restart)
    ui=groups(NativePanel(task,commit=commit,pending=lambda:not accepted[0] and (bool(task.refs) or not task.after_apply),close=close,
                          reset=reset,status=task.status,title='Constraint'))
    def clear_refs():
        task.refs=[];task.updateJoint()
        from .. import task_selection
        task_selection.changed(task)
    ui.picker('references',task.jForm.featureList,references=lambda:task.refs,
              remove=lambda:task._removeSelectedItems(task.jForm.featureList.selectedIndexes()),clear=clear_refs)
    for name in ('angleSpinbox','distanceSpinbox','distanceSpinbox2','offsetSpinbox','rotationSpinbox',
                 'limitLenMinSpinbox','limitLenMaxSpinbox','limitRotMinSpinbox','limitRotMaxSpinbox'):
        field=getattr(task.jForm,name,None)
        if field is not None:
            ui.dimension(name,field);ui.follow_native_visibility(field)
    task.adaptUi()
    return ui
