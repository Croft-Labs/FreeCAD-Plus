# SPDX-License-Identifier: LGPL-2.1-or-later
"""Extrude-only shared panel adapter. Calculation/persistence stay in extrusion."""
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore, QtWidgets
from pivy import coin
from . import document, editing, modeling, planes, task_selection, feature_visibility
from . import task_visibility, result_names
from .extrude_task import ExtrudeTask
from .selection_list import reference_key
from .task_panel import (TaskController, Issue, ValidationFailure, ReferenceCollector,
                         ResourceScope, ContextGuard, PreviewController, PreviewMode,
                         Operation, GeometryPreview)
from .task_panel.controls import (Section, SectionErrors, CompletionButtons, GeometryField,
                                  FormulaEditor, DimensionFields, PreviewScheduler)
from .task_panel.native_preview import branch, LinearHandle


class SourceDisplay(task_visibility.ExtrudeDisplay):
    """Keep existing History visibility ownership; never recolor/fade source objects."""
    def update_style(self):pass

    def __init__(self, task):
        super().__init__(task)
        # Nothing changed these properties, so do not overwrite deliberate appearance edits on close.
        self.materials.clear()


class NativePreview:
    def __init__(self, task):
        self.task = task; self.geometry = None; self.inputs = None
        self.handles = []; self.input_count = 0

    def clear_geometry(self):
        task = self.task
        if self.geometry is not None and task.scene.findChild(self.geometry)>=0:task.scene.removeChild(self.geometry)
        self.geometry = coin.SoSeparator(); task.scene.addChild(self.geometry)
        task.clear_overlay()

    def show_target(self, target, style):
        if target is not None:
            self.geometry.addChild(branch(planes.shape(self.task.owner, target), self.task.world,
                                          style.face, style.edge))

    def show_overlay(self, shape, style):
        self.geometry.addChild(branch(shape, self.task.world, style.face, style.edge,
                                      transparency=.3, overlay=True))
        self.task.hide_results([self.task.feature] if self.task.feature else [])

    def show_result(self, shape):
        task = self.task
        source = task.feature or task.links.get('target', (None,''))[0]
        color = tuple(source.ViewObject.ShapeColor[:3]) if source else (.65,.68,.70)
        edge = tuple(source.ViewObject.LineColor[:3]) if source else (.15,.15,.15)
        self.geometry.addChild(branch(shape, task.world, color, edge))
        task.showing_result = True
        task.hide_results([task.feature, task.links.get('target', (None,''))[0]])

    def show_inputs(self, references):
        task = self.task
        if self.inputs is not None and task.scene.findChild(self.inputs)>=0:task.scene.removeChild(self.inputs)
        self.inputs = coin.SoAnnotation(); self.input_count = 0
        # Retain the established selected-profile color; visibility is independent of focus/preview success.
        for ref in references:
            try:
                shape = planes.shape(task.owner, ref)
                if not shape.isNull() and shape.BoundBox.DiagonalLength<1e6:
                    self.inputs.addChild(branch(shape, task.world, (1,.6,.08), (1,.6,.08), edges_only=True))
                    self.input_count += 1
            except (ValueError, RuntimeError, ReferenceError):pass
        task.scene.addChild(self.inputs); task.profile_highlight = self.inputs if self.input_count else None

    def update_handles(self):
        if any(handle.dragging for handle in self.handles):return
        for handle in self.handles:handle.close()
        self.handles = []
        task = self.task
        if not task.valid or not task.visible.isChecked() or not task.refs:return
        try:
            normal, axis = task.handle_axis()
            shape = task.tool_shape
            if shape is None:return
            points = [v.Point for v in shape.Vertexes]
            for second, end in enumerate((task.end1,task.end2) if task.sides.currentText()=='Two sides' else (task.end1,)):
                if end['kind'].currentText()!='Length':continue
                field = end['length']; direction = axis * (-1 if second else 1)
                top = max(p.dot(direction) for p in points)
                cap = [p for p in points if abs(p.dot(direction)-top)<1e-6]
                point = sum(cap, App.Vector())/len(cap)
                worldpoint = task.world.multVec(point); worldaxis = task.world.Rotation.multVec(direction)
                factor = abs(normal.dot(axis)) if normal is not None and task.measure.currentIndex()==1 else 1.
                scale = (0.5 if task.sides.currentText()=='Symmetric' else 1.)/factor
                if not task.handle_editable(field):continue
                self.handles.append(LinearHandle(task, read=lambda f=field:task.values[f],
                    write=lambda value,f=field:task.drag_dimension(f,value), editable=lambda f=field:task.handle_editable(f),
                    position=lambda p=worldpoint,a=worldaxis:(p,a), scale=scale))
        except (ValueError, RuntimeError, AttributeError):
            for handle in self.handles:handle.close()
            self.handles=[]

    def close(self):
        for handle in self.handles:handle.close()
        self.handles=[]
        for node in (self.geometry,self.inputs):
            if node is not None and self.task.scene.findChild(node)>=0:self.task.scene.removeChild(node)
        self.geometry=self.inputs=None
        self.task.clear_overlay()


