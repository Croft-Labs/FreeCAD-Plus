# SPDX-License-Identifier: LGPL-2.1-or-later
"""Opt-in shared controls/layers for construction and embedded sketch tasks.

The host retains selection eligibility, native editing and all model transactions.
No document appearance or sketch geometry is changed by these controls.
"""
import FreeCAD as App
from PySide6 import QtCore, QtWidgets
from pivy import coin
from . import TaskController, PreviewController, PreviewMode, ResourceScope, ReferenceCollector, Issue, ValidationFailure
from .controls import Section, SectionErrors, CompletionButtons, add_task_footer, GeometryField, FormulaEditor, DimensionFields, PreviewScheduler
from .native_preview import branch
from .standalone import replace_widget


def register_sketch_workflow(form):
    """Keep native sketch exit controls hidden for this embedded full workflow.

    Tokens keep delayed destruction of an old panel from clearing a newer one.
    The native dialog owns the controls; closing the document is safe in either order.
    """
    import FreeCADGui as Gui
    from shiboken6 import isValid
    box=Gui.getMainWindow().findChild(QtWidgets.QDialogButtonBox,'SketchOperationControls')
    if box is None:return lambda:None
    token=str(id(form))
    tokens=list(box.property('SketchEmbeddedOperations') or [])
    tokens.append(token);box.setProperty('SketchEmbeddedOperations',tokens)
    def close(*args):
        if isValid(box):
            current=list(box.property('SketchEmbeddedOperations') or [])
            if token in current:
                current.remove(token);box.setProperty('SketchEmbeddedOperations',current)
    form.destroyed.connect(close)
    return close


def sectionize(form, group, title=None):
    """Preserve original field/layout objects and their signals."""
    section=Section(title or group.title())
    contents=QtWidgets.QWidget();contents.setLayout(group.layout());section.body.addWidget(contents)
    replace_widget(form,group,section)
    return section


class Layers:
    inputs_first = False

    def __init__(self,task):
        self.task=task;self.root=coin.SoSeparator();self.geometry=coin.SoSeparator();self.inputs=coin.SoSeparator()
        nodes = (self.inputs, self.geometry) if self.inputs_first else (self.geometry, self.inputs)
        for node in nodes:self.root.addChild(node)
        task.scene.addChild(self.root)
        self.input_count=0
    def clear_geometry(self):self.geometry.removeAllChildren()
    def show_target(self,target,style):pass
    def draw(self,node,shape,face,edge,**kwargs):
        # Native BRep export omits isolated vertices in compounds.
        if not shape.Edges and not shape.Faces:
            for vertex in shape.Vertexes:node.addChild(branch(vertex,self.task.world,face,edge,**kwargs))
        else:node.addChild(branch(shape,self.task.world,face,edge,**kwargs))
    def show_overlay(self,shape,style):
        self.draw(self.geometry,shape,style.face,style.edge,transparency=.3,overlay=True)
        self.task.draw_guides(self.geometry)
    def show_result(self,shape):
        # Sketch curves retain native edit-view visibility through supporting solids.
        self.draw(self.geometry,shape,(.7,.7,.7),(.15,.15,.15),overlay=not bool(shape.Faces))
        self.task.draw_guides(self.geometry)
    def show_inputs(self,references):
        self.inputs.removeAllChildren();self.input_count=0;self.input_errors=[]
        for ref in references:
            try:
                shape=self.task.input_shape(ref)
                if shape is not None and not shape.isNull():
                    self.draw(self.inputs,shape,(1,.6,.08),(1,.6,.08),edges_only=True,overlay=True);self.input_count+=1
            except (ValueError,RuntimeError,ReferenceError,IndexError) as error:self.input_errors.append(str(error))
        annotate=getattr(self.task,'annotate_inputs',None)
        if annotate:annotate(self.inputs)
    def close(self):
        if self.task.scene.findChild(self.root)>=0:self.task.scene.removeChild(self.root)


