# SPDX-License-Identifier: LGPL-2.1-or-later
"""Shared composition for existing non-Extrude forms, without replacing their recipes."""
import FreeCADGui as Gui
from PySide6 import QtCore, QtWidgets
from freecad_plus import editing, feature_visibility, task_selection
from freecad_plus.extrude_task import ExtrudeTask
from freecad_plus.history_operations import selection_label
from freecad_plus.selection_list import reference_key
from . import TaskController, Issue, ValidationFailure, ReferenceCollector, PreviewController, PreviewMode, ResourceScope
from .controls import Section, SectionErrors, CompletionButtons, add_task_footer, GeometryField, FormulaEditor, DimensionFields, PreviewScheduler
from .modeling import SourceDisplay, NativePreview, ModelingPanel,visible_sources


def replace_widget(root,old,new):
    """Qt recursive replacement retains form-row labels and the original field object."""
    container=old.parentWidget();item=None
    while container is not None:
        if container.layout():item=container.layout().replaceWidget(old,new)
        if item is not None:break
        container=container.parentWidget()
    if item is None:raise ValueError('The field is not in its task form.')
    old.hide()


class StandalonePanel:
    def __init__(self,*args,**kwargs):
        self.shared_ready=False;self.document_closing=False;self.after_apply=False
        self.epoch=0;self.revisions=0;self.evaluating=False;self.valid=False
        self.sections={};self.pickers={};self.editors={};self.dimension_keys={}
        super().__init__(*args,**kwargs)
        self.timer.stop();self.scene=self.view.getSceneGraph()
        self.world=editing.world_placement(self.doc,self.path)
        self.overlay=None;self.hidden=False;self.hidden_objects=[];self.profile_highlight=None
        self.presentation=None;self.presentation=SourceDisplay(self)
        # Keep the legacy form objects and their specific options/signals. Shared sections own layout/errors.
        root=self.form.layout();parameters=Section('Parameters');self.sections['Parameters']=parameters
        self.parameters=parameters
        for button in (self.form.done,self.form.apply,self.form.cancel):
            button.clicked.disconnect();button.hide()
        while root.count():
            item=root.takeAt(0)
            if item.widget() in (self.form.status,):continue
            if item.widget():parameters.body.addWidget(item.widget())
            elif item.layout():
                layout=item.layout();layout.setParent(None);parameters.body.addLayout(layout)
            else:parameters.body.addItem(item)
        root.addWidget(parameters)
        preview=Section('Preview');self.sections['Preview']=preview;root.addWidget(preview)
        self.names.parentWidget().layout().removeWidget(self.names);preview.body.addWidget(self.names)
        self.form.preview.parentWidget().layout().removeWidget(self.form.preview)
        self.form.preview.setText('Show preview');preview.body.addWidget(self.form.preview)
        # The original name/preview group has been emptied by the move above.
        for group in self.form.findChildren(QtWidgets.QGroupBox):
            if group.title()=='Preview':group.hide()
        self.display=QtWidgets.QComboBox();self.display.addItems(['Overlay','Show final result']);preview.body.addWidget(self.display)
        self.automatic=QtWidgets.QCheckBox('Recompute on update');self.automatic.setChecked(True);preview.body.addWidget(self.automatic)
        self.refresh_button=QtWidgets.QPushButton('Update preview');preview.body.addWidget(self.refresh_button)
        self.status=self.form.status;root.addWidget(self.status);self.visible=self.form.preview
        self.errors=SectionErrors(self.status)
        for key,section in self.sections.items():self.errors.register(key,section)
        self.dimension_fields=DimensionFields(self.owner.Document,self.owner,self.feature)
        self.configure_shared()
        self.backend=NativePreview(self);self.preview_controller=PreviewController(self.backend)
        self._presented=None
        self.scheduler=PreviewScheduler(lambda:self.refresh(scheduled=True),self)
        self.resources=ResourceScope()
        self.resources.add(lambda:self.presentation.restore())
        self.resources.add(self.preview_controller.close);self.resources.add(self.scheduler.close)
        self.controller=TaskController(self,report=self.errors.present,check_context=self.check,changed=self.action_state)
        self.completion=CompletionButtons();self.completion.bind(self.controller)
        add_task_footer(self.form, self.completion)
        self.names.changed.connect(self.action_state)
        self.display.currentIndexChanged.connect(self.refresh_visibility)
        self.automatic.toggled.connect(self.schedule);self.refresh_button.clicked.connect(self.render)
        self.shared_ready=True;self.fields();self.schedule()
        # This adapter owns its input layer; do not add the legacy whole-face tint as well.
        task_selection.begin(self,highlight=False)

    def sectionize(self,group,key):
        if key in self.sections:return self.sections[key]
        title=group.title();contents=QtWidgets.QWidget();contents.setLayout(group.layout())
        layout=QtWidgets.QVBoxLayout(group);layout.setContentsMargins(0,0,0,0)
        group.setTitle('');group.setFlat(True)
        section=Section(title);section.body.addWidget(contents);layout.addWidget(section)
        self.sections[key]=section;self.errors.register(key,section)
        return section

    def add_picker(self,key,field,*,multiple=True,title=None,removed=()):
        field.removeEventFilter(self)
        picker=GeometryField(title or key.title(),ReferenceCollector(key=reference_key,multiple=multiple),
                             describe=lambda ref:selection_label(ref[0],self.owner)+(' · '+ref[1] if ref[1] else ''))
        replace_widget(self.form,field,picker)
        self.pickers[key]=picker
        picker.activated.connect(lambda:self.activate_picker(key))
        picker.changed.connect(lambda:self.picker_changed(key))
        for button in removed:button.hide();button.clicked.disconnect()
        return picker.field

    def add_dimension(self,key,field,section='Parameters'):
        if field in self.editors:return
        # Keep the native QuantityNumber, limits, unit metadata, and saved-recipe bindings.
        placeholder=QtWidgets.QWidget();replace_widget(self.form,field,placeholder)
        editor=FormulaEditor(field);replace_widget(self.form,placeholder,editor);placeholder.deleteLater()
        field.show();self.editors[field]=editor;self.dimension_keys[field]=key
        self.dimension_fields.add(key,field,editor,section=section,errors=self.errors)
        editor.validityChanged.connect(self.formula_changed)

    def formula_changed(self,*args):self.action_state();self.schedule()
    def output(self):return 'Solid'
    def mode(self):return 'New Solid'
    def usable_geometry(self,obj,sheet=False):return ExtrudeTask.usable_geometry(self,obj,sheet)
    def refresh_target(self):pass
    def draw_guides(self,node):pass
    def extra_result_shapes(self):return ()
    def input_color(self,reference):return ModelingPanel.input_color(self,reference)
    def overlay_hidden_sources(self):return self.output_objects()
    def result_hidden_sources(self):return self.output_objects()+[r[0] for r in self.source_references()]
    def hide_results(self,objects):ExtrudeTask.hide_results(self,visible_sources(self.owner,objects))
    def clear_overlay(self):
        if self.document_closing:
            from freecad_plus import display
            display.task_hidden(self.view);self.hidden=False
        else:ExtrudeTask.clear_overlay(self)

    def fields(self):
        if not self.shared_ready:return super().fields()
        self.sync_pickers();self.schedule()

    def schedule(self,*args):
        if self.shared_ready and not self.closed and not self.evaluating:
            if self.automatic.isChecked():self.scheduler.request()
            else:self.refresh(automatic=False)

    def slotChangedObject(self,obj,prop):
        if prop in ('Shape','Placement','Geometry','Constraints'):
            self.epoch+=1;self.schedule()
    def slotRecomputedDocument(self,*args):self.schedule()
    def refresh_visibility(self,*args):self.refresh(automatic=False)
    def geometry_issue(self,error):return Issue(str(error),'Parameters')
    def refresh(self,*,automatic=None,force=False,scheduled=False):
        if getattr(self, 'plane_session', None) and self.plane_session.child:return
        if not self.shared_ready or self.closed or self.busy or self.evaluating:return
        try:
            self.check();self.world=editing.world_placement(self.doc,self.path)
            key=(tuple(reference_key(r) for r in self.input_references()),repr(self.settings()),self.extra_key(),self.epoch,str(self.world))
            mode=PreviewMode.OFF if not self.visible.isChecked() else PreviewMode.RESULT if self.display.currentIndex()==1 else PreviewMode.OVERLAY
            # A preview can itself generate recompute notifications. Do not clear
            # the pick list and replace the scene and draggers on every such tick.
            # User refresh, visibility edits and a newly valid field still repaint.
            auto=self.automatic.isChecked() if automatic is None else automatic
            state=(key,mode,auto,tuple(self.dimension_fields.issues()),
                   tuple(r[0].Label for r in self.input_references() if r[0]))
            if scheduled and not force and state==self._presented:
                return
            self._presented=None
            self.sync_pickers()
            self.preview_controller.update(key=key,evaluate=self.evaluate_preview,inputs=self.input_references(),mode=mode,
                operation=self.preview_operation(),automatic=auto,refresh=force)
            geometry=self.preview_controller.geometry
            self.result_shape=geometry.result if geometry else None;self.tool_shape=geometry.overlay if geometry else None
            self.valid=self.result_shape is not None
            issues=list(self.dimension_fields.issues())
            if self.has_inputs() and self.preview_controller.error:issues.append(self.geometry_issue(self.preview_controller.error))
            self.errors.present(issues)
            if not issues:
                self.status.setText('Select geometry.' if not self.has_inputs() else 'Preview needs update.' if self.preview_controller.pending else 'Result preview ready.');self.status.show()
            self.backend.update_handles();self.action_state()
            self._presented=state
        except Exception as error:
            self._presented=None
            self.valid=False;self.errors.present((Issue(str(error),'Parameters'),));self.action_state()

    def render(self,*args):self.scheduler.timer.stop();self.refresh(force=True)
    def has_pending(self):return self.has_inputs() or self.feature is not None or not self.after_apply
    def action_state(self,*args):
        if not self.shared_ready or self.closed:return
        names_ok=all(field.text().strip() and not any(ord(c)<32 for c in field.text()) for field in self.names.fields.values())
        valid=self.has_inputs() and names_ok and not self.dimension_fields.issues()
        if self.visible.isChecked() and self.automatic.isChecked():valid=valid and self.valid
        self.completion.set_state(valid=valid,pending=self.has_pending(),busy=self.controller.busy)
    def flush(self):self.scheduler.timer.stop();self.dimension_fields.flush()
    def validate(self):
        issues=list(self.dimension_fields.issues())
        try:self.names.values()
        except ValueError as error:issues.append(Issue(str(error),'Preview'))
        if not issues:
            try:self.evaluate_preview()
            except Exception as error:issues.append(self.geometry_issue(error))
        return tuple(issues)

    @feature_visibility.committing
    def commit(self):
        self.busy=True
        try:
            self.backend.close();self.presentation.restore();self.commit_model()
        except Exception as error:
            self.busy=False
            self.presentation.apply();self.refresh(automatic=False)
            raise ValidationFailure(Issue(str(error),'Parameters')) from error
        finally:self.busy=False
        return True

    def reset_after_apply(self):
        self.busy=True
        try:
            self.presentation.restore();feature_visibility.end(self)
            self.reset_model()
            self.after_apply=True;self.valid=False;self.preview_controller.invalidate()
            self.presentation=SourceDisplay(self);task_selection.completed(self)
            self.dimension_fields.context=(str(self.owner.Document.Uid),self.owner.Name,None,self.owner.Document.Name)
            self.reset_dimensions();self.fields()
        finally:self.busy=False
        self.refresh(automatic=False)

    def reset_dimensions(self):
        for field,editor in self.editors.items():
            editor.variable_context=self.dimension_fields.context;editor.reload()
    def apply(self):return self.controller.apply() if self.shared_ready else False
    def accept(self):return self.controller.done() if self.shared_ready else False
    def reject(self):return self.controller.cancel() if self.shared_ready else super().reject()
    def discard_pending(self):pass
    def close(self):
        try:self.resources.close()
        finally:super().reject()
    def slotDeletedDocument(self,doc):
        if doc in (self.doc,self.owner.Document):self.document_closing=True;self.reject()
    def handle_editable(self,field):return ModelingPanel.handle_editable(self,field)
    def drag_dimension(self,field,value):
        if self.handle_editable(field):
            field.setValue(max(field.minimum(),min(field.maximum(),value)));self.editors[field].reload();self.schedule()
    def create_handles(self):return ()