class ExtrudePanel(ExtrudeTask):
    presentation_type = SourceDisplay

    def __init__(self, feature=None, which='Pad'):
        self.sections={}; self.pickers={}; self.editors={}; self.epoch=0
        self.evaluating=False; self.after_apply=False; self.document_closing=False; self.resources=ResourceScope()
        super().__init__(feature,which)
        self.guard=ContextGuard(lambda:(modeling._routing_context(self.doc,*modeling._context(self.doc)),
                                      Gui.activeDocument().activeView() if Gui.activeDocument() else None))
        for release in (lambda:Gui.Selection.removeObserver(self), lambda:App.removeDocumentObserver(self),
                        lambda:editing.remove_context_observer(self.context_changed),
                        lambda:QtWidgets.QApplication.instance().focusChanged.disconnect(self.focus_changed),
                        lambda:None if self.document_closing else self.view.removeEventCallbackPivy(coin.SoMouseButtonEvent.getClassTypeId(),self.mouse_callback),
                        lambda:self.presentation.restore(), self.preview_controller.close, self.scheduler.close):
            self.resources.add(release)
        self.changed()

    def section(self, layout, title, expanded=True):
        section=Section(title,expanded);layout.addWidget(section)
        section.layout=section.body;section.layout.setContentsMargins(6,0,0,2);section.layout.setSpacing(4)
        self.sections[title]=section
        return section

    def numeric(self, layout, title, value, suffix=' mm'):
        holder,field=super().numeric(layout,title,value,suffix)
        row=holder.layout().itemAt(0).layout()
        placeholder=QtWidgets.QWidget();row.replaceWidget(field,placeholder)
        editor=FormulaEditor(field);row.replaceWidget(placeholder,editor);placeholder.deleteLater()
        self.editors[field]=editor
        return holder,field

    def reference(self,layout,title,key,placeholder):
        collector=ReferenceCollector(key=reference_key,multiple=False)
        widget=GeometryField(title,collector,describe=lambda ref:ref[0].Label+
                             (' · '+Part.splitSubname(ref[1])[2] if ref[1] else ''))
        widget.field.setPlaceholderText(placeholder);self.fields[key]=widget.field;self.pickers[key]=widget
        widget.activated.connect(lambda key=key:self.activate_picker(key))
        widget.changed.connect(lambda key=key:self.picker_changed(key))
        layout.addWidget(widget)
        return widget

    @staticmethod
    def describe(ref):
        obj,sub=ref; element=Part.splitSubname(sub)[2]
        return obj.Label+' · '+(element or ('Whole sketch' if obj.isDerivedFrom('Sketcher::SketchObject') else 'All curves'))

    def configure_form(self):
        # Replace only this instance's legacy collector; sibling task forms keep their original widgets.
        self.profiles.removeEventFilter(self);self.profile.layout.removeWidget(self.profiles);self.profiles.deleteLater()
        row=self.profile.layout.takeAt(1).layout()
        while row.count():
            item=row.takeAt(0)
            if item.widget():item.widget().deleteLater()
        collector=ReferenceCollector(key=reference_key)
        picker=GeometryField('Selected profiles',collector,describe=self.describe);self.pickers['profile']=picker
        self.profiles=picker.field;self.profile.layout.addWidget(picker)
        picker.activated.connect(lambda:self.activate_picker('profile'))
        picker.changed.connect(lambda:self.picker_changed('profile'))
        whole=QtWidgets.QPushButton('Whole sketch');whole.clicked.connect(self.whole_profile);self.profile.layout.addWidget(whole)
        self.errors=SectionErrors(self.status)
        for title,section in self.sections.items():self.errors.register(title,section)
        self.dimensions=DimensionFields(self.source_doc,self.owner,self.feature)
        for key,field in self.quantity_fields().items():
            section=('Start' if field is self.start_offset else 'Direction and taper' if field in (self.taper,self.taper2)
                     else 'Second side' if field in (self.end2['length'],self.end2['offset']) else 'Extent')
            self.dimensions.add(key,field,self.editors[field],section=section,errors=self.errors)
            self.editors[field].validityChanged.connect(self.dimension_changed)
        self.backend=NativePreview(self);self.preview_controller=PreviewController(self.backend)
        self.scheduler=PreviewScheduler(self._render,self)
        self.controller=TaskController(self,report=self.errors.present,check_context=self.check,changed=self.action_state)
        self.completion=CompletionButtons();self.completion.bind(self.controller);self.form.layout().addWidget(self.completion)
        self.names.changed.connect(self.action_state)
        with QtCore.QSignalBlocker(self.display):self.display.setItemText(1,'Show final result')

    def load_feature(self,feature):
        super().load_feature(feature)
        self.dimensions.restore(feature)
        for editor in self.editors.values():editor.reload()

    def activate_picker(self,key):
        if not self.closed:self.pick=key

    def picker_changed(self,key):
        refs=list(self.pickers[key].collector.references)
        if key=='profile':self.refs=refs
        elif refs:self.links[key]=refs[0]
        else:self.links.pop(key,None)
        if key=='target':self.automatic_target=None
        self.refresh_fields();self.changed()

    def refresh_fields(self):
        for key,picker in self.pickers.items():
            picker.collector.replace(self.refs if key=='profile' else ([self.links[key]] if key in self.links else []))
            picker.refresh()

    def remove_profile(self):self.pickers['profile'].remove_selected()
    def clear_profile(self):self.pickers['profile'].clear()
    def refresh_target(self):pass  # The shared preview owns the target layer.

    def clear_overlay(self):
        if self.document_closing:
            # The document owns native view teardown; do not reapply hidden paths to a dying view.
            from . import display
            display.task_hidden(self.view)
            self.overlay=None;self.hidden=False;self.hidden_objects=[];self.profile_highlight=None
        else:super().clear_overlay()

    def focus_changed(self,old,current):
        if self.closed or current is None or not self.form.isAncestorOf(current):return
        self.pick=next((key for key,picker in self.pickers.items() if picker is current or picker.isAncestorOf(current)),'profile')

    def dimension_changed(self,*args):
        if not self.ready or self.closed:return
        editor=self.sender()
        if not getattr(editor,'dirty',False):self.commit_numbers()
        self.action_state()

    def commit_numbers(self):
        changed=False
        for field in self.numbers:
            if self.editors[field].dirty or (field.hasFocus() and field is not self.sender()):continue
            value=field.value()
            if self.values[field]!=value:self.values[field]=value;changed=True
        if changed:self.changed()

    def addSelection(self,doc,name,sub,*args):
        super().addSelection(doc,name,sub,*args)
        if not self.closed and self.status.error:
            section={'profile':'Profile','target':'Operation','start':'Start','direction':'Direction and taper',
                     'limit':'Extent','secondlimit':'Second side'}.get(self.pick,'')
            self.errors.present((*self.dimensions.issues(),Issue(self.status.text(),section)))

    def changed(self,*args):
        if not self.ready or self.closed:return
        self.update_output();self.presentation.update_usable();self.update_target()
        two=self.sides.currentText()=='Two sides';self.second.setVisible(two);self.taper2_row.setVisible(two)
        self.start_row.setVisible(self.start_type.currentText()=='Reference')
        self.start_offset_row.setVisible(self.start_type.currentText()!='Profile plane')
        self.direction_row.setVisible(self.direction.currentIndex()==1)
        self.direction_label.setText('Direction: '+self.direction.currentText());self.measure.setEnabled(self.direction.currentIndex()==1)
        for end in (self.end1,self.end2):
            kind=end['kind'].currentText();end['length_row'].setVisible(kind=='Length')
            end['limit_row'].setVisible(kind in ('Up to face','Up to shape'))
            end['offset_row'].setVisible(kind in ('Up to face','Up to shape','To first','To last'))
        self.end1['length_row'].findChild(QtWidgets.QLabel).setText('Total length' if self.sides.currentText()=='Symmetric' else 'Length')
        self.start.header.setText('Start · '+self.start_type.currentText())
        self._render(automatic=False)
        if self.automatic.isChecked():self.scheduler.request()

    def geometry_key(self):
        return (tuple(reference_key(ref) for ref in self.refs),
                tuple((key,reference_key(ref)) for key,ref in sorted(self.links.items())),
                tuple(sorted(self.settings().items())),self.epoch,str(self.world),
                self.feature.Name if self.feature else None)

    def evaluate_preview(self):
        self.evaluating=True
        try:
            result,tool,_=self.engine.evaluate(self.owner,self.refs,self.links,self.settings(),self.feature)
            self.revisions+=1
            return GeometryPreview(result=result,overlay=tool)
        finally:self.evaluating=False

    def render(self,*args):
        self.scheduler.timer.stop();self._render(refresh=True)

    def _render(self,*,refresh=False,automatic=None):
        if self.closed or not self.ready:return
        try:
            self.check();self.world=editing.world_placement(self.doc,self.path)
            mode=PreviewMode.OFF if not self.visible.isChecked() else PreviewMode.RESULT if self.display.currentIndex()==1 else PreviewMode.OVERLAY
            inputs=self.refs+[ref for key,ref in self.links.items() if key!='target']
            self.preview_controller.update(key=self.geometry_key(),evaluate=self.evaluate_preview,inputs=inputs,mode=mode,
                operation={'New Solid':Operation.NEW,'Add':Operation.ADD,'Subtract':Operation.SUBTRACT}[self.mode()],
                target=self.links.get('target'),automatic=self.automatic.isChecked() if automatic is None else automatic,refresh=refresh)
            geometry=self.preview_controller.geometry
            self.result_shape=geometry.result if geometry else None;self.tool_shape=geometry.overlay if geometry else None
            self.valid=self.result_shape is not None
            issues=list(self.dimensions.issues())
            if self.preview_controller.error and self.refs:issues.append(self.geometry_issue(self.preview_controller.error))
            self.errors.present(issues)
            if not issues:
                self.status.setText('Select a profile.' if not self.refs else 'Preview needs update.' if self.preview_controller.pending
                                    else 'Sheet preview · no thickness.' if self.output()=='Sheet' else 'Result preview · one solid.')
                self.status.show()
            self.backend.update_handles();self.action_state()
        except Exception as error:
            self.valid=False;self.errors.present((Issue(str(error)),));self.action_state()

    def geometry_issue(self,error):
        text=str(error);lower=text.lower()
        section=('Operation' if any(word in lower for word in ('target','one solid','contact')) else
                 'Profile' if any(word in lower for word in ('profile','sketch','wire','curve')) else
                 'Direction and taper' if any(word in lower for word in ('taper','direction','axis')) else
                 'Start' if 'start' in lower else 'Extent')
        return Issue(text,section)

    def refresh_visibility(self):self._render(automatic=False)

    def slotChangedObject(self,obj,prop):
        if self.closed or not self.ready or self.evaluating:return
        if obj.Document==self.source_doc and prop in ('Shape','Geometry','Placement','Constraints'):
            self.epoch+=1;self.scheduler.request()

    def check(self):
        super().check()
        if hasattr(self,'guard'):self.guard.check()

    def handle_axis(self):
        if self.output()=='Solid':
            _,placement,_=self.engine.profile_shape(self.owner,self.refs)
            normal=placement.Rotation.multVec(App.Vector(0,0,1))
        elif self.refs[0][0].isDerivedFrom('Sketcher::SketchObject'):
            obj=self.refs[0][0];placement=self.owner.getGlobalPlacement().inverse().multiply(obj.getGlobalPlacement())
            normal=placement.Rotation.multVec(App.Vector(0,0,1))
        else:
            plane=planes.shape(self.owner,self.refs[0]).findPlane();normal=plane.Axis if plane else None
        axis=planes.describe(self.owner,self.links['direction'])[2] if 'direction' in self.links else normal
        axis=App.Vector(axis).normalize()
        return normal, -axis if self.reverse.isChecked() else axis

    def handle_editable(self,field):
        editor=self.editors[field];ref=getattr(field,'_quantity_reference',None) or {}
        linked=bool(ref) and ('expression' not in ref or bool(ref['expression']))
        return editor.valid and not editor.dirty and not linked and not getattr(field,'_pending_measurement',None)

    def drag_dimension(self,field,value):
        if not self.handle_editable(field):return
        field.setValue(max(field.minimum(),min(field.maximum(),value)));self.values[field]=field.value()
        self.editors[field].reload();self.changed()

    def getStandardButtons(self):return QtWidgets.QDialogButtonBox.NoButton
    def set_ok(self,enabled):self.action_state()

    def has_pending(self):return bool(self.refs) or self.feature is not None or not self.after_apply

    def action_state(self,*args):
        if not hasattr(self,'completion') or self.closed:return
        pending=self.has_pending()
        name_ok=bool(self.names.field.text().strip()) and not any(ord(c)<32 for c in self.names.field.text())
        valid=bool(self.refs) and self.target_ready() and not self.dimensions.issues() and name_ok
        if self.visible.isChecked() and self.automatic.isChecked():valid=valid and self.valid
        self.completion.set_state(valid=valid,pending=pending,busy=self.controller.busy,closed=self.closed)

    def flush(self):
        self.scheduler.timer.stop();self.dimensions.flush()
        for field in self.numbers:field.interpretText();self.values[field]=field.value()
        self.update_output();self.update_target()

    def validate(self):
        issues=list(self.dimensions.issues())
        try:result_names.checked(self.names.field.text())
        except ValueError as error:issues.append(Issue(str(error),'Preview'))
        if not issues:
            try:self.engine.validate(self.owner,self.refs,self.links,self.settings(),self.feature)
            except Exception as error:issues.append(self.geometry_issue(error))
        return tuple(issues)

    @feature_visibility.committing
    def commit(self):
        self.check();self.backend.close();self.presentation.restore()
        values=self.settings();values['_units']=self.dimensions.metadata();values['_result_name']=self.names.value()
        try:self.result=self.engine.save(self.doc,self.refs,self.links,values,self.feature)
        except Exception as error:
            self.presentation.apply();self._render(refresh=True)
            raise ValidationFailure(self.geometry_issue(error)) from error
        return True

    def reset_after_apply(self):
        self.ready=False
        try:
            # End/rebase the existing visibility session at its committed snapshot, never pre-Apply state.
            self.presentation.restore();feature_visibility.end(self)
            self.feature=None;self.refs=[];self.links={};self.automatic_target=None;self.target_mode=self.mode()
            self.after_apply=True;self.valid=False;self.result_shape=self.tool_shape=None
            self.preview_controller.invalidate();task_selection.completed(self)
            self.names.reset();self.dimensions.context=(str(self.source_doc.Uid),self.owner.Name,None,self.source_doc.Name)
            for field,editor,section in self.dimensions.entries.values():editor.variable_context=self.dimensions.context
            self.presentation=SourceDisplay(self);self.refresh_fields()
        finally:self.ready=True
        self._render(automatic=False)

    def discard_pending(self):pass  # Drafts/preview never mutate the feature; no Undo on Cancel.

    def accept(self):return self.controller.done()

    def reject(self,document_closing=False):
        self.document_closing=document_closing
        return self.controller.cancel()

    def close(self):
        if self.closed:return
        self.closed=True
        from . import extrude_task,panel
        if extrude_task._active is self:extrude_task._active=None
        try:self.resources.close()
        finally:
            Gui.Control.closeDialog();panel.end_feature_task(self)
