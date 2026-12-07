# SPDX-License-Identifier: LGPL-2.1-or-later
"""Three-tier imported surface organization, scoped display, and sewing task."""
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore, QtWidgets
from pivy import coin
from . import surface_groups as groups, document, modeling, editing, panel, feature_visibility
from . import result_names
from .quantity_fields import QuantityNumber, units, restore_units
from .task_status import TaskStatus
from .task_panel import GeometryPreview, Operation, Issue
from .task_panel.controls import Section
from .task_panel.session import PanelUI
from .task_panel.native_preview import branch

_active = None
ROLE = QtCore.Qt.UserRole


def note(layout, text):
    item=QtWidgets.QLabel(text);item.setWordWrap(True);layout.addWidget(item);return item


class Task(QtCore.QObject):
    def __init__(self,feature=None):
        super().__init__();self.ready=False;self.closed=False;self.busy=False;self.valid=False;self.epoch=0
        self.document_closing=False;self.feature=feature if groups.is_result(feature) else None
        self.doc=Gui.activeDocument().Document;self.owner,self.path=modeling._context(self.doc);self.definition=self.owner
        self.context=modeling._routing_context(self.doc,self.owner,self.path);self.view=Gui.activeDocument().activeView()
        self.scene=self.view.getSceneGraph();self.world=editing.world_placement(self.doc,self.path)
        self.groups=groups.load(self.owner);self.dirty=any(g.obj is None for g in self.groups)
        self.isolated=None;self.isolated_members=None;self.matches=[];self.internal_selection=False;self.working=False;self.after_apply=False
        self.open_boundaries=[];self.member_nodes={}
        self.form=QtWidgets.QWidget();self.form.setWindowTitle('STEP structure, geometry groups and sewing')
        self.form.setMinimumWidth(520);layout=QtWidgets.QVBoxLayout(self.form)
        note(layout,'Part: '+self.owner.Label+' · original imported geometry is retained')
        self.tabs=QtWidgets.QTabWidget();layout.addWidget(self.tabs)
        source=QtWidgets.QWidget();first=QtWidgets.QVBoxLayout(source);self.tabs.addTab(source,'1 · Structure')
        note(first,'Imported source structure. Grouping and sewing do not move source parts or their instances.')
        self.structure=QtWidgets.QTreeWidget();self.structure.setHeaderLabels(['Source structure','Type']);first.addWidget(self.structure)
        self.source_tree()
        second=QtWidgets.QWidget();second_box=QtWidgets.QVBoxLayout(second);self.tabs.addTab(second,'2 · Groups')
        self.group_section=Section('Geometry groups');second_box.addWidget(self.group_section);box=self.group_section.body
        self.tree=QtWidgets.QTreeWidget();self.tree.setHeaderLabels(['Group / member','Membership / type'])
        self.tree.header().setSectionResizeMode(0,QtWidgets.QHeaderView.ResizeToContents)
        self.tree.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection);box.addWidget(self.tree)
        self.tree.itemChanged.connect(self.item_changed);self.tree.itemSelectionChanged.connect(self.selected)
        self.tree.itemExpanded.connect(lambda item:self.remember_expansion(item,True))
        self.tree.itemCollapsed.connect(lambda item:self.remember_expansion(item,False));self.expanded=set()
        self.buttons(box,[('Expand all',self.tree.expandAll),('Collapse all',self.tree.collapseAll),('New group',self.new_group)])
        self.buttons(box,[('Show selected',lambda:self.set_selected_visible(True)),('Hide selected',lambda:self.set_selected_visible(False)),('Show only selected',self.show_selected)])
        self.buttons(box,[('Show only this group',self.show_only),('Show all groups',self.show_all),('Restore view',self.restore_filter)])
        self.buttons(box,[('Find groups',self.find_groups),('Split group…',self.split),('Merge groups…',self.merge)])
        self.buttons(box,[('Confirm membership',self.confirm),('Rename group…',self.rename)])
        self.destination=QtWidgets.QComboBox();box.addWidget(self.destination)
        self.buttons(box,[('Move selected',lambda:self.transfer(False)),('Copy selected',lambda:self.transfer(True))])
        note(box,'Move removes the origin assignment. Copy keeps both assignments; sources are not duplicated or reparented.')
        self.adjacent_section=Section('Adjacent objects');second_box.addWidget(self.adjacent_section)
        note(self.adjacent_section.body,'Maximum edge distance')
        self.distance=QuantityNumber();self.distance.setSuffix('mm');self.distance.setRange(0,1000000);self.distance.setValue(.1)
        self.adjacent_section.body.addWidget(self.distance)
        self.buttons(self.adjacent_section.body,[('Show adjacent objects',self.show_adjacent),('Restore view',self.restore_filter)])
        self.match_list=QtWidgets.QListWidget();self.match_list.setMaximumHeight(100);self.adjacent_section.body.addWidget(self.match_list)
        self.match_list.itemClicked.connect(self.match_selected)
        self.continue_button=QtWidgets.QPushButton('Continue to sewing →');second_box.addWidget(self.continue_button)
        self.continue_button.clicked.connect(self.continue_sewing)
        third=QtWidgets.QWidget();third_box=QtWidgets.QVBoxLayout(third);self.tabs.addTab(third,'3 · Sew / Solid')
        self.sew_section=Section('Groups to process');third_box.addWidget(self.sew_section)
        self.process=QtWidgets.QTreeWidget();self.process.setHeaderLabels(['Group','Status']);self.sew_section.body.addWidget(self.process)
        self.process.header().setSectionResizeMode(0,QtWidgets.QHeaderView.ResizeToContents)
        self.process.itemChanged.connect(self.changed)
        self.sewing_note=note(self.sew_section.body,'Existing solids are skipped. Only loose surfaces are sewn.')
        self.surface=QtWidgets.QRadioButton('Sewn surface');self.solid=QtWidgets.QRadioButton('Solid body');self.surface.setChecked(True)
        mode=QtWidgets.QHBoxLayout();mode.addWidget(self.surface);mode.addWidget(self.solid);self.sew_section.body.addLayout(mode)
        note(self.sew_section.body,'Maximum joining tolerance (independent of the nearby-object distance)')
        self.tolerance=QuantityNumber();self.tolerance.setSuffix('mm');self.tolerance.setRange(.0000001,1000);self.tolerance.setValue(.001)
        self.sew_section.body.addWidget(self.tolerance)
        self.names=result_names.Names(self.sew_section.body,self.owner)
        self.preview_section=Section('Preview');layout.addWidget(self.preview_section)
        self.status=TaskStatus();layout.addWidget(self.status)
        self.shared=PanelUI(self,self.form,{'Surface groups':self.group_section,'Adjacent objects':self.adjacent_section,'Groups to process':self.sew_section},preview=self.preview_section)
        self.shared.dimension('EdgeDistance',self.distance,'Adjacent objects')
        self.shared.dimension('JoiningTolerance',self.tolerance,'Groups to process')
        self.completion=self.shared.completion
        self.display_root=coin.SoSeparator();self.scene.addChild(self.display_root)
        self.shared.resources.add(self.remove_display)
        self.saved_visibility={};self.snapshot_visibility()
        self.shared.resources.add(self.restore_visibility)
        self.tabs.currentChanged.connect(self.tab_changed)
        self.surface.toggled.connect(self.changed);self.solid.toggled.connect(self.changed);self.tolerance.valueChanged.connect(self.changed)
        self.names.changed.connect(self.action_state)
        Gui.Selection.addObserver(self);App.addDocumentObserver(self);editing.add_context_observer(self.context_changed)
        self.shared.resources.add(lambda:Gui.Selection.removeObserver(self));self.shared.resources.add(lambda:App.removeDocumentObserver(self))
        self.shared.resources.add(lambda:editing.remove_context_observer(self.context_changed))
        self.pick_nodes=[]
        self.pick_callback=self.view.addEventCallbackPivy(coin.SoMouseButtonEvent.getClassTypeId(),self.pick_surface)
        self.shared.resources.add(lambda:self.view.removeEventCallbackPivy(coin.SoMouseButtonEvent.getClassTypeId(),self.pick_callback))
        panel.begin_feature_task(self)
        self.ready=True;self.refresh_lists();self.tabs.setCurrentIndex(1)
        if groups.is_group(feature):
            for i,g in enumerate(self.groups):
                if g.obj==feature:self.tree.setCurrentItem(self.tree.topLevelItem(i));self.tree.topLevelItem(i).setExpanded(True)
        if self.feature:
            self.solid.setChecked(self.feature.MakeSolid);self.surface.setChecked(not self.feature.MakeSolid)
            self.solid.setEnabled(False);self.surface.setEnabled(False);self.tolerance.setValue(self.feature.JoiningTolerance.Value)
            restore_units({'JoiningTolerance':self.tolerance},self.feature.QuantityPresentationUnits)
            for i,g in enumerate(self.groups):
                if g.obj==self.feature.SurfaceGroup:self.process.topLevelItem(i).setCheckState(0,QtCore.Qt.Checked)
            self.tabs.setCurrentIndex(2)
        self.changed()

    def buttons(self,layout,entries):
        row=QtWidgets.QHBoxLayout();layout.addLayout(row)
        for title,callback in entries:
            button=QtWidgets.QPushButton(title);button.clicked.connect(lambda checked=False,fn=callback:self.run(fn));row.addWidget(button)

    def run(self,callback):
        if self.working or self.shared.controller.busy:return
        try:self.check();callback()
        except Exception as exc:self.shared.errors.present((Issue(str(exc)),))

    def source_tree(self):
        def add(parent,obj,seen):
            row=QtWidgets.QTreeWidgetItem(parent,[obj.Label,obj.TypeId])
            target=obj.LinkedObject if obj.TypeId=='App::Link' else obj
            if target in seen:return
            for child in getattr(target,'Group',()):
                if not groups.is_group(child) and not groups.is_result(child):add(row,child,seen|{target})
        add(self.structure,self.owner,set());self.structure.expandToDepth(1)

    def snapshot_visibility(self):
        self.saved_visibility={o:bool(o.Visibility) for o in self.owner.Group if hasattr(o,'Visibility')}

    def restore_visibility(self):
        for obj,visible in self.saved_visibility.items():
            try:
                if obj.Document:feature_visibility.temporary_visibility(obj,visible)
            except (RuntimeError,ReferenceError):pass

    def remove_display(self):
        if self.scene.findChild(self.display_root)>=0:self.scene.removeChild(self.display_root)

    def remember_expansion(self,item,expanded):
        data=item.data(0,ROLE)
        if data and data[1] is None:
            if expanded:self.expanded.add(data[0])
            else:self.expanded.discard(data[0])

    def refresh_lists(self):
        current=self.tree.currentItem();data=current.data(0,ROLE) if current else (0,None)
        checked={self.process.topLevelItem(i).data(0,ROLE) for i in range(self.process.topLevelItemCount())
                 if self.process.topLevelItem(i).checkState(0)==QtCore.Qt.Checked}
        with QtCore.QSignalBlocker(self.tree),QtCore.QSignalBlocker(self.process):
            self.tree.clear();self.process.clear();self.destination.clear()
            for i,g in enumerate(self.groups):
                status='Confirmed' if g.confirmed else 'Needs membership review'
                count=groups.surface_count(g);solids=len(g.refs)-count
                item=QtWidgets.QTreeWidgetItem(self.tree,[f'{g.name} · {solids} solids · {count} surfaces',status]);item.setData(0,ROLE,(i,None))
                item.setCheckState(0,QtCore.Qt.Checked if g.visible else QtCore.Qt.Unchecked)
                for j,(obj,sub) in enumerate(g.refs):
                    child=QtWidgets.QTreeWidgetItem(item,[(obj.Label if obj else 'Missing source')+' · '+sub,'Solid' if groups.solid((obj,sub)) else 'Surface'])
                    child.setData(0,ROLE,(i,j))
                    child.setCheckState(0,QtCore.Qt.Unchecked if obj and groups.key((obj,sub)) in g.hidden else QtCore.Qt.Checked)
                item.setExpanded(i in self.expanded)
                result=QtWidgets.QTreeWidgetItem(self.process,[g.name,f'{count} surfaces · {solids} solids skipped · '+status if count else f'{solids} solids skipped · no sewing']);result.setData(0,ROLE,i)
                if count:result.setCheckState(0,QtCore.Qt.Checked if i in checked else QtCore.Qt.Unchecked)
                else:result.setFlags(result.flags() & ~QtCore.Qt.ItemIsEnabled & ~QtCore.Qt.ItemIsUserCheckable)
                self.destination.addItem(g.name,i)
            if self.groups:self.tree.setCurrentItem(self.tree.topLevelItem(min(data[0],len(self.groups)-1)))
        self.continue_button.setEnabled(any(groups.surface_count(g) for g in self.groups))
        self.sync_names();self.draw_groups()

    def sync_names(self):
        selected=self.selected_results();defaults=result_names.defaults(self.owner,['Sew']*len(selected))
        self.names.sync([(str(i),self.groups[i].name,self.feature.Label if self.feature else name) for i,name in zip(selected,defaults)])

    def selected_results(self):
        return [i for i in range(self.process.topLevelItemCount()) if groups.surface_count(self.groups[i]) and self.process.topLevelItem(i).checkState(0)==QtCore.Qt.Checked]

    def selected_group(self):
        item=self.tree.currentItem()
        if item is None:raise ValueError('Select a group first.')
        return item.data(0,ROLE)[0]

    def selected_refs(self):
        values=[]
        for item in self.tree.selectedItems():
            i,j=item.data(0,ROLE)
            values.extend(self.groups[i].refs if j is None else [self.groups[i].refs[j]])
        return list({groups.key(ref):ref for ref in values if ref[0] is not None}.values())

    def item_changed(self,item,column):
        if not self.ready:return
        i,j=item.data(0,ROLE)
        g=self.groups[i];visible=item.checkState(0)==QtCore.Qt.Checked
        if j is None:g.visible=visible
        elif g.refs[j][0]:
            key=groups.key(g.refs[j])
            if visible:g.hidden.discard(key)
            else:g.hidden.add(key)
        self.dirty=True;self.draw_groups();self.action_state()

    def selected(self):
        if not self.ready:return
        try:self.shared.backend.show_inputs(self.selected_refs())
        except Exception as exc:self.status.setError(str(exc))

    def draw_groups(self):
        if not self.ready or self.closed:return
        self.restore_visibility();self.display_root.removeAllChildren();self.pick_nodes=[]
        sources={r[0] for g in self.groups for r in g.refs if r[0] is not None}
        for obj in sources|{g.obj for g in self.groups if g.obj}:
            if obj.Document:feature_visibility.temporary_visibility(obj,False)
        if self.isolated is not None or self.isolated_members is not None:
            for obj in self.saved_visibility:
                if hasattr(obj,'Shape') or obj.TypeId=='App::Link':feature_visibility.temporary_visibility(obj,False)
        drawn=set()
        for i,g in enumerate(self.groups):
            if (self.isolated is None and g.visible) or i==self.isolated or self.isolated_members is not None:
                for j,(ref,guard) in enumerate(zip(g.refs,g.guards)):
                    try:
                        key=groups.key(ref)
                        if key in drawn:continue
                        if self.isolated_members is not None:
                            if key not in self.isolated_members:continue
                        elif key in g.hidden:continue
                        if self.tabs.currentIndex()==2 and self.shared.visible.isChecked() and self.shared.display.currentIndex()==1 and i in self.selected_results() and not groups.solid(ref):continue
                        node_key=(key,guard,hash(ref[0].Shape),ref[0].ViewObject.Transparency)
                        node=self.member_nodes.get(node_key)
                        if node is None:
                            node=groups.display_member(self.owner,ref,self.world,guard);self.member_nodes[node_key]=node
                        drawn.add(key)
                        self.pick_nodes.append((node,i,j));self.display_root.addChild(node)
                    except Exception as exc:self.status.setError(str(exc))
        for obj in self.owner.Group:
            if getattr(obj,'GeometryRemainderVersion',0):feature_visibility.temporary_visibility(obj,False)
        if self.isolated is None and self.isolated_members is None:
            for obj in sources:
                for shape in groups.residual(obj.Shape):
                    self.display_root.addChild(branch(shape,self.world,tuple(obj.ViewObject.ShapeColor[:3]),tuple(obj.ViewObject.LineColor[:3])))
        for ref,_ in self.matches:
            try:self.display_root.addChild(branch(groups.source_face(self.owner,ref),self.world,(1,.65,.1),(.5,.3,0),overlay=True))
            except (ValueError,RuntimeError):pass

    def pick_surface(self,callback):
        if self.closed or self.tabs.currentIndex()!=1:return
        event=callback.getEvent()
        if event.getButton()!=coin.SoMouseButtonEvent.BUTTON1 or event.getState()!=coin.SoButtonEvent.DOWN:return
        picked=callback.getPickedPoint()
        if picked is None:return
        path=picked.getPath()
        for node,i,j in self.pick_nodes:
            if path.containsNode(node):
                root=self.tree.topLevelItem(i);root.setExpanded(True)
                root.setSelected(False)
                root.child(j).setSelected(not event.wasShiftDown());self.tree.scrollToItem(root.child(j))
                callback.setHandled();return

    def show_only(self):self.isolated=self.selected_group();self.isolated_members=None;self.matches=[];self.draw_groups()
    def show_selected(self):
        refs=self.selected_refs()
        if not refs:raise ValueError('Select members to isolate.')
        self.isolated=None;self.isolated_members={groups.key(r) for r in refs};self.matches=[];self.draw_groups()
    def set_selected_visible(self,visible):
        for item in self.tree.selectedItems():
            i,j=item.data(0,ROLE);g=self.groups[i]
            if j is None:
                g.visible=visible
                if visible:g.hidden.clear()
            elif g.refs[j][0]:
                key=groups.key(g.refs[j])
                if visible:g.hidden.discard(key);g.visible=True
                else:g.hidden.add(key)
        self.dirty=True;self.restore_filter();self.refresh_lists();self.action_state()
    def restore_filter(self):self.isolated=None;self.isolated_members=None;self.matches=[];self.match_list.clear();self.draw_groups()
    def show_all(self):
        for g in self.groups:g.visible=True;g.hidden.clear()
        self.dirty=True;self.restore_filter();self.refresh_lists();self.action_state()

    def new_group(self):
        name,ok=QtWidgets.QInputDialog.getText(self.form,'New geometry group','Group name')
        if ok and name.strip():self.groups.append(groups.Group(name.strip()));self.modified()

    def rename(self):
        g=self.groups[self.selected_group()];name,ok=QtWidgets.QInputDialog.getText(self.form,'Rename group','Name',text=g.name)
        if ok and name.strip():g.name=name.strip();self.modified()

    def confirm(self):
        for i in {item.data(0,ROLE)[0] for item in self.tree.selectedItems()}:
            g=self.groups[i]
            for ref in g.refs:groups.source_face(self.owner,ref)
            g.guards=[groups.member_fingerprint(r) for r in g.refs]
            g.confirmed=True
        self.modified()

    def transfer(self,copy):
        target=self.destination.currentData()
        if target is None:raise ValueError('Create a destination group first.')
        selected={}
        for item in self.tree.selectedItems():
            i,j=item.data(0,ROLE)
            selected.setdefault(i,set()).update(range(len(self.groups[i].refs)) if j is None else [j])
        if target in selected:raise ValueError('Destination cannot also be an origin.')
        for i,indexes in selected.items():groups.transfer(self.groups,self.groups[i],self.groups[target],indexes,copy=copy)
        self.modified()

    def split(self):
        selected=self.selected_refs()
        if not selected:raise ValueError('Select the members for a new group.')
        before=len(self.groups);self.new_group()
        if len(self.groups)==before:return
        self.destination.setCurrentIndex(len(self.groups)-1)
        # New-group refresh changes selection; preserve the explicit face identities.
        destination=self.groups[-1]
        for origin in self.groups[:-1]:
            indexes=[i for i,r in enumerate(origin.refs) if groups.key(r) in {groups.key(s) for s in selected}]
            if indexes:groups.transfer(self.groups,origin,destination,indexes)
        self.modified()

    def merge(self):
        indexes=sorted({item.data(0,ROLE)[0] for item in self.tree.selectedItems()})
        if len(indexes)<2:raise ValueError('Select at least two groups. Membership moves into the first selected group.')
        target=self.groups[indexes[0]]
        for i in indexes[1:]:
            if self.groups[i].refs:groups.transfer(self.groups,self.groups[i],target,range(len(self.groups[i].refs)))
        self.modified()

    def progress(self):
        dialog=QtWidgets.QProgressDialog('Comparing surface boundaries…','Cancel',0,100,self.form)
        dialog.setWindowModality(QtCore.Qt.WindowModal);dialog.setMinimumDuration(250)
        def update(i,total):
            dialog.setValue(int(100*i/max(total,1)));QtWidgets.QApplication.processEvents()
            if dialog.wasCanceled():raise ValueError('Search canceled; group membership is unchanged.')
        return dialog,update

    def find_groups(self):
        index=self.selected_group();source=self.groups[index]
        if not source.refs:raise ValueError('The selected group is empty.')
        dialog,progress=self.progress();self.working=True
        try:found=groups.suggest(self.owner,source,self.distance.value(),progress)
        finally:dialog.close();self.working=False
        source.refs=[];source.guards=[];source.confirmed=False
        existing={g.name for g in self.groups}
        for g in found:
            name=g.name;n=2
            while name in existing:name=f'{g.name} ({n})';n+=1
            g.name=name;existing.add(name)
        self.groups.extend(found);self.modified()

    def show_adjacent(self):
        selected=self.selected_refs();candidates=list({groups.key(r):r for g in self.groups for r in g.refs if r[0]}.values())
        dialog,progress=self.progress();self.working=True
        try:matches=groups.adjacent(self.owner,selected,candidates,self.distance.value(),progress)
        finally:dialog.close();self.working=False
        self.matches=matches;self.isolated=self.selected_group();self.isolated_members=None;self.match_list.clear()
        for ref,distance in matches:self.match_list.addItem(f'{ref[0].Label} · {ref[1]} · {distance:g} mm')
        self.draw_groups();self.status.setText(f'{len(matches)} adjacent members. Membership is unchanged.')

    def match_selected(self,item):
        index=self.match_list.row(item)
        if 0<=index<len(self.matches):
            wanted=groups.key(self.matches[index][0]);self.tree.clearSelection()
            for i,g in enumerate(self.groups):
                for j,ref in enumerate(g.refs):
                    if groups.key(ref)==wanted:
                        root=self.tree.topLevelItem(i);root.setExpanded(True);root.child(j).setSelected(True);self.tree.scrollToItem(root.child(j))

    def addSelection(self,doc,name,sub,point=None):
        if not self.ready or self.closed or self.internal_selection:return
        for i,g in enumerate(self.groups):
            for j,(obj,face) in enumerate(g.refs):
                if obj and obj.Document.Name==doc and obj.Name==name and (not sub or face==sub):
                    item=self.tree.topLevelItem(i);item.setExpanded(True);item.setSelected(False);child=item.child(j)
                    from .selection_list import removing
                    child.setSelected(not removing())
    def clearSelection(self,*args):pass
    def removeSelection(self,*args):pass
    def input_shape(self,ref):return groups.source_face(self.owner,ref)
    def draw_guides(self,node):
        if self.open_boundaries:
            node.addChild(branch(Part.makeCompound(self.open_boundaries),self.world,(1,.2,.1),(1,.2,.1),edges_only=True,overlay=True))
    def create_handles(self):return ()
    def active_dimension_keys(self):return {'JoiningTolerance'} if self.tabs.currentIndex()==2 else {'EdgeDistance'}

    def modified(self):self.dirty=True;self.epoch+=1;self.restore_filter();self.refresh_lists();self.changed()
    def changed(self,*args):
        if not self.ready:return
        self.sync_names();self.epoch+=1;self.shared.schedule();self.action_state()
    def tab_changed(self,*args):
        if not self.ready:return
        if self.tabs.currentIndex()==2 and self.dirty:
            self.tabs.setCurrentIndex(1);self.status.setError('Apply grouping changes before sewing.');return
        self.preview_section.setVisible(self.tabs.currentIndex()==2);self.changed()
    def continue_sewing(self):
        if self.dirty and not self.shared.controller.apply():return
        self.tabs.setCurrentIndex(2)

    def evaluate_preview(self):
        self.open_boundaries=[];shapes=[];errors=[]
        for index in self.selected_results():
            g=self.groups[index]
            try:
                shell=groups.sew(groups.faces(self.owner,g),self.tolerance.value(),False)
                edges=[]
                for edge in shell.Edges:
                    parents=shell.ancestorsOfType(edge,Part.Face)
                    if len(parents)==1 and not edge.isSeam(parents[0]):edges.append(edge)
                # Seam edges on periodic faces are not free boundaries.
                if not shell.isClosed():self.open_boundaries.extend(edges)
                description='Closed shell' if shell.isClosed() else f'{len(edges)} open edges'
                with QtCore.QSignalBlocker(self.process):self.process.topLevelItem(index).setText(1,description)
                shapes.append(groups.sew(groups.faces(self.owner,g),self.tolerance.value(),True) if self.solid.isChecked() else shell)
            except Exception as exc:
                errors.append(f'{g.name}: {exc}')
                with QtCore.QSignalBlocker(self.process):self.process.topLevelItem(index).setText(1,str(exc))
        if errors:raise ValueError('\n'.join(errors))
        if not shapes:raise ValueError('Choose groups to sew.')
        shape=Part.makeCompound(shapes);return GeometryPreview(result=shape,overlay=shape)
    def render(self,*,automatic=None,force=False):
        if not self.ready or self.closed or self.shared.controller.busy:return
        try:
            self.check()
            if self.tabs.currentIndex()!=2:
                self.shared.backend.clear_geometry();self.valid=True;self.draw_groups();self.action_state();return
            if not any(groups.surface_count(g) for g in self.groups):
                self.shared.backend.clear_geometry();self.valid=True;self.draw_groups()
                self.status.setText('Existing solids need no sewing. Return to Groups to organize them, or Done to finish.')
                self.action_state();return
            self.shared.preview.update(key=(self.epoch,tuple(self.selected_results()),self.tolerance.value(),self.solid.isChecked()),evaluate=self.evaluate_preview,
                inputs=[],mode=self.shared.mode(),operation=Operation.NEW,
                automatic=self.shared.automatic.isChecked() if automatic is None else automatic,refresh=force)
            self.draw_groups()
            self.valid=bool(self.shared.preview.geometry and self.shared.preview.geometry.result)
            if self.shared.preview.error and self.shared.visible.isChecked():self.draw_guides(self.shared.backend.geometry)
            issues=list(self.shared.issues())
            if self.shared.preview.error:issues.append(Issue(str(self.shared.preview.error),'Groups to process'))
            self.shared.errors.present(issues)
            if not issues:self.status.setText('Preview needs update.' if self.shared.preview.pending else 'Selected groups are ready.' if self.valid else 'Select groups to sew.')
            self.action_state()
        except Exception as exc:self.valid=False;self.shared.errors.present((Issue(str(exc)),));self.action_state()
    def check(self):
        if self.closed or Gui.activeDocument() is None or Gui.activeDocument().activeView()!=self.view:raise ValueError('Return to the view where this task was opened.')
        owner,path=modeling._context(self.doc)
        if modeling._routing_context(self.doc,owner,path)!=self.context:raise ValueError('The edited part changed. Reopen surface groups.')
    def context_changed(self):
        if self.closed:return
        try:self.check()
        except Exception:self.reject()
    def slotDeletedDocument(self,doc):
        if doc in (self.doc,self.owner.Document):self.document_closing=True;self.reject()
    def slotDeletedObject(self,obj):
        if self.ready and not self.closed:self.epoch+=1;self.shared.schedule()
    def slotChangedObject(self,obj,prop):
        if self.ready and not self.closed and not self.shared.controller.busy and prop in ('Shape','Placement'):
            self.epoch+=1;self.shared.schedule()
    def has_pending(self):return self.dirty if self.tabs.currentIndex()!=2 else bool(self.selected_results())
    def action_state(self):
        if not self.ready or self.closed:return
        self.completion.set_state(valid=not self.shared.issues(),pending=self.has_pending(),busy=self.shared.controller.busy or self.working)
    def flush(self):self.shared.flush()
    def validate(self):
        issues=list(self.shared.issues())
        try:
            if self.tabs.currentIndex()!=2:
                for g in self.groups:groups.members(self.owner,g)
            if self.tabs.currentIndex()==2:
                if self.dirty:raise ValueError('Apply grouping changes in tier 2 first.')
                for i in self.selected_results():
                    g=self.groups[i]
                    if not g.confirmed:raise ValueError(f'Confirm membership for {g.name} in tier 2.')
                    groups.sew(groups.faces(self.owner,g),self.tolerance.value(),self.solid.isChecked())
                self.names.values()
        except Exception as exc:issues.append(Issue(str(exc)))
        return tuple(issues)
    @feature_visibility.committing
    def commit(self):
        self.restore_visibility()
        if self.tabs.currentIndex()==2:
            indexes=self.selected_results();selected=[self.groups[i] for i in indexes]
            self.results=groups.create_results(self.owner,selected,self.tolerance.value(),self.solid.isChecked(),units({'JoiningTolerance':self.tolerance}),self.feature,self.names.values())
            # Labels are assigned within the result transaction by the backend.
        else:groups.save(self.owner,self.groups)
        # Shared transaction handling retains accepted visibility in its saved
        # state, then reapplies draft presentation. End it before capturing the
        # accepted baseline for the next draft.
        feature_visibility.end(self);self.snapshot_visibility()
        feature_visibility.begin(self,saved=self.saved_visibility);return True
    def reset_after_apply(self):
        self.dirty=False;self.after_apply=True;self.feature=None
        self.names.drafts.clear()
        self.surface.setEnabled(True);self.solid.setEnabled(True)
        with QtCore.QSignalBlocker(self.process):
            for i in range(self.process.topLevelItemCount()):self.process.topLevelItem(i).setCheckState(0,QtCore.Qt.Unchecked)
        self.shared.preview.invalidate();self.shared.backend.clear_geometry();self.shared.backend.show_inputs([])
        feature_visibility.end(self);self.restore_visibility();feature_visibility.begin(self,saved=self.saved_visibility)
        self.refresh_lists();self.action_state()
    def discard_pending(self):
        if self.working:raise ValueError('Cancel the boundary search before closing the task.')
    def close(self):
        global _active
        if self.closed:return
        self.closed=True;self.shared.close();Gui.Control.closeDialog();panel.end_feature_task(self);_active=None
    def getStandardButtons(self):return 0
    def apply(self):return self.shared.controller.apply()
    def accept(self):return self.shared.controller.done()
    def reject(self):return False if self.working else self.shared.controller.cancel()


def show(feature=None):
    global _active
    if Gui.Control.activeDialog():raise ValueError('Finish the current task first.')
    _active=Task(feature);Gui.Control.showDialog(_active);return _active


class Command:
    def GetResources(self):return dict(MenuText='Geometry groups',ToolTip='Organize imported solids and surfaces; sew only loose surfaces',Pixmap='Part_Compound')
    def IsActive(self):
        if not Gui.activeDocument() or Gui.Control.activeDialog():return False
        try:modeling._context(Gui.activeDocument().Document);return True
        except (ValueError,RuntimeError):return False
    def Activated(self):
        try:show()
        except Exception as exc:
            from .thicken_task import show_error
            show_error('Surface groups',str(exc))


def install():Gui.addCommand('FreeCADPlus_SurfaceGroups',Command())
