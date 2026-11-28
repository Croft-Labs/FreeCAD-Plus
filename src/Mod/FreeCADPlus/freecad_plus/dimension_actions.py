# SPDX-License-Identifier: LGPL-2.1-or-later
"""Shared measurement and variable actions beside length/angle task controls."""
import FreeCAD as App
import FreeCADGui as Gui
import json
from PySide6 import QtCore,QtWidgets
from . import quantity_links

_timer=None
_variables=None


def field_dimension(field):
    if hasattr(field,'_dimension'):return field._dimension
    unit=field.property('unit')
    return App.Units.Quantity('1 '+unit).Unit


def set_field(field,value,unit,reference=None):
    if value.Unit!=field_dimension(field):raise ValueError('The selected value has incompatible units.')
    target=None
    if field.property('quantityBindingDocument'):
        target=App.getDocument(field.property('quantityBindingDocument')).getObject(field.property('quantityBindingObject'))
    if reference:quantity_links.resolve(reference,target.Document if target else None,target)
    field._setting_reference=True
    try:
        if hasattr(field,'_unit'):
            if not field.minimum()<=value.Value<=field.maximum():raise ValueError('The measured value is outside this dimension’s allowed range.')
            field.setSuffix(unit);field.setValue(value.Value)
        else:
            field.setProperty('presentationUnit',unit);field.setProperty('rawValue',value.Value)
            if abs(float(field.property('rawValue'))-value.Value)>1e-9:raise ValueError('The value is outside this dimension’s allowed range.')
        field._quantity_reference=reference
        if target is not None:
            prop=field.property('quantityBindingProperty')
            if reference is None:target.setExpression(prop,None)
            field.setProperty('presentationEdited',True)
            from .quantity_fields import save
            metadata={prop:unit}
            if reference:metadata[quantity_links.PREFIX+prop]=json.dumps(reference)
            save(target,metadata)
        field.setToolTip(('Linked to '+reference['object']+'.'+reference['property']) if reference else '')
        field.editingFinished.emit()
        if hasattr(field,'committed'):field.committed.emit()
    finally:field._setting_reference=False


def clear_reference(field,*unused):
    if not getattr(field,'_setting_reference',False):
        field._quantity_reference=None;field._pending_measurement=None


class Variables(QtWidgets.QDialog):
    def __init__(self,field):
        super().__init__(Gui.getMainWindow(),QtCore.Qt.Tool);self.field=field
        from .measurement_task import context
        self.context=context();window_doc,owner,_=self.context
        self.doc=owner.Document if owner else window_doc
        field.destroyed.connect(self.reject)
        self.setWindowTitle('Variables for dimension');self.setModal(False);self.resize(480,460)
        root=QtWidgets.QVBoxLayout(self);form=QtWidgets.QFormLayout();self.sets=QtWidgets.QComboBox();form.addRow('Variable set',self.sets);root.addLayout(form)
        self.search=QtWidgets.QLineEdit();self.search.setPlaceholderText('Search variables');root.addWidget(self.search)
        self.table=QtWidgets.QTreeWidget();self.table.setRootIsDecorated(False);self.table.setHeaderLabels(['Variable','Type','Value']);root.addWidget(self.table)
        self.description=QtWidgets.QLabel('The dimension follows the selected variable. Its definition stays unchanged.');self.description.setWordWrap(True);root.addWidget(self.description)
        self.status=QtWidgets.QLabel();self.status.setWordWrap(True);root.addWidget(self.status)
        row=QtWidgets.QHBoxLayout();row.addStretch();self.use=QtWidgets.QPushButton('Use variable');cancel=QtWidgets.QPushButton('Cancel');row.addWidget(self.use);row.addWidget(cancel);root.addLayout(row)
        self.sources=[obj for obj in self.doc.Objects if obj.TypeId=='App::VarSet']
        for obj in self.sources:self.sets.addItem(obj.Label)
        self.sets.currentIndexChanged.connect(self.populate);self.search.textChanged.connect(self.filter)
        self.table.currentItemChanged.connect(self.selection);self.use.clicked.connect(self.accept_value);cancel.clicked.connect(self.reject);self.populate()
    def populate(self,*unused):
        self.table.clear()
        if not self.sources:self.selection();return
        obj=self.sources[self.sets.currentIndex()];dim=field_dimension(self.field)
        for prop in obj.PropertiesList:
            value=getattr(obj,prop)
            if isinstance(value,App.Units.Quantity) and value.Unit==dim:
                item=QtWidgets.QTreeWidgetItem([prop,'Angle' if dim==App.Units.Angle else 'Length',value.UserString])
                item.setData(0,QtCore.Qt.UserRole,quantity_links.reference(obj,prop));self.table.addTopLevelItem(item)
        if self.table.topLevelItemCount():self.table.setCurrentItem(self.table.topLevelItem(0))
        self.filter()
    def filter(self,*unused):
        text=self.search.text().casefold()
        for i in range(self.table.topLevelItemCount()):
            item=self.table.topLevelItem(i);item.setHidden(text not in item.text(0).casefold())
        self.selection()
    def selection(self,*unused):
        item=self.table.currentItem();valid=item is not None and not item.isHidden();self.use.setEnabled(valid)
        self.status.setText(('Reference: '+item.data(0,QtCore.Qt.UserRole)['object']+'.'+item.text(0)) if valid else 'No compatible variable selected.')
    def accept_value(self):
        try:
            from .measurement_task import context
            if context()!=self.context:raise ValueError('The active component changed. Reopen the variable picker.')
            item=self.table.currentItem()
            if item is None or item.isHidden():raise ValueError('Select a compatible variable.')
            ref=item.data(0,QtCore.Qt.UserRole);obj,prop,value=quantity_links.resolve(ref)
            unit=self.field._unit if hasattr(self.field,'_unit') else self.field.property('presentationUnit') or self.field.property('unit')
            set_field(self.field,value,unit,ref);self.accept()
        except Exception as error:self.status.setText(str(error))


