# SPDX-License-Identifier: LGPL-2.1-or-later
"""Sketch-local dimension aliases over persistent native constraint identities.

Aliases are input/presentation only. Saved expressions use native constraint paths,
so FreeCAD handles index changes, Undo and whole-object copy relocation.
"""
import FreeCAD as App
from . import variables,reference_dimensions as refs


def names(sketch):
    return [getattr(c,'LocalDimensionId','') for c in sketch.Constraints]


def canonical(sketch,text):
    if not sketch or not sketch.isDerivedFrom('Sketcher::SketchObject'):return text
    mapping={name:'Constraints['+str(i)+']' for i,name in enumerate(names(sketch)) if name}
    for match in variables.TOKENS.finditer(text):
        token=match[0]
        if match.start() and (text[match.start()-1].isalnum() or text[match.start()-1] in '_.#'):continue
        if variables.LOCAL_DIMENSION_ID.fullmatch(token) and token not in mapping:
            raise ValueError('Unknown local dimension '+token+'. Use a dimension from this sketch or a descriptive shared variable name.')
    return variables.translate(text,mapping)


def display(sketch,text):
    ids=names(sketch)
    # Keep legacy reserved shared names qualified; they must never become local IDs.
    mapping={r['object']+'.'+r['property']:r['name'] for r in variables.rows(sketch.Document)
             if not variables.LOCAL_DIMENSION_ID.fullmatch(r['name'])}
    for match,index in reversed(refs.expression_refs(sketch,text)):
        if index is not None and index<len(ids) and ids[index]:
            text=text[:match.start()]+ids[index]+text[match.end():]
    return variables.translate(text,mapping)


def shared_row(sketch,index):
    c=sketch.Constraints[index];expression=refs.expressions(sketch).get(index,'')
    return next((r for r in variables.rows(sketch.Document)
                 if (r['object']==sketch.Name and r['property']=='Constraints.'+c.Name)
                 or (not r.get('reference') and r['object']+'.'+r['property']==expression)),None)


def removal_error(sketch,indices):
    if not hasattr(sketch,'Document'):return ''
    removed=set(indices)
    for doc in App.listDocuments().values():
        for obj in doc.Objects:
            for path,expression in obj.ExpressionEngine:
                if obj==sketch and refs.constraint_index(sketch,path) in removed:continue
                for match,index in refs.expression_refs(sketch,str(expression)):
                    if obj!=sketch and not match[0].startswith(sketch.Name+'.'):continue
                    if obj!=sketch and doc!=sketch.Document:continue
                    if index in removed:
                        return 'Cannot remove '+names(sketch)[index]+': it is used by '+obj.Label+'. Release its dependent expressions first.'
    return ''


def rows(sketch):
    result=[];expressions=refs.expressions(sketch)
    for i,(c,name) in enumerate(zip(sketch.Constraints,names(sketch))):
        if not name:continue
        shared=shared_row(sketch,i);text=expressions.get(i,'')
        if shared and not shared.get('dimension') and not shared.get('reference'):text=shared['value']
        result.append(dict(index=i,id=name,shared=shared['name'] if shared else '',
                           value=display(sketch,text) if text else variables.literal(sketch.getDatum(i),c.PresentationUnit),
                           measured=not c.Driving))
    return result


def edit_dimension(sketch,index,text=None,name=None):
    """Atomic table edit. Native datum popup uses the same alias/publication services."""
    doc=sketch.Document;c=sketch.Constraints[index];shared=shared_row(sketch,index)
    draft=variables.Draft(doc);expression=None;value=None
    key='Constraints['+str(index)+']'
    saved=getattr(sketch,'QuantityPresentationUnits',{})
    unit=c.PresentationUnit or saved.get(key,'')
    entered_unit=None
    if name and (not shared or shared['name']!=name):variables.check_name(name)
    if text is not None:
        if not c.Driving:raise ValueError('Measured dimensions are controlled by geometry.')
        dimension=sketch.getDatum(index).Unit
        default=unit or ('deg' if dimension==App.Units.Angle else 'mm')
        value,expression,_=variables.dimension_expression(draft,text,default,dimension,sketch)
        refs.validate_expression(sketch,key,expression)
        entered_unit=variables.literal_unit(text,dimension)
    doc.openTransaction('Edit sketch dimension')
    try:
        if shared and not shared.get('dimension') and not shared.get('reference'):
            if name=='':raise ValueError('Remove this shared variable through Variables after releasing its consumers.')
            if name is not None:draft.rename(shared['id'],name)
            if text is not None:
                row=next(r for r in draft.rows if r['id']==shared['id']);row['value']=expression
            draft.apply(sketch)
        else:
            if text is not None:
                sketch.setExpression(key,None)
                sketch.setDatum(index,value)
                sketch.setExpression(key,expression)
            if name or (name is None and entered_unit and shared and shared.get('dimension')):
                refs.publish(sketch,index,name or shared['name'],notes=shared['notes'] if shared else '',
                             unit=entered_unit or unit or (shared['unit'] if shared else ''),allow_driving=True)
            elif name=='' and shared:
                draft.rows=[r for r in draft.rows if r['id']!=shared['id']];draft.apply()
        # The viewport reads the native constraint, not the expression's unit.
        # Fetch fresh copies after any datum, binding or name changes.
        if entered_unit and entered_unit!=c.PresentationUnit:
            constraints=sketch.Constraints
            constraints[index].PresentationUnit=entered_unit
            sketch.Constraints=constraints
        if entered_unit and key in saved and saved[key]!=entered_unit:
            sketch.QuantityPresentationUnits={**saved,key:entered_unit}
        doc.recompute()
        if 'Invalid' in sketch.State:raise ValueError('The dimension could not be solved. Check its dependencies.')
        doc.commitTransaction()
    except Exception:
        doc.abortTransaction();raise


