"""Guide-curve presentation prototype. No document or geometry writes."""
from PySide6 import QtCore, QtWidgets, QtGui
from freecad_plus.plane_task import Section
from freecad_plus.selection_list import SelectionList
from freecad_plus.task_status import TaskStatus

class Preview:
    proposed = True
    def __init__(self, task, guide_records):
        self.task=task
        self.seed=[dict(r,hits=list(r['hits'])) for r in guide_records]
        self.records=[dict(r,hits=list(r['hits'])) for r in guide_records]
        self.section=Section('Guide curves · optional')
        form=task.form.layout()
        form.insertWidget(form.indexOf(task.curve_section)+1,self.section)
        layout=self.section.layout
        hint=QtWidgets.QLabel('Click this list, then select guide curves. Each guide must meet every selected profile contour.')
        hint.setWordWrap(True);layout.addWidget(hint)
        self.guides=SelectionList();self.guides.setObjectName('LoftGuidesPreview')
        layout.addWidget(self.guides)
        row=QtWidgets.QHBoxLayout();layout.addLayout(row)
        self.remove=QtWidgets.QPushButton('Remove');self.clear=QtWidgets.QPushButton('Clear')
        self.remove.clicked.connect(self.remove_current);self.clear.clicked.connect(self.clear_all)
        row.addWidget(self.remove);row.addWidget(self.clear)
        self.detail=QtWidgets.QLabel();self.detail.setWordWrap(True);layout.addWidget(self.detail)
        self.status=TaskStatus();layout.addWidget(self.status)
        self.guides.currentRowChanged.connect(self.selected)
        self.delete_shortcut=QtGui.QShortcut(QtGui.QKeySequence.Delete,self.guides)
        self.delete_shortcut.setContext(QtCore.Qt.WidgetWithChildrenShortcut)
        self.delete_shortcut.activated.connect(self.remove_current)
        self.refresh()
    def refresh(self):
        current=max(0,min(self.guides.currentRow(),len(self.records)-1))
        with QtCore.QSignalBlocker(self.guides):
            self.guides.clear()
            for record in self.records:
                hits=sum(record['hits'])
                item=QtWidgets.QListWidgetItem(f"{record['name']}  ·  {hits}/3 profiles")
                item.setToolTip(record['source']);self.guides.addItem(item)
        self.guides.setCurrentRow(current if self.records else -1)
        self.selected(self.guides.currentRow())
        self.remove.setEnabled(bool(self.records));self.clear.setEnabled(bool(self.records))
        if not self.records:
            self.status.setText('No guides selected. Use the existing profile-only Loft.')
            allowed=True
        elif any(r.get('disconnected') for r in self.records):
            self.status.setError('Rear rail contains disconnected curves. Select one connected, non-branching chain.')
            allowed=False
        elif any(not all(r['hits']) for r in self.records):
            self.status.setError('Rear rail misses Profile 2: Waist profile. Edit the guide or select a curve that meets this contour.')
            allowed=False
        elif len(self.records)<2:
            self.status.setError('Add a second guide, or clear guides to use a profile-only Loft.')
            allowed=False
        else:
            self.status.setText(f'{len(self.records)} guides meet all 3 profiles. Ready to preview.')
            allowed=True
        self.task.completion.done.setEnabled(allowed);self.task.completion.apply.setEnabled(allowed)
        self.task.status.setText('' if allowed else 'Resolve the guide-curve selection above.')
        self.task.form.adjustSize()
    def selected(self,index):
        if index<0 or index>=len(self.records):
            self.detail.setText('Select two or more guides for a guided Loft.');return
        r=self.records[index]
        checks=['Meets' if hit else 'Missing' for hit in r['hits']]
        self.detail.setText(r['source']+'\n'+'   ·   '.join(f'{name}: {hit}' for name,hit in zip(('Base','Waist','Top'),checks)))
    def remove_current(self):
        row=self.guides.currentRow()
        if row>=0:self.records.pop(row);self.refresh()
    def clear_all(self):
        self.records=[];self.refresh()
    def set_case(self,case):
        self.records=[dict(r,hits=list(r['hits'])) for r in self.seed]
        if case=='missing-intersection':self.records[1]['hits'][1]=False
        elif case=='no-guides':self.records=[]
        elif case=='one-guide':self.records=self.records[:1]
        elif case=='disconnected-guide':self.records[1]['disconnected']=True
        self.refresh()
        if len(self.records)>1:self.guides.setCurrentRow(1)
    def verify(self):
        checks=[]
        self.set_case('valid');assert self.task.completion.done.isEnabled();checks.append('valid fixture enables completion')
        self.guides.setCurrentRow(1);assert 'Edge2' in self.detail.text();checks.append('selected guide details')
        self.set_case('missing-intersection');assert self.status.error and not self.task.completion.done.isEnabled();checks.append('missing profile blocks completion')
        assert len(self.records)==len(self.seed);checks.append('failure retains guides')
        self.set_case('one-guide');assert not self.task.completion.apply.isEnabled();checks.append('one-guide bounded scope')
        self.clear_all();assert self.task.completion.done.isEnabled() and not self.status.error;checks.append('clear restores ordinary Loft')
        self.set_case('disconnected-guide');assert self.status.error;checks.append('disconnected chain feedback')
        self.set_case('valid');self.guides.setCurrentRow(1);self.remove_current();assert len(self.records)==len(self.seed)-1;checks.append('remove selected guide')
        self.set_case('valid');checks.append('valid recovery')
        return checks
