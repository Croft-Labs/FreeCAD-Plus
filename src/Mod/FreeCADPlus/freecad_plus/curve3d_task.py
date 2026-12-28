# SPDX-License-Identifier: LGPL-2.1-or-later
"""One shared task-panel workflow for three associative curve methods."""
import uuid
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore, QtWidgets, QtGui
from . import curve3d, modeling, editing, planes, result_names, task_selection, feature_visibility
from .quantity_fields import QuantityNumber, units, restore_units
from .selection_list import SelectionList, reference_key, removing
from .task_status import TaskStatus
from .task_panel import ReferenceCollector, GeometryPreview, Operation, Issue, ValidationFailure
from .task_panel.controls import Section, GeometryField
from .task_panel.session import PanelUI
from .task_panel.native_preview import LinearHandle, branch

_active=None


def note(layout,text):
    label=QtWidgets.QLabel(text);label.setWordWrap(True);layout.addWidget(label);return label


class PointEditor(QtWidgets.QWidget):
    def __init__(self,task,depth=False,record=None,refs=()):
        super().__init__();self.task=task;self.depth=depth;self.uid=(record or {}).get('id',uuid.uuid4().hex)
        layout=QtWidgets.QVBoxLayout(self);layout.setContentsMargins(0,0,0,0)
        self.kind=QtWidgets.QComboBox();self.kind.addItems(['Depth value','Linked 3D point'] if depth else ['Linked vertex','Point on curve','Coordinates']);layout.addWidget(self.kind)
        self.source=task.picker(layout,'Source',lambda:self)
        self.position_label=note(layout,'Position along curve · from its start')
        self.position=QtWidgets.QDoubleSpinBox();self.position.setRange(0,100);self.position.setDecimals(4);self.position.setSuffix(' %');self.position.setValue(50);layout.addWidget(self.position)
        self.fields={};self.labels={}
        for axis in (('Depth',) if depth else ('X','Y','Z')):
            self.labels[axis]=note(layout,axis)
            field=QuantityNumber();field.setRange(-1e6,1e6);field.setSuffix('mm');layout.addWidget(field)
            key=self.uid+axis;self.fields[axis]=field;task.shared.dimension(key,field,'Selected point')
            field.committed.connect(task.changed)
        self.summary=note(layout,'');self.kind.currentIndexChanged.connect(self.changed)
        self.position.valueChanged.connect(task.changed);self.source.changed.connect(self.changed)
        if record:
            self.kind.setCurrentText(record['kind']);self.position.setValue(record.get('position',.5)*100)
            i=record.get('source')
            if i is not None and i<len(refs) and refs[i][0] is not None:self.source.collector.replace([refs[i]]);self.source.refresh()
            for i,(axis,field) in enumerate(self.fields.items()):field.setValue(record.get('depth',0) if depth else record.get('xyz',[0,0,0])[i])
        self.changed()
    def changed(self,*args):
        kind=self.kind.currentText();numeric=kind in ('Coordinates','Depth value')
        self.source.setVisible(not numeric);self.position.setVisible(self.depth or kind=='Point on curve');self.position_label.setVisible(self.depth or kind=='Point on curve');self.position.setEnabled(kind!='Linked 3D point')
        self.summary.setText('Depth is measured normal to the sketch plane.' if self.depth and numeric else 'A linked point must project onto the base sketch curve.' if self.depth else 'Fixed in component coordinates.' if numeric else '')
        for axis,field in self.fields.items():
            self.labels[axis].setVisible(numeric);self.task.shared.editors[field].setVisible(numeric)
        self.task.changed()
    def active_fields(self):
        return {self.uid+axis:field for axis,field in self.fields.items()} if self.kind.currentText() in ('Coordinates','Depth value') else {}
    def record(self,pack):
        value=dict(id=self.uid,kind=self.kind.currentText(),position=self.position.value()/100)
        if value['kind']=='Coordinates':value['xyz']=[self.fields[a].value() for a in ('X','Y','Z')]
        elif value['kind']=='Depth value':value['depth']=self.fields['Depth'].value()
        else:value['source']=pack(next(iter(self.source.collector.references),None))
        if value['kind']=='Linked 3D point':value.pop('position',None)
        return value
    def dispose(self):
        for axis,field in self.fields.items():
            key=self.uid+axis;self.task.shared.dimensions.entries.pop(key,None);self.task.shared.editors.pop(field,None)
            self.task.shared.errors.fields.pop(('Selected point',key),None);self.task.shared.errors._field_messages.pop(('Selected point',key),None)
        self.deleteLater()


