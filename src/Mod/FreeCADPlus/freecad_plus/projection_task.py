# SPDX-License-Identifier: LGPL-2.1-or-later
"""External projection collector in the existing sketch task panel."""
from . import task_selection
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore,QtGui,QtWidgets
from . import projections,panel
from .selection_list import SelectionList,removing,reference_key
from .task_status import TaskStatus

_active=None


class ProjectionTask(QtCore.QObject):
    reference_guidance=True
    def __init__(self,sketch,host,group=None,defining=True):
        super().__init__(host)
        self.sketch=sketch;self.doc=sketch.Document;self.view=Gui.activeDocument().activeView()
        self.group=group;self.defining=defining;self.closed=False;self.busy=False
        self.refs=projections.sources(sketch,projections.records(sketch)[group]) if group else []
        self.form=QtWidgets.QGroupBox('External Projection',host);self.form.setObjectName('PlusProjectionTask')
        layout=QtWidgets.QVBoxLayout(self.form)
        label=QtWidgets.QLabel('Curves — click adds; Shift-click removes');label.setWordWrap(True);layout.addWidget(label)
        self.sources=SelectionList();self.sources.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)
        self.sources.setMinimumHeight(150);layout.addWidget(self.sources);self.sources.installEventFilter(self)
        row=QtWidgets.QHBoxLayout();self.remove=QtWidgets.QPushButton('Remove');self.clear=QtWidgets.QPushButton('Clear')
        row.addWidget(self.remove);row.addWidget(self.clear);layout.addLayout(row)
        label=QtWidgets.QLabel('Linked projection · curves follow their source.');label.setWordWrap(True);layout.addWidget(label)
        self.status=TaskStatus();layout.addWidget(self.status)
        row=QtWidgets.QHBoxLayout();self.done=QtWidgets.QPushButton('Done');self.apply_button=QtWidgets.QPushButton('Apply');self.cancel=QtWidgets.QPushButton('Cancel')
        for button in (self.done,self.apply_button,self.cancel):row.addWidget(button)
        layout.addLayout(row);host.layout().insertWidget(0,self.form)
        self.remove.clicked.connect(self.remove_rows);self.clear.clicked.connect(self.clear_rows)
        self.done.clicked.connect(self.accept);self.apply_button.clicked.connect(self.apply);self.cancel.clicked.connect(self.reject)
        self.timer=QtCore.QTimer(self);self.timer.setInterval(200);self.timer.timeout.connect(self.check_edit);self.timer.start()
        Gui.Selection.addObserver(self,0);App.addDocumentObserver(self);self.fields()

    def fields(self):
        self.sources.clear()
        for obj,sub in self.refs:
            element=Part.splitSubname(sub)[2]
            self.sources.addItem(QtWidgets.QListWidgetItem(Gui.getIcon('Sketcher_Projection'),obj.Label+('.'+element if element else '')))
        self.apply_button.setEnabled(bool(self.refs));self.status.setText(str(len(self.refs))+' sources selected.' if self.refs else 'Select source curves.')

    def eventFilter(self,obj,event):
        if not self.closed and obj is self.sources and event.type()==QtCore.QEvent.KeyPress and event.key()==QtCore.Qt.Key_Delete:
            self.remove_rows();return True
        return False

    def remove_rows(self):
        for i in sorted((self.sources.row(item) for item in self.sources.selectedItems()),reverse=True):self.refs.pop(i)
        self.fields()

    def clear_rows(self):self.refs=[];self.fields()

    @task_selection.picked
    def addSelection(self,doc,name,sub,*args):
        if self.closed or self.busy:return
        self.busy=True
        try:
            ref=projections.canonical(self.sketch,(App.getDocument(doc).getObject(name),sub))
            if removing():self.refs=[r for r in self.refs if reference_key(r)!=reference_key(ref)]
            elif reference_key(ref) not in [reference_key(r) for r in self.refs]:self.refs.append(ref)
            Gui.Selection.removeSelection(doc,name,sub);self.fields()
        except Exception as exc:self.status.setError(str(exc))
        finally:self.busy=False

    @task_selection.applied
    def apply(self):
        try:
            projections.save(self.sketch,self.refs,self.group,self.defining)
            self.group=None;self.refs=[];self.fields();return True
        except Exception as exc:self.status.setError(str(exc));return False

    def accept(self):
        if not self.refs or self.apply():self.reject()

    def check_edit(self):
        try:
            gui=Gui.activeDocument();edit=gui.getInEdit() if gui else None
            if edit is None or edit.Object!=self.sketch or gui.activeView()!=self.view:self.reject()
        except (RuntimeError,ReferenceError):self.reject()

    def reject(self,*args,reset_handler=True):
        global _active
        if self.closed:return
        self.closed=True;self.timer.stop();Gui.Selection.removeObserver(self);App.removeDocumentObserver(self)
        self.form.hide();self.form.deleteLater()
        if _active is self:_active=None
        if reset_handler and Gui.activeDocument() and Gui.activeDocument().getInEdit():Gui.runCommand('Sketcher_StopOperation')
        panel.end_feature_task(self);self.deleteLater()

    def slotDeletedDocument(self,doc):
        if doc==self.doc:self.reject()

    def slotDeletedObject(self,obj):
        if self.closed:return
        if obj==self.sketch:self.reject();return
        self.refs=[ref for ref in self.refs if ref[0]!=obj];self.fields()

    def slotUndoDocument(self,doc):
        if not self.closed and doc==self.doc:
            self.group=None;self.refs=[];self.fields()

    slotRedoDocument=slotUndoDocument


def show(group=None,defining=True):
    global _active
    if _active and not _active.closed:_active.reject(reset_handler=False)
    gui=Gui.activeDocument();edit=gui.getInEdit() if gui else None
    if edit is None or not edit.Object.isDerivedFrom('Sketcher::SketchObject'):raise ValueError('Edit a sketch first.')
    dock=Gui.getMainWindow().findChild(QtWidgets.QDockWidget,'Tasks')
    host=next((w for w in dock.findChildren(QtWidgets.QWidget) if w.inherits('Gui::TaskView::TaskPanel')),None) if dock else None
    if host is None:raise ValueError('The sketch task panel is unavailable.')
    initial=task_selection.take_sketch_inputs(edit.Object)
    from .sketch_reference_panels import ProjectionPanel
    task=ProjectionPanel(edit.Object,host,group,defining);_active=task;panel.begin_feature_task(task)
    if group is None:
        for doc,name,sub in initial:task.addSelection(doc,name,sub)
    return task


def handler_closed():
    task=_active
    if task is not None and not task.closed:QtCore.QTimer.singleShot(0,lambda:task.reject(reset_handler=False))
