# SPDX-License-Identifier: LGPL-2.1-or-later
"""Read-only projection of the History model for direct child and local picks."""
from PySide6 import QtCore as C, QtWidgets as W
from . import document, history_operations as history, derived_geometry as derived, copy_geometry, panel
from .task_status import TaskStatus

TYPES = ('Solid','Sheet','Sketch','Plane','Curve','Point')


def names(owner):
    from .measurements import is_measurement
    counts, labels = {}, {}
    for obj in document.history(owner.Document,owner):
        if not is_measurement(obj):
            code=history.automatic_name(obj,counts)
            nick=history.nickname(obj,code)
            labels[obj]=(code, nick if nick!=code else '')
    return labels


def describe(owner,obj,labels=None):
    from . import boolean
    source=obj.Tip if obj.TypeId=='PartDesign::Body' else obj
    if source is None: raise ValueError('Missing body tip.')
    if labels is None:labels=names(owner)
    code,nick=labels.get(source,(source.Label,''))
    kind=derived.object_kind(source)
    result=''
    if kind in ('body','surface'):
        main=getattr(source,'ExtrudeSource',None) or boolean.primary(source)
        if main is not None and main!=source and labels:
            code,nick=labels.get(main,(code,nick))
        index=getattr(source,'BooleanIndex',getattr(source,'ExtrudeIndex',getattr(source,'TransformIndex',0)))
        result=f'Body {index+1:02d}'
    return code,nick,result,{'body':'Solid','surface':'Sheet'}.get(kind,kind.title())


def caption(owner,obj):
    return ' / '.join(s for s in describe(owner,obj)[:3] if s)


def choose(task):
    local=task.extract
    faces=task.operation=='Extract'
    if local and task.copy_options.frozen:return
    dialog=W.QDialog(task.form)
    dialog.setWindowTitle('Copy / Extract Bodies' if local else 'Clone from direct children')
    dialog.resize(805,510)
    layout=W.QVBoxLayout(dialog)
    search=W.QLineEdit()
    search.setPlaceholderText('Search component, feature name, nickname or result')
    layout.addWidget(search)
    bar=W.QHBoxLayout()
    layout.addLayout(bar)
    kinds={}
    for kind in (('Face',) if faces else TYPES[:2] if local else TYPES):
        box=W.QCheckBox(kind)
        box.setChecked(True)
        kinds[kind]=box
        bar.addWidget(box)
    bar.addStretch()
    for action in ('All','None'):
        b=W.QPushButton(action)
        b.setAutoDefault(False)
        b.clicked.connect(lambda _,value=action=='All':[box.setChecked(value) for box in kinds.values()])
        bar.addWidget(b)
    tree=W.QTreeWidget()
    tree.setHeaderLabels(['Feature name','Nickname','Result','Type'])
    tree.header().setSectionResizeMode(1,W.QHeaderView.Stretch)
    tree.setColumnWidth(0,245)
    layout.addWidget(tree)
    row=W.QHBoxLayout()
    selected=W.QCheckBox('Show selected only')
    stages=W.QCheckBox('Include History stages')
    count=W.QLabel()
    for w in (selected,stages,count):row.addWidget(w)
    layout.addLayout(row)
    status=TaskStatus()
    layout.addWidget(status)
    buttons=W.QDialogButtonBox(W.QDialogButtonBox.Ok|W.QDialogButtonBox.Cancel)
    layout.addWidget(buttons)
    entries=[]
    groups=[]
    from . import excluded, display
    # An excluded occurrence can point to a local identity placeholder. It
    # retains the dependency but does not have its own editable History.
    owners=[None] if local else [o for o in task.definition.Group if o.TypeId=='App::Link'
            and o.LinkedObject and not excluded.placeholder(o.LinkedObject)
            and display.state(o)[0]!='Excluded']
    for link in owners:
        owner=link.LinkedObject if link else task.definition
        if not owner:continue
        label=owner.Label
        if link:
            same=[o for o in owners if o.LinkedObject==owner]
            label+=' ('+str(same.index(link)+1)+')'
        group=W.QTreeWidgetItem(tree,[label])
        group.setFirstColumnSpanned(True)
        group.setFlags(C.Qt.ItemIsEnabled)
        group.setExpanded(True)
        groups.append(group)
        labels=names(owner)
        def visit(obj,route):
            if obj.TypeId=='App::Link':return
            try:
                body=obj.getParentGeoFeatureGroup()
                is_body=body and body.TypeId=='PartDesign::Body'
                code,nick,result,kind=describe(owner,obj,labels)
                stage=bool(is_body and body.Tip!=obj and kind in TYPES[:2])
                if local:
                    if obj.TypeId=='PartDesign::Body':raise ValueError()
                    copy_geometry.stage(owner,obj)
                    if task.feature and (obj==task.feature or task.feature in obj.OutListRecursive):
                        raise ValueError()
                    refs=[(obj,'Face'+str(i+1)) for i in range(len(obj.Shape.Faces))] if faces else [(obj,'')]
                else:
                    ref=(link,''.join(o.Name+'.' for o in route))
                    derived.whole_source(task.definition,ref)
                    if is_body and obj==body.Tip and ref not in task.refs:raise ValueError()
                    refs=[ref]
                for ref in refs:
                    values=[code,nick,ref[1] if faces else result,'Face' if faces else kind]
                    item=W.QTreeWidgetItem(group,values)
                    item.setData(0,C.Qt.UserRole,(panel.identity(ref[0]),ref[1]))
                    item.setFlags(item.flags()|C.Qt.ItemIsUserCheckable)
                    item.setCheckState(0,C.Qt.Checked if ref in task.refs else C.Qt.Unchecked)
                    entries.append((item,ref,stage,' '.join([label,*values]).casefold()))
            except (ValueError,RuntimeError,ReferenceError):pass
            for child in document.owned_children(obj):visit(child,route+[child])
        for obj in document.owned_children(owner):visit(obj,[obj])
    def update(*args):
        shown=set()
        checked=0
        words=search.text().casefold().split()
        for item,ref,stage,text in entries:
            on=item.checkState(0)==C.Qt.Checked
            checked+=on
            visible=(kinds[item.text(3)].isChecked() and (on or not selected.isChecked())
                     and (not stage or stages.isChecked() or on) and all(w in text for w in words))
            item.setHidden(not visible)
            if visible:shown.add(id(item.parent()))
        for g in groups:g.setHidden(id(g) not in shown)
        count.setText(f'{checked} selected')
    for box in [*kinds.values(),selected,stages]:box.toggled.connect(update)
    search.textChanged.connect(update)
    tree.itemChanged.connect(update)
    update()
    def accept():
        try:
            task.check()
            refs=[ref for item,ref,_,_ in entries if item.checkState(0)==C.Qt.Checked]
            for ref in refs:
                if task.operation=='Copy':copy_geometry.body_value(task.definition,ref,task.feature)
                else:derived.evaluate(task.definition,ref,task.operation,feature=task.feature)
            if task.feature and not local and len(refs)!=1 and task.feature.GeometryKind!='body':
                raise ValueError('Select exactly one source for this feature.')
            task.refs=[r for r in task.refs if r in refs]+[r for r in refs if r not in task.refs]
            dialog.accept()
        except (ValueError,RuntimeError,ReferenceError,TypeError) as e:status.setError(str(e))
    buttons.accepted.connect(accept)
    buttons.rejected.connect(dialog.reject)
    if dialog.exec()==W.QDialog.Accepted:
        task.fields()
        task.refresh()
    dialog.deleteLater()
