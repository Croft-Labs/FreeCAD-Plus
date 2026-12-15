# SPDX-License-Identifier: LGPL-2.1-or-later
"""Inline dimension drafts; native expressions own saved dependencies."""
import copy
import json
import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore,QtWidgets
from . import variables,quantity_links
from .variable_ui import Formula,watch_variables
from .task_status import TaskStatus,DimensionError

_property_editors={}


def binding(field):
    name=field.property('quantityBindingDocument')
    return (App.getDocument(name).getObject(field.property('quantityBindingObject')),field.property('quantityBindingProperty')) if name else (None,None)


def context(field):
    target,prop=binding(field)
    if target:
        from . import document
        root=next((o for o in target.Document.Objects if 'PlusFormat' in o.PropertiesList),None)
        owner=next((p for p in root.Definitions if document.owned_path(p,target) is not None),None) if root else None
        return target.Document,owner,target
    pinned=getattr(getattr(field,'_formula_controller',None),'variable_context',None)
    if pinned:
        doc=App.listDocuments().get(pinned[3])
        if doc is None or str(doc.Uid)!=pinned[0]:raise ValueError('The dimension document is no longer available.')
        return doc,doc.getObject(pinned[1]) if pinned[1] else None,doc.getObject(pinned[2]) if pinned[2] else None
    from .variable_task import context as active_context
    doc,owner=active_context();return doc,owner,owner or next(iter(doc.Objects),None)


