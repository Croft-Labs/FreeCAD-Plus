# SPDX-License-Identifier: LGPL-2.1-or-later
"""Shared native Clone/Extract creation and editing form."""
from PySide6 import QtCore, QtWidgets
from .task_status import TaskStatus


class SourceList(QtWidgets.QTreeWidget):
    activated = QtCore.Signal()
    removeRequested = QtCore.Signal()
    def __init__(self):
        super().__init__()
        self.setColumnCount(2); self.setRootIsDecorated(False)
        self.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)
        self.header().setSectionResizeMode(0,QtWidgets.QHeaderView.Stretch)
        self.header().setSectionResizeMode(1,QtWidgets.QHeaderView.ResizeToContents)
        self.setMinimumHeight(5 * (self.fontMetrics().height()+8) + self.header().sizeHint().height()+6)
        self.setMaximumHeight(self.minimumHeight()+30)
        self.setToolTip('Click the list to pick. Click adds; Shift-click removes. Delete removes selected inputs.')
    def mousePressEvent(self,event):
        self.activated.emit(); super().mousePressEvent(event)
    def keyPressEvent(self,event):
        if event.key() in (QtCore.Qt.Key_Delete,QtCore.Qt.Key_Backspace):
            self.removeRequested.emit(); event.accept()
        else: super().keyPressEvent(event)


class GeometryForm(QtWidgets.QGroupBox):
    def __init__(self,definition,extract=False,feature=None):
        super().__init__()
        self.setWindowTitle('Copy / Extract Bodies' if extract else 'Clone')
        layout=QtWidgets.QVBoxLayout(self); layout.setContentsMargins(6,6,6,6)
        def note(text,bold=False):
            label=QtWidgets.QLabel(text); label.setWordWrap(True); label.setTextFormat(QtCore.Qt.PlainText)
            if bold:
                font=label.font();font.setBold(True);label.setFont(font)
            layout.addWidget(label);return label
        note('Editing component: '+definition.Label,True)
        if feature: note('Editing: '+feature.Label)
        if extract:
            mode=QtWidgets.QHBoxLayout()
            self.bodies=QtWidgets.QRadioButton('Bodies')
            self.faces=QtWidgets.QRadioButton('Faces')
            self.bodies.setChecked(True)
            mode.addWidget(self.bodies);mode.addWidget(self.faces);mode.addStretch()
            layout.addLayout(mode)
            self.hint=note('Select solid or sheet bodies in the view or History.')
        else:
            note('Click a body, surface or sketch in a direct child component.')
        header=QtWidgets.QHBoxLayout();header.addWidget(QtWidgets.QLabel('Selected geometry' if extract else 'Whole objects'));header.addStretch()
        self.browse=None
        if not extract:
            self.browse=QtWidgets.QPushButton('Browse direct children…');header.addWidget(self.browse)
        layout.addLayout(header)
        self.objects=SourceList()
        self.objects.setHeaderLabels(['Source' if extract else 'Source object','Result name'])
        layout.addWidget(self.objects)
        actions=QtWidgets.QHBoxLayout();self.remove=QtWidgets.QPushButton('Remove');self.clear=QtWidgets.QPushButton('Clear')
        actions.addWidget(self.remove);actions.addWidget(self.clear);actions.addStretch();layout.addLayout(actions)
        self.join=None
        self.unite=None
        if extract:
            self.associative=QtWidgets.QCheckBox('Associative')
            self.associative.setChecked(True)
            layout.addWidget(self.associative)
            self.link_hint=note('Changes to the selected source update each copy.')
            self.retain=QtWidgets.QCheckBox('Retain appearances')
            self.retain.setChecked(True)
            layout.addWidget(self.retain)
            self.unite=QtWidgets.QCheckBox('Unite bodies')
            self.unite.setToolTip('Combine touching or intersecting solid bodies into one solid per copy.')
            self.unite.setEnabled(False); layout.addWidget(self.unite)
            self.join=QtWidgets.QCheckBox('Join faces')
            self.join.setChecked(bool(getattr(feature,'JoinSurfaces',False)) if feature else True)
            layout.addWidget(self.join)
            self.join.setToolTip('Create one surface from faces connected by shared edges. Clear to create a separate History result for each face.')
            self.join_hint=note('')
            self.join.toggled.connect(self.update_join_hint)
            self.update_join_hint()
            self.join.hide();self.join_hint.hide()
            copies=QtWidgets.QHBoxLayout()
            copies.addWidget(QtWidgets.QLabel('Number of copies'))
            self.copies=QtWidgets.QSpinBox();self.copies.setRange(1,10000)
            copies.addWidget(self.copies,1);layout.addLayout(copies)
            self.placement=QtWidgets.QGroupBox('Placement')
            placement=QtWidgets.QVBoxLayout(self.placement);layout.addWidget(self.placement)
            self.position=QtWidgets.QComboBox();self.position.addItem('Copy 1')
            self.position.hide();placement.addWidget(self.position)
            self.offset=QtWidgets.QComboBox();self.offset.addItems(['Translation','Rotation'])
            placement.addWidget(self.offset)
            self.axes=QtWidgets.QVBoxLayout()
            placement.addLayout(self.axes)
        else:
            self.unite=QtWidgets.QCheckBox('Unite bodies')
            self.unite.setToolTip('Select two or more solid bodies that form one connected solid. Keeps the child appearances.')
            self.unite.setEnabled(False)
            layout.addWidget(self.unite)
            note('Clicking a face or edge selects its whole source object. Use Copy / Extract Bodies for individual faces.')
            note('Source construction history stays in the child. Parent features can modify the cloned result or combine it with a parent body.')
        group=QtWidgets.QGroupBox('Preview');self.preview_layout=QtWidgets.QVBoxLayout(group);layout.addWidget(group)
        self.preview=QtWidgets.QCheckBox('Show preview');self.preview.setChecked(True);self.preview_layout.addWidget(self.preview)
        self.update=QtWidgets.QCheckBox('Recompute on update');self.update.setChecked(True);self.preview_layout.addWidget(self.update)
        self.update.setToolTip('Refresh the preview automatically when inputs change.')
        if not extract:note('Updates from the source in the parent coordinate system.')
        self.status=TaskStatus();layout.addWidget(self.status)
        self.summary=note('');layout.addStretch()

    def update_join_hint(self,*args):
        self.join_hint.setText('Faces must share edges to form one sheet body.' if self.join.isChecked() else
                              'Creates a separate sheet body for each face.')