def variables(field):
    global _variables
    if _variables:_variables.close()
    _variables=Variables(field);_variables.show();return _variables


def attach(field):
    if field.property('PlusDimensionActions') or field.isReadOnly() or field.isHidden():return
    # Native display/grid/preferences controls are not feature dimensions.
    if not hasattr(field,'_dimension') and not field.property('quantityBindingProperty'):
        ancestor=field.parentWidget()
        while ancestor is not None and not type(ancestor).__module__.startswith('freecad_plus'):
            ancestor=ancestor.parentWidget()
        if ancestor is None:return
    dim=field_dimension(field)
    if dim not in (App.Units.Length,App.Units.Angle):return
    parent=field.parentWidget()
    if parent is None or parent.layout() is None:return
    wrap=QtWidgets.QWidget(parent);wrap.setObjectName('PlusDimensionActions');row=QtWidgets.QHBoxLayout(wrap);row.setContentsMargins(0,0,0,0);row.setSpacing(3)
    old=parent.layout().replaceWidget(field,wrap)
    if old is None:wrap.deleteLater();return
    field.setProperty('PlusDimensionActions',True);row.addWidget(field,1)
    wrap.setSizePolicy(QtWidgets.QSizePolicy.Expanding,QtWidgets.QSizePolicy.Fixed)
    wrap.setMinimumHeight(max(28,field.minimumSizeHint().height()))
    row.setSizeConstraint(QtWidgets.QLayout.SetMinimumSize)
    measure=QtWidgets.QToolButton(wrap);measure.setObjectName('MeasureDimension');measure.setIcon(Gui.getIcon('umf-measurement'));measure.setToolTip('Measure this dimension')
    var=QtWidgets.QToolButton(wrap);var.setObjectName('VariableDimension');var.setText('{}');var.setToolTip('Use a variable')
    for button in (measure,var):button.setFixedSize(28,28);row.addWidget(button)
    from . import measurement_task
    measure.clicked.connect(lambda:measurement_task.popup(field));var.clicked.connect(lambda:variables(field))
    if hasattr(field,'valueChanged'):field.valueChanged.connect(lambda *args:clear_reference(field))
    line=field if isinstance(field,QtWidgets.QLineEdit) else field.findChild(QtWidgets.QLineEdit)
    if line:line.textEdited.connect(lambda *args:clear_reference(field))
    wrap.show();parent.layout().setSizeConstraint(QtWidgets.QLayout.SetMinimumSize)
    parent.layout().invalidate();parent.updateGeometry()
    container=parent.parentWidget()
    while container is not None and not isinstance(container,QtWidgets.QDockWidget):
        if type(container).__module__.startswith('freecad_plus') and container.layout():
            container.layout().setSizeConstraint(QtWidgets.QLayout.SetMinimumSize);container.updateGeometry()
        container=container.parentWidget()


def scan():
    # Only active task/dialog controls; never decorate Property editor cells.
    from . import ui_modes
    if ui_modes.modes()[2]!='Plus':return
    main=Gui.getMainWindow();roots=[]
    task=main.findChild(QtWidgets.QDockWidget,'Tasks')
    if task:roots.append(task)
    roots.extend(w for w in QtWidgets.QApplication.topLevelWidgets() if isinstance(w,QtWidgets.QDialog) and w.isVisible())
    for root in roots:
        for field in root.findChildren(QtWidgets.QWidget):
            if hasattr(field,'_dimension') or (field.isVisible() and (field.inherits('Gui::QuantitySpinBox') or field.inherits('Gui::InputField'))):
                try:attach(field)
                except (ValueError,TypeError,RuntimeError):pass


class TaskControls(QtCore.QObject):
    def eventFilter(self,obj,event):
        if event.type()==QtCore.QEvent.Show and isinstance(obj,QtWidgets.QWidget):
            if hasattr(obj,'_dimension') or obj.inherits('Gui::QuantitySpinBox') or obj.inherits('Gui::InputField'):
                _timer.start(0)
        return False


_events=None
def install():
    global _timer,_events
    if _timer is None:
        _timer=QtCore.QTimer(Gui.getMainWindow());_timer.setSingleShot(True);_timer.timeout.connect(scan)
        _events=TaskControls(Gui.getMainWindow());QtWidgets.QApplication.instance().installEventFilter(_events)
        _timer.start(0)