class CurveTask(QtCore.QObject):
    def __init__(self,feature=None):
        super().__init__();self.ready=False;self.closed=False;self.busy=False;self.internal_selection=False;self.after_apply=False;self.valid=False;self.epoch=0;self.document_closing=False
        self.doc=Gui.activeDocument().Document;self.owner,self.path=modeling._context(self.doc);self.definition=self.owner;self.feature=feature
        self.context=modeling._routing_context(self.doc,self.owner,self.path);self.view=Gui.activeDocument().activeView();self.scene=self.view.getSceneGraph();self.world=editing.world_placement(self.doc,self.path)
        self.form=QtWidgets.QWidget();self.form.setWindowTitle('3D Curve');layout=QtWidgets.QVBoxLayout(self.form);layout.setContentsMargins(6,4,6,4)
        note(layout,'Component: '+self.owner.Label);title=note(layout,'3D Curve');font=title.font();font.setBold(True);title.setFont(font)
        self.method_section=Section('Method');layout.addWidget(self.method_section);self.methods=[];self.method_group=QtWidgets.QButtonGroup(self.form)
        for i,title in enumerate(curve3d.METHODS):
            radio=QtWidgets.QRadioButton(title);self.methods.append(radio);self.method_group.addButton(radio,i);self.method_section.body.addWidget(radio)
        self.methods[0].setChecked(True)
        self.points_section=Section('Points');layout.addWidget(self.points_section);note(self.points_section.body,'Pick vertices or points on curves in order. Add coordinates for points in free space.')
        self.points=SelectionList();self.points_section.body.addWidget(self.points);self.point_rows=[];self.depth_rows=[]
        actions=QtWidgets.QGridLayout();self.points_section.body.addLayout(actions)
        self.add=QtWidgets.QToolButton();self.add.setText('Add point');self.add.setPopupMode(QtWidgets.QToolButton.InstantPopup);menu=QtWidgets.QMenu(self.add);self.add.setMenu(menu)
        for kind in ('Linked vertex','Point on curve','Coordinates'):menu.addAction(kind,lambda kind=kind:self.add_point(kind))
        actions.addWidget(self.add,0,0)
        for text,fn,r,c in (('Remove',lambda:self.remove_point(False),0,1),('Clear',lambda:self.clear_points(False),0,2),('Up',lambda:self.move(-1),1,0),('Down',lambda:self.move(1),1,1)):
            button=QtWidgets.QPushButton(text);button.clicked.connect(fn);actions.addWidget(button,r,c)
        self.sketches=Section('Sketch curves');layout.addWidget(self.sketches)
        self.first=self.picker(self.sketches.body,'First sketch curve',lambda:self.first)
        self.second=self.picker(self.sketches.body,'Second sketch curve',lambda:self.second)
        note(self.sketches.body,'Projection follows each sketch plane normal. Select one edge from each sketch.')
        note(self.sketches.body,'Result branch');self.branches=QtWidgets.QComboBox();self.branches.addItem('1. Result curve');self.sketches.body.addWidget(self.branches)
        self.depth_section=Section('Sketch and depth points');layout.addWidget(self.depth_section)
        self.base=self.picker(self.depth_section.body,'Base sketch curve',lambda:self.base)
        note(self.depth_section.body,'Depth is normal to the sketch plane. Negative values go to the other side.')
        self.stations=SelectionList();self.depth_section.body.addWidget(self.stations)
        row=QtWidgets.QHBoxLayout();self.depth_section.body.addLayout(row)
        for text,fn in (('Add depth point',lambda:self.add_point('Depth value',True)),('Remove',lambda:self.remove_point(True)),('Clear',lambda:self.clear_points(True))):
            button=QtWidgets.QPushButton(text);button.clicked.connect(fn);row.addWidget(button)
        self.selected_section=Section('Selected point');layout.addWidget(self.selected_section);self.stack=QtWidgets.QStackedWidget();self.selected_section.body.addWidget(self.stack)
        self.shape_section=Section('Curve shape');layout.addWidget(self.shape_section)
        self.straight=QtWidgets.QRadioButton('Straight segments');self.smooth=QtWidgets.QRadioButton('Smooth curve');self.shape_group=QtWidgets.QButtonGroup(self.form)
        for radio in (self.straight,self.smooth):self.shape_group.addButton(radio);self.shape_section.body.addWidget(radio)
        self.smooth.setChecked(True);self.closed_curve=QtWidgets.QCheckBox('Closed curve');self.shape_section.body.addWidget(self.closed_curve)
        self.spacing=QtWidgets.QComboBox();self.spacing.addItems(['Chord length','Centripetal','Uniform']);self.shape_section.body.addWidget(self.spacing)
        self.tolerance_label=note(self.shape_section.body,'Maximum deviation from sketch-defined curve');self.tolerance=QuantityNumber();self.tolerance.setRange(.000001,1000);self.tolerance.setSuffix('mm');self.tolerance.setValue(.1);self.shape_section.body.addWidget(self.tolerance)
        self.shape_hint=note(self.shape_section.body,'')
        self.preview_section=Section('Preview');layout.addWidget(self.preview_section);self.names=result_names.Names(self.preview_section.body,self.owner,'3D Curve',feature)
        self.status=TaskStatus();layout.addWidget(self.status)
        self.shared=PanelUI(self,self.form,{'Points':self.points_section,'Sketch curves':self.sketches,'Sketch and depth points':self.depth_section,'Selected point':self.selected_section,'Curve shape':self.shape_section},preview=self.preview_section)
        self.shared.dimension('Tolerance',self.tolerance,'Curve shape');self.completion=self.shared.completion;self.scheduler=self.shared.scheduler
        self.pick_target='points'
        self.points.currentRowChanged.connect(self.select_row);self.stations.currentRowChanged.connect(self.select_row)
        self.points.installEventFilter(self);self.stations.installEventFilter(self)
        self.method_group.idClicked.connect(self.changed)
        for control in (self.straight,self.smooth,self.closed_curve):control.toggled.connect(self.changed)
        self.spacing.currentIndexChanged.connect(self.changed);self.branches.currentIndexChanged.connect(self.changed);self.names.changed.connect(self.action_state)
        if feature:self.load(feature)
        else:
            for f,d in ((0,0),(1,0)):self.add_point('Depth value',True,dict(kind='Depth value',position=f,depth=d))
        self.ready=True;self.changed();self.pick_target='points';Gui.Selection.addObserver(self);App.addDocumentObserver(self);editing.add_context_observer(self.context_changed)
        self.shared.resources.add(lambda:Gui.Selection.removeObserver(self));self.shared.resources.add(lambda:App.removeDocumentObserver(self));self.shared.resources.add(lambda:editing.remove_context_observer(self.context_changed))
        preselection=[(entry.DocumentName,entry.ObjectName,sub) for entry in Gui.Selection.getSelectionEx('*',0) for sub in entry.SubElementNames or ('',)]
        feature_visibility.begin(self);self.shared.resources.add(lambda:feature_visibility.end(self));task_selection.begin(self,highlight=False);self.shared.resources.add(lambda:task_selection.end(self))
        if feature is None:
            for doc,name,sub in preselection:self.addSelection(doc,name,sub)
        self.render()
    def picker(self,layout,title,target):
        picker=GeometryField(title,ReferenceCollector(key=reference_key,multiple=False),describe=lambda r:r[0].Label+(' · '+r[1] if r[1] else ''))
        layout.addWidget(picker);picker.activated.connect(lambda:self.activate(target()));picker.changed.connect(self.changed);return picker
    def accepts_vertices(self):
        target = self.pick_target
        if target == 'points':return self.method_group.checkedId()==0
        return isinstance(target,PointEditor) and target.kind.currentText() in ('Linked vertex','Linked 3D point')

    def activate(self,target):self.pick_target=target
    def add_point(self,kind,depth=False,record=None,refs=()):
        record=record or dict(kind=kind,position=.5,xyz=[0,0,0],depth=0)
        editor=PointEditor(self,depth,record,refs);rows=self.depth_rows if depth else self.point_rows;rows.append(editor);self.stack.addWidget(editor)
        self.refresh_lists();(self.stations if depth else self.points).setCurrentRow(len(rows)-1);self.pick_target=editor;self.changed();return editor
    def remove_point(self,depth):
        self.shared.clear_handles()
        rows=self.depth_rows if depth else self.point_rows;listing=self.stations if depth else self.points;i=listing.currentRow()
        if 0<=i<len(rows):editor=rows.pop(i);self.stack.removeWidget(editor);editor.dispose();self.refresh_lists();listing.setCurrentRow(min(i,len(rows)-1));self.changed()
    def clear_points(self,depth):
        self.shared.clear_handles()
        rows=self.depth_rows if depth else self.point_rows
        for editor in rows:self.stack.removeWidget(editor);editor.dispose()
        rows.clear();self.refresh_lists();self.changed()
    def move(self,delta):
        i=self.points.currentRow();j=i+delta
        if 0<=i<len(self.point_rows) and 0<=j<len(self.point_rows):self.point_rows[i],self.point_rows[j]=self.point_rows[j],self.point_rows[i];self.refresh_lists();self.points.setCurrentRow(j);self.changed()
    def refresh_lists(self):
        for listing,rows in ((self.points,self.point_rows),(self.stations,self.depth_rows)):
            current=listing.currentRow()
            with QtCore.QSignalBlocker(listing):
                listing.clear()
                for i,row in enumerate(rows):
                    refs=row.source.collector.references;label=(refs[0][0].Label+' · '+refs[0][1]) if refs else row.kind.currentText()
                    if row.depth:label=f'{row.position.value():g}% · '+(f'{row.fields["Depth"].value():g} mm' if row.kind.currentText()=='Depth value' else label)
                    elif row.kind.currentText()=='Point on curve':label+=f' · {row.position.value():g}%'
                    listing.addItem(f'{i+1}. {label}')
                listing.setCurrentRow(min(max(0,current),len(rows)-1))
    def select_row(self,*args):
        depth=self.method_group.checkedId()==2;rows=self.depth_rows if depth else self.point_rows;listing=self.stations if depth else self.points;i=listing.currentRow()
        active=self.method_group.checkedId()!=1 and 0<=i<len(rows);self.selected_section.setVisible(active)
        if active:
            self.stack.setCurrentWidget(rows[i]);self.pick_target=rows[i];self.selected_section.header.setText(('Selected depth point' if depth else 'Selected point')+f' · {i+1}')
        else:self.pick_target=(self.first if not self.first.collector.references else self.second) if self.method_group.checkedId()==1 else self.base if depth else 'points'
        if depth and not self.base.collector.references:self.pick_target=self.base
    def eventFilter(self,obj,event):
        if event.type()==QtCore.QEvent.MouseButtonPress:self.pick_target='points' if obj is self.points else self.stack.currentWidget()
        if event.type()==QtCore.QEvent.KeyPress and event.key()==QtCore.Qt.Key_Delete:self.remove_point(obj is self.stations);return True
        return False
    def changed(self,*args):
        if not self.ready or self.closed:return
        method=self.method_group.checkedId();self.points_section.setVisible(method==0);self.sketches.setVisible(method==1);self.depth_section.setVisible(method==2)
        self.closed_curve.setVisible(method==0);self.spacing.setVisible(method==0 and self.smooth.isChecked());self.tolerance_label.setVisible(method!=0);self.shared.editors[self.tolerance].setVisible(method!=0)
        self.shape_hint.setText(('A smooth spline passes through every listed point.' if self.smooth.isChecked() else 'Straight segments connect every listed point.') if method==0 else ('The sketch-defined curve is retained. Corners require smooth source sketches.' if self.smooth.isChecked() else 'Straight segments approximate the sketch-defined curve within the chosen tolerance.'))
        self.refresh_lists();self.select_row();self.shared.schedule()
    def active_fields(self):
        method=self.method_group.checkedId();fields={} if method==0 else {'Tolerance':self.tolerance}
        for row in (self.point_rows if method==0 else self.depth_rows if method==2 else []):fields.update(row.active_fields())
        return fields
    def active_dimension_keys(self):return set(self.active_fields())
    def request(self):
        cfg=curve3d.defaults();refs=[];paths={};method=self.method_group.checkedId()
        def pack(ref):
            if ref is None:return None
            if ref not in refs:refs.append(ref)
            return refs.index(ref)
        cfg.update(method=curve3d.METHODS[method],smooth=self.smooth.isChecked(),closed=self.closed_curve.isChecked(),parameterization=(1.,.5,0.)[self.spacing.currentIndex()],tolerance=self.tolerance.value(),branch=self.branches.currentIndex())
        rows=self.point_rows if method==0 else self.depth_rows if method==2 else [];key='points' if method==0 else 'depths'
        cfg[key]=[row.record(pack) for row in rows]
        for i,row in enumerate(rows):
            for axis in row.fields:
                if row.uid+axis in row.active_fields():paths[row.uid+axis]=[key,i,'depth'] if row.depth else [key,i,'xyz',('X','Y','Z').index(axis)]
        for picker in ((self.first,self.second) if method==1 else (self.base,) if method==2 else ()):
            cfg['sketches'].append(pack(next(iter(picker.collector.references),None)))
        if method!=0:paths['Tolerance']=['tolerance']
        return refs,cfg,paths
    def load(self,feature):
        cfg=curve3d.settings(feature);refs=curve3d.references(feature);self.methods[curve3d.METHODS.index(cfg['method'])].setChecked(True)
        self.smooth.setChecked(cfg['smooth']);self.straight.setChecked(not cfg['smooth']);self.closed_curve.setChecked(cfg['closed']);self.spacing.setCurrentIndex((1.,.5,0.).index(cfg['parameterization']));self.tolerance.setValue(cfg['tolerance'])
        for record in cfg['points']:self.add_point(record['kind'],False,record,refs)
        for record in cfg['depths']:self.add_point(record['kind'],True,record,refs)
        for picker,i in zip((self.first,self.second) if cfg['method']==curve3d.METHODS[1] else (self.base,),cfg['sketches']):
            if i is not None and i<len(refs) and refs[i][0] is not None:picker.collector.replace([refs[i]]);picker.refresh()
        self.branches.clear()
        for i in range(cfg['branch']+1):self.branches.addItem(f'{i+1}. Result curve')
        self.branches.setCurrentIndex(cfg['branch'])
        restore_units({key:entry[0] for key,entry in self.shared.dimensions.entries.items()},dict(feature.QuantityPresentationUnits))
    @task_selection.picked
    def addSelection(self,doc,name,sub,*args):
        if not self.ready or self.internal_selection or self.closed or self.shared.controller.busy:return
        try:
            self.check();obj=App.getDocument(doc).getObject(name);ref=planes.canonical(self.owner,[(obj,sub)])[0]
            document_refs=[ref]
            from . import document
            document.require_predecessors(self.owner,self.feature,document_refs)
            shape=planes.shape(self.owner,ref);target=self.pick_target;method=self.method_group.checkedId()
            if method==1 and not isinstance(target,GeometryField):target=self.first if not self.first.collector.references else self.second
            if method==2 and not isinstance(target,(GeometryField,PointEditor)):target=self.base
            if method==0 and (target=='points' or isinstance(target,PointEditor) and target.source.collector.references):
                if shape.ShapeType not in ('Vertex','Edge'):raise ValueError('Pick a vertex or an edge.')
                if removing():
                    index=next((i for i,r in enumerate(self.point_rows) if ref in r.source.collector.references),None)
                    if index is not None:self.points.setCurrentRow(index);self.remove_point(False)
                    return
                if any(ref in r.source.collector.references for r in self.point_rows):return
                target=self.add_point('Linked vertex' if shape.ShapeType=='Vertex' else 'Point on curve')
            if isinstance(target,PointEditor):
                kind=target.kind.currentText()
                if kind in ('Linked vertex','Linked 3D point') and shape.ShapeType!='Vertex':raise ValueError('Pick a vertex.')
                if kind=='Point on curve' and shape.ShapeType!='Edge':raise ValueError('Pick an edge.')
                if kind in ('Coordinates','Depth value'):raise ValueError('Choose a linked point definition to pick geometry.')
                target=target.source
            if not isinstance(target,GeometryField):raise ValueError('Activate a source field first.')
            if target in (self.first,self.second,self.base):curve3d.sketch_edge(self.owner,[ref],0)
            target.collector.replace([] if removing() else [ref]);target.refresh();self.changed()
        except Exception as exc:self.shared.errors.present((Issue(str(exc),'Selected point' if self.method_group.checkedId()==0 else 'Sketch curves' if self.method_group.checkedId()==1 else 'Sketch and depth points'),))
    def clearSelection(self,*args):pass
    def removeSelection(self,*args):pass
    def input_shape(self,ref):return planes.shape(self.owner,ref)
    def input_references(self):return self.request()[0]
    def draw_guides(self,node):
        refs,cfg,_=self.request()
        if cfg['method']==curve3d.METHODS[0]:
            for row in cfg['points']:
                try:node.addChild(branch(Part.Vertex(curve3d.point(self.owner,refs,row)),self.world,(1,.6,.08),(1,.6,.08),overlay=True))
                except (ValueError,RuntimeError):pass
    def evaluate_preview(self):
        refs,cfg,_=self.request()
        if cfg['method']==curve3d.METHODS[1]:
            count=len(curve3d.intersections(self.owner,refs,cfg));index=self.branches.currentIndex()
            if count!=self.branches.count():
                with QtCore.QSignalBlocker(self.branches):self.branches.clear();self.branches.addItems([f'{i+1}. Result curve' for i in range(count)]);self.branches.setCurrentIndex(min(index,count-1))
                cfg['branch']=self.branches.currentIndex()
        shape=curve3d.solve(self.owner,refs,cfg);return GeometryPreview(result=shape,overlay=shape)
    def render(self,*,automatic=None,force=False):
        if not self.ready or self.closed or self.shared.controller.busy:return
        try:
            self.check();self.world=editing.world_placement(self.doc,self.path);refs,cfg,_=self.request()
            self.shared.preview.update(key=(repr(cfg),tuple(reference_key(r) for r in refs),self.epoch,str(self.world)),evaluate=self.evaluate_preview,inputs=refs,mode=self.shared.mode(),operation=Operation.NEW,automatic=self.shared.automatic.isChecked() if automatic is None else automatic,refresh=force)
            self.valid=bool(self.shared.preview.geometry and self.shared.preview.geometry.result);issues=list(self.shared.issues())
            if self.shared.preview.error:issues.append(Issue(str(self.shared.preview.error),self.error_section()))
            self.shared.errors.present(issues)
            if not issues:self.status.setText('Preview needs update.' if self.shared.preview.pending else 'Curve ready.');self.status.show()
            current=self.stack.currentWidget()
            if isinstance(current,PointEditor) and current.kind.currentText()=='Linked 3D point' and cfg['method']==curve3d.METHODS[2]:
                try:
                    edge,normal=curve3d.sketch_edge(self.owner,refs,cfg['sketches'][0]);fraction,depth=curve3d.depth_station(self.owner,refs,edge,normal,cfg['depths'][self.depth_rows.index(current)])
                    with QtCore.QSignalBlocker(current.position):current.position.setValue(fraction*100)
                    current.summary.setText(f'Depth: {depth:g} mm · follows the linked point.');self.refresh_lists()
                except Exception:current.summary.setText('The linked point must project onto the base sketch curve.')
            if isinstance(current,PointEditor) and not current.depth and current.kind.currentText()!='Coordinates':
                try:
                    index=self.point_rows.index(current);p=curve3d.point(self.owner,refs,cfg['points'][index]);current.summary.setText(f'X: {p.x:g} mm · Y: {p.y:g} mm · Z: {p.z:g} mm\nFollows source geometry. Coordinates are read-only.')
                except Exception:current.summary.setText('Coordinates unavailable: choose a valid source.')
            self.shared.update_handles();self.action_state()
        except Exception as exc:self.valid=False;self.shared.errors.present((Issue(str(exc),self.error_section()),));self.action_state()
    def error_section(self):return ('Points','Sketch curves','Sketch and depth points')[self.method_group.checkedId()]
    def create_handles(self):
        row=self.stack.currentWidget()
        if isinstance(row,PointEditor) and row.kind.currentText()=='Depth value' and self.method_group.checkedId()==2 and self.shared.editable(row.fields['Depth']):
            refs,cfg,_=self.request();edge,normal=curve3d.sketch_edge(self.owner,refs,cfg['sketches'][0]);field=row.fields['Depth']
            point=curve3d.edge_point(edge,row.position.value()/100)+normal*field.value()
            return (LinearHandle(self,read=field.value,write=lambda value:self.shared.drag(field,value),editable=lambda:self.shared.editable(field),position=lambda:(self.world.multVec(point),self.world.Rotation.multVec(normal))),)
        if not isinstance(row,PointEditor) or row.kind.currentText()!='Coordinates' or self.method_group.checkedId()!=0:return ()
        point=App.Vector(*[row.fields[a].value() for a in ('X','Y','Z')]);result=[]
        for axis,direction in zip(('X','Y','Z'),(App.Vector(1,0,0),App.Vector(0,1,0),App.Vector(0,0,1))):
            field=row.fields[axis]
            if self.shared.editable(field):result.append(LinearHandle(self,read=field.value,write=lambda value,f=field:self.shared.drag(f,value),editable=lambda f=field:self.shared.editable(f),position=lambda d=direction:(self.world.multVec(point),self.world.Rotation.multVec(d))))
        return result
    def check(self):
        if self.closed or Gui.activeDocument() is None or Gui.activeDocument().activeView()!=self.view:raise ValueError('Return to the view where this curve task was opened.')
        owner,path=modeling._context(self.doc)
        if modeling._routing_context(self.doc,owner,path)!=self.context:raise ValueError('The edited component changed. Reopen 3D Curve.')
    def context_changed(self):
        if self.closed:return
        try:self.check()
        except Exception:self.reject()
    def slotChangedObject(self,obj,prop):
        if self.ready and not self.closed and not self.shared.controller.busy and obj.Document==self.owner.Document and prop in ('Shape','Placement','Geometry','Constraints'):
            self.epoch+=1;self.shared.schedule()
    def slotDeletedObject(self,obj):
        if self.ready and not self.closed:self.epoch+=1;self.shared.schedule()
    def slotDeletedDocument(self,doc):
        if doc in (self.doc,self.owner.Document):self.document_closing=True;self.reject()
    def has_pending(self):
        refs,cfg,_=self.request();return bool(refs or cfg['points'] or self.feature) or not self.after_apply
    def action_state(self):
        if not self.ready or self.closed:return
        valid=bool(self.names.field.text().strip()) and not self.shared.issues()
        if self.shared.visible.isChecked() and self.shared.automatic.isChecked():valid=valid and self.valid
        self.completion.set_state(valid=valid,pending=self.has_pending(),busy=self.shared.controller.busy)
    def flush(self):self.shared.flush()
    def validate(self):
        issues=list(self.shared.issues())
        try:self.names.value();refs,cfg,_=self.request();curve3d.solve(self.owner,refs,cfg)
        except Exception as exc:issues.append(Issue(str(exc),self.error_section()))
        return tuple(issues)
    @feature_visibility.committing
    def commit(self):
        refs,cfg,paths=self.request();self.result=curve3d.save(self.doc,refs,cfg,self.feature,self.names.value(),units(self.active_fields()),paths);return True
    def reset_after_apply(self):
        self.ready=False;self.feature=None;self.clear_points(False);self.clear_points(True)
        for picker in (self.first,self.second,self.base):picker.collector.clear();picker.refresh()
        self.names.reset();self.after_apply=True;self.shared.preview.invalidate();feature_visibility.end(self);task_selection.completed(self)
        self.shared.dimensions.context=(str(self.owner.Document.Uid),self.owner.Name,None,self.owner.Document.Name)
        for f,d in ((0,0),(1,0)):self.add_point('Depth value',True,dict(kind='Depth value',position=f,depth=d))
        self.ready=True;self.changed();self.shared.backend.clear_geometry();self.shared.backend.show_inputs([])
    def discard_pending(self):pass
    def close(self):
        global _active
        if self.closed:return
        self.closed=True;self.shared.close();Gui.Control.closeDialog()
        from . import panel
        panel.end_feature_task(self);_active=None
    def getStandardButtons(self):return 0
    def apply(self):return self.shared.controller.apply()
    def accept(self):return self.shared.controller.done()
    def reject(self):return self.shared.controller.cancel()


def show(feature=None):
    global _active
    if Gui.Control.activeDialog():raise ValueError('Finish the current task first.')
    _active=CurveTask(feature);Gui.Control.showDialog(_active)
    from . import panel
    panel.begin_feature_task(_active);return _active


class Command:
    def GetResources(self):return dict(MenuText='3D Curve',ToolTip='Create a curve through points, from two sketches, or from a sketch and depth',Pixmap='Draft_BSpline')
    def IsActive(self):
        if not Gui.activeDocument() or Gui.Control.activeDialog():return False
        try:modeling._context(Gui.activeDocument().Document);return True
        except (ValueError,RuntimeError):return False
    def Activated(self):
        try:show()
        except Exception as exc:
            from .thicken_task import show_error
            show_error('3D Curve',str(exc))


def install():Gui.addCommand('FreeCADPlus_Curve3D',Command())
