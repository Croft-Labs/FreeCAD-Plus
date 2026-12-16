# SPDX-License-Identifier: LGPL-2.1-or-later
"""List-driven shared Fillet/Chamfer task with no document writes before OK."""
from . import task_selection
import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore,QtWidgets
from pivy import coin
from . import document,dressup,editing,extrude_task,modeling,planes
from .plane_task import label
from .history_operations import selection_label
from .selection_list import removing,reference_key


class DressUpTask(extrude_task.ExtrudeTask):
    engine=dressup
    title='Fillet & Chamfer'
    icon='PartDesign_Fillet'
    selection_noun='edges / faces'

    def configure_form(self):
        for section in (self.operation,self.start,self.extent,self.advanced):section.hide()
        self.fields={};self.numbers=[];self.values={}
        layout=self.form.layout()
        self.kind_section=self.section(layout,'Fillet && Chamfer');layout.removeWidget(self.kind_section);layout.insertWidget(1,self.kind_section)
        row=QtWidgets.QHBoxLayout();self.kind_section.layout.addLayout(row);self.kind_group=QtWidgets.QButtonGroup(self);self.kinds={}
        for name in dressup.KINDS:
            button=QtWidgets.QRadioButton(name);self.kind_group.addButton(button);self.kinds[name]=button;row.addWidget(button);button.toggled.connect(self.changed)
        self.kinds['Fillet'].setChecked(True);row.addStretch()
        self.profile.header.setText('Edges / faces')
        self.solid_label=label('Solid: pick an edge or face');self.profile.layout.insertWidget(0,self.solid_label)
        self.profile_hint.setText('Click edges to add. Shift-click to remove.\nSelect a face to use its eligible boundary edges.')
        self.profiles.setObjectName('listWidgetReferences');self.profiles.setMinimumHeight(self.profiles.fontMetrics().height()*5+30)
        self.profiles.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)
        self.profiles.viewport().installEventFilter(self)
        for button in self.profile.findChildren(QtWidgets.QPushButton):
            if button.text()=='Whole sketch':button.hide()
        self.all_edges=QtWidgets.QCheckBox('Use all edges');self.profile.layout.addWidget(self.all_edges);self.all_edges.toggled.connect(self.all_changed)
        self.scope=label('');self.profile.layout.addWidget(self.scope)
        self.parameters=self.section(layout,'Parameters');layout.removeWidget(self.parameters);layout.insertWidget(layout.indexOf(self.preview),self.parameters)
        self.chamfer_row=QtWidgets.QWidget();cr=QtWidgets.QHBoxLayout(self.chamfer_row);cr.setContentsMargins(0,0,0,0)
        cr.addWidget(QtWidgets.QLabel('Chamfer type'));self.chamfer=QtWidgets.QComboBox();self.chamfer.addItems(dressup.CHAMFERS);cr.addWidget(self.chamfer,1)
        self.parameters.layout.addWidget(self.chamfer_row);self.chamfer.currentIndexChanged.connect(self.changed)
        self.dimensions={};self.rows={}
        for key,title,suffix in [('radius','Radius',' mm'),('distance','Distance',' mm'),('distance2','Second distance',' mm'),('angle','Angle',' °')]:
            holder,field=self.numeric(self.parameters.layout,title,dressup.DEFAULTS[key],suffix)
            field.setProperty('PlusPreferenceDecimals',True);field.setRange(0,180 if key=='angle' else 100000)
            self.rows[key]=holder;self.dimensions[key]=field
        self.flip=QtWidgets.QCheckBox('Flip direction');self.parameters.layout.addWidget(self.flip);self.flip.toggled.connect(self.changed)
        self.flip.setToolTip('Swap which adjoining face receives the first distance.')
        self.parameters.layout.addWidget(self.refine);self.refine.show()
        self.display.setCurrentText('Result')  # Result-only preview for dress-ups.
        preview_row=self.preview.layout.itemAt(1)
        if preview_row and preview_row.layout():
            for i in range(preview_row.layout().count()):
                widget=preview_row.layout().itemAt(i).widget()
                if widget:widget.hide()

    def mode(self):return 'Add'  # Shared source-solid display, not an additive operation.
    def output(self):return 'Solid'
    def update_target(self):pass
    def require_target(self):return self.target_ready()
    def quantity_fields(self):return {dressup.PREFIX+key:field for key,field in self.dimensions.items()}
    def settings(self):
        return dict(kind=next(k for k,b in self.kinds.items() if b.isChecked()),chamfer=self.chamfer.currentText(),
                    all_edges=self.all_edges.isChecked(),flip=self.flip.isChecked(),refine=self.refine.isChecked(),
                    continuation=dressup.settings(self.feature)['continuation'] if self.feature else dressup.DEFAULTS['continuation'],
                    **{key:self.values[field] for key,field in self.dimensions.items()})
    def update_output(self):
        fillet=self.kinds['Fillet'].isChecked();mode=self.chamfer.currentIndex()
        active={'radius'} if fillet else {'distance'}|({'distance2'} if mode==1 else {'angle'} if mode==2 else set())
        for key,row in self.rows.items():row.setVisible(key in active)
        self.chamfer_row.setVisible(not fillet);self.flip.setVisible(not fillet and mode!=0)
        self.all_edges.setEnabled(bool(self.links));self.profiles.setEnabled(not self.all_edges.isChecked())
        for button in self.profile.findChildren(QtWidgets.QPushButton):
            if button.text()=='Remove':button.setEnabled(not self.all_edges.isChecked() and bool(self.refs))
        self.scope.setText('All eligible edges · manual references retained' if self.all_edges.isChecked() else str(len(self.refs))+(' reference' if len(self.refs)==1 else ' references'))

    def load_feature(self,feature):
        self.refs=planes.flatten(feature.ProfileReferences);self.links=dressup.references(feature);v=dressup.settings(feature)
        self.kinds[v['kind']].setChecked(True);self.chamfer.setCurrentText(v['chamfer'])
        for key,field in self.dimensions.items():field.setValue(v[key]);self.values[field]=field.value()
        for key,widget in [('all_edges',self.all_edges),('flip',self.flip),('refine',self.refine)]:widget.setChecked(v[key])
        from .quantity_fields import restore
        restore(feature,self.quantity_fields())

    def initial_selection(self,which):
        self.kinds['Chamfer' if which=='Chamfer' else 'Fillet'].setChecked(True);self.entry_error=''
        raw=[(entry.Object,sub) for entry in Gui.Selection.getSelectionEx('*',0) for sub in entry.SubElementNames or ('',)]
        for ref in raw:
            try:self.intake(ref)
            except Exception as exc:self.entry_error=str(exc)
        if not raw:
            candidates=self.target_candidates()
            if len(candidates)==1:self.links={'target':(candidates[0],'')}

    def intake(self,ref,remove=False):
        ref=dressup.profile_reference(planes.canonical(self.owner,[ref])[0]);obj,sub=ref
        if obj.TypeId=='PartDesign::Body':obj=obj.Tip;ref=(obj,sub)
        if remove:
            self.refs=[old for old in self.refs if reference_key(old)!=reference_key(ref)];return
        links=self.links or {'target':(obj,'')}
        if obj!=links['target'][0]:raise ValueError('Select edges or faces from one solid. Clear before choosing another solid.')
        refs=self.refs+([ref] if sub and reference_key(ref) not in {reference_key(r) for r in self.refs} else [])
        refs,links,_=dressup.validate(self.owner,refs,links,self.settings(),self.feature,incomplete=True)
        self.refs=refs;self.links=links

    def refresh_fields(self):
        super().refresh_fields()
        self.solid_label.setText('Solid: '+selection_label(self.links['target'][0],self.owner) if self.links else 'Solid: pick an edge or face')

    def eventFilter(self,obj,event):
        if not self.ready or self.closed:return False
        if obj in (self.profiles,self.profiles.viewport()):
            if event.type() in (QtCore.QEvent.FocusIn,QtCore.QEvent.MouseButtonPress):self.activate_list()
            if event.type() in (QtCore.QEvent.ShortcutOverride,QtCore.QEvent.KeyPress) and event.key()==QtCore.Qt.Key_Delete:
                if event.type()==QtCore.QEvent.KeyPress:self.remove_profile()
                event.accept();return True
        return False

    def activate_list(self):
        self.pick=None if self.all_edges.isChecked() else 'profile'
        if self.ready:self.render() if self.automatic.isChecked() else self.changed()

    def focus_changed(self,old,current):
        if self.closed or current is None or not self.form.isAncestorOf(current):return
        picking=current is self.profiles or self.profiles.isAncestorOf(current)
        new='profile' if picking and not self.all_edges.isChecked() else None
        if self.pick!=new:
            self.pick=new
            if self.ready and self.valid and self.automatic.isChecked():self.render()

    def all_changed(self):
        self.pick=None if self.all_edges.isChecked() else 'profile';self.changed()

    @task_selection.picked
    def addSelection(self,doc,obj,sub,point=None):
        if self.closed or self.pick!='profile' or self.all_edges.isChecked():return
        try:
            self.check();self.intake((App.getDocument(doc).getObject(obj),sub),removing());self.refresh_fields();self.changed()
        except Exception as exc:self.status.setError(str(exc))
        finally:Gui.Selection.removeSelection(doc,obj,sub)

    def remove_profile(self):
        if self.all_edges.isChecked():return
        rows={self.profiles.row(item) for item in self.profiles.selectedItems()}
        self.refs=[r for i,r in enumerate(self.refs) if i not in rows];self.refresh_fields();self.changed()

    def clear_profile(self):
        with QtCore.QSignalBlocker(self.all_edges):self.all_edges.setChecked(False)
        self.refs=[];self.links={};self.pick='profile';self.refresh_fields();self.changed()

    def changed(self,*args):
        if not self.ready or self.closed:return
        self.update_output();self.presentation.update_style()
        if self.automatic.isChecked():self.render()
        else:
            self.clear_overlay();self.result_shape=None;self.valid=False
            self.status.setText('Preview needs update.');self.set_ok(bool(self.links) and (bool(self.refs) or self.all_edges.isChecked()))
            self.refresh_target();self.show_input_highlight()

    def show_input_highlight(self):
        if not self.refs:return
        try:
            self.world=editing.world_placement(self.doc,self.path)
            if self.overlay is None:
                self.overlay=coin.SoSeparator();pick=coin.SoPickStyle();pick.style=coin.SoPickStyle.UNPICKABLE;self.overlay.addChild(pick)
                self.scene.addChild(self.overlay)
            self.highlight_profile()
        except (ValueError,RuntimeError,ReferenceError):
            pass  # Stale inputs must not replace the task's validation error.

    def render(self,*args):
        if not self.ready or self.closed:return
        self.update_output();self.clear_overlay();self.clear_target();self.valid=False;self.result_shape=None
        try:
            self.check();result,_,_=dressup.evaluate(self.owner,self.refs,self.links,self.settings(),self.feature)
            self.result_shape=result;self.valid=True;self.revisions+=1;self.world=editing.world_placement(self.doc,self.path)
            self.overlay=coin.SoSeparator();pick=coin.SoPickStyle();pick.style=coin.SoPickStyle.UNPICKABLE;self.overlay.addChild(pick)
            if self.visible.isChecked():
                self.add_shape(result,(.65,.68,.70),.4 if self.pick else 0)
                self.showing_result=not bool(self.pick)
                self.hide_results(([self.feature] if self.feature else [])+([self.links['target'][0]] if not self.pick else []))
            self.scene.addChild(self.overlay)
            self.status.setText(self.settings()['kind']+' preview · one solid.')
        except Exception as exc:
            if self.refs or self.all_edges.isChecked():self.status.setError(str(exc))
            else:self.status.setText('Pick edges or faces from one solid, or explicitly choose Use all edges.')
        self.show_input_highlight()
        self.set_ok(self.valid);self.refresh_target()

    def accept(self):
        for field in self.dimensions.values():
            controller=getattr(field,'_formula_controller',None)
            if controller and (controller.dirty or getattr(field,'_formula_error',None)) and not controller.commit():
                self.status.setError('Correct the invalid dimension expression before accepting.');return False
        return super().accept()


def show(feature=None,which='Fillet'):
    if Gui.Control.activeDialog():raise ValueError('Finish the current task first.')
    if feature and not dressup.is_dressup(feature):raise ValueError('This feature uses its native editor.')
    from .secondary_panels import DressUpPanel
    task=DressUpPanel(feature,which);extrude_task._active=task;Gui.Control.showDialog(task);task.changed()
    if getattr(task,'entry_error',''):task.status.setError(task.entry_error)
    from . import panel
    panel.begin_feature_task(task);return task

def dispatch(which):modeling._context(Gui.activeDocument().Document);show(which=which);return True

class Command:
    def GetResources(self):return dict(MenuText='Fillet && Chamfer',ToolTip='Round or bevel edges of a solid',Pixmap='PartDesign_Fillet')
    def IsActive(self):return Gui.activeDocument() is not None and not Gui.Control.activeDialog()
    def Activated(self):
        try:
            if not any('PlusFormat' in o.PropertiesList for o in Gui.activeDocument().Document.Objects):Gui.runCommand('PartDesign_Fillet');return
            show()
        except Exception as exc:
            from .thicken_task import show_error
            show_error('Fillet & Chamfer',str(exc))

def install():Gui.addCommand('FreeCADPlus_FilletChamfer',Command())
