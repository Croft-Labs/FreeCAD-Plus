# SPDX-License-Identifier: LGPL-2.1-or-later
"""Ordered source/curve collectors for Loft; shared panel owns preview and commits."""
import json
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore, QtWidgets
from . import document, loft, loft_profiles, modeling, planes, task_selection
from .selection_list import SelectionList, reference_key, removing
from .history_operations import selection_label
from .task_panel import Issue


class LoftProfiles:
    def __init__(self, *args, **kwargs):
        self.profile_rows=[];self._synced_refs=();self._legacy_profiles=False;self._refreshing_profiles=False
        super().__init__(*args, **kwargs)

    def install_profile_collector(self):
        old=self.profiles;old.removeEventFilter(self)
        for index in reversed(range(self.profile.layout.count())):
            item=self.profile.layout.itemAt(index);row=item.layout()
            if item.widget() is old:
                self.profile.layout.takeAt(index);old.deleteLater()
            elif row and row.count() and all(isinstance(row.itemAt(i).widget(),QtWidgets.QPushButton) for i in range(row.count())):
                self.profile.layout.takeAt(index)
                while row.count():row.takeAt(0).widget().deleteLater()
        self.sections.pop('Profile',None);self.sections['Profiles']=self.profile
        self.profile.header.setText('Profiles');self.profile_hint.hide()
        hint=QtWidgets.QLabel('Select profiles in loft order. Drag rows or use Up / Down.');hint.setWordWrap(True)
        self.profile.layout.addWidget(hint)
        self.profiles=SelectionList();self.profiles.setObjectName('LoftProfiles')
        self.profiles.setDragDropMode(QtWidgets.QAbstractItemView.InternalMove)
        self.profile.layout.addWidget(self.profiles)
        row=QtWidgets.QHBoxLayout();self.profile.layout.addLayout(row)
        self.profile_buttons={}
        for title,callback in (('Add profile',self.add_profile),('Remove',self.remove_profile),
                               ('Up',lambda:self.move_section(-1)),('Down',lambda:self.move_section(1))):
            button=QtWidgets.QPushButton(title);button.clicked.connect(callback);row.addWidget(button);self.profile_buttons[title]=button
        self.profile_minimum=QtWidgets.QLabel('At least two profiles are required.');self.profile.layout.addWidget(self.profile_minimum)
        layout=self.form.layout();self.curve_section=self.section(layout,'Profile curves')
        layout.removeWidget(self.curve_section);layout.insertWidget(layout.indexOf(self.profile)+1,self.curve_section)
        self.curve_hint=QtWidgets.QLabel();self.curve_hint.setWordWrap(True);self.curve_section.layout.addWidget(self.curve_hint)
        self.curves=SelectionList();self.curves.setObjectName('LoftProfileCurves');self.curve_section.layout.addWidget(self.curves)
        row=QtWidgets.QHBoxLayout();self.curve_section.layout.addLayout(row)
        for title,callback in (('Select all',lambda:self.select_curves(True)),('Clear',lambda:self.select_curves(False))):
            button=QtWidgets.QPushButton(title);button.clicked.connect(callback);row.addWidget(button)
        self.curve_count=QtWidgets.QLabel();self.curve_section.layout.addWidget(self.curve_count)
        for field in (self.profiles,self.curves):field.installEventFilter(self);field.viewport().installEventFilter(self)
        self.profiles.currentRowChanged.connect(self.profile_selected)
        self.profiles.model().rowsMoved.connect(self.sections_moved)
        self.curves.itemChanged.connect(self.curve_changed)

    def initial_selection(self, which):
        self.entry_error=''
        raw=[(entry.Object,sub) for entry in Gui.Selection.getSelectionEx('*',0) for sub in entry.SubElementNames or ('',)]
        for candidate in raw:
            try:
                ref=planes.canonical(self.owner,[candidate])[0];obj,sub=ref
                if not sub and hasattr(obj,'Shape') and obj.Shape.Solids and not obj.isDerivedFrom('Sketcher::SketchObject'):
                    target=obj.Tip if obj.TypeId=='PartDesign::Body' else obj
                    modeling._target_body(self.owner,target)
                    if self.links.get('target',(target,''))[0]!=target:raise ValueError('Select one target solid.')
                    self.links['target']=(target,'')
                else:
                    ref=loft.profile_reference(ref);loft_profiles.available(self.owner,ref)
                    if ref not in self.refs:self.refs.append(ref)
            except Exception as error:self.entry_error=str(error)
        self.modes['Subtract' if which=='SubtractiveLoft' else 'Add' if which=='AdditiveLoft' else 'New Solid'].setChecked(True)
        self.adopt_profiles(self.refs)

    def load_feature(self, feature):
        super().load_feature(feature)
        groups=loft_profiles.groups(self.refs,self.links,loft.settings(feature)['profile_sizes'])
        self.adopt_profiles(self.refs,groups,legacy=groups is None)

    def adopt_profiles(self, refs, groups=None, legacy=False):
        self.profile_rows=[];self._legacy_profiles=legacy
        for i,ref in enumerate(refs):
            try:curves=list(groups[i]) if groups is not None else loft_profiles.available(self.owner,ref)
            except (ValueError,RuntimeError):curves=[]
            self.profile_rows.append(dict(source=ref,curves=curves))
        while len(self.profile_rows)<2:self.profile_rows.append(dict(source=None,curves=[]))
        self.sync_profiles()

    def sync_profiles(self):
        self.refs=[row['source'] for row in self.profile_rows if row['source'] is not None]
        self._synced_refs=tuple(self.refs)
        self.links={key:ref for key,ref in self.links.items() if not key.startswith(loft_profiles.CURVE_KEY)}
        if not self._legacy_profiles:
            curves=[ref for row in self.profile_rows if row['source'] for ref in row['curves']]
            self.links.update({loft_profiles.CURVE_KEY+str(i):ref for i,ref in enumerate(curves)})

    def settings(self):
        values=super().settings()
        values['profile_sizes']='' if self._legacy_profiles else json.dumps([len(row['curves']) for row in self.profile_rows if row['source']])
        return values

    def refresh_fields(self):
        if self.closed:return
        if tuple(self.refs)!=self._synced_refs or not self.profile_rows:self.adopt_profiles(self.refs)
        if self._refreshing_profiles:return
        self._refreshing_profiles=True
        try:
            for key,picker in self.pickers.items():picker.collector.replace(self.picker_references(key));picker.refresh()
            index=max(0,min(self.profiles.currentRow(),len(self.profile_rows)-1))
            with QtCore.QSignalBlocker(self.profiles):
                self.profiles.clear()
                for i,row in enumerate(self.profile_rows):
                    source=row['source'];element=Part.splitSubname(source[1])[2] if source else ''
                    label=selection_label(source[0],self.owner)+(' · '+element if element else '') if source else 'Select a profile…'
                    item=QtWidgets.QListWidgetItem(f'{i+1}. {label}');item.setData(QtCore.Qt.UserRole,i);self.profiles.addItem(item)
                self.profiles.setCurrentRow(index)
            self.profile_selected(index)
        finally:self._refreshing_profiles=False

    def profile_selected(self,index):
        if self.closed:return
        if index<0 or index>=len(self.profile_rows):return
        row=self.profile_rows[index];source=row['source'];self.pick='profile'
        self.profile_buttons['Remove'].setEnabled(len(self.profile_rows)>2)
        self.profile_buttons['Up'].setEnabled(index>0);self.profile_buttons['Down'].setEnabled(index+1<len(self.profile_rows))
        self.curve_hint.setText((f'Profile {index+1}: {selection_label(source[0],self.owner)}. ' if source else 'Choose a source for this profile. ')+
                               'Select connected curves; Solid requires a closed contour. Shift-click to remove.')
        try:available=loft_profiles.available(self.owner,source) if source else []
        except (ValueError,RuntimeError):available=[]
        keys={reference_key(ref) for ref in row['curves']}
        # Keep missing references visible instead of silently discarding a broken recipe.
        available_keys={reference_key(ref) for ref in available}
        missing=[ref for ref in row['curves'] if reference_key(ref) not in available_keys]
        with QtCore.QSignalBlocker(self.curves):
            self.curves.clear()
            for ref in available+missing:
                item=QtWidgets.QListWidgetItem(Part.splitSubname(ref[1])[2]+(' · missing' if ref in missing else ''))
                item.setData(QtCore.Qt.UserRole,ref);item.setFlags(item.flags()|QtCore.Qt.ItemIsUserCheckable)
                item.setCheckState(QtCore.Qt.Checked if reference_key(ref) in keys else QtCore.Qt.Unchecked);self.curves.addItem(item)
        self.curve_count.setText(f'{len(row["curves"])} of {len(available)} curves selected')

    def curve_changed(self,item):
        index=self.profiles.currentRow()
        if self._refreshing_profiles or index<0:return
        self._legacy_profiles=False
        self.profile_rows[index]['curves']=[self.curves.item(i).data(QtCore.Qt.UserRole) for i in range(self.curves.count())
                                           if self.curves.item(i).checkState()==QtCore.Qt.Checked]
        self.sync_profiles();self.curve_count.setText(f'{len(self.profile_rows[index]["curves"])} of {self.curves.count()} curves selected')
        self.pick='curves';self.changed()

    def select_curves(self,selected):
        with QtCore.QSignalBlocker(self.curves):
            for i in range(self.curves.count()):self.curves.item(i).setCheckState(QtCore.Qt.Checked if selected else QtCore.Qt.Unchecked)
        self.curve_changed(None)

    def add_profile(self):
        choices=[]
        for obj in self.source_doc.Objects:
            try:
                ref=loft.profile_reference(planes.canonical(self.owner,[(obj,'')])[0])
                document.require_predecessors(self.owner,self.feature,[ref])
                loft_profiles.available(self.owner,ref)
                choices.append(ref)
            except (ValueError,RuntimeError,AttributeError):continue
        if not choices:
            self.pick='profile';self.profiles.setFocus()
            self.errors.present((Issue('Select a sketch, profile face or curves in the viewport or History.','Profiles'),));return
        labels=[f'{selection_label(ref[0],self.owner)} ({ref[0].Name})' for ref in choices]
        label,ok=QtWidgets.QInputDialog.getItem(self.form,'Add profile','Profile source',labels,0,False)
        if ok:self.append_profile(choices[labels.index(label)],allow_repeat=True)

    def append_profile(self,ref,allow_repeat=False):
        if not self.require_target():return
        document.require_predecessors(self.owner,self.feature,[ref])
        curves=loft_profiles.available(self.owner,ref)
        if not allow_repeat:
            existing=next((i for i,row in enumerate(self.profile_rows) if row['source'] and reference_key(row['source'])==reference_key(ref)),None)
            if existing is not None:self.profiles.setCurrentRow(existing);return
        index=next((i for i,row in enumerate(self.profile_rows) if row['source'] is None),len(self.profile_rows))
        row=dict(source=ref,curves=curves)
        if index==len(self.profile_rows):self.profile_rows.append(row)
        else:self.profile_rows[index]=row
        self.sync_profiles();self.refresh_fields();self.profiles.setCurrentRow(index);self.changed()

    def remove_profile(self):
        if len(self.profile_rows)<=2:
            self.errors.present((Issue('At least two profiles are required.','Profiles'),));return
        index=self.profiles.currentRow()
        if index>=0:
            self.profile_rows.pop(index);self.sync_profiles();self.refresh_fields();self.changed()

    def clear_profile(self):self.select_curves(False)

    def move_section(self,delta):
        index=self.profiles.currentRow();other=index+delta
        if index<0 or not 0<=other<len(self.profile_rows):return
        self.profile_rows[index],self.profile_rows[other]=self.profile_rows[other],self.profile_rows[index]
        self.sync_profiles();self.refresh_fields();self.profiles.setCurrentRow(other);self.changed()

    def sections_moved(self,*args):
        if self._refreshing_profiles:return
        order=[self.profiles.item(i).data(QtCore.Qt.UserRole) for i in range(self.profiles.count())]
        self.profile_rows=[self.profile_rows[i] for i in order]
        self.sync_profiles();QtCore.QTimer.singleShot(0,self,self.refresh_fields);self.changed()

    def focus_changed(self,old,current):
        if self.closed or current is None:return
        if current is self.curves or self.curve_section.isAncestorOf(current):self.pick='curves'
        elif current is self.profiles or self.profile.isAncestorOf(current):self.pick='profile'
        elif any(picker is current or picker.isAncestorOf(current) for picker in self.pickers.values()):super().focus_changed(old,current)

    def eventFilter(self,obj,event):
        if getattr(self,'closed',False):return False
        curves=getattr(self,'curves',None);profiles=getattr(self,'profiles',None)
        if curves is not None and obj in (curves,curves.viewport(),profiles,profiles.viewport()):
            field=curves if obj in (curves,curves.viewport()) else profiles
            if event.type() in (QtCore.QEvent.FocusIn,QtCore.QEvent.MouseButtonPress):self.pick='curves' if field is curves else 'profile'
            if event.type()==QtCore.QEvent.MouseButtonPress and obj is field.viewport():
                item=field.itemAt(event.position().toPoint())
                if item is not None and removing():
                    if field is curves:item.setCheckState(QtCore.Qt.Unchecked)
                    else:profiles.setCurrentItem(item);self.remove_profile()
                    return True
            if event.type() in (QtCore.QEvent.ShortcutOverride,QtCore.QEvent.KeyPress) and event.key()==QtCore.Qt.Key_Delete:
                event.accept()
                if event.type()==QtCore.QEvent.KeyPress:
                    if field is curves and curves.currentItem():curves.currentItem().setCheckState(QtCore.Qt.Unchecked)
                    elif field is profiles:self.remove_profile()
                return True
            return False
        return super().eventFilter(obj,event)

    @task_selection.picked
    def addSelection(self,doc,name,sub,*args):
        if self.closed:return
        if self.pick not in ('profile','curves'):return super().addSelection(doc,name,sub,*args)
        try:
            self.check();ref=planes.canonical(self.owner,[(App.getDocument(doc).getObject(name),sub)])[0]
            if self.pick=='curves':
                row=self.profile_rows[self.profiles.currentRow()]
                if not row['source']:raise ValueError('Choose a source in Profiles first.')
                source=row['source'];allowed=loft_profiles.available(self.owner,source)
                if ref[0]!=source[0]:raise ValueError('Select curves from the active profile source.')
                picked=[ref] if Part.splitSubname(ref[1])[2].startswith(('Edge','Vertex')) else loft_profiles.available(self.owner,ref)
                allowed_keys={reference_key(item) for item in allowed}
                if any(reference_key(item) not in allowed_keys for item in picked):raise ValueError('Select curves from the active profile source.')
                keys={reference_key(item) for item in picked}
                with QtCore.QSignalBlocker(self.curves):
                    for i in range(self.curves.count()):
                        item=self.curves.item(i)
                        if reference_key(item.data(QtCore.Qt.UserRole)) in keys:item.setCheckState(QtCore.Qt.Unchecked if removing() else QtCore.Qt.Checked)
                self.curve_changed(None)
            else:
                ref=loft.profile_reference(ref)
                if removing():
                    index=next((i for i,row in enumerate(self.profile_rows) if row['source'] and reference_key(row['source'])==reference_key(ref)),None)
                    if index is not None:self.profiles.setCurrentRow(index);self.remove_profile()
                else:self.append_profile(ref)
        except Exception as error:self.errors.present((Issue(str(error),self.selection_section()),))
        finally:Gui.Selection.removeSelection(doc,name,sub)

    def input_references(self):
        return self.refs if self._legacy_profiles else [ref for row in self.profile_rows for ref in row['curves']]

    def has_inputs(self):return bool(self.refs)

    def profile_issues(self):
        return tuple(Issue(f'Profile {i+1}: select a source.' if not row['source'] else f'Profile {i+1}: select at least one curve.',
                           'Profile curves' if i==self.profiles.currentRow() and row['source'] else 'Profiles')
                     for i,row in enumerate(self.profile_rows) if not row['source'] or (not row['curves'] and not self._legacy_profiles))

    def evaluate_preview(self):
        issues=self.profile_issues()
        if issues:raise ValueError(issues[0].message)
        return super().evaluate_preview()

    def validate(self):return self.profile_issues() or super().validate()

    def action_state(self,*args):
        super().action_state(*args)
        if self.closed:return
        if hasattr(self,'completion') and self.has_pending() and self.profile_issues():
            self.completion.set_state(valid=False,pending=True,busy=self.controller.busy,closed=self.closed)

    def selection_section(self):
        return {'profile':'Profiles','curves':'Profile curves'}.get(self.pick,super().selection_section())

    def geometry_issue(self,error):
        if isinstance(error,loft_profiles.ProfileError):return Issue(str(error),'Profile curves' if error.index==self.profiles.currentRow() else 'Profiles')
        issue=super().geometry_issue(error)
        return Issue(issue.message,'Profiles') if issue.section=='Profile' else issue

    def idle_message(self):return 'Select at least two profiles in loft order.'
