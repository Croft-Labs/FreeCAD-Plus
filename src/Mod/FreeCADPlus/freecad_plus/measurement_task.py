# SPDX-License-Identifier: LGPL-2.1-or-later
"""Measurement task and modeless dimension utility; preview never edits a document."""
from .feature_visibility import committing
from . import task_selection
import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore, QtWidgets
from . import measurements as model
from .task_status import TaskStatus
from .selection_list import SelectionList, pick_intent, removing, reference_key

_active=None
_popup=None


def route_selection(doc,name,sub,point=None):
    """A dimension utility owns picks until it closes, without notifying its parent."""
    if _popup is None or _popup.closed:return False
    _popup.addSelection(doc,name,sub,point)
    return True


def context():
    doc=App.ActiveDocument
    if doc is None:raise ValueError('Open a document first.')
    if any('PlusFormat' in obj.PropertiesList for obj in doc.Objects):
        from . import editing
        owner,path=editing.context_path(doc,allow_native=True)
        if owner is None:raise ValueError('Make a component active before measuring.')
        return doc,owner,path
    return doc,None,()


class MeasureForm(QtWidgets.QGroupBox):
    def __init__(self,popup=False):
        super().__init__();self.setWindowTitle('Measure');self.setObjectName('PlusMeasurementForm')
        # Use the themed task background; a plain QWidget inherits the OS palette
        # even when FreeCAD's stylesheet selects a different light/dark theme.
        self.setStyleSheet('QGroupBox#PlusMeasurementForm { border: 0; margin: 0; }')
        root=QtWidgets.QVBoxLayout(self);form=QtWidgets.QFormLayout()
        self.mode=QtWidgets.QComboBox();self.mode.addItems(model.MODES);form.addRow('Mode',self.mode)
        self.name=QtWidgets.QLineEdit();self.name.setPlaceholderText('Automatic name');form.addRow('Name',self.name);root.addLayout(form)
        root.addWidget(QtWidgets.QLabel('Selected objects'));self.picks=SelectionList();root.addWidget(self.picks)
        row=QtWidgets.QHBoxLayout();row.addStretch();self.remove=QtWidgets.QPushButton('Remove');self.clear=QtWidgets.QPushButton('Clear')
        row.addWidget(self.remove);row.addWidget(self.clear);root.addLayout(row)
        self.hint=QtWidgets.QLabel('Select geometry in the document viewer to measure it.');self.hint.setWordWrap(True);root.addWidget(self.hint)
        self.delta=QtWidgets.QCheckBox('Show X, Y and Z distances');self.delta.setChecked(True);root.addWidget(self.delta)
        form=QtWidgets.QFormLayout();self.result_kind=QtWidgets.QComboBox();form.addRow('Use result' if popup else 'Result type',self.result_kind)
        self.units=QtWidgets.QComboBox();self.units.addItems(model.UNITS['length']);form.addRow('Units',self.units)
        self.result=QtWidgets.QLineEdit();self.result.setReadOnly(True);form.addRow('Result',self.result);root.addLayout(form)
        self.deltas=QtWidgets.QLabel();self.deltas.setWordWrap(True);root.addWidget(self.deltas)
        self.save=QtWidgets.QCheckBox('Save measurement');self.save.setVisible(popup);root.addWidget(self.save)
        self.link=QtWidgets.QCheckBox('Keep linked to measurement');self.link.setVisible(popup);root.addWidget(self.link)
        self.status=TaskStatus('Select geometry to start a measurement.');root.addWidget(self.status)
        row=QtWidgets.QHBoxLayout();self.done=QtWidgets.QPushButton('Use measurement' if popup else 'Done')
        self.apply=QtWidgets.QPushButton('Apply');self.apply.setVisible(not popup);self.cancel=QtWidgets.QPushButton('Cancel')
        for button in (self.done,self.apply,self.cancel):row.addWidget(button)
        root.addLayout(row);root.addStretch()


