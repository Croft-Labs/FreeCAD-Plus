# SPDX-License-Identifier: LGPL-2.1-or-later
"""Inline sketch datum UI; native EditDatumDialog retains solver and Undo ownership."""
import copy
import json
import math
import re
from decimal import Decimal,ROUND_DOWN
import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore,QtWidgets
from . import variables,quantity_fields,quantity_links,dimension_actions
from .variable_ui import Formula,watch_variables
from .task_status import TaskStatus,DimensionError

_editors={}


def local_labels_enabled():
    from .ui_modes import modes
    return modes()[2]=='Plus'


def leader_names(sketch):
    """Display aliases only; never rename solver constraints or expression paths."""
    from . import reference_dimensions
    constraints=sketch.Constraints
    names=['']*len(constraints)
    records=reference_dimensions.registry(sketch)
    for i,c in enumerate(constraints):
        if c.Name in records and (not c.Driving or records[c.Name].get('dimension')):names[i]=records[c.Name]['name']
    bindings={}
    for obj in sketch.Document.Objects:
        if obj.TypeId=='App::VarSet':
            bindings.update({obj.Name+'.'+prop:info['name'] for prop,info in variables.metadata(obj).items()
                             if prop in obj.PropertiesList})
    for path,expression in sketch.ExpressionEngine:
        index=reference_dimensions.constraint_index(sketch,path)
        if index is not None and index<len(names) and constraints[index].Driving:
            names[index]=bindings.get(str(expression),'') or names[index]
    return names


def rename_variable(sketch,index,name):
    """Rename the published variable, not its persistent constraint/property path."""
    from . import reference_dimensions
    constraints=sketch.Constraints
    constraint=constraints[index]
    if constraint.Driving and constraint.Name not in reference_dimensions.registry(sketch):
        expression=reference_dimensions.expressions(sketch).get(index,'')
        row=next((r for r in variables.rows(sketch.Document)
                  if r['object']+'.'+r['property']==expression),None)
    else:
        row=next((r for r in reference_dimensions.rows(sketch)
                  if r['property']=='Constraints.'+constraint.Name),None)
    if row is None:raise ValueError('This dimension is no longer bound to a variable.')
    draft=variables.Draft(sketch.Document)
    draft.rename(row['id'],name)
    draft.apply()


def places(unit):
    prefs=App.ParamGet('User parameter:BaseApp/Preferences/Units')
    result=prefs.GetInt('Decimals',2)
    if unit:
        try:
            q=App.Units.Quantity('1 '+unit);primary=q.getUserPreferred()[1]
            secondary=App.Units.schemaTranslate(q,prefs.GetInt('SecondarySchema',3))[1]
            if abs(q.Value-secondary)<1e-12 and abs(q.Value-primary)>1e-12:result=prefs.GetInt('SecondaryDecimals',3)
        except Exception:pass
    return max(0,min(15,result))