class Editor(QtWidgets.QWidget):
    def __init__(self,field,property_cell=False):
        super().__init__(field.parentWidget());self.field=field;self.property_cell=property_cell
        self.busy=True;self.dirty=False;self.valid=True;self.popups=[];self.variable_context=None;self.variable_rows=[]
        self.setObjectName('PlusInlineDimension');self.setProperty('PlusDimensionEditor',property_cell)
        self.setAttribute(QtCore.Qt.WA_StyledBackground,True)
        self.setAutoFillBackground(True);self.setSizePolicy(QtWidgets.QSizePolicy.Expanding,QtWidgets.QSizePolicy.Fixed)
        field._formula_controller=self;field.setProperty('PlusDimensionActions',True)
        if property_cell:field.setObjectName('PlusPropertyQuantity')
        root=QtWidgets.QVBoxLayout(self);root.setContentsMargins(2,2,2,2);root.setSpacing(4)
        line=QtWidgets.QHBoxLayout();line.setAlignment(QtCore.Qt.AlignTop);root.addLayout(line)
        self.result_column=QtWidgets.QWidget();left=QtWidgets.QVBoxLayout(self.result_column);left.setContentsMargins(0,0,0,0)
        caption=QtWidgets.QHBoxLayout();icon=QtWidgets.QLabel();icon.setPixmap(Gui.getIcon('bound-expression').pixmap(20,20));caption.addWidget(icon);caption.addWidget(QtWidgets.QLabel('='));caption.addStretch();left.addLayout(caption)
        self.result=QtWidgets.QLabel();left.addWidget(self.result);left.addStretch();line.addWidget(self.result_column)
        self.stack=QtWidgets.QStackedWidget();self.stack.setSizePolicy(QtWidgets.QSizePolicy.Expanding,QtWidgets.QSizePolicy.Ignored)
        self.formula=Formula(self.names);self.formula.setObjectName('PlusDimensionFormula');self.stack.addWidget(field);self.stack.addWidget(self.formula);line.addWidget(self.stack,1)
        buttons=QtWidgets.QHBoxLayout();buttons.addStretch()
        self.fx=QtWidgets.QToolButton();self.fx.setIcon(Gui.getIcon('bound-expression'));self.fx.setCheckable(True);self.fx.setToolTip('Expand or collapse expression editor');self.fx.setObjectName('FormulaDimension')
        self.measure=QtWidgets.QToolButton();self.measure.setIcon(Gui.getIcon('umf-measurement'));self.measure.setToolTip('Measure this dimension');self.measure.setObjectName('MeasureDimension')
        self.variable=QtWidgets.QToolButton();self.variable.setText('{}');self.variable.setToolTip('Create, edit or use variables');self.variable.setObjectName('VariableDimension')
        for button in (self.fx,self.measure,self.variable):button.setFixedSize(28,28);buttons.addWidget(button)
        root.addLayout(buttons);self.status=TaskStatus('');root.addWidget(self.status);self.status.hide()
        self.errors=DimensionError(self.formula,self.status,self.resize_editor)
        self.setFocusProxy(self.formula);self.formula.installEventFilter(self)
        # The live value is the most visible part of a collapsed dimension.
        # Treat a click there as an explicit request to replace this quantity.
        if not property_cell:
            for label in self.result_column.findChildren(QtWidgets.QLabel):
                label.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents)
            self.result_column.setCursor(QtCore.Qt.IBeamCursor)
            self.result_column.installEventFilter(self)
        self.fx.toggled.connect(self.mode);self.formula.textChanged.connect(self.changed);self.formula.resized.connect(self.resize_editor)
        self.variable.clicked.connect(self.open_variables);self.measure.clicked.connect(self.open_measure)
        field.editingFinished.connect(self.numeric_finished)
        edit=field if isinstance(field,QtWidgets.QLineEdit) else field.findChild(QtWidgets.QLineEdit)
        if edit:edit.textEdited.connect(self.literal_edited)
        self.busy=False;self.reload()
        watch_variables(self)
        if property_cell:QtCore.QTimer.singleShot(0,self.initialize_property)

    def initialize_property(self):
        self.reload();self.reveal()

    def unit(self):
        explicit=getattr(self.field,'_unit',None) or self.field.property('presentationUnit')
        match=variables.LITERAL.fullmatch(self.field.text())
        return explicit or (match[1].strip().replace('°','deg') if match else None) or self.field.property('unit') or 'mm'

    def draft(self):
        doc,owner,target=context(self.field)
        self.variable_context=(str(doc.Uid),owner.Name if owner else None,target.Name if target else None,doc.Name)
        pending=getattr(self.field,'_pending_variables',None)
        draft=variables.Draft(doc,owner,copy.deepcopy(pending))
        if pending and draft.refresh_names():self.field._pending_variables=draft.payload()
        return draft,target

    def sync_names(self,draft):
        mapping=variables.renamed(self.variable_rows,draft.rows)
        if mapping:
            with QtCore.QSignalBlocker(self.formula):self.formula.rename(mapping)
        self.variable_rows=copy.deepcopy(draft.rows)

    def variable_names_changed(self,doc):
        if not self.busy and self.variable_context and doc.Name==self.variable_context[3] and str(doc.Uid)==self.variable_context[0]:self.changed(mark_dirty=False)

    def names(self):
        try:return [r['name'] for r in self.draft()[0].rows]
        except Exception:return []

    def reload(self,from_field=False):
        if self.busy:return
        self.busy=True
        try:
            self.variable_rows=copy.deepcopy(self.draft()[0].rows)
            ref=getattr(self.field,'_quantity_reference',None);target,prop=binding(self.field)
            expression=dict(target.ExpressionEngine).get(prop,'') if target and not from_field else ''
            if target and not ref and not from_field:
                raw=getattr(target,'QuantityPresentationUnits',{}).get('@reference:'+prop)
                saved=json.loads(raw) if raw else None
                if saved and saved.get('saved_expression')==expression:ref=saved;self.field._quantity_reference=ref
            text=variables.reference_name(ref,context(self.field)[0]) if ref else ''
            if not text and expression:text=variables.display_expression(target.Document,expression)
            if not text:
                from .dimension_actions import field_dimension
                raw=self.field.value() if hasattr(self.field,'_unit') else self.field.property('rawValue')
                text=(self.field.textFromValue(raw)
                      if hasattr(self.field,'_unit') and self.field.property('PlusPreferenceDecimals')
                      else variables.literal(App.Units.Quantity(raw,field_dimension(self.field)),self.unit()))
            self.formula.setPlainText(text);self.dirty=False
        finally:self.busy=False
        self.field._formula_error=None;self.valid=True;self.enable_actions()
        self.mode(self.fx.isChecked(),initial=True)

    def resize_editor(self):
        self.stack.setFixedHeight(self.formula.height())
        if self.layout():self.layout().activate()
        height=self.sizeHint().height();changed=self.property('PlusEditorHeight')!=height
        self.setProperty('PlusEditorHeight',height);self.updateGeometry()
        if self.property_cell and changed:QtCore.QTimer.singleShot(0,self.reveal)

    def reveal(self):
        try:
            view=self.parentWidget()
            while view and not isinstance(view,QtWidgets.QAbstractItemView):view=view.parentWidget()
            if view:
                view.doItemsLayout();view.scrollTo(view.currentIndex())
        except RuntimeError:pass

    def mode(self,enabled,initial=False):
        self.stack.setCurrentIndex(1);self.result_column.show();self.formula.setExpanded(enabled)
        if initial:self.changed(mark_dirty=False)
        self.resize_editor()

    def evaluate(self):
        draft,target=self.draft()
        self.sync_names(draft)
        from .dimension_actions import field_dimension
        value,expression,entered=variables.dimension_expression(draft,self.formula.toPlainText(),self.unit(),field_dimension(self.field),target)
        minimum=self.field.minimum() if hasattr(self.field,'minimum') else self.field.property('minimum')
        maximum=self.field.maximum() if hasattr(self.field,'maximum') else self.field.property('maximum')
        if isinstance(minimum,(int,float)) and value.Value<minimum or isinstance(maximum,(int,float)) and value.Value>maximum:raise ValueError('The formula result is outside the allowed range.')
        return draft,target,value,expression,entered

    def changed(self,*unused,mark_dirty=True):
        if self.busy:return
        if mark_dirty:self.dirty=True
        try:
            draft,target,value,expression,entered=self.evaluate()
            unit=variables.literal_unit(self.formula.toPlainText(),value.Unit)
            if unit:
                if hasattr(self.field,'_unit'):self.field._unit=unit
                else:self.field.setProperty('presentationUnit',unit)
            from .sketch_dimension import places
            factor=App.Units.Quantity('1 '+self.unit()).Value
            self.result.setText(format(value.Value/factor,'.'+str(places(self.unit()))+'f')+' '+self.unit())
            self.field._formula_error=None;self.valid=True;self.errors.clear();self.busy=True;self.field._setting_reference=True
            try:
                with QtCore.QSignalBlocker(self.field):
                    if hasattr(self.field,'_unit'):self.field.setValue(value.Value)
                    else:self.field.setProperty('rawValue',value.Value)
                ref=getattr(self.field,'_quantity_reference',None)
                self.backend_text=self.field.text()
                if mark_dirty or not ref and self.dirty or ref and 'expression' in ref:
                    self.field._quantity_reference=dict(document=str(draft.doc.Uid),expression=expression,entered=entered,context=target.Name if target else None)
            finally:self.field._setting_reference=False;self.busy=False
        except Exception as error:
            self.valid=False;self.field._formula_error=str(error);self.result.setText('—');self.errors.setError(str(error))
        self.enable_actions();self.resize_editor()

    def enable_actions(self):
        if self.property_cell:return
        scope=self.window();ancestor=self.parentWidget()
        while ancestor:
            if isinstance(ancestor,QtWidgets.QDockWidget):scope=ancestor;break
            ancestor=ancestor.parentWidget()
        invalid=any(getattr(w,'_formula_error',None) for w in scope.findChildren(QtWidgets.QWidget))
        for button in scope.findChildren(QtWidgets.QPushButton):
            if button.text().replace('&','').lower() not in ('done','apply','ok'):continue
            if invalid and button.isEnabled():button.setProperty('PlusFormulaDisabled',True);button.setEnabled(False)
            elif not invalid and button.property('PlusFormulaDisabled'):button.setProperty('PlusFormulaDisabled',False);button.setEnabled(True)

    def prepare(self):
        # Native task controls also receive programmatic resets/prefills. Adopt
        # those values without allowing a bound property's recompute to replace
        # its saved expression or an active user draft.
        if not binding(self.field)[0] and self.field.text()!=getattr(self,'backend_text',self.field.text()) and (not self.dirty or not self.formula.hasFocus()):
            self.formula.setPlainText(self.field.text())
        self.changed(mark_dirty=False)
        if not self.valid:raise ValueError(self.field._formula_error)

    def commit(self):
        if self.busy:return True
        try:
            self.prepare()
            if not self.dirty:return True
            target,prop=binding(self.field)
            if target:
                doc=target.Document;own=not (doc.HasPendingTransaction or App.getActiveTransaction())
                if own:doc.openTransaction('Edit dimension formula')
                try:
                    self.busy=True;self.setProperty('PlusFormulaCommitting',True);metadata={prop:self.unit()}
                    if getattr(self.field,'_quantity_reference',None):metadata['@reference:'+prop]=json.dumps(self.field._quantity_reference)
                    payload=getattr(self.field,'_pending_variables',None)
                    if payload:metadata['@variables:'+prop]=json.dumps(payload)
                    pending=getattr(self.field,'_pending_measurement',None)
                    if pending:metadata['@measurement:'+prop]=json.dumps(pending)
                    from .quantity_fields import save
                    save(target,metadata);doc.recompute()
                    if own:doc.commitTransaction()
                    self.field._pending_variables=None;self.field._pending_measurement=None
                except Exception:
                    if own:doc.abortTransaction()
                    raise
                finally:self.busy=False;self.setProperty('PlusFormulaCommitting',False)
            self.dirty=False;self.busy=True
            try:
                self.field.editingFinished.emit()
                if hasattr(self.field,'committed'):self.field.committed.emit()
            finally:self.busy=False
            return True
        except Exception as error:self.errors.setError(str(error),confirmed=True);self.valid=False;return False

    def literal_edited(self,*unused):
        if self.busy or getattr(self.field,'_setting_reference',False):return
        self.field._quantity_reference=None;self.field._pending_variables=None;self.field._formula_error=None;self.dirty=True
        self.formula.setPlainText(self.field.text())

    def numeric_finished(self):
        if self.property_cell and any(p.isVisible() for p in self.popups):return
        if not self.busy and not getattr(self.field,'_setting_reference',False):self.commit()

    def open_variables(self):
        from .variable_task import popup
        self.popups.append(popup(self.field))

    def open_measure(self):
        from .measurement_task import popup
        parent=self.window();modality=parent.windowModality()
        if isinstance(parent,QtWidgets.QDialog) and modality!=QtCore.Qt.NonModal:
            parent.hide();parent.setWindowModality(QtCore.Qt.NonModal);parent.show();parent.setEnabled(False)
        task=popup(self.field);self.popups.append(task.dialog)
        if isinstance(parent,QtWidgets.QDialog) and modality!=QtCore.Qt.NonModal:
            def restore():
                parent.setEnabled(True);parent.hide();parent.setWindowModality(modality);parent.show();parent.raise_()
            task._restore_parent=restore

    def use_variable(self,draft,row):
        replace=not self.dirty and not getattr(self.field,'_quantity_reference',None)
        previous={r['id']:r['name'] for r in self.draft()[0].rows};self.field._pending_variables=copy.deepcopy(draft.payload())
        renamed={previous[r['id']]:r['name'] for r in draft.rows if r['id'] in previous}
        for sibling in self.window().findChildren(QtWidgets.QWidget):
            payload=getattr(sibling,'_pending_variables',None)
            controller=getattr(sibling,'_formula_controller',None)
            if controller and context(sibling)[0]!=draft.doc:continue
            if payload and payload['document']==str(draft.doc.Uid):sibling._pending_variables=copy.deepcopy(draft.payload())
            if controller and controller is not self and (getattr(sibling,'_quantity_reference',None) or {}).get('document')==str(draft.doc.Uid):
                sibling._pending_variables=copy.deepcopy(draft.payload())
                with QtCore.QSignalBlocker(controller.formula):controller.formula.rename(renamed)
                controller.variable_rows=copy.deepcopy(draft.rows);controller.changed(mark_dirty=False)
        with QtCore.QSignalBlocker(self.formula):self.formula.rename(renamed)
        self.variable_rows=copy.deepcopy(draft.rows)
        if replace:self.formula.selectAll()
        self.formula.insert_name(row['name'])
        self.changed();self.formula.setFocus()
        if binding(self.field)[0] and not self.property_cell:self.commit()

    def close_property(self,cancel=False):
        if cancel:self.dirty=False;return True
        if any(p.isVisible() for p in self.popups):return False
        return self.commit()

    def eventFilter(self,obj,event):
        if (obj is self.result_column and event.type() == QtCore.QEvent.MouseButtonPress
                and event.button() == QtCore.Qt.LeftButton and self.formula.isEnabled()):
            self.formula.setFocus(QtCore.Qt.MouseFocusReason)
            self.formula.selectAll()
            return True
        if obj==self.formula and event.type()==QtCore.QEvent.KeyPress and not self.formula.completer.popup().isVisible():
            if event.key()==QtCore.Qt.Key_Escape and self.property_cell:self.setProperty('PlusCancelFormula',True);self.close_cell(True);return True
            if event.key() in (QtCore.Qt.Key_Return,QtCore.Qt.Key_Enter) and self.property_cell and not event.modifiers()&QtCore.Qt.ShiftModifier:
                if self.commit():self.close_cell()
                return True
            if event.key() in (QtCore.Qt.Key_Return,QtCore.Qt.Key_Enter) and not self.fx.isChecked():
                if event.modifiers()&QtCore.Qt.ShiftModifier:self.fx.setChecked(True)
                else:
                    if self.commit():self.focusNextChild()
                    return True
        if obj==self.formula and event.type()==QtCore.QEvent.FocusOut:QtCore.QTimer.singleShot(0,self.blur)
        return False

    def blur(self):
        try:
            focus=QtWidgets.QApplication.focusWidget()
            if self.formula.completer.popup().isVisible() or focus and self.isAncestorOf(focus) or any(p.isVisible() for p in self.popups):return
            self.commit()
        except RuntimeError:pass

    def close_cell(self,cancel=False):
        view=self.parentWidget()
        while view and not isinstance(view,QtWidgets.QAbstractItemView):view=view.parentWidget()
        if view:view.itemDelegate().closeEditor.emit(self,QtWidgets.QAbstractItemDelegate.RevertModelCache if cancel else QtWidgets.QAbstractItemDelegate.NoHint)


def property_editor(field):
    from .ui_modes import modes
    if modes()[2]!='Plus':return field
    target,prop=binding(field)
    if target is None:return field
    try:
        value=quantity_links.quantity(target,prop)
        if value.Unit not in (App.Units.Length,App.Units.Angle):return field
        field.setProperty('unit','deg' if value.Unit==App.Units.Angle else 'mm')
    except (AttributeError,ValueError):return field
    editor=Editor(field,True);key=id(editor);editor.setProperty('PlusEditorKey',key)
    _property_editors[key]=editor;editor.destroyed.connect(lambda:_property_editors.pop(key,None))
    return editor


def activate_native(field):
    from .ui_modes import modes
    if modes()[2]!='Plus':return False
    controller=getattr(field,'_formula_controller',None)
    if controller:controller.fx.setChecked(True);controller.formula.setFocus();return True
    return False


def finish_property(editor,cancel):
    controller=_property_editors.get(editor.property('PlusEditorKey'))
    return controller.close_property(cancel or bool(editor.property('PlusCancelFormula'))) if controller else True