def copy_expression(source,index,offset,xinv,yinv):
    """Relocate internal dependencies; retain explicitly authored external links."""
    text=refs.expressions(source).get(index,'')
    shared=shared_row(source,index)
    if not text or shared and not shared.get('dimension') and not shared.get('reference'):return ''
    def inverse(c,path):
        if (c.Type=='DistanceX' and xinv or c.Type=='DistanceY' and yinv) and c.First!=c.Second:return '-('+path+')'
        if c.Type!='Angle':return path
        first,second=c.First,c.Second
        if xinv and yinv:
            return '('+path+' - 180 deg)' if first in (-1,-2) or second in (-1,-2,-2000) else path
        if xinv:
            return '(180 deg - '+path+')' if first==-1 or second in (-1,-2000) else '-('+path+')'
        if yinv:
            return '(180 deg - '+path+')' if first==-2 or second==-2 else '-('+path+')'
        return path
    for match,i in reversed(refs.expression_refs(source,text)):
        if i is None:raise ValueError('Cannot copy a formula referencing a missing dimension.')
        path='Constraints['+str(offset+i)+']'
        text=text[:match.start()]+inverse(source.Constraints[i],path)+text[match.end():]
    return text


def choose_copy(source):
    from .sketch_dimension import local_labels_enabled
    if not local_labels_enabled():return 0
    import FreeCADGui as Gui
    from PySide6 import QtWidgets
    dialog=QtWidgets.QDialog(Gui.getMainWindow());dialog.setWindowTitle('Carbon Copy')
    layout=QtWidgets.QFormLayout(dialog);layout.addRow('Source sketch',QtWidgets.QLabel(source.Label))
    combo=QtWidgets.QComboBox();combo.addItems(['Independent — local dimensions','Linked to source'])
    layout.addRow('Dimensions',combo)
    label=QtWidgets.QLabel('Independent copies use their own local IDs.\nShared variable names are not duplicated.');layout.addRow(label)
    buttons=QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok|QtWidgets.QDialogButtonBox.Cancel)
    buttons.button(QtWidgets.QDialogButtonBox.Ok).setText('Copy');buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject);layout.addRow(buttons)
    return (1 if combo.currentIndex()==0 else 0) if dialog.exec() else -1


def refresh_views():
    """Invalidate native label caches after a preference Apply, without a recompute."""
    import FreeCADGui as Gui
    def visit(node):
        if node.getTypeId().getName()=='SoDatumLabel':node.touch()
        if hasattr(node,'getNumChildren'):
            for i in range(node.getNumChildren()):visit(node.getChild(i))
    for doc in App.listDocuments().values():
        gui=Gui.getDocument(doc.Name)
        if gui:
            for view in gui.mdiViewsOfType('Gui::View3DInventor'):
                if hasattr(view,'getSceneGraph'):visit(view.getSceneGraph())
    Gui.updateGui()