class Editor(QtCore.QObject):
    def __init__(self,dialog,sketch,index,new):
        super().__init__(dialog);self.dialog=dialog;self.sketch=sketch;self.index=index;self.doc=sketch.Document;self.initializing=True;self.closed=False
        dialog.finished.connect(self.finished)
        from . import document
        root=next((o for o in self.doc.Objects if 'PlusFormat' in o.PropertiesList),None)
        self.owner=next((p for p in root.Definitions if document.owned_path(p,sketch) is not None),None) if root else None
        if root and self.owner is None:raise ValueError('The sketch must belong to a component.')
        self.draft=variables.Draft(self.doc,self.owner)
        self.native=dialog.findChild(QtWidgets.QWidget,'labelEdit');self.native.setProperty('PlusDimensionActions',True)
        self.driving=dialog.findChild(QtWidgets.QCheckBox,'cbDriving')
        label=dialog.findChild(QtWidgets.QLabel,'label').text();self.label=label;self.dimension=sketch.getDatum(index)
        from .reference_dimensions import constraint_index
        expression=next((expr for path,expr in sketch.ExpressionEngine if constraint_index(sketch,path)==index),'')
        if isinstance(expression,tuple):expression=expression[0]
        self.expression=str(expression);self.variable_id=None
        for row in self.draft.rows:
            if not row.get('reference') and self.expression==row['object']+'.'+row['property']:self.variable_id=row['id']
            if row.get('reference') and row['object']==sketch.Name and row['property']=='Constraints.'+sketch.Constraints[index].Name:
                self.variable_id=row['id']
        # Keep backend native widgets alive, but hide the retired form and buttons.
        for widget in dialog.findChildren(QtWidgets.QWidget):widget.hide()
        self.form=QtWidgets.QGroupBox();self.form.setObjectName('PlusSketchDimensionForm')
        self.form.setStyleSheet('QGroupBox#PlusSketchDimensionForm { border:0; margin:0; }')
        root_layout=QtWidgets.QVBoxLayout(self.form);root_layout.setAlignment(QtCore.Qt.AlignTop);grid=QtWidgets.QGridLayout()
        from . import local_dimensions
        local_id=local_dimensions.names(sketch)[index]
        identity_row=QtWidgets.QFormLayout();self.local_id=QtWidgets.QLineEdit(local_id);self.local_id.setReadOnly(True)
        self.local_id.setToolTip('Automatically assigned. Available only in this sketch.')
        identity_row.addRow('Dimension ID — this sketch only',self.local_id);root_layout.addLayout(identity_row)
        left=QtWidgets.QVBoxLayout();title=QtWidgets.QHBoxLayout();self.icon=QtWidgets.QLabel();self.icon.setPixmap(Gui.getIcon('bound-expression').pixmap(20,20));self.caption=QtWidgets.QLabel(label)
        title.addWidget(self.icon);title.addWidget(self.caption);title.addStretch();left.addLayout(title)
        self.result=QtWidgets.QLabel();left.addWidget(self.result);left.addStretch();grid.addLayout(left,0,0)
        self.number=quantity_fields.QuantityNumber();self.number.setObjectName('PlusSketchValue');self.number.setProperty('PlusDimensionActions',True);self.number.setRange(-1e100,1e100)
        saved_unit=getattr(sketch,'QuantityPresentationUnits',{}).get('Constraints['+str(index)+']')
        unit=self.native.property('presentationUnit') or saved_unit or ('deg' if self.dimension.Unit==App.Units.Angle else 'mm' if self.dimension.Unit==App.Units.Length else '')
        if not self.native.property('presentationUnit') and not saved_unit:
            try:unit=self.dimension.getUserPreferred()[2]
            except Exception:pass
        self.number.setSuffix(unit);self.number.setValue(self.dimension.Value)
        if new and not self.expression and not self.driving.isChecked():
            factor=App.Units.Quantity('1 '+unit).Value if unit else 1
            number=Decimal(str(self.dimension.Value/factor)).quantize(Decimal(1).scaleb(-places(unit)),rounding=ROUND_DOWN)
            self.number.setValue(float(number)*factor)
        self.formula=Formula(lambda:[n for n in local_dimensions.names(self.sketch) if n]+[r['name'] for r in self.draft.rows if not local_dimensions.RESERVED.fullmatch(r['name'])]);self.formula.setObjectName('PlusSketchFormula')
        saved=getattr(sketch,'QuantityPresentationUnits',{}).get('@reference:Constraints['+str(index)+']')
        saved=json.loads(saved) if saved else {}
        entered=saved.get('entered') if saved.get('saved_expression')==self.expression else None
        self.formula.setPlainText(local_dimensions.display(sketch,entered or self.expression) if self.expression else self.number.text())
        from .reference_dimensions import display_expression
        if self.expression:self.formula.setPlainText(display_expression(self.sketch,self.formula.toPlainText()))
        self.stack=QtWidgets.QStackedWidget();self.stack.setSizePolicy(QtWidgets.QSizePolicy.Expanding,QtWidgets.QSizePolicy.Ignored);self.stack.addWidget(self.number);self.stack.addWidget(self.formula);grid.addWidget(self.stack,0,1);grid.setColumnStretch(1,1);root_layout.addLayout(grid)
        row=QtWidgets.QHBoxLayout();self.reference=QtWidgets.QCheckBox('Reference');self.reference.setChecked(self.driving.isChecked());row.addWidget(self.reference);row.addStretch()
        self.fx=QtWidgets.QToolButton();self.fx.setIcon(Gui.getIcon('bound-expression'));self.fx.setToolTip('Expand or collapse expression editor');self.fx.setCheckable(True)
        self.measure=QtWidgets.QToolButton();self.measure.setIcon(Gui.getIcon('umf-measurement'));self.measure.setToolTip('Measure this dimension')
        self.variable=QtWidgets.QToolButton();self.variable.setText('{}');self.variable.setToolTip('Create, edit or use variables')
        for button in (self.fx,self.measure,self.variable):button.setFixedSize(32,28);row.addWidget(button)
        root_layout.addLayout(row)
        self.publish=QtWidgets.QWidget();publish_layout=QtWidgets.QVBoxLayout(self.publish);publish_layout.setContentsMargins(0,0,0,0)
        self.publish_toggle=QtWidgets.QToolButton();self.publish_toggle.setText('Set value as a variable');self.publish_toggle.setCheckable(True)
        self.publish_toggle.setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon);self.publish_toggle.setArrowType(QtCore.Qt.RightArrow);self.publish_toggle.setAutoRaise(True)
        self.publish_toggle.setSizePolicy(QtWidgets.QSizePolicy.Expanding,QtWidgets.QSizePolicy.Fixed)
        self.publish_toggle.setStyleSheet('QToolButton { text-align:left; }');publish_layout.addWidget(self.publish_toggle)
        self.publish_fields=QtWidgets.QWidget();fields=QtWidgets.QFormLayout(self.publish_fields);fields.setContentsMargins(16,0,0,0)
        publish_layout.addWidget(self.publish_fields);self.publish_fields.hide()
        self.publish_toggle.toggled.connect(self.toggle_publish)
        self.name=QtWidgets.QLineEdit();self.name.setPlaceholderText('Optional — e.g. OverallLength');self.notes=QtWidgets.QPlainTextEdit();self.notes.setFixedHeight(72);self.notes.setPlaceholderText('Optional description')
        fields.addRow('Shared variable — optional',self.name);fields.addRow('Notes',self.notes);root_layout.addWidget(self.publish)
        fields.addRow(QtWidgets.QLabel('Available in all sketches. The local ID stays '+local_id+'.'))
        self.name.setToolTip('Use a descriptive name. Single-letter-plus-digits names are reserved for local dimensions.')
        if self.variable_id:
            existing=next(r for r in self.draft.rows if r['id']==self.variable_id);self.name.setText(existing['name']);self.notes.setPlainText(existing['notes'])
            if not existing.get('dimension'):self.formula.setPlainText(existing['value'])
        self.status=TaskStatus('Enter a value, measure geometry or use a variable.');root_layout.addWidget(self.status)
        self.errors=DimensionError(self.formula,self.status,self.dialog.adjustSize)
        buttons=QtWidgets.QHBoxLayout();self.ok=QtWidgets.QPushButton('OK');self.ok.setObjectName('PlusSketchAccept');self.ok.setDefault(True);cancel=QtWidgets.QPushButton('Cancel');buttons.addWidget(self.ok);buttons.addWidget(cancel);root_layout.addLayout(buttons)
        dialog.layout().insertWidget(0,self.form);self.form.show();dialog.setMinimumWidth(470)
        self.fx.toggled.connect(self.mode);self.reference.toggled.connect(self.ref_mode);self.formula.textChanged.connect(self.feedback);self.formula.resized.connect(self.resize_formula)
        self.ok.clicked.connect(self.accept);cancel.clicked.connect(dialog.reject)
        self.measure.clicked.connect(self.measure_value);self.variable.clicked.connect(lambda:dimension_actions.variables(self.number))
        self.number.editingFinished.connect(self.picked)
        self.number.lineEdit().textEdited.connect(lambda *_:dimension_actions.clear_reference(self.number))
        self.formula.installEventFilter(self)
        self.initializing=False;self.mode(self.fx.isChecked());self.ref_mode(self.reference.isChecked())
        self.publish_toggle.setChecked(True)
        self.formula.selectAll();self.formula.setFocus()
        watch_variables(self)
    def toggle_publish(self,expanded):
        self.publish_toggle.setArrowType(QtCore.Qt.DownArrow if expanded else QtCore.Qt.RightArrow)
        self.publish_fields.setVisible(expanded)
        self.publish.layout().activate();self.form.layout().activate()
        QtCore.QTimer.singleShot(0,self.dialog.adjustSize)
        self.dialog.layout().activate();self.dialog.adjustSize()
    def variable_names_changed(self,doc):
        if self.closed or self.doc!=doc:return
        self.sync_names();self.feedback()
    def sync_names(self):
        mapping=self.draft.refresh_names()
        if mapping:
            with QtCore.QSignalBlocker(self.formula):self.formula.rename(mapping)
            if self.name.text() in mapping:self.name.setText(mapping[self.name.text()])
            if getattr(self.number,'_pending_variables',None):self.number._pending_variables=self.draft.payload()
    def resize_formula(self):
        self.stack.setFixedHeight(self.formula.height())
        self.dialog.layout().activate();self.dialog.adjustSize()
    def mode(self,enabled):
        self.stack.setCurrentIndex(1);self.icon.show();self.result.show();self.caption.setText('=');self.formula.setExpanded(enabled)
        self.resize_formula();self.feedback()
    def ref_mode(self,enabled):
        self.publish.setVisible(True);self.number.setReadOnly(enabled);self.formula.setReadOnly(enabled)
        self.publish_toggle.setText('Set measured value as a variable' if enabled else 'Set value as a variable')
        for button in (self.fx,self.measure,self.variable):button.setEnabled(not enabled)
        if enabled:
            self.number.setValue(self.dimension.Value);self.formula.setPlainText(self.number.text());self.status.setText('Measured from geometry. A named variable follows this value.')
        self.dialog.adjustSize()
    def feedback(self):
        try:
            self.sync_names()
            value,expression,entered=variables.dimension_expression(self.draft,self.formula.toPlainText(),self.number._unit,self.dimension.Unit,self.sketch)
            unit=variables.literal_unit(self.formula.toPlainText(),value.Unit)
            if unit:self.number._unit=unit
            self.number._setting_reference=True
            try:
                with QtCore.QSignalBlocker(self.number):self.number.setValue(value.Value)
            finally:self.number._setting_reference=False
            factor=App.Units.Quantity('1 '+self.number._unit).Value if self.number._unit else 1
            self.result.setText(format(value.Value/factor,'.'+str(places(self.number._unit))+'f')+' '+self.number._unit)
            self.errors.clear();self.status.setText('Calculated value. Choose OK to apply.');self.status.show();self.ok.setEnabled(True)
        except Exception as error:self.result.setText('—');self.errors.setError(str(error));self.ok.setEnabled(False)
    def measure_value(self):
        from . import measurement_task
        task=measurement_task.popup(self.number)
        # QDialog.exec normally blocks the viewer. Keep its event loop and Undo
        # operation alive while temporarily allowing the modeless measurement tool.
        modality=self.dialog.windowModality();self.dialog.hide();self.dialog.setWindowModality(QtCore.Qt.NonModal);self.dialog.show();self.form.setEnabled(False)
        def restore():
            if self.closed:return
            self.form.setEnabled(True);self.dialog.hide();self.dialog.setWindowModality(modality);self.dialog.show();self.dialog.raise_()
        task._restore_parent=restore;task.dialog.raise_();task.dialog.activateWindow()
    def finished(self,*unused):
        self.closed=True
        from . import measurement_task,variable_task
        if measurement_task._popup and measurement_task._popup.field is self.number:measurement_task._popup.reject()
        if variable_task._popup and variable_task._popup.field is self.number:variable_task._popup.reject()
    def picked(self):
        if self.initializing:return
        pending=getattr(self.number,'_pending_variables',None)
        if pending:
            original={r['id']:r['name'] for r in self.draft.rows};self.draft=variables.Draft(self.doc,self.owner,copy.deepcopy(pending))
            renamed={original[r['id']]:r['name'] for r in self.draft.rows if r['id'] in original}
            self.formula.rename(renamed)
        ref=getattr(self.number,'_quantity_reference',None)
        if ref:
            row=next((r for r in self.draft.rows if r['object']==ref['object'] and r['property']==ref['property']),None)
            self.formula.insert_name(row['name'] if row else ref['object']+'.'+ref['property']);self.number._quantity_reference=None
        elif getattr(self.number,'_setting_reference',False):self.formula.setPlainText(self.number.text())
        self.feedback()
    def eventFilter(self,obj,event):
        if obj==self.formula and event.type()==QtCore.QEvent.KeyPress and not self.formula.completer.popup().isVisible():
            if event.key() in (QtCore.Qt.Key_Return,QtCore.Qt.Key_Enter):
                if event.modifiers()&QtCore.Qt.ShiftModifier:self.fx.setChecked(True)
                else:self.accept();return True
        return False
    def accept(self):
        try:
            if self.doc.getObject(self.sketch.Name)!=self.sketch:raise ValueError('The sketch is no longer available.')
            self.sync_names()
            text=self.formula.toPlainText()
            value,expression,entered=variables.dimension_expression(self.draft,text,self.number._unit,self.dimension.Unit,self.sketch)
            name=self.name.text().strip();reference=self.reference.isChecked();working=variables.Draft(self.doc,self.owner,copy.deepcopy(self.draft.payload()))
            existing=next((r for r in working.rows if r['id']==self.variable_id),None)
            local_publication=bool(existing and existing.get('dimension')) or (not self.variable_id and bool(name))
            if name and (not existing or existing['name']!=name):variables.check_name(name)
            if not reference and name and not local_publication:
                if self.variable_id:
                    working.rename(self.variable_id,name);row=next(r for r in working.rows if r['id']==self.variable_id)
                    row.update(value=variables.translate(expression,{r['object']+'.'+r['property']:r['name'] for r in working.rows}),notes=self.notes.toPlainText())
                else:row=working.add(name,variables.translate(expression,{r['object']+'.'+r['property']:r['name'] for r in working.rows}),self.notes.toPlainText())
                row['unit']=self.number._unit;expression=row['object']+'.'+row['property']
            if not reference:working.validate(self.sketch)
            from . import reference_dimensions
            if not reference:reference_dimensions.validate_expression(self.sketch,'Constraints['+str(self.index)+']',expression)
            if self.variable_id and not reference and any(r['id']==self.variable_id and r.get('reference') and not r.get('dimension') for r in working.rows):
                raise ValueError('This dimension publishes a measured variable. Keep it as a reference dimension.')
            metadata=quantity_fields.units({'Constraints['+str(self.index)+']':self.number})
            if reference and self.variable_id and not name:
                raise ValueError('Enter a variable name. To remove the variable, use the Variables list.')
            if reference and name:
                variables.check_name(name)
                if any(r['name']==name and r['id']!=self.variable_id for r in working.rows):raise ValueError('Variable names must be unique: '+name)
                self.driving.setChecked(True)
                reference_dimensions.publish(self.sketch,self.index,name,self.notes.toPlainText(),self.number._unit)
                self.dialog.findChild(QtWidgets.QLineEdit,'name').setText(self.sketch.Constraints[self.index].Name)
            if not reference and local_publication:
                if not name:raise ValueError('Remove the shared name through the dimension list after releasing its consumers.')
            if not reference:
                # Materialize only now, within the native datum operation's transaction.
                if working.rows!=working.original:working.apply(self.sketch)
                if local_publication:
                    reference_dimensions.publish(self.sketch,self.index,name,self.notes.toPlainText(),self.number._unit,allow_driving=True)
                    self.dialog.findChild(QtWidgets.QLineEdit,'name').setText(self.sketch.Constraints[self.index].Name)
                metadata={k:v for k,v in metadata.items() if not k.startswith(variables.PENDING)}
                quantity_links.materialize(self.sketch,metadata)
                raw=metadata.get(quantity_links.PREFIX+'Constraints['+str(self.index)+']')
                if raw and not name:
                    source=json.loads(raw);obj,prop,q=quantity_links.resolve(source,self.doc,self.sketch);expression=obj.Name+'.'+prop
                if expression:self.sketch.evalExpression(expression)
                key='Constraints['+str(self.index)+']'
                metadata['@reference:'+key]=json.dumps(dict(document=str(self.doc.Uid),expression=expression,entered=entered,context=self.sketch.Name))
                quantity_fields.save(self.sketch,metadata)
            with QtCore.QSignalBlocker(self.native):
                self.native.setProperty('presentationUnit',self.number._unit);self.native.setProperty('rawValue',value.Value)
            self.native.setProperty('PlusInlineDatum',True);self.native.setProperty('PlusExpression',expression if not reference else '')
            self.driving.setChecked(reference)
            self.dialog.accept()
        except Exception as error:self.errors.setError(str(error),confirmed=True)


def attach(docname,sketchname,index,new):
    from . import ui_modes
    if ui_modes.modes()[2]!='Plus':return False
    dialog=Gui.getMainWindow().findChild(QtWidgets.QDialog,'PlusSketchDatumDialog')
    if dialog is None:raise ValueError('The native dimension dialog is unavailable.')
    editor=Editor(dialog,App.getDocument(docname).getObject(sketchname),index,new);_editors[id(dialog)]=editor
    dialog.finished.connect(lambda *_:_editors.pop(id(dialog),None))
    return True
