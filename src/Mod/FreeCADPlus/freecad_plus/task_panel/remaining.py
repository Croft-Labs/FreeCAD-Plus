# SPDX-License-Identifier: LGPL-2.1-or-later
"""Explicit opt-in adapters for non-modeling and native-command task forms."""
from PySide6 import QtWidgets
from .native_panel import NativePanel


def groups(ui):
    # Snapshot before inserting shared sections; retain checkable groups and tabs.
    for group in tuple(ui.form.findChildren(QtWidgets.QGroupBox)):
        if group.layout() is not None and group.title():ui.section(group)
    return ui


def mesh(task):
    ui=groups(NativePanel(task,commit=task.apply,pending=lambda:bool(task.refs),title='Mesh settings'))
    ui.picker('sources',task.form.sources,references=lambda:task.refs,remove=task.remove,clear=task.clear,buttons=(task.form.remove,task.form.clear))
    # The compact mesher fields drive the native advanced controls. Wrap those
    # authoritative visible inputs, not their hidden advanced-page mirrors.
    task.form._shared_fields=lambda:mesh_dimensions(task)
    mesh_dimensions(task)
    return ui


def mesh_dimensions(task):
    ui=task.shared_panel
    ui.dimensions=None;ui.editors.clear();ui.errors._field_messages.clear()
    for name,field in task.form.controls.items():
        if hasattr(field,'editingFinished') and field.property('rawValue') is not None:
            ui.dimension(name,field)


def measurement(task):
    popup=task.field is not None
    ui=NativePanel(task,commit=task.apply,pending=lambda:bool(task.refs or task.points),title='Measurement',
                   done=task.accept if popup else None,apply_visible=not popup)
    ui.picker('sources',task.form.picks,references=lambda:task.refs,remove=task.remove,clear=task.clear,buttons=(task.form.remove,task.form.clear))
    if popup:ui.completion.done.setText('Use measurement')
    return ui


def image(task):
    ui=groups(NativePanel(task,commit=task.apply,pending=lambda:bool(task.filename),title='Image'))
    for key,field in task.length_fields().items():ui.dimension(key,field)
    ui.stack_dimension_rows()
    return ui


def appearance(task):
    ui=groups(NativePanel(task,commit=task.apply,pending=lambda:bool(task.form.targets),title='Appearance'))
    ui.picker('targets',task.form.items,references=lambda:task.form.targets,remove=task.form.remove_selected,clear=task.form.clear_targets,buttons=(task.form.remove,task.form.clear))
    return ui


def variables(task):
    import json
    snapshot=lambda:json.dumps(task.draft.payload(),sort_keys=True,default=str)
    saved=[snapshot()]
    def pending():
        return task.form.grid.state()==QtWidgets.QAbstractItemView.EditingState or snapshot()!=saved[0]
    ui=NativePanel(task,commit=task.apply,pending=pending,reset=lambda:saved.__setitem__(0,snapshot()),title='Variables')
    # Flush only on explicit confirmation through the native item delegate.
    # Passive validity checks must not terminate an in-progress grid edit.
    def flush():
        grid=task.form.grid
        if grid.state()==QtWidgets.QAbstractItemView.EditingState:
            editor=next((w for w in grid.findChildren(QtWidgets.QLineEdit) if not w.isHidden()),None)
            if editor is not None:
                grid.commitData(editor);grid.closeEditor(editor,QtWidgets.QAbstractItemDelegate.NoHint)
        grid.setFocus();QtWidgets.QApplication.processEvents()
    task.form.flush=flush
    return ui


def recovery(task):
    # Search/Stop/Use remain the verified-file actions. Done retains folder
    # persistence; it must not silently choose or relink a search result.
    return groups(NativePanel(task,commit=lambda:False,pending=lambda:False,
                              done=task.accept,apply_visible=False,title='Find missing file'))


def clone(task):
    def reset():
        from .. import task_selection
        task.feature=None;task.feature_ref=None;task.revision=None;task.refs=[]
        task.pending.clear();task.pick_timer.stop();task.clear_preview()
        if task.copy_options:task.copy_options.reset()
        task.fields()
        task_selection.completed(task)
    ui=groups(NativePanel(task,commit=task.commit,pending=lambda:bool(task.refs),reset=reset,title='Sources'))
    from .scene_style import selector
    selector(task,ui.sections.get('Preview',ui.parameters).body,lambda:task.refresh(force=True))
    update=QtWidgets.QPushButton('Update preview');ui.sections.get('Preview',ui.parameters).body.addWidget(update)
    update.clicked.connect(lambda:task.refresh(force=True))
    ui.picker('sources',task.form.objects,references=lambda:task.refs,remove=task.remove_inputs,clear=task.clear_inputs,buttons=(task.form.remove,task.form.clear))
    return ui


def instances(task):
    def reset():
        from .. import task_selection
        task.pattern_ref=None;task.revision=None;task.refs.clear();task.clear_preview()
        task.parts=();task.label=None;task.form.summary.setText('Choose components to add more instances.')
        task_selection.completed(task)
    ui=groups(NativePanel(task,commit=task.commit,pending=lambda:bool(task.parts or task.label is not None),
                          reset=reset,title='Instances'))
    from .scene_style import selector
    selector(task,ui.parameters.body,task.refresh)
    for key,field in task.form.units.items():
        ui.dimension(key,field)
        # Only the formula page participates in Tab navigation. Reaching the
        # underlying InputField delays the last coordinate's blur until Done.
        field.hide()
    # A queued preview can restore the one-line Ready message during a click.
    # Keep the buttons in place between press and release.
    policy=task.form.status.sizePolicy()
    policy.setRetainSizeWhenHidden(True)
    task.form.status.setSizePolicy(policy)
    ui.stack_dimension_rows()
    return ui


def movement(task):
    task.form.done=task.done;task.form.apply=task.apply_button;task.form.cancel=task.cancel
    native=task.apply
    def commit():native();return True
    ui=NativePanel(task,commit=commit,pending=lambda:bool(task.paths),status=task.message,title='Movement')
    from .scene_style import selector
    selector(task,ui.parameters.body,task.update_preview)
    movement_dimensions(task)
    buttons=[button for button in task.components.parentWidget().findChildren(QtWidgets.QPushButton) if button.text() in ('Remove','Clear')]
    ui.picker('components',task.components,references=lambda:task.paths,remove=lambda:task.run(task.remove_selected),clear=lambda:task.run(task.clear),buttons=buttons,title='Components')
    return ui


def movement_dimensions(task):
    ui=getattr(task,'shared_panel',None)
    if ui is None:return
    # Dynamic methods rebuild their fields. Retire their old registries together.
    ui.dimensions=None;ui.editors.clear();ui.errors._field_messages.clear()
    for index,field in enumerate(task.numeric):ui.dimension('Value'+str(index),field)
    ui.stack_dimension_rows()


def command(task):
    def reset():
        from .. import task_selection
        task.selection=[];task.objects=[];task.sources.clear();task.names.sync([])
        task_selection.completed(task)
    ui=groups(NativePanel(task,commit=task.commit,pending=lambda:bool(task.selection),reset=reset,title='Operation'))
    ui.picker('sources',task.sources,references=lambda:task.selection,remove=task.remove_inputs,clear=task.clear_inputs)
    return ui
