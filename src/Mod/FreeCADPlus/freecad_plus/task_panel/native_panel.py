# SPDX-License-Identifier: LGPL-2.1-or-later
"""Shared presentation adapter for tasks which retain native execution and previews.

The host supplies commit, pending and close semantics. In particular this adapter
does not turn measurements, textured images or assembly solver previews into BReps.
Original widgets remain authoritative for their values, signals and saved recipes.
"""
import sys
from PySide6 import QtCore, QtWidgets
from shiboken6 import isValid
from .controls import Section, SectionErrors, CompletionButtons, add_task_footer, FormulaEditor, DimensionFields, GeometryField
from .references import ReferenceCollector
from .lifecycle import TaskController, Issue, ValidationFailure
from .resources import ResourceScope
from .standalone import replace_widget


def geometry_picker(form,key,field,*,references,remove,clear,buttons=(),title='',changed=lambda:None):
    """Share actions and keyboard behavior while keeping native row data/signals.

    Native callbacks retain compound-source eligibility and parallel point/name
    data; replacing their lists with a second independent model would lose it.
    """
    placeholder=QtWidgets.QWidget();replace_widget(form,field,placeholder)
    picker=GeometryField(title,ReferenceCollector(key=lambda ref:repr(ref)))
    if not title:picker.layout().itemAt(0).widget().hide()
    generated=picker.field;picker.layout().replaceWidget(generated,field)
    generated.deleteLater();picker.field=field;field.show();picker.setFocusProxy(field)
    field.installEventFilter(picker)
    if isinstance(field,QtWidgets.QAbstractItemView):field.viewport().installEventFilter(picker)
    picker.remove_button.clicked.disconnect();picker.clear_button.clicked.disconnect()
    def refresh():
        picker.collector.replace(references())
        picker.set_clear_enabled(bool(picker.collector.references))
    def remove_rows():
        if picker.remove_button.hasFocus():
            field.setFocus()
        remove();refresh();changed()
    def clear_rows():clear();refresh();changed()
    picker.remove_selected=remove_rows;picker.clear=clear_rows;picker.refresh=refresh
    picker.remove_button.clicked.connect(remove_rows);picker.clear_button.clicked.connect(clear_rows)
    for button in buttons:button.hide()
    replace_widget(form,placeholder,picker);placeholder.deleteLater()
    refresh()
    return picker