class PanelUI:
    def __init__(self,task,form,sections,*,preview=None,layers=Layers):
        self.task=task;self.form=form;self.sections=sections;self.pickers={};self.editors={};self.handles=[]
        self.errors=SectionErrors(task.status, operation=type(task).__name__)
        for key,section in sections.items():self.errors.register(key,section)
        self.dimensions=DimensionFields(task.owner.Document,task.owner,getattr(task,'feature',None))
        self.preview_section=preview or Section('Preview')
        if preview is None:form.layout().addWidget(self.preview_section)
        if 'Preview' not in sections:self.errors.register('Preview',self.preview_section)
        row=self.preview_section.body
        self.visible=QtWidgets.QCheckBox('Show preview');self.visible.setChecked(True);row.addWidget(self.visible)
        self.display=QtWidgets.QComboBox();self.display.addItems(['Overlay','Show final result']);row.addWidget(self.display)
        self.automatic=QtWidgets.QCheckBox('Recompute on update');self.automatic.setChecked(True);row.addWidget(self.automatic)
        self.refresh_button=QtWidgets.QPushButton('Update preview');row.addWidget(self.refresh_button)
        self.backend=layers(task);self.preview=PreviewController(self.backend)
        self.scheduler=PreviewScheduler(task.render,form)
        self.controller=TaskController(task,report=self.errors.present,check_context=task.check,changed=task.action_state)
        self.completion=CompletionButtons();self.completion.bind(self.controller)
        add_task_footer(form, self.completion)
        self.visible.toggled.connect(lambda:task.render(automatic=False))
        self.display.currentIndexChanged.connect(lambda:task.render(automatic=False))
        self.automatic.toggled.connect(self.schedule);self.refresh_button.clicked.connect(lambda:task.render(force=True))
        self.resources=ResourceScope();self.resources.add(self.preview.close);self.resources.add(self.scheduler.close);self.resources.add(self.clear_handles)
    def picker(self,key,old,title,*,multiple=True,describe=str,reference_key=lambda r:r):
        old.removeEventFilter(self.task)
        picker=GeometryField(title,ReferenceCollector(key=reference_key,multiple=multiple),describe=describe)
        replace_widget(self.form,old,picker);self.pickers[key]=picker
        picker.activated.connect(lambda:self.task.activate_picker(key))
        picker.changed.connect(lambda:self.task.picker_changed(key))
        return picker
    def dimension(self,key,field,section):
        placeholder=QtWidgets.QWidget();replace_widget(self.form,field,placeholder)
        editor=FormulaEditor(field);replace_widget(self.form,placeholder,editor);placeholder.deleteLater();field.show()
        self.dimensions.add(key,field,editor,section=section,errors=self.errors);self.editors[field]=editor
        editor.validityChanged.connect(lambda:self.task.action_state());field.committed.connect(self.schedule)
        return editor
    def issues(self):
        active=getattr(self.task,'active_dimension_keys',lambda:set(self.dimensions.entries))()
        return tuple(i for i in self.dimensions.issues() if i.field in active)
    def flush(self):
        self.scheduler.timer.stop();active=getattr(self.task,'active_dimension_keys',lambda:set(self.dimensions.entries))()
        for key,(field,editor,section) in self.dimensions.entries.items():
            if key in active and not editor.commit():raise ValidationFailure(Issue('Correct the dimension expression.',section,key))
    def schedule(self,*args):
        if not self.task.closed and not self.controller.busy:
            if self.automatic.isChecked():self.scheduler.request()
            else:self.task.render(automatic=False)
    def mode(self):return PreviewMode.OFF if not self.visible.isChecked() else PreviewMode.RESULT if self.display.currentIndex()==1 else PreviewMode.OVERLAY
    def clear_handles(self):
        for handle in self.handles:handle.close()
        self.handles=[]
    def update_handles(self):
        if any(h.dragging for h in self.handles):return
        self.clear_handles()
        if self.visible.isChecked() and self.task.valid:
            self.handles=list(self.task.create_handles())
    def editable(self,field):
        editor=self.editors.get(field)
        ref=getattr(field,'_quantity_reference',None) or {}
        linked=bool(ref) and ('expression' not in ref or bool(ref['expression']))
        return bool(editor and editor.valid and not editor.dirty and not linked and not getattr(field,'_pending_measurement',None))
    def drag(self,field,value):
        if self.editable(field):field.setValue(max(field.minimum(),min(field.maximum(),value)));self.schedule()
    def close(self):self.resources.close()
