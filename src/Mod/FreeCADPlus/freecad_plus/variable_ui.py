# SPDX-License-Identifier: LGPL-2.1-or-later
"""Shared editable variable grid and inline native-expression editor."""
from PySide6 import QtCore,QtGui,QtWidgets
from .task_status import TaskStatus
import weakref

_views=weakref.WeakSet()
_observer=None


class RegistryObserver:
    def __init__(self):
        self.pending=set();self.timer=QtCore.QTimer(QtWidgets.QApplication.instance())
        self.timer.setSingleShot(True);self.timer.timeout.connect(self.refresh)
    def queue(self,doc):
        self.pending.add(doc.Name);self.timer.start(0)
    def slotChangedObject(self,obj,prop):
        from .variables import META
        if prop in (META,'PlusReferenceVariables'):self.queue(obj.Document)
    slotUndoDocument=queue
    slotRedoDocument=queue
    def refresh(self):
        import FreeCAD as App
        import FreeCADGui as Gui
        pending=self.pending;self.pending=set()
        for name in pending:
            doc=App.listDocuments().get(name)
            if doc is None:continue
            for view in list(_views):
                try:view.variable_names_changed(doc)
                except (RuntimeError,ReferenceError):pass  # Qt may have disposed the editor.
        if pending:
            for view in Gui.getMainWindow().findChildren(QtWidgets.QTreeView):
                if view.inherits('Gui::PropertyEditor::PropertyEditor'):view.viewport().update()


def watch_variables(view):
    global _observer
    import FreeCAD as App
    if _observer is None:_observer=RegistryObserver();App.addDocumentObserver(_observer)
    _views.add(view)


class Grid(QtWidgets.QTableWidget):
    edited=QtCore.Signal()
    rejected=QtCore.Signal(str)
    def __init__(self,draft,full=False):
        super().__init__();self.draft=draft;self.full=full;self.busy=False
        self.setColumnCount(3 if full else 2);self.setHorizontalHeaderLabels(['Variable','Value','Notes'] if full else ['Variable','Value'])
        self.verticalHeader().hide();self.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        self.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
        self.itemChanged.connect(self.changed);self.fill()
    def fill(self):
        selected=self.currentRow();self.busy=True;self.setRowCount(len(self.draft.rows))
        for i,row in enumerate(self.draft.rows):
            for j,key in enumerate(('name','value','notes')[:self.columnCount()]):
                item=QtWidgets.QTableWidgetItem(row[key]);item.setData(QtCore.Qt.UserRole,row['id']);self.setItem(i,j,item)
                if key=='value' and row.get('reference'):
                    item.setFlags(item.flags() & ~QtCore.Qt.ItemIsEditable)
                    item.setToolTip('Published from a sketch dimension; edit its source dimension to change it.' if row.get('dimension') else 'Measured from a reference dimension; edit its source geometry to change it.')
            self.setRowHeight(i,48 if self.full else 32)
        self.busy=False
        if 0<=selected<self.rowCount():self.selectRow(selected)
    def changed(self,item):
        if self.busy:return
        row=self.draft.rows[item.row()];key=('name','value','notes')[item.column()]
        if key=='name':
            try:self.draft.rename(row['id'],item.text().strip())
            except ValueError as error:self.fill();self.rejected.emit(str(error));return
            self.fill()
        else:row[key]=item.text()
        self.edited.emit()
    def selected(self):
        index=self.currentRow()
        return self.draft.rows[index] if 0<=index<len(self.draft.rows) else None


class Form(QtWidgets.QGroupBox):
    def __init__(self,draft,full=False):
        super().__init__();self.draft=draft;self.setWindowTitle('Variables');self.setObjectName('PlusVariableForm')
        root=QtWidgets.QVBoxLayout(self);root.addWidget(QtWidgets.QLabel('Edit names and values directly in the grid.'))
        self.grid=Grid(draft,full);root.addWidget(self.grid,1)
        row=QtWidgets.QHBoxLayout();self.add=QtWidgets.QPushButton('Add variable');self.remove=QtWidgets.QPushButton('Remove')
        row.addWidget(self.add);row.addWidget(self.remove);root.addLayout(row)
        self.notes=None
        if not full:
            root.addWidget(QtWidgets.QLabel('Notes for selected variable'));self.notes=QtWidgets.QPlainTextEdit();self.notes.setFixedHeight(84);root.addWidget(self.notes)
            self.grid.currentCellChanged.connect(self.select);self.notes.textChanged.connect(self.note_changed)
        self.status=TaskStatus('Changes are pending until applied.');root.addWidget(self.status)
        self.grid.rejected.connect(self.status.setError);watch_variables(self)
        row=QtWidgets.QHBoxLayout();self.done=QtWidgets.QPushButton('Use variable' if full else 'Done');self.apply=QtWidgets.QPushButton('Apply');self.cancel=QtWidgets.QPushButton('Cancel')
        row.addWidget(self.done)
        if not full:row.addWidget(self.apply)
        row.addWidget(self.cancel);root.addLayout(row)
        self.add.clicked.connect(self.add_row);self.remove.clicked.connect(self.remove_row)
    def select(self,*unused):
        row=self.grid.selected()
        with QtCore.QSignalBlocker(self.notes):self.notes.setPlainText(row['notes'] if row else '')
        self.notes.setEnabled(row is not None)
    def note_changed(self):
        row=self.grid.selected()
        if row:row['notes']=self.notes.toPlainText()
    def add_row(self):
        names={r['name'] for r in self.draft.rows};name='Variable';i=1
        while name in names:name='Variable'+str(i);i+=1
        self.draft.add(name,getattr(self,'default_value','0 mm'));self.grid.fill();self.grid.setCurrentCell(self.grid.rowCount()-1,0);self.grid.editItem(self.grid.currentItem())
    def remove_row(self):
        row=self.grid.selected()
        if row:self.draft.rows.remove(row);self.grid.fill()
    def flush(self):
        self.done.setFocus();QtWidgets.QApplication.processEvents()
    def variable_names_changed(self,doc):
        if self.draft.doc!=doc or self.grid.state()==QtWidgets.QAbstractItemView.EditingState:return
        if self.draft.refresh_names():self.grid.fill()


