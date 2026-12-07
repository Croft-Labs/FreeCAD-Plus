# SPDX-License-Identifier: LGPL-2.1-or-later
"""Active-component variable editor and deferred dimension popup."""
from . import task_selection
import copy
import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore,QtWidgets
from . import variables as model
from .variable_ui import Form

_active=None
_popup=None


def release_popup(popup):
    global _popup
    if _popup is popup:_popup=None


def context():
    doc=App.ActiveDocument
    if doc is None:raise ValueError('Open a document first.')
    root=next((o for o in doc.Objects if 'PlusFormat' in o.PropertiesList),None)
    if root:
        from . import editing
        owner,path=editing.context_path(doc,allow_native=True)
        return owner.Document,owner
    return doc,None


class Task:
    def __init__(self):
        self.doc,self.owner=context();self.draft=model.Draft(self.doc,self.owner);self.form=Form(self.draft)
        self.form.done.clicked.connect(self.accept);self.form.apply.clicked.connect(self.apply);self.form.cancel.clicked.connect(self.reject)
        self.closed=False
        from .task_panel.remaining import variables
        variables(self)
    @task_selection.applied
    def apply(self):
        try:
            if context()!=(self.doc,self.owner):raise ValueError('The active component changed. Reopen Variables.')
            self.form.flush();self.draft.validate()
            self.doc.openTransaction('Edit variables')
            try:self.draft.apply();self.doc.commitTransaction()
            except Exception:self.doc.abortTransaction();raise
            self.form.grid.fill();self.form.grid.clearSelection();self.form.grid.setCurrentCell(-1,-1);self.form.notes.clear()
            self.form.status.setText('Changes applied. Select a variable or add another.')
            from . import panel
            if panel._panel:panel._panel.refresh()
            return True
        except Exception as error:self.form.status.setError(str(error));return False
    def accept(self):
        if self.apply():return self.reject()
        return False
    def reject(self):
        task_selection.end(self)
        global _active
        if self.closed:return True
        self.closed=True
        if _active is self:_active=None;Gui.Control.closeDialog()
        return True
    def getStandardButtons(self):return 0
    def isAllowedAlterSelection(self):return True
    def isAllowedAlterView(self):return True
    def isAllowedAlterDocument(self):return False


def show():
    global _active
    if Gui.Control.activeDialog():raise ValueError('Finish the current task first.')
    _active=Task();Gui.Control.showDialog(_active);task_selection.begin(_active, highlight=False);return _active


class Popup(QtWidgets.QDialog):
    def __init__(self,field):
        super().__init__(field.window(),QtCore.Qt.Tool);self.field=field;self.doc,self.owner=context()
        self.finished.connect(lambda *_:release_popup(self))
        self.destroyed.connect(lambda *_:release_popup(self))
        controller=getattr(field,'_formula_controller',None)
        if controller:
            from .dimension_formula import context as field_context
            self.doc,self.owner,_=field_context(field)
        self.scope=field.window();ancestor=field.parentWidget()
        while ancestor is not None:
            if type(ancestor).__module__.startswith('freecad_plus'):self.scope=ancestor
            ancestor=ancestor.parentWidget()
        pending=next((getattr(candidate,'_pending_variables',None) for candidate in [field,*self.scope.findChildren(QtWidgets.QWidget)] if getattr(candidate,'_pending_variables',None)),None)
        self.draft=model.Draft(self.doc,self.owner,copy.deepcopy(pending))
        self.setWindowTitle('Variables for dimension');self.setModal(False);self.resize(720,480)
        self.form=Form(self.draft,True);root=QtWidgets.QVBoxLayout(self);root.addWidget(self.form)
        self.form.default_value='0 '+(getattr(field,'_unit',None) or field.property('unit') or '')
        self.form.done.clicked.connect(self.use);self.form.cancel.clicked.connect(self.reject);field.destroyed.connect(self.reject)
        self.form.status.setText('Choose a variable to insert in the dimension expression.')
        self.form.grid.edited.connect(self.filter);self.filter()
    def filter(self):
        from .dimension_actions import field_dimension
        first=None
        for i,row in enumerate(self.draft.rows):
            try:hidden=not (getattr(self.field,'_formula_controller',None) or self.field.objectName()=='PlusSketchValue') and self.draft.evaluate(row['value']).Unit!=field_dimension(self.field)
            except Exception:hidden=False
            self.form.grid.setRowHidden(i,hidden)
            if not hidden and first is None:first=i
        if first is not None and (self.form.grid.currentRow()<0 or self.form.grid.isRowHidden(self.form.grid.currentRow())):self.form.grid.selectRow(first)
    def use(self):
        try:
            from . import dimension_actions,quantity_links
            controller=getattr(self.field,'_formula_controller',None)
            if not controller and context()!=(self.doc,self.owner):raise ValueError('The active component changed. Reopen Variables.')
            self.form.flush();row=self.form.grid.selected()
            # Flushing processes Show events: the task's shared editor may have
            # attached since the popup opened. Route to the current editor.
            controller=getattr(self.field,'_formula_controller',None)
            if row is None:raise ValueError('Select a variable to use.')
            self.draft.validate();value=self.draft.evaluate(row['value'])
            if controller:
                controller.use_variable(self.draft,row);self.accept();return
            if value.Unit!=dimension_actions.field_dimension(self.field):raise ValueError('This variable has incompatible units for the dimension.')
            reference=model.ref(row,self.doc);payload=copy.deepcopy(self.draft.payload())
            if self.field.property('quantityBindingDocument'):
                # Native tasks already own an Undo transaction; reject cancels their changes.
                target=App.getDocument(self.field.property('quantityBindingDocument')).getObject(self.field.property('quantityBindingObject'))
                self.draft.apply(target)
                dimension_actions.set_field(self.field,value,row.get('unit') or getattr(self.field,'_unit',None) or self.field.property('presentationUnit') or self.field.property('unit'),reference)
            else:
                unit=row.get('unit') or getattr(self.field,'_unit',None) or self.field.property('presentationUnit') or self.field.property('unit')
                with QtCore.QSignalBlocker(self.field):dimension_actions.set_field(self.field,value,unit,None)
                self.field._quantity_reference=reference;self.field._pending_variables=payload
                for sibling in self.scope.findChildren(QtWidgets.QWidget):
                    previous=getattr(sibling,'_pending_variables',None)
                    if previous and previous['document']==payload['document']:sibling._pending_variables=copy.deepcopy(payload)
                self.field.setToolTip('Linked to '+row['name']);self.field.editingFinished.emit()
                if hasattr(self.field,'committed'):self.field.committed.emit()
            self.accept()
        except Exception as error:self.form.status.setError(str(error))


def popup(field):
    global _popup
    if _popup:_popup.close()
    _popup=Popup(field);_popup.show();return _popup


def dispatch():
    from . import ui_modes
    if ui_modes.modes()[2]!='Plus':return False
    try:show()
    except Exception as error:QtWidgets.QMessageBox.warning(Gui.getMainWindow(),'Variables',str(error))
    return True