def attach(sketch):
    from .sketch_dimension import local_labels_enabled
    if not local_labels_enabled():return
    import FreeCADGui as Gui
    from PySide6 import QtCore,QtGui,QtWidgets
    from .task_status import TaskStatus
    parent=Gui.getMainWindow().findChild(QtWidgets.QWidget,'SketcherGui__TaskSketcherConstraints')
    if parent is None or parent.findChild(QtWidgets.QWidget,'PlusLocalDimensions'):return

    class Dimensions(QtWidgets.QGroupBox):
        def __init__(self):
            super().__init__('Dimensions and variables',parent);self.setObjectName('PlusLocalDimensions');self.snapshot=None;self.busy=False
            layout=QtWidgets.QVBoxLayout(self);self.grid=QtWidgets.QTableWidget(0,3)
            self.grid.setHorizontalHeaderLabels(['ID','Variable name','Value / expression'])
            for column, tip in enumerate((
                'Use this ID to reference the dimension in this sketch only.',
                'Use this name to reference the dimension anywhere in this part.',
                'Enter a value or a formula. You can use dimension IDs\nfrom this sketch and previously defined variable names.',
            )):
                self.grid.horizontalHeaderItem(column).setToolTip(tip)
            self.grid.verticalHeader().hide()
            header=self.grid.horizontalHeader()
            header.setSectionResizeMode(QtWidgets.QHeaderView.Fixed)
            header.setMinimumSectionSize(1)
            self.grid.viewport().installEventFilter(self)
            self.grid.setMinimumHeight(150);layout.addWidget(self.grid)
            hint=QtWidgets.QLabel('IDs are automatic and read-only. Add a variable name to use a dimension throughout the part.');hint.setWordWrap(True);layout.addWidget(hint)
            self.status=TaskStatus('');layout.addWidget(self.status)
            self.grid.itemChanged.connect(self.changed);self.grid.cellClicked.connect(self.select)
            self.timer=QtCore.QTimer(self);self.timer.timeout.connect(self.refresh);self.timer.start(350);self.refresh()
        def fit_columns(self):
            grid=self.grid
            header=grid.horizontalHeader()
            fm=grid.fontMetrics()
            width=max([fm.horizontalAdvance('D88')]+[fm.horizontalAdvance(r['id']) for r in self.snapshot or []])+14
            grid.setColumnWidth(0,width)
            space=grid.viewport().width()-width
            names=max(header.sectionSizeHint(1),round(space*.4))
            grid.setColumnWidth(1,names)
            grid.setColumnWidth(2,max(header.sectionSizeHint(2),space-names))
        def eventFilter(self,watched,event):
            if event.type()==QtCore.QEvent.Resize and watched is self.grid.viewport():
                self.fit_columns()
            return super().eventFilter(watched,event)
        def refresh(self):
            if self.grid.state()==QtWidgets.QAbstractItemView.EditingState:return
            try:current=rows(sketch)
            except (ReferenceError,RuntimeError):self.timer.stop();return
            if current==self.snapshot:return
            self.snapshot=current;self.busy=True;self.grid.setRowCount(len(current))
            # Keep read-only cells legible with the active theme's text color.
            read_only=QtGui.QColor('#353a42' if self.grid.palette().text().color().lightness()>128 else '#eef1f5')
            for i,row in enumerate(current):
                for j,key in enumerate(('id','shared','value')):
                    item=QtWidgets.QTableWidgetItem(row[key]);item.setData(QtCore.Qt.UserRole,row['id'])
                    if j==0 or j==2 and row['measured']:
                        item.setFlags(item.flags() & ~QtCore.Qt.ItemIsEditable);item.setBackground(read_only)
                    if j==0:
                        item.setTextAlignment(QtCore.Qt.AlignCenter)
                        item.setToolTip('Automatically assigned. Available only in '+sketch.Label+'.')
                    if j==1:item.setToolTip('Optional name for all sketches. One letter followed by digits is reserved.')
                    self.grid.setItem(i,j,item)
            self.fit_columns()
            self.busy=False
        def changed(self,item):
            if self.busy:return
            try:
                identity=item.data(QtCore.Qt.UserRole)
                if identity not in names(sketch):raise ValueError('This dimension was removed. Reopen the remaining dimension to edit it.')
                edit_dimension(sketch,names(sketch).index(identity),**({'name':item.text().strip()} if item.column()==1 else {'text':item.text()}))
                self.status.setText('')
            except Exception as error:self.status.setError(str(error))
            self.snapshot=None;self.refresh()
        def select(self,row,column):
            identity=self.grid.item(row,0).data(QtCore.Qt.UserRole)
            if identity not in names(sketch):return
            index=names(sketch).index(identity)
            Gui.Selection.clearSelection();Gui.Selection.addSelection(sketch,'Constraint'+str(index+1))

    parent.setMaximumHeight(16777215)
    dimensions=Dimensions();parent.layout().insertWidget(0,dimensions)
    # Keep Python callbacks alive for the native task's lifetime.
    parent._plus_dimensions=dimensions
