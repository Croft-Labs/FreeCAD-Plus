"""Presentation-only Plus 3D Curve proposal. No geometry or feature writes."""
from PySide6 import QtCore, QtWidgets, QtGui
from freecad_plus.task_panel.controls import Section, CompletionButtons, FormulaEditor, GeometryField
from freecad_plus.task_panel.references import ReferenceCollector
from freecad_plus.selection_list import SelectionList
from freecad_plus.task_status import TaskStatus
from freecad_plus.quantity_fields import QuantityNumber
from freecad_plus.result_names import Names

class Preview:
    proposed=True
    def __init__(self,native_form,owner,records):
        self.seed=[dict(r,xyz=list(r['xyz'])) for r in records]
        self.records=[dict(r,xyz=list(r['xyz'])) for r in records]
        self.form=QtWidgets.QWidget();self.form.setWindowTitle('3D Curve')
        self.root=QtWidgets.QVBoxLayout(self.form);self.root.setContentsMargins(6,6,6,6)
        self.root.addWidget(QtWidgets.QLabel('Component: '+owner.Label))
        heading=QtWidgets.QLabel('3D Curve · Through Points');font=heading.font();font.setBold(True);heading.setFont(font);self.root.addWidget(heading)
        self.points_section=Section('Points');self.root.addWidget(self.points_section)
        hint=QtWidgets.QLabel('Pick vertices or points on curves in order. Add coordinates for points in free space.');hint.setWordWrap(True);self.points_section.body.addWidget(hint)
        self.points=SelectionList();self.points.setObjectName('Curve3DPoints');self.points_section.body.addWidget(self.points)
        row=QtWidgets.QGridLayout();self.points_section.body.addLayout(row)
        self.add=QtWidgets.QToolButton();self.add.setText('Add point');self.add.setPopupMode(QtWidgets.QToolButton.InstantPopup)
        menu=QtWidgets.QMenu(self.add)
        for title in ('Linked vertex','Point on curve','Coordinates'):
            action=menu.addAction(title);action.triggered.connect(lambda checked=False,t=title:self.add_point(t))
        self.add.setMenu(menu);row.addWidget(self.add,0,0)
        self.remove=QtWidgets.QPushButton('Remove');self.remove.clicked.connect(self.remove_point);row.addWidget(self.remove,0,1)
        self.up=QtWidgets.QPushButton('Up');self.up.clicked.connect(lambda:self.move(-1));row.addWidget(self.up,1,0)
        self.down=QtWidgets.QPushButton('Down');self.down.clicked.connect(lambda:self.move(1));row.addWidget(self.down,1,1)
        self.clear=QtWidgets.QPushButton('Clear');self.clear.clicked.connect(self.clear_points);row.addWidget(self.clear,0,2)
        self.count=QtWidgets.QLabel();self.points_section.body.addWidget(self.count)
        self.point_section=Section('Selected point');self.root.addWidget(self.point_section)
        self.definition=QtWidgets.QLabel();self.point_section.body.addWidget(self.definition)
        collector=ReferenceCollector(key=str,multiple=False)
        self.reference=GeometryField('Source',collector,describe=str)
        self.point_section.body.addWidget(self.reference)
        self.reference.changed.connect(self.source_cleared)
        self.percent_row=QtWidgets.QWidget();percent_layout=QtWidgets.QVBoxLayout(self.percent_row);percent_layout.setContentsMargins(0,0,0,0)
        percent_layout.addWidget(QtWidgets.QLabel('Position along edge · from its start'))
        self.percent=QtWidgets.QDoubleSpinBox();self.percent.setRange(0,100);self.percent.setDecimals(3);self.percent.setSuffix(' %');self.percent.setValue(50);percent_layout.addWidget(self.percent)
        self.point_section.body.addWidget(self.percent_row)
        self.coords_title=QtWidgets.QLabel('Coordinates · component coordinate system');self.point_section.body.addWidget(self.coords_title)
        self.fields=[];self.editors=[];self.axis_labels=[]
        self.coordinate_summary=QtWidgets.QLabel();self.point_section.body.addWidget(self.coordinate_summary)
        for axis in ('X','Y','Z'):
            axis_label=QtWidgets.QLabel(axis);self.point_section.body.addWidget(axis_label);self.axis_labels.append(axis_label)
            field=QuantityNumber();field.setRange(-1e6,1e6);field.setSuffix('mm')
            editor=FormulaEditor(field);self.point_section.body.addWidget(editor)
            self.fields.append(field);self.editors.append(editor)
        self.point_note=QtWidgets.QLabel();self.point_note.setWordWrap(True);self.point_section.body.addWidget(self.point_note)
        self.curve_section=Section('Curve options');self.root.addWidget(self.curve_section)
        self.closed=QtWidgets.QCheckBox('Closed curve');self.curve_section.body.addWidget(self.closed);self.closed.toggled.connect(self.validate)
        self.curve_section.body.addWidget(QtWidgets.QLabel('Shape between points'))
        self.spacing=QtWidgets.QComboBox();self.spacing.addItems(['Chord length','Centripetal','Uniform']);self.curve_section.body.addWidget(self.spacing)
        hint=QtWidgets.QLabel('The curve passes through every listed point. These options change the shape between the points.');hint.setWordWrap(True);self.curve_section.body.addWidget(hint)
        self.preview=Section('Preview');self.root.addWidget(self.preview)
        self.names=Names(self.preview.body,owner);self.names.sync([('curve','Result name','3D Curve')])
        self.display=QtWidgets.QComboBox();self.display.addItems(['Overlay','Show final result']);self.preview.body.addWidget(self.display)
        row=QtWidgets.QHBoxLayout();self.preview.body.addLayout(row)
        self.visible=QtWidgets.QCheckBox('Show preview');self.visible.setChecked(True);row.addWidget(self.visible)
        self.automatic=QtWidgets.QCheckBox('Recompute on update');self.automatic.setChecked(True);row.addWidget(self.automatic)
        self.refresh_button=QtWidgets.QPushButton('Update preview');self.preview.body.addWidget(self.refresh_button)
        self.status=TaskStatus();self.root.addWidget(self.status)
        self.completion=CompletionButtons();self.root.addWidget(self.completion)
        self.points.currentRowChanged.connect(self.selected)
        self.delete=QtGui.QShortcut(QtGui.QKeySequence.Delete,self.points);self.delete.setContext(QtCore.Qt.WidgetWithChildrenShortcut);self.delete.activated.connect(self.remove_point)
        self.refresh(1)
    def refresh(self,index=0):
        with QtCore.QSignalBlocker(self.points):
            self.points.clear()
            for i,r in enumerate(self.records):
                label=(r['source'] or 'Missing reference') if r['kind']!='Coordinates' else 'Coordinates'
                if r['kind']=='Point on curve':label+=' · 50%'
                item=QtWidgets.QListWidgetItem(f'{i+1}. {label}');item.setToolTip(r['kind']);self.points.addItem(item)
        self.points.setCurrentRow(min(index,len(self.records)-1));self.selected(self.points.currentRow());self.validate()
    def selected(self,index):
        self.point_section.setVisible(index>=0)
        self.remove.setEnabled(index>=0);self.up.setEnabled(index>0);self.down.setEnabled(0<=index<len(self.records)-1)
        if index<0:return
        r=self.records[index];kind=r['kind'];linked=kind!='Coordinates'
        self.point_section.header.setText(f'Selected point · {index+1}')
        self.definition.setText('Definition: '+kind)
        with QtCore.QSignalBlocker(self.reference):
            self.reference.collector.replace([r['source']] if r.get('source') else [])
            self.reference.refresh()
        self.reference.setVisible(linked);self.percent_row.setVisible(kind=='Point on curve')
        self.coordinate_summary.setText('   ·   '.join(f'{axis}: {value:g} mm' for axis,value in zip(('X','Y','Z'),r['xyz'])))
        self.coordinate_summary.setVisible(linked)
        if linked and not r.get('source'):self.coordinate_summary.setText('Coordinates unavailable: source missing.')
        for label,field,editor,value in zip(self.axis_labels,self.fields,self.editors,r['xyz']):
            field.setValue(value);editor.setEnabled(not linked);editor.setVisible(not linked);label.setVisible(not linked)
        self.point_note.setText(('Follows its source geometry. Coordinates are read-only.' if r.get('source') else 'Pick a replacement source to restore this point.') if linked else 'Fixed in the component coordinate system. Enter values, formulas or measurements.')
    def source_cleared(self):
        i=self.points.currentRow()
        if i>=0:
            self.records[i]['source']=next(iter(self.reference.collector.references),'');self.validate()
    def validate(self,*args):
        self.count.setText(f'{len(self.records)} points · at least '+('3' if self.closed.isChecked() else '2')+' required')
        minimum=3 if self.closed.isChecked() else 2
        missing=next((i for i,r in enumerate(self.records) if r['kind']!='Coordinates' and not r.get('source')),None)
        self.point_section.set_issues([]);self.points_section.set_issues([])
        from freecad_plus.task_panel.lifecycle import Issue
        valid=len(self.records)>=minimum and missing is None
        if missing is not None:
            self.point_section.set_issues([Issue(f'Point {missing+1}: source reference is missing. Pick a replacement or remove this point.','Selected point')])
            self.status.setText('Resolve the missing point reference.')
        elif len(self.records)<minimum:self.status.setText(f'Add at least {minimum} distinct points to preview the curve.')
        else:self.status.setText(f'{len(self.records)} points ready.')
        self.completion.set_state(valid=valid,pending=True);self.form.adjustSize()
    def add_point(self,kind):
        self.records.append(dict(name='New point',kind=kind,source='' if kind!='Coordinates' else '',xyz=[0,0,0]));self.refresh(len(self.records)-1)
    def remove_point(self):
        i=self.points.currentRow()
        if i>=0:self.records.pop(i);self.refresh(max(0,i-1))
    def move(self,delta):
        i=self.points.currentRow();j=i+delta
        if 0<=j<len(self.records):self.records[i],self.records[j]=self.records[j],self.records[i];self.refresh(j)
    def clear_points(self):self.records=[];self.refresh()
    def set_case(self,case):
        self.records=[dict(r,xyz=list(r['xyz'])) for r in self.seed];self.closed.setChecked(False)
        if case=='coordinates':self.records[1].update(kind='Coordinates',source='')
        elif case=='point-on-curve':self.records[1].update(kind='Point on curve',source='Shoulder · Edge2')
        elif case=='missing-reference':self.records[1]['source']=''
        elif case=='empty':self.records=[]
        self.refresh(1)
    def verify(self):
        checks=[]
        self.set_case('linked');assert all(not e.isEnabled() for e in self.editors);checks.append('linked coordinates read-only')
        first=self.records[1]['source'];self.move(-1);assert self.records[0]['source']==first;checks.append('ordered point move')
        self.set_case('coordinates');assert all(e.isEnabled() for e in self.editors);checks.append('coordinate fields editable')
        self.set_case('point-on-curve');assert not self.percent_row.isHidden();checks.append('edge percentage visible')
        self.set_case('missing-reference');assert not self.completion.done.isEnabled() and len(self.records)==4;checks.append('missing reference retains draft and blocks completion')
        self.set_case('linked');assert self.completion.done.isEnabled();checks.append('reference recovery')
        self.clear_points();assert not self.completion.apply.isEnabled();checks.append('empty startup blocks creation')
        self.add_point('Coordinates');assert len(self.records)==1;self.add_point('Coordinates');assert self.completion.done.isEnabled();checks.append('two-point presentation minimum')
        self.closed.setChecked(True);assert not self.completion.done.isEnabled();checks.append('closed presentation minimum')
        self.set_case('linked');return checks
