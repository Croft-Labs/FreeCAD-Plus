# SPDX-License-Identifier: LGPL-2.1-or-later
"""Block anchors in normalized coordinates, measured from the lower left."""
import FreeCAD as App
from pivy import coin
from PySide6 import QtWidgets as W


def offset_summary(fields):
    """Round the collapsed summary only. Preserve full precision in editors."""
    from ..sketch_dimension import places
    parts = []
    for label, field in fields:
        unit = field.suffix().strip()
        factor = App.Units.Quantity('1 ' + unit).Value
        value = field.locale().toString(field.value() / factor, 'f', places(unit))
        parts.append(label + '  ' + value + ('°' if unit == 'deg' else ' ' + unit))
    return '     '.join(parts)


def plane_point(view, event, placement):
    """Project a viewport click onto the current plane, in world coordinates."""
    return viewport_plane_point(view, event.getPosition().getValue(), placement)


def viewport_plane_point(view, position, placement):
    """Project bottom-left device-pixel coordinates onto a world plane."""
    x, y = position
    origin = view.getPoint(int(x), int(y))
    camera = view.getCameraNode()
    direction = view.getCameraOrientation().multVec(App.Vector(0, 0, -1))
    if isinstance(camera, coin.SoPerspectiveCamera):
        center = App.Vector(*camera.position.getValue().getValue())
        direction, origin = origin - center, center
    normal = placement.Rotation.multVec(App.Vector(0, 0, 1))
    divisor = normal.dot(direction)
    if abs(divisor) < 1e-10:
        raise ValueError('Turn the view toward the plane before picking a point.')
    return origin + direction * (normal.dot(placement.Base - origin) / divisor)


class AnchorPicker(W.QWidget):
    """Preset or arbitrary normalized point. The host owns actual placement."""
    def __init__(self, target, *, show_location=False):
        super().__init__()
        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        choices = W.QHBoxLayout()
        self.preset = W.QRadioButton('Preset')
        self.custom = W.QRadioButton('Custom')
        choices.addWidget(self.preset)
        choices.addWidget(self.custom)
        choices.addStretch()
        layout.addLayout(choices)
        self.grid = AnchorGrid(show_label=not show_location)
        layout.addWidget(self.grid)
        row = W.QWidget()
        line = W.QHBoxLayout(row)
        line.setContentsMargins(0, 0, 0, 0)
        self.coordinates = W.QLineEdit()
        self.coordinates.setReadOnly(True)
        self.coordinates.setAccessibleName('Anchor coordinates')
        self.pick = W.QPushButton('Pick point')
        if not show_location:
            line.addWidget(self.coordinates, 1)
        line.addWidget(self.pick)
        layout.addWidget(row)
        self.location = None
        if show_location:
            self.location = W.QLabel()
            self.location.setAccessibleName('Anchor location')
            layout.addWidget(self.location)
            layout.addWidget(self.coordinates)
        hint = W.QLabel(f'Pick a point on the {target}. X and Y start at the lower left.')
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.custom.toggled.connect(self.grid.setHidden)
        self.custom.toggled.connect(row.setVisible)
        self.custom.toggled.connect(hint.setVisible)
        row.hide()
        hint.hide()
        self.preset.setChecked(True)

    def show_point(self, uv):
        self.coordinates.setText(f'X  {uv[0]*100:.2f}%     Y  {uv[1]*100:.2f}%')
        if self.location is not None:
            preset = self.grid.anchor.checkedButton()
            name = 'Picked point' if self.custom.isChecked() else preset.accessibleName()
            self.location.setText(f'Anchor: {name}')


class AnchorGrid(W.QWidget):
    def __init__(self, *, show_label=True):
        super().__init__()
        row = W.QHBoxLayout()
        self.setLayout(row)
        row.setContentsMargins(0, 0, 0, 0)
        grid = W.QGridLayout()
        grid.setSpacing(1)
        row.addLayout(grid)
        self.anchor = W.QButtonGroup(self)
        current = W.QLabel('Center') if show_label else None
        for i, name in enumerate(('Top left', 'Top center', 'Top right',
                                  'Middle left', 'Center', 'Middle right',
                                  'Bottom left', 'Bottom center', 'Bottom right')):
            button = W.QToolButton()
            button.setFixedSize(32, 26)
            button.setStyleSheet('QToolButton:checked { background: palette(highlight); color: palette(highlighted-text); border-radius: 3px; }')
            button.setCheckable(True)
            button.setText('●' if i == 4 else '○')
            button.setAccessibleName(name)
            button.setToolTip(name)
            button.toggled.connect(lambda checked, b=button: b.setText('●' if checked else '○'))
            if current is not None:
                button.toggled.connect(lambda checked, n=name: current.setText(n) if checked else None)
            self.anchor.addButton(button, i)
            grid.addWidget(button, i // 3, i % 3)
        self.anchor.button(4).setChecked(True)
        if current is not None:
            labels = W.QVBoxLayout()
            row.addSpacing(8)
            row.addLayout(labels, 1)
            labels.addStretch()
            labels.addWidget(W.QLabel('<b>Block anchor</b>'))
            labels.addWidget(current)
            labels.addStretch()
        else:
            row.addStretch(1)

    def point(self):
        index = self.anchor.checkedId()
        return [index % 3 / 2, 1 - (index // 3) / 2]

    def restore(self, uv):
        u, v = uv
        self.anchor.button(round((1-v)*2)*3 + round(u*2)).setChecked(True)
