# SPDX-License-Identifier: LGPL-2.1-or-later
"""Shared task panel controls for tracing and DXF export."""
from PySide6 import QtCore as C, QtWidgets as W
from . import result_names
from .task_panel.session import PanelUI
from .task_panel.controls import Section, dimension
from .task_panel.placement import AnchorPicker
from .task_status import TaskStatus


def note(text):
    label = W.QLabel(text)
    label.setWordWrap(True)
    return label


def row(layout, *items):
    line = W.QHBoxLayout()
    for item in items:
        if item is None:
            line.addStretch()
        elif isinstance(item, str):
            line.addWidget(W.QLabel(item))
        else:
            line.addWidget(item)
    layout.addLayout(line)
    return line


def choices(layout, left, right):
    a, b = W.QRadioButton(left), W.QRadioButton(right)
    row(layout, a, b, None)
    group = W.QButtonGroup(a)
    group.addButton(a)
    group.addButton(b)
    a.setChecked(True)
    return a, b


def combo(*labels):
    field = W.QComboBox()
    field.addItems(labels)
    field.setSizePolicy(W.QSizePolicy.Expanding, W.QSizePolicy.Fixed)
    return field


class TraceControls:
    def build_form(self):
        owner = self.owner
        self.form = W.QWidget()
        self.form.setWindowTitle('Image Trace')
        layout = W.QVBoxLayout(self.form)
        layout.setContentsMargins(9, 6, 9, 6)
        layout.setSpacing(4)
        layout.addWidget(W.QLabel('Component: ' + owner.Label))
        layout.addWidget(W.QLabel('<b>Image Trace</b>'))
        self.sections = {}
        self.fields = []

        def section(title, parent=layout, expanded=True):
            box = Section(title, expanded)
            parent.addWidget(box)
            self.sections[title] = box
            return box

        def qty(group, key, title, value, unit='mm'):
            field, editor = dimension(group.body, title, value=value, unit=unit)
            editor.parentWidget().layout().itemAt(0).widget().setMinimumWidth(82)
            self.fields.append((key, field, editor, group.header.text()))

        source = section('Source').body
        self.existing, self.load = choices(source, 'Reference image', 'Load image file')
        self.source = W.QStackedWidget()
        source.addWidget(self.source)
        self.ref = combo('Select a reference image…')
        self.source.addWidget(self.ref)
        file_row = W.QWidget()
        line = W.QHBoxLayout(file_row)
        line.setContentsMargins(0, 0, 0, 0)
        self.filename = W.QLineEdit()
        self.filename.setPlaceholderText('Choose an image…')
        self.filename.setReadOnly(True)
        line.addWidget(self.filename, 1)
        self.browse = W.QPushButton('Browse…')
        line.addWidget(self.browse)
        self.source.addWidget(file_row)
        self.info = note('')
        source.addWidget(self.info)

        output = section('Output').body
        self.make, self.export = choices(output, 'Create profile', 'Export DXF')
        self.options = W.QStackedWidget()
        output.addWidget(self.options)
        for i in range(2):
            widget = W.QWidget()
            rows = W.QVBoxLayout(widget)
            rows.setContentsMargins(0, 0, 0, 0)
            if not i:
                self.names = result_names.Names(rows, owner, 'Image Trace', self.feature)
            else:
                self.dxf_name = W.QLineEdit('Image Trace.dxf')
                self.units = combo('mm', 'in')
                row(rows, 'File name', self.dxf_name, 'Units', self.units)
            self.options.addWidget(widget)
        self.explanation = note('')
        output.addWidget(self.explanation)

        self.size = section('Image size', expanded=False)
        qty(self.size, 'width', 'Width', 120)
        qty(self.size, 'height', 'Height', 80)
        self.lock = W.QCheckBox('Keep aspect ratio')
        self.lock.setChecked(True)
        self.calibrate = W.QPushButton('Calibrate from 2 points…')
        row(self.size.body, self.lock, None, self.calibrate)
        self.size.summary.show()
        self.size.header.toggled.connect(self.size.summary.setHidden)

        self.placement = section('Placement')
        self.plane = combo()
        row(self.placement.body, 'Plane', self.plane)
        self.anchor = AnchorPicker('image')
        self.placement.body.addWidget(self.anchor)
        self.offsets = section('Offsets and rotation', self.placement.body, False)
        for key, title in (('x','U'), ('y','V'), ('z','Offset'), ('angle','Rotation')):
            qty(self.offsets, key, title, 0, 'deg' if key == 'angle' else 'mm')
        self.offsets.summary.show()
        self.offsets.header.toggled.connect(self.offsets.summary.setHidden)

        self.trace = section('Trace settings')
        controls = W.QGridLayout()
        controls.setColumnStretch(1, 1)
        self.trace.body.addLayout(controls)

        def setting(i, label, low, high, value, suffix, hint):
            title = W.QLabel(label)
            slider = W.QSlider(C.Qt.Horizontal)
            field = W.QSpinBox()
            auto = W.QCheckBox('Auto')
            field.setSuffix(suffix)
            field.setMinimumWidth(62)
            for w in (slider, field):
                w.setRange(low, high)
                w.setValue(value)
                w.setAccessibleName(label)
                w.setToolTip(hint)
                auto.toggled.connect(w.setDisabled)
            slider.valueChanged.connect(field.setValue)
            field.valueChanged.connect(slider.setValue)
            auto.setChecked(True)
            auto.setAccessibleName('Automatic ' + label.lower())
            for col, w in enumerate((title, slider, field, auto)):
                controls.addWidget(w, i, col)
            return field, auto

        self.threshold, self.auto_threshold = setting(
            0, 'Threshold', 0, 255, 128, '', 'Brightness where the contour crosses the edge.')
        self.blur, self.auto_blur = setting(
            1, 'Blur tolerance', 0, 20, 8, ' px', 'Maximum width of a gradual light-to-dark transition.')
        self.trace.body.addWidget(note('Blur tolerance lets one soft edge span several pixels.'))
        self.invert = W.QCheckBox('Invert black and white')
        self.trace.body.addWidget(self.invert)
        self.specks = specks = W.QSpinBox()
        specks.setRange(0,99999)
        specks.setSuffix(' px²')
        specks.setValue(12)
        row(self.trace.body, 'Ignore regions smaller than', specks, None)
        qty(self.trace, 'tolerance', 'Line smoothing', .1)
        self.trace.body.addWidget(note('Maximum distance the curve can move from the traced edge.'))
        self.corners = corners = W.QCheckBox('Preserve sharp corners')
        corners.setChecked(True)
        self.trace.body.addWidget(corners)

        preview = section('Preview')
        self.status = TaskStatus()
        layout.addWidget(self.status)
        self.shared = PanelUI(self, self.form, self.sections, preview=preview)
        self.completion = self.shared.completion
        self.scheduler = self.shared.scheduler
        self.numbers = {}
        self.shared.display.addItem('Source image')
        for key, field, editor, group in self.fields:
            self.numbers[key] = field
            self.shared.dimensions.add(key, field, editor, section=group, errors=self.shared.errors)
            self.shared.editors[field] = editor
            editor.validityChanged.connect(self.action_state)
            field.valueChanged.connect(lambda *args,k=key:self.dimension_changed(k))
            field.committed.connect(self.changed)
        for field in (self.load, self.export, self.auto_blur, self.auto_threshold,
                      self.invert, self.corners):
            field.toggled.connect(self.changed)
        for field in (self.specks, self.threshold, self.blur):
            field.valueChanged.connect(self.changed)
        for field in (self.plane,self.ref):
            field.currentIndexChanged.connect(self.changed)
        self.lock.toggled.connect(self.ratio_changed)
        self.names.changed.connect(self.action_state)
        self.dxf_name.textChanged.connect(self.action_state)
        self.browse.clicked.connect(self.choose_file)
        self.anchor.grid.anchor.idClicked.connect(self.change_anchor)
        self.anchor.custom.toggled.connect(self.anchor_mode)
        self.anchor.pick.clicked.connect(lambda:self.start_pick('anchor'))
        self.calibrate.clicked.connect(lambda:self.start_pick('calibrate'))

    def refresh_form(self):
        file = self.load.isChecked()
        dxf = self.export.isChecked()
        chosen = self.has_source()
        self.source.setCurrentIndex(int(file))
        self.options.setCurrentIndex(int(dxf))
        self.explanation.setText('Saves closed 2D polylines without adding a feature.' if dxf else
                                 'Adds an editable profile to History for use with Extrude.')
        self.size.setVisible(file)
        self.placement.setVisible(file and not dxf)
        self.calibrate.setEnabled(chosen)
        self.anchor.pick.setEnabled(chosen)
        self.trace.setEnabled(chosen)
        self.sections['Preview'].setEnabled(chosen)
        self.completion.done.setText('Export DXF…' if dxf else 'Done')
        self.completion.done.setAccessibleName(self.completion.done.text())
        self.completion.apply.setVisible(not dxf)
        if not chosen:
            self.info.setText('Choose an image file.' if file else 'Choose an image above or select one in History.')