class MeasurementTask(QtCore.QObject):
    def __init__(self,feature=None,field=None):
        super().__init__();self.doc,self.owner,self.path=context();self.feature=feature;self.field=field
        self.view=Gui.activeDocument().activeView();self.closed=False;self.busy=False;self.refs=[];self.values={};self.existing=None
        self.overlay=None;self.preview_points=[];self.points=[]
        self.form=MeasureForm(field is not None);self.form.mode.currentTextChanged.connect(self.refresh)
        self.form.units.currentTextChanged.connect(self.display);self.form.result_kind.currentTextChanged.connect(self.display)
        self.form.delta.toggled.connect(self.display);self.form.save.toggled.connect(self.display);self.form.link.toggled.connect(self.display)
        self.form.remove.clicked.connect(self.remove);self.form.clear.clicked.connect(self.clear)
        self.form.done.clicked.connect(self.accept);self.form.apply.clicked.connect(self.apply);self.form.cancel.clicked.connect(self.reject)
        self.form.picks.installEventFilter(self)
        self.timer=QtCore.QTimer(self);self.timer.setSingleShot(True);self.timer.timeout.connect(self.refresh)
        App.addDocumentObserver(self)
        if field is None:Gui.Selection.addObserver(self,0)
        else:
            from pivy import coin
            self.click=self.view.addEventCallbackPivy(coin.SoMouseButtonEvent.getClassTypeId(),self.viewer_click)
            QtWidgets.QApplication.instance().installEventFilter(self)
            self.form.hint.setText('Click geometry or an existing measurement in the document viewer.')
        if feature:
            self.refs=model.references(feature)
            self.points=([feature.Position1,feature.Position2] if model.mode_of(feature)=='Distance Free' else [model.center(r) for r in self.refs])
            self.form.mode.setCurrentText(model.mode_of(feature));self.form.mode.setEnabled(False)
            self.form.name.setText(feature.Label.split(':')[0]);self.refresh()
            self.form.units.setCurrentText(getattr(feature,'DisplayUnit','') or self.form.units.currentText())
        self.display()
        from .task_panel.remaining import measurement
        measurement(self)

    def accepts_vertices(self):
        return self.form.mode.currentText() in ('Auto','Distance','Angle','Position')

    def check(self):
        if self.closed or App.getDocument(self.doc.Name)!=self.doc or context()!=(self.doc,self.owner,self.path):
            raise ValueError('The active document or component changed. Reopen Measure.')
        if self.feature and self.feature.Document.getObject(self.feature.Name)!=self.feature:raise ValueError('The measurement was deleted.')

    def eventFilter(self,widget,event):
        if self.closed:return False
        if widget is self.form.picks and event.type()==QtCore.QEvent.KeyPress and event.key() in (QtCore.Qt.Key_Delete,QtCore.Qt.Key_Backspace):self.remove();return True
        if self.field is not None and event.type() in (QtCore.QEvent.MouseButtonPress,QtCore.QEvent.MouseButtonRelease,QtCore.QEvent.MouseButtonDblClick) and event.button()==QtCore.Qt.LeftButton:
            viewport=self.view.graphicsView().viewport()
            if isinstance(widget,QtWidgets.QWidget) and (widget is viewport or viewport.isAncestorOf(widget)):
                if event.type()==QtCore.QEvent.MouseButtonPress:
                    point=viewport.mapFromGlobal(widget.mapToGlobal(event.position().toPoint()));ratio=viewport.devicePixelRatioF()
                    self.pick_at((round(point.x()*ratio),round((viewport.height()-1-point.y())*ratio)),bool(event.modifiers() & QtCore.Qt.ShiftModifier))
                # Consume before the parent's Coin callback (including sketch-region picks).
                return True
        return False

    def viewer_click(self,callback):
        from pivy import coin
        event=callback.getEvent()
        if event.getState()!=coin.SoButtonEvent.DOWN or event.getButton()!=coin.SoMouseButtonEvent.BUTTON1:return
        callback.setHandled()
        self.pick_at(tuple(event.getPosition().getValue()),event.wasShiftDown())

    def pick_at(self,position,remove=False):
        try:
            marker = self.hints.nearest(position) if self.field is not None else None
            if marker:
                root,sub,point = marker
                self.hints.clear()
                with pick_intent(remove):
                    self.addSelection(root.Document.Name,root.Name,sub,tuple(point))
                return
            info=self.view.getObjectInfo(position)
            if not info:return
            root=info.get('ParentObject')
            selection=(root.Document.Name,root.Name,info['SubName']) if root is not None else (info['Document'],info['Object'],info.get('Component',''))
            with pick_intent(remove):
                self.addSelection(*selection,(info.get('x',0),info.get('y',0),info.get('z',0)))
        except Exception as error:self.form.status.setError(str(error))

    @task_selection.picked
    def addSelection(self,doc,name,sub,point=None):
        if self.closed or self.busy:return
        try:
            self.check();obj=App.getDocument(doc).getObject(name)
            resolved=obj.getSubObject(sub,1) if sub else obj
            if model.is_measurement(resolved):
                if self.field is None:
                    raise ValueError('Open the measurement from History to edit it, or select geometry for a new measurement.')
                if removing():
                    if self.existing==resolved:self.existing=None
                else:self.existing=resolved;self.refs=[];self.points=[];self.form.link.setChecked(True)
            else:
                if self.owner:
                    from . import geometry,planes
                    geometry.require_access(self.doc,obj,sub,active=self.owner,active_path=self.path)
                    obj,sub=planes.canonical(self.owner,[(obj,sub)])[0]
                ref=(obj,sub);model.shape(ref)
                index=next((i for i,old in enumerate(self.refs) if reference_key(old)==reference_key(ref)),None)
                if removing():
                    if index is not None:
                        self.refs.pop(index)
                        if index<len(self.points):self.points.pop(index)
                elif index is None:
                    self.existing=None
                    self.refs.append(ref)
                    picked=App.Vector(*point) if point is not None else model.center(ref)
                    if point is not None and self.owner:
                        from . import editing
                        frame=editing.world_placement(self.doc,self.path).multiply(self.owner.getGlobalPlacement().inverse())
                        picked=frame.inverse().multVec(picked)
                    self.points.append(picked)
            self.refresh()
            if self.existing:self.form.units.setCurrentText(getattr(self.existing,'DisplayUnit','') or self.form.units.currentText())
        except Exception as error:self.form.status.setError(str(error))

    def refresh(self,*unused):
        if self.closed or self.busy:return
        self.busy=True;self.values={};self.form.picks.clear()
        try:
            self.check()
            if self.existing:
                self.form.picks.addItem(self.existing.Label)
                self.actual_mode=model.mode_of(self.existing);values=model.results(self.existing)
            else:
                for obj,sub in self.refs:self.form.picks.addItem(obj.Label+(' · '+sub if sub else ''))
                if not self.refs:self.form.status.setText('Select geometry to start a measurement.');return
                self.actual_mode,values,self.preview_points=model.evaluate(self.refs,self.form.mode.currentText(),with_positions=True,points=self.points or None)
            if self.field is not None:
                from .dimension_actions import field_dimension
                dim=field_dimension(self.field)
                values={key:value for key,value in values.items() if value.Unit==dim}
                if not values:raise ValueError('Choose a measurement compatible with this dimension field.')
            self.values=values;previous=self.form.result_kind.currentText();self.form.result_kind.clear();self.form.result_kind.addItems(values)
            if previous in values:self.form.result_kind.setCurrentText(previous)
            unit=self.form.units.currentText();available=model.UNITS[model.dimension(self.actual_mode)]
            self.form.units.clear();self.form.units.addItems(available)
            if unit in available:self.form.units.setCurrentText(unit)
            self.form.status.setText('Ready. Choose units, then '+('Use measurement.' if self.field is not None else 'Done or Apply.'))
        except Exception as error:self.form.status.setError(str(error))
        finally:self.busy=False;self.display()

    def display(self,*unused):
        if self.busy:return
        value=self.values.get(self.form.result_kind.currentText());valid=value is not None
        self.form.apply.setEnabled(valid);self.form.done.setEnabled(valid or (self.field is None and not self.refs))
        self.form.mode.setEnabled(self.existing is None and self.feature is None)
        self.form.save.setEnabled(self.existing is None);self.form.link.setEnabled(self.existing is not None or self.form.save.isChecked())
        self.form.result.setText(model.format_value(value,self.form.units.currentText()) if valid else '')
        deltas=[]
        if valid and self.form.delta.isChecked():
            deltas=[key[-1]+': '+model.format_value(q,self.form.units.currentText()) for key,q in self.values.items() if key.startswith('Distance') and key!='Distance']
        self.form.deltas.setText('   '.join(deltas))
        self.draw_preview()

    def draw_preview(self):
        from pivy import coin
        scene=self.view.getSceneGraph()
        if self.overlay is not None:scene.removeChild(self.overlay);self.overlay=None
        if not self.values or self.existing or not self.preview_points:return
        points=self.preview_points
        if self.owner:
            from . import editing
            frame=editing.world_placement(self.doc,self.path).multiply(self.owner.getGlobalPlacement().inverse())
            points=[frame.multVec(p) for p in points]
        node=coin.SoAnnotation();pick=coin.SoPickStyle();pick.style=coin.SoPickStyle.UNPICKABLE;node.addChild(pick)
        color=coin.SoBaseColor();color.rgb=(.1,.4,.8);node.addChild(color)
        if len(points)==2:
            coords=coin.SoCoordinate3();coords.point.setValues(0,2,[tuple(p) for p in points]);node.addChild(coords)
            line=coin.SoLineSet();line.numVertices=2;node.addChild(line)
        move=coin.SoTranslation();move.translation=tuple(sum(points,App.Vector())/len(points));node.addChild(move)
        font=coin.SoFont();font.size=16;node.addChild(font);text=coin.SoText2();text.string=self.form.result.text();node.addChild(text)
        self.overlay=node;scene.addChild(node)

    def remove(self):
        indexes=sorted((self.form.picks.row(item) for item in self.form.picks.selectedItems()),reverse=True)
        if self.existing and indexes:self.existing=None
        else:
            for index in indexes:
                del self.refs[index]
                if index<len(self.points):del self.points[index]
        self.refresh()

    def clear(self):self.refs=[];self.points=[];self.existing=None;self.refresh()

    def reset(self):
        self.busy=True;self.refs=[];self.points=[];self.existing=None;self.feature=None;self.values={};self.form.picks.clear()
        self.form.mode.setCurrentIndex(0);self.form.mode.setEnabled(True);self.form.name.clear()
        self.form.units.clear();self.form.units.addItems(model.UNITS['length']);self.form.result_kind.clear()
        self.form.delta.setChecked(True);self.form.save.setChecked(False);self.form.link.setChecked(False)
        self.busy=False;self.display()

    @committing
    def apply(self):
        try:
            self.check()
            if not self.refs:raise ValueError('Select geometry to measure.')
            self.result=model.save(self.owner.Document if self.owner else self.doc,self.owner,self.refs,self.form.mode.currentText(),self.form.units.currentText(),self.form.name.text(),self.form.delta.isChecked(),self.feature,self.points or None)
            self.reset();Gui.Selection.clearSelection();self.form.status.setText('Measurement saved. Select geometry for the next measurement.')
            from . import panel
            if panel._panel:panel._panel.refresh()
            return True
        except Exception as error:self.form.status.setError(str(error));return False

    def accept(self):
        if self.field is not None:
            try:
                self.check();self.refresh();key=self.form.result_kind.currentText();value=self.values[key]
                from .dimension_actions import set_field
                from .quantity_links import reference
                ref=reference(self.existing,key) if self.existing and self.form.link.isChecked() else None
                pending=None
                if self.form.save.isChecked() and self.existing is None:
                    pending=dict(refs=[dict(document=str(o.Document.Uid),object=o.Name,sub=s) for o,s in self.refs],
                                 mode=self.actual_mode,unit=self.form.units.currentText(),name=self.form.name.text(),
                                 delta=self.form.delta.isChecked(),result=key,link=self.form.link.isChecked(),points=[tuple(p) for p in self.points])
                set_field(self.field,value,self.form.units.currentText(),ref)
                self.field._pending_measurement=pending
                # Forward metadata to workflows with a separate native control.
                self.field.editingFinished.emit()
                if pending and self.field.property('quantityBindingDocument') and not getattr(self.field,'_formula_controller',None):
                    # Native tasks already own their edit transaction.
                    from .quantity_links import apply as bind
                    import json
                    target=App.getDocument(self.field.property('quantityBindingDocument')).getObject(self.field.property('quantityBindingObject'))
                    bind(target,{'@measurement:'+self.field.property('quantityBindingProperty'):json.dumps(pending)})
                    self.field._pending_measurement=None
                return self.reject()
            except Exception as error:self.form.status.setError(str(error));return False
        if self.refs and not self.apply():return False
        return self.reject()

    def reject(self):
        global _active,_popup
        if self.closed:return True
        from . import panel
        panel.end_feature_task(self)
        self.closed=True;self.timer.stop();App.removeDocumentObserver(self)
        if self.overlay is not None:
            try:self.view.getSceneGraph().removeChild(self.overlay)
            except (RuntimeError,ReferenceError):pass
            self.overlay=None
        if self.field is None:Gui.Selection.removeObserver(self)
        else:
            self.hints.close()
            from pivy import coin
            QtWidgets.QApplication.instance().removeEventFilter(self)
            try:self.view.removeEventCallbackPivy(coin.SoMouseButtonEvent.getClassTypeId(),self.click)
            except (RuntimeError,ReferenceError):pass
        if _active is self:_active=None;Gui.Control.closeDialog()
        if _popup is self:_popup=None;self.dialog.close()
        restore=getattr(self,'_restore_parent',None)
        if restore:
            self._restore_parent=None
            try:restore()
            except RuntimeError:pass  # The owning dimension was closed/deleted.
        return True

    def slotDeletedDocument(self,doc):
        if doc in (self.doc,self.owner.Document if self.owner else self.doc):self.reject()
    def slotChangedObject(self,obj,prop):
        if not self.busy and (obj==self.existing or any(obj==o for o,s in self.refs)):self.timer.start(100)
    def getStandardButtons(self):return 0
    def isAllowedAlterSelection(self):return True
    def isAllowedAlterView(self):return True
    def isAllowedAlterDocument(self):return False


