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
        controller=getattr(field,'_formula_controller',None)
        if target is not None and controller is None:
            prop=field.property('quantityBindingProperty')
            if reference is None:target.setExpression(prop,None)
            field.setProperty('presentationEdited',True)
            from .quantity_fields import save
            metadata={prop:unit}
            if reference:metadata[quantity_links.PREFIX+prop]=json.dumps(reference)
            save(target,metadata)
        from .variables import reference_name
        field.setToolTip(('Linked to '+reference_name(reference)) if reference else '')
        if controller:
            controller.reload(from_field=True);controller.dirty=True
            if target is not None and not controller.property_cell:controller.commit()
        field.editingFinished.emit()
        if hasattr(field,'committed'):field.committed.emit()
    finally:field._setting_reference=False


def clear_reference(field,*unused):
    if not getattr(field,'_setting_reference',False):
        field._quantity_reference=None;field._pending_measurement=None;field._pending_variables=None


def variables(field):
    from .variable_task import popup
    return popup(field)


def attach(field):
    if field.property('PlusDimensionActions') or (field.isReadOnly() and not field.property('quantityBindingProperty')) or field.isHidden():return
    # Wrapping reparents the native editor, which causes focus-out and commits
    # its draft. Leave an active field (including its line edit) untouched;
    # the next scan can add the actions after the user moves focus away.
    focused=QtWidgets.QApplication.focusWidget()
    if focused is not None and (focused is field or field.isAncestorOf(focused)):return
    # Native display/grid/preferences controls are not feature dimensions.
    if not hasattr(field,'_dimension') and not field.property('quantityBindingProperty'):
        ancestor=field.parentWidget()
        while ancestor is not None:
            if isinstance(ancestor,QtWidgets.QDialog):
                if 'Preferences' in ancestor.metaObject().className():return
                break
            if type(ancestor).__module__.startswith('freecad_plus') or isinstance(ancestor,QtWidgets.QDockWidget) and ancestor.objectName()=='Tasks':break
            ancestor=ancestor.parentWidget()
        if ancestor is None:return
    dim=field_dimension(field)
    if dim not in (App.Units.Length,App.Units.Angle):return
    parent=field.parentWidget()
    if parent is None or parent.layout() is None:return
    placeholder=QtWidgets.QWidget(parent)
    old=parent.layout().replaceWidget(field,placeholder)
    if old is None:placeholder.deleteLater();return
    from .dimension_formula import Editor
    wrap=Editor(field)
    parent.layout().replaceWidget(placeholder,wrap);placeholder.deleteLater()
    wrap.show();parent.layout().setSizeConstraint(QtWidgets.QLayout.SetMinimumSize)
    parent.layout().invalidate();parent.updateGeometry()
    container=parent.parentWidget()
    while container is not None and not isinstance(container,QtWidgets.QDockWidget):
        layout=QtWidgets.QWidget.layout(container)
        if type(container).__module__.startswith('freecad_plus') and layout:
            layout.setSizeConstraint(QtWidgets.QLayout.SetMinimumSize);container.updateGeometry()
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
        if event.type() in (QtCore.QEvent.Show,QtCore.QEvent.FocusOut) and isinstance(obj,QtWidgets.QWidget):
            if hasattr(obj,'_dimension') or obj.inherits('Gui::QuantitySpinBox') or obj.inherits('Gui::InputField'):
                # Prepare before Qt gives a newly shown control initial focus.
                # An already focused control is still deferred by attach().
                if event.type()==QtCore.QEvent.Show:
                    from .ui_modes import modes
                    if modes()[2]=='Plus':
                        try:attach(obj)
                        except (ValueError,TypeError,RuntimeError):pass
                # Retry skipped active fields after their genuine focus-out has
                # completed; never reparent inside the focus transition itself.
                _timer.start(0)
        return False


_events=None
def install():
    global _timer,_events
    if _timer is None:
        _timer=QtCore.QTimer(Gui.getMainWindow());_timer.setSingleShot(True);_timer.timeout.connect(scan)
        _events=TaskControls(Gui.getMainWindow());QtWidgets.QApplication.instance().installEventFilter(_events)
        _timer.start(0)