class Formula(QtWidgets.QPlainTextEdit):
    resized=QtCore.Signal()
    def __init__(self,names):
        super().__init__();self.names=names;self.expanded=True
        self.completer=QtWidgets.QCompleter(self);self.completer.setWidget(self);self.completer.setCaseSensitivity(QtCore.Qt.CaseInsensitive)
        self.completer.setCompletionMode(QtWidgets.QCompleter.PopupCompletion);self.completer.activated.connect(self.insert_name)
        self.textChanged.connect(self.grow);self.setTabChangesFocus(False);self.grow()
    def grow(self):
        width=max(100,self.viewport().width()-8);metrics=self.fontMetrics()
        # Include both explicit newlines and visual wrapping before Qt lays out a block.
        lines=sum(max(1,(metrics.horizontalAdvance(line)+width-1)//width) for line in self.toPlainText().split('\n'))
        self.setLineWrapMode(QtWidgets.QPlainTextEdit.WidgetWidth if self.expanded else QtWidgets.QPlainTextEdit.NoWrap)
        self.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAsNeeded if self.expanded else QtCore.Qt.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        self.setFixedHeight(metrics.lineSpacing()*max(3,lines)+24 if self.expanded else metrics.lineSpacing()+12);self.resized.emit()
    def setExpanded(self,expanded):
        self.expanded=expanded;self.grow()
    def resizeEvent(self,event):
        super().resizeEvent(event)
        # The task can close before the deferred layout pass runs.
        QtCore.QTimer.singleShot(0,self,self.grow)
    def insert_name(self,name):
        cursor=self.textCursor()
        if not cursor.hasSelection():cursor.select(QtGui.QTextCursor.WordUnderCursor)
        cursor.insertText(name);self.setTextCursor(cursor);self.completer.popup().hide()
    def rename(self,mapping):
        from . import variables
        text=self.toPlainText();cursor=self.textCursor()
        def offset(position):
            result=position
            for match in variables.TOKENS.finditer(text):
                if match.start()>=position:break
                replacement=mapping.get(match[0],match[0]) if not (match.start() and text[match.start()-1] in '.#') else match[0]
                result+=min(position-match.start(),len(replacement))-min(position-match.start(),len(match[0]))
            return result
        position,anchor=offset(cursor.position()),offset(cursor.anchor())
        self.setPlainText(variables.translate(text,mapping));cursor=self.textCursor();cursor.setPosition(anchor);cursor.setPosition(position,QtGui.QTextCursor.KeepAnchor);self.setTextCursor(cursor)
    def suggest(self):
        cursor=self.textCursor();cursor.select(QtGui.QTextCursor.WordUnderCursor);prefix=cursor.selectedText()
        if not prefix:self.completer.popup().hide();return
        self.completer.setModel(QtCore.QStringListModel(self.names(),self.completer));self.completer.setCompletionPrefix(prefix)
        self.completer.popup().setCurrentIndex(self.completer.completionModel().index(0,0))
        rect=self.cursorRect();rect.setWidth(300);self.completer.complete(rect)
    def keyPressEvent(self,event):
        popup=self.completer.popup()
        if popup.isVisible():
            if event.key() in (QtCore.Qt.Key_Tab,QtCore.Qt.Key_Return,QtCore.Qt.Key_Enter):self.insert_name(self.completer.currentCompletion());return
            if event.key()==QtCore.Qt.Key_Escape:popup.hide();return
            if event.key() in (QtCore.Qt.Key_Up,QtCore.Qt.Key_Down):
                row=popup.currentIndex().row()+(1 if event.key()==QtCore.Qt.Key_Down else -1)
                popup.setCurrentIndex(self.completer.completionModel().index(max(0,min(row,self.completer.completionCount()-1)),0));return
        if event.key() in (QtCore.Qt.Key_Tab,QtCore.Qt.Key_Backtab):
            self.focusNextPrevChild(event.key()!=QtCore.Qt.Key_Backtab and not event.modifiers()&QtCore.Qt.ShiftModifier);return
        super().keyPressEvent(event);self.suggest()