def show(feature=None):
    global _active
    if Gui.Control.activeDialog():raise ValueError('Finish the current task first.')
    initial=[(e.DocumentName,e.ObjectName,s) for e in Gui.Selection.getSelectionEx('*',0) for s in e.SubElementNames or ('',)]
    task=MeasurementTask(feature);_active=task;Gui.Control.showDialog(task)
    from . import panel
    panel.begin_feature_task(task)
    if feature is None:
        for doc,name,sub in initial:task.addSelection(doc,name,sub)
    return task


def popup(field):
    global _popup
    if _popup:_popup.reject()
    task=MeasurementTask(field=field);_popup=task
    from .vertex_hover import Hints
    task.hints=Hints(task,task.view,task)
    dialog=QtWidgets.QDialog(Gui.getMainWindow(),QtCore.Qt.Tool);dialog.setWindowTitle('Measure for dimension');dialog.setModal(False)
    layout=QtWidgets.QVBoxLayout(dialog);layout.addWidget(task.form);task.dialog=dialog
    dialog.rejected.connect(task.reject);field.destroyed.connect(lambda:task.reject());dialog.resize(460,620);dialog.show();return task


def dispatch():
    from . import ui_modes
    if ui_modes.modes()[2]!='Plus':return False
    try:show()
    except Exception as error:QtWidgets.QMessageBox.warning(Gui.getMainWindow(),'Measure',str(error))
    return True
