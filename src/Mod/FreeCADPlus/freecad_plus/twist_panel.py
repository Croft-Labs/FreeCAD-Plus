# SPDX-License-Identifier: LGPL-2.1-or-later
"""Optional twist stations for ordered Loft profiles and Sweep paths."""
import json

from PySide6 import QtCore, QtWidgets

from . import sweep
from .section_twist import decode
from .task_panel import Issue


class StationValue(QtWidgets.QDoubleSpinBox):
    def textFromValue(self, value):
        # Display only significant decimal places while retaining field precision.
        return self.locale().toString(value, 'f', self.decimals()).rstrip('0').rstrip(self.locale().decimalPoint())


class TwistPanel:
    def configure_adapter(self):
        super().configure_adapter()
        self.by_distance = self.engine is sweep
        layout = self.form.layout()
        section = self.section(layout, 'Twist', False)
        layout.removeWidget(section)
        layout.insertWidget(layout.indexOf(self.preview), section)
        self.twist_enabled = QtWidgets.QCheckBox(
            'Set angle along path' if self.by_distance else 'Set angle by profile')
        section.layout.addWidget(self.twist_enabled)
        table = self.twist_table = QtWidgets.QTableWidget(0, 2)
        table.setObjectName('TwistStations')
        table.setHorizontalHeaderLabels(['Distance along path' if self.by_distance else 'Profile', 'Angle'])
        table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
        table.verticalHeader().hide()
        table.setMinimumHeight(135)
        table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        table.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        section.layout.addWidget(table)
        self.twist_buttons = []
        if self.by_distance:
            actions = QtWidgets.QHBoxLayout()
            section.layout.addLayout(actions)
            for title, callback in [('Add station', self.add_station), ('Remove', self.remove_station)]:
                button = QtWidgets.QPushButton(title)
                button.clicked.connect(callback)
                actions.addWidget(button)
                self.twist_buttons.append(button)
        self.twist_enabled.toggled.connect(self.toggle_twist)
        self.toggle_twist(False)

    def path_length(self):
        try:
            return sweep.path_wire(self.owner, sweep.path_references(self.links)).Length
        except (RuntimeError, ValueError, KeyError):
            return 0.

    def toggle_twist(self, checked):
        self.twist_table.setVisible(checked)
        for button in self.twist_buttons:
            button.setVisible(checked)
        if checked and self.by_distance and not self.twist_table.rowCount():
            self.station(0., 0.)
            length = self.path_length()
            if length:
                self.station(length, 0.)
        self.sync_twist()
        self.changed()

    def spin(self, row, column, value):
        field = StationValue()
        distance = column == 0
        field.setRange(0 if distance else -1e6, 1e9 if distance else 1e6)
        field.setDecimals(7 if distance else 5)
        field.setSuffix(' mm' if distance else '°')
        field.setKeyboardTracking(False)
        field.setValue(value)
        if self.by_distance:
            field.valueChanged.connect(self.changed)
        self.twist_table.setCellWidget(row, column, field)

    def station(self, distance, angle):
        row = next((i for i, (d, _) in enumerate(self.table_values()) if distance < d),
                   self.twist_table.rowCount())
        self.twist_table.insertRow(row)
        self.spin(row, 0, distance)
        self.spin(row, 1, angle)
        self.twist_table.selectRow(row)

    def add_station(self):
        rows = sorted(self.table_values())
        if not rows:
            self.station(0., 0.)
        elif len(rows) == 1:
            d, a = rows[0]
            self.station((self.path_length() or 1.) if d == 0 else 0., a)
        else:
            left, right = max(zip(rows, rows[1:]), key=lambda pair: pair[1][0]-pair[0][0])
            self.station((left[0]+right[0])/2, (left[1]+right[1])/2)
        self.changed()

    def remove_station(self):
        index = self.twist_table.currentRow()
        if index >= 0:
            self.twist_table.removeRow(index)
            if not self.twist_table.rowCount():
                self.twist_enabled.setChecked(False)
            self.changed()

    def table_values(self):
        table = self.twist_table
        if self.by_distance:
            return [[table.cellWidget(i, j).value() for j in range(2)] for i in range(table.rowCount())]
        return [row.get('angle', 0.) for row in self.profile_rows if row['source']]

    def sync_twist(self):
        if self.by_distance or not self.twist_enabled.isChecked():
            return
        table = self.twist_table
        rows = [row for row in self.profile_rows if row['source']]
        table.setRowCount(0)
        for i, row in enumerate(rows):
            table.insertRow(i)
            obj, sub = row['source']
            label = obj.Label + (' · ' + sub if sub else '') if obj else 'Missing profile'
            item = QtWidgets.QTableWidgetItem(label)
            item.setFlags(item.flags() & ~QtCore.Qt.ItemIsEditable)
            table.setItem(i, 0, item)
            self.spin(i, 1, row.get('angle', 0.))
            field = table.cellWidget(i, 1)
            field.valueChanged.connect(lambda angle, row=row: self.profile_angle(row, angle))

    def profile_angle(self, row, angle):
        row['angle'] = angle
        self.changed()

    def refresh_fields(self):
        super().refresh_fields()
        self.sync_twist()

    def settings(self):
        values = super().settings()
        values['twist'] = json.dumps(self.table_values()) if self.twist_enabled.isChecked() else ''
        return values

    def load_feature(self, feature):
        super().load_feature(feature)
        data = decode(self.engine.settings(feature)['twist'])
        if self.by_distance:
            for d, angle in data:
                self.station(d, angle)
        else:
            for row, angle in zip(self.profile_rows, data):
                row['angle'] = angle
        self.twist_enabled.setChecked(bool(data))

    def reset_after_apply(self):
        self.twist_enabled.setChecked(False)
        self.twist_table.setRowCount(0)
        super().reset_after_apply()

    def geometry_issue(self, error):
        if str(error).startswith('Twist:'):
            return Issue(str(error), 'Twist')
        return super().geometry_issue(error)
