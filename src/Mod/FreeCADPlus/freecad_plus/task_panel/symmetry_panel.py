# SPDX-License-Identifier: LGPL-2.1-or-later
"""Presentation bridge for the native sketch symmetry handler, not a second solver."""
import FreeCADGui as Gui
import Part
from PySide6 import QtCore, QtWidgets
from .controls import Section, SectionErrors, CompletionButtons, add_task_footer
from .lifecycle import TaskController, Issue
from .preview import PreviewController, PreviewMode, GeometryPreview, Operation
from .session import Layers, register_sketch_workflow
from ..task_status import TaskStatus


class SymmetryPanel(QtCore.QObject):
    def __init__(self, form, sketch):
        super().__init__(form)
        self.form=form;self.sketch=sketch;self.closed=False;self.finished=False
        self.doc=Gui.activeDocument().Document;self.view=Gui.activeDocument().activeView();self.scene=self.view.getSceneGraph()
        from ..sketch_pattern_panel import PatternPanel
        self.world=PatternPanel.frame(self)
        self.items=form.findChild(QtWidgets.QListWidget,'SymmetryGeometry')
        self.native_status=form.findChild(QtWidgets.QLabel,'SymmetryStatus')
        self.native={key:form.findChild(QtWidgets.QPushButton,'Symmetry'+key.title()) for key in ('done','apply','cancel')}
        root=form.layout();section=Section('Symmetry')
        while root.count():
            item=root.takeAt(0)
            if item.widget():section.body.addWidget(item.widget())
            elif item.layout():item.layout().setParent(None);section.body.addLayout(item.layout())
        root.addWidget(section)
        for button in self.native.values():button.hide();button.installEventFilter(self)
        self.native_status.hide();self.native_status.installEventFilter(self)
        self.status=TaskStatus();root.addWidget(self.status);self.errors=SectionErrors(self.status);self.errors.register('Symmetry',section)
        self.controller=TaskController(self,report=self.errors.present,changed=self.state)
        self.completion=CompletionButtons();self.completion.bind(self.controller)
        add_task_footer(form, self.completion)
        from .native_panel import geometry_picker
        remove=form.findChild(QtWidgets.QPushButton,'SymmetryRemove')
        clear=form.findChild(QtWidgets.QPushButton,'SymmetryClear')
        self.picker=geometry_picker(form,'geometry',self.items,
            references=lambda:[self.items.item(i).data(QtCore.Qt.UserRole) for i in range(self.items.count())],
            remove=remove.click,clear=clear.click,buttons=(remove,clear),changed=self.state)
        self.backend=Layers(self);self.preview=PreviewController(self.backend)
        self.release_sketch=register_sketch_workflow(form)
        form.destroyed.connect(self.close_preview)
        form.shared_panel=self
        self.state()

    def state(self):
        if self.closed:return
        if hasattr(self,'picker'):self.picker.refresh()
        error=self.native_status.property('PlusSymmetryError')
        text=self.native_status.text()
        self.errors.present((Issue(text,'Symmetry'),) if error else ())
        if not error:self.status.setText(text);self.status.setVisible(bool(text))
        self.completion.set_state(valid=self.native['apply'].isEnabled(),pending=self.has_pending(),busy=self.controller.busy)
    def has_pending(self):return self.items.count()>0
    def flush(self):pass
    def validate(self):
        return () if self.native['apply'].isEnabled() else (Issue(self.native_status.text() or 'Complete the symmetry inputs.','Symmetry'),)
    def commit(self):
        self.native['apply'].click()
        return self.items.count()==0
    def reset_after_apply(self):pass
    def discard_pending(self):pass
    def close(self):
        self.close_preview();self.native['cancel'].click()
    def close_preview(self,*args):
        if self.closed:return
        self.closed=True;self.preview.close();self.release_sketch()
    def eventFilter(self,obj,event):
        if event.type()==QtCore.QEvent.EnabledChange or event.type()==QtCore.QEvent.DynamicPropertyChange and bytes(event.propertyName())==b'PlusSymmetryRevision':self.state()
        return False
    def input_shape(self,index):return self.sketch.Geometry[index].toShape()
    def draw_guides(self,node):pass
    def show_preview(self,geometries):
        if self.closed:return
        inputs=tuple(self.items.item(i).data(QtCore.Qt.UserRole) for i in range(self.items.count()))
        shape=Part.makeCompound([geometry.toShape() for geometry in geometries]) if geometries else None
        self.preview.update(key=object(),evaluate=lambda:GeometryPreview(shape,shape),inputs=inputs,
                            mode=PreviewMode.OVERLAY,operation=Operation.TRANSFORM)


def create(form,sketch):return SymmetryPanel(form,sketch)