class NativePanel(QtCore.QObject):
    def __init__(self, task, *, commit, pending, close=None, reset=lambda: None,
                 title='Parameters', form=None, status=None, done=None, apply_visible=True):
        form=form or task.form
        super().__init__(form)
        self.task=task;self.form=form;self.commit_native=commit;self.pending_native=pending
        self.committing = False
        self.close_native=close or task.reject;self.close_options={};self.reset_native=reset;self.after_apply=False
        self.closed=False;self.error='';self.updating=False;self.state_busy=False;self.finishing=False;self.resources=ResourceScope()
        self.status=status or getattr(task,'status',None) or form.status
        self.sections={};self.editors={};self.pickers={};self.original_buttons={}
        self.dimensions=None;self.done_native=done
        root=form.layout()
        root.setSizeConstraint(QtWidgets.QLayout.SetMinimumSize)
        for name in ('done','apply','cancel'):
            button=getattr(form,name,None)
            if isinstance(button,QtWidgets.QAbstractButton):
                self.original_buttons[name]=button
                button.clicked.disconnect();button.hide();button.installEventFilter(self)
        self.parameters=Section(title);self.sections[title]=self.parameters
        while root.count():
            item=root.takeAt(0)
            if item.widget() is self.status:continue
            if item.widget():self.parameters.body.addWidget(item.widget())
            elif item.layout():
                layout=item.layout();layout.setParent(None);self.parameters.body.addLayout(layout)
            else:self.parameters.body.addItem(item)
        root.addWidget(self.parameters)
        self.errors=SectionErrors(self.status, operation=type(task).__name__);self.errors.register(title,self.parameters)
        root.addWidget(self.status)
        # Route native validation to the section without replacing its exception handling.
        self.set_status_error=self.status.setError;self.set_status_text=self.status.setText
        self.status.setError=self.native_error;self.status.setText=self.native_text
        self.controller=TaskController(self,report=self.report,changed=self.action_state)
        self.completion=CompletionButtons();self.completion.bind(self.controller)
        self.completion.apply.setVisible(apply_visible)
        if apply_visible:
            add_task_footer(form, self.completion)
        else:
            root.addWidget(self.completion)
        if done is not None:
            self.completion.done.clicked.disconnect();self.completion.done.clicked.connect(self.done)
        task.shared_panel=self
        task.getStandardButtons=lambda:0
        task.apply=self.apply;task.accept=self.done;task.reject=self.cancel
        for name,button in self.original_buttons.items():
            button.clicked.connect({'done':self.done,'apply':self.apply,'cancel':self.cancel}[name])
        for widget in form.findChildren(QtWidgets.QWidget):widget.installEventFilter(self)
        self.action_state()

    def section(self, group, key=None):
        """Keep group identity, check state and native show/hide connections."""
        key=key or group.title()
        if not key or key in self.sections:return self.sections.get(key)
        contents=QtWidgets.QWidget();contents.setLayout(group.layout())
        layout=QtWidgets.QVBoxLayout(group);layout.setContentsMargins(0,0,0,0)
        section=Section(group.title() or key);section.body.addWidget(contents);layout.addWidget(section)
        if not group.isCheckable():group.setTitle('');group.setFlat(True)
        self.sections[key]=section;self.errors.register(key,section)
        return section

    def dimension(self, key, field, section=None):
        if field in self.editors:return self.editors[field]
        task=self.task;owner=getattr(task,'owner',None) or getattr(task,'definition',None)
        doc=owner.Document if owner else getattr(task,'doc',None)
        if doc is None:raise ValueError('A dimension requires its owning document.')
        if self.dimensions is None:self.dimensions=DimensionFields(doc,owner,getattr(task,'feature',None))
        old=getattr(field,'_formula_controller',None)
        if old is not None:
            # Keep existing expression bindings, drafts, popup ownership and slots.
            editor=old
            editor.enable_actions=self.action_state
        else:
            placeholder=QtWidgets.QWidget();replace_widget(self.form,field,placeholder)
            editor=FormulaEditor(field);replace_widget(self.form,placeholder,editor);placeholder.deleteLater();field.show()
        self.editors[field]=editor
        if section is None:
            parent=editor.parentWidget()
            while parent is not None and section is None:
                section=next((key for key,value in self.sections.items() if parent is value),None)
                parent=parent.parentWidget()
        self.dimensions.add(key,field,editor,section=section or next(iter(self.sections)),errors=self.errors)
        if hasattr(editor,'validityChanged'):editor.validityChanged.connect(self.action_state)
        return editor

    def follow_native_visibility(self, field):
        """Native hosts still decide which parameters their operation exposes."""
        editor=self.editors[field]
        # The raw field is inside the formula stack. Native setVisible calls
        # must control the complete editor, not reveal the hidden numeric page.
        enabled=field.isEnabled();field.setEnabled(True);editor.setEnabled(enabled)
        field.setVisible=editor.setVisible
        field.setEnabled=editor.setEnabled

    def stack_dimension_rows(self):
        """Keep expanded formula tools readable in rows of several dimensions."""
        editors=set(self.editors.values())
        for layout in tuple(self.form.findChildren(QtWidgets.QHBoxLayout)):
            if sum(layout.itemAt(i).widget() in editors for i in range(layout.count()))<2:continue
            items=[]
            while layout.count():items.append(layout.takeAt(0))
            layout.setDirection(QtWidgets.QBoxLayout.TopToBottom)
            row=None
            for item in items:
                widget=item.widget()
                if isinstance(widget,QtWidgets.QLabel):
                    row=QtWidgets.QHBoxLayout();layout.addLayout(row);row.addWidget(widget)
                elif widget in editors and row is not None:
                    row.addWidget(widget,1);row=None
                else:
                    layout.addItem(item);row=None

    def picker(self,key,field,*,references,remove,clear,buttons=(),title=''):
        picker=geometry_picker(self.form,key,field,references=references,remove=remove,clear=clear,
                               buttons=buttons,title=title,changed=self.action_state)
        self.pickers[key]=picker
        return picker

    def active_entries(self):
        if self.dimensions is None:return ()
        keys=getattr(self.task,'active_dimension_keys',lambda:set(self.dimensions.entries))()
        return tuple((key,entry) for key,entry in self.dimensions.entries.items()
                     if key in keys and isValid(entry[0]) and entry[0].isEnabled() and not entry[1].isHidden())

    def flush(self):
        for key,(field,editor,section) in self.active_entries():
            if not editor.commit():raise ValidationFailure(Issue(getattr(field,'_formula_error',None) or 'Correct the dimension expression.',section,key))

    def validate(self):
        return tuple(Issue(getattr(field,'_formula_error',None) or 'Correct the dimension expression.',section,key)
                     for key,(field,editor,section) in self.active_entries() if not editor.valid)

    def has_pending(self):return bool(self.pending_native())

    def commit(self):
        self.error = ''
        self.committing = True
        self.commit_cause = None
        try:
            if self.commit_native() is not True:
                message = self.error or 'The operation was not applied. Inputs are retained.'
                raise ValidationFailure(Issue(message, next(iter(self.sections)))) from self.commit_cause
            return True
        finally:
            self.committing = False
            self.commit_cause = None

    def reset_after_apply(self):
        self.reset_native();self.after_apply=True
        for key,(field,editor,section) in self.active_entries():editor.reload()

    def discard_pending(self):pass  # The native close owns rollback and resource cleanup.

    def close(self):
        if self.closed:return
        if self.close_native(**self.close_options) is False:raise ValueError('The operation is still active.')
        self.closed=True;self.resources.close()

    def report(self, issues):
        self.updating=True
        try:
            for picker in self.pickers.values():picker.refresh()
            self.errors.present(issues)
            # Keep the native eligibility state in sync without logging a second event.
            if issues:
                self.status.displayError('\n'.join(dict.fromkeys(issue.message for issue in issues)))
                self.status.setVisible(any(issue.section not in self.sections for issue in issues))
        finally:self.updating=False

    def native_error(self, message):
        if self.updating:return self.set_status_error(message)
        if self.committing:
            # Native adapters can catch an exception, set a status and return
            # False. Report it once via the controller, preserving its cause.
            self.error = message
            self.commit_cause = sys.exc_info()[1]
            return self.status.displayError(message)
        self.error=message;self.report((Issue(message,next(iter(self.sections))),));self.action_state()

    def native_text(self, message):
        if self.updating:return self.set_status_text(message)
        self.error='';self.report(())
        self.set_status_text(message);self.status.setVisible(bool(message));self.action_state()

    def action_state(self, *args):
        if self.closed or self.state_busy or not hasattr(self,'completion'):return
        self.state_busy=True
        try:
            pending=self.has_pending();valid=not self.validate() and getattr(self,'geometry_valid',True)
            original=self.original_buttons.get('apply')
            if original is not None:valid=valid and original.isEnabled()
            self.completion.set_state(valid=valid,pending=pending,busy=self.controller.busy)
            if self.done_native is not None:
                old=self.original_buttons.get('done')
                self.completion.done.setEnabled(not self.controller.busy and (old is None or old.isEnabled()))
        except (RuntimeError,ReferenceError):pass
        finally:self.state_busy=False

    def apply(self):return self.controller.apply()
    def done(self):
        if self.done_native is None:
            self.finishing=True
            try:return self.controller.done()
            finally:self.finishing=False
        try:self.flush();return self.done_native()
        except Exception as error:self.native_error(str(error));return False
    def cancel(self, *args, **kwargs):
        self.close_options=kwargs
        if self.controller.busy:
            # Native mesh cancellation is delivered while its mesher pumps Qt events.
            if getattr(self.task,'busy',False) and hasattr(self.task,'cancel_mesh'):
                self.task.cancel_mesh()
            return False
        return self.controller.cancel()

    def eventFilter(self, obj, event):
        if event.type() in (QtCore.QEvent.EnabledChange,QtCore.QEvent.FocusOut,QtCore.QEvent.KeyRelease,
                            QtCore.QEvent.MouseButtonRelease):
            if not self.updating:self.action_state()
        return False
