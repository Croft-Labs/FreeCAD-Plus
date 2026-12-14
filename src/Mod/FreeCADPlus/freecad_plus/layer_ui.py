# SPDX-License-Identifier: LGPL-2.1-or-later
"""Design toolbar, non-modal Layers dock and History's separate visibility column."""
import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore as C, QtGui as G, QtWidgets as W

from . import document, layers, panel, toolbars, ui_modes

LAYER = C.Qt.UserRole + 8
ERRORS = (ValueError, RuntimeError, ReferenceError, KeyError)


def _controller():
    dock = panel._panel
    return dock.layers if dock and not dock._closed else None


def _dark(widget):
    # Windows' system palette can differ from the selected FreeCAD stylesheet.
    theme = App.ParamGet('User parameter:BaseApp/Preferences/MainWindow').GetString('Theme')
    return 'Dark' in theme or ('Light' not in theme and widget.palette().base().color().lightness() < 125)


def _icon():
    pix = G.QPixmap(32, 32)
    pix.fill(C.Qt.transparent)
    p = G.QPainter(pix)
    p.setRenderHint(G.QPainter.Antialiasing)
    p.setPen(G.QPen(G.QColor('#65737c'), 1.5))
    p.setBrush(G.QColor('#e4e9eb'))
    for y in (14, 8, 2):
        p.drawPolygon(G.QPolygon([C.QPoint(x, y + dy)
                                  for x, dy in ((2, 7), (16, 0), (30, 7), (16, 14))]))
    p.end()
    return G.QIcon(pix)


def append_controls(row):
    def menu_for(menu, move):
        menu.clear()
        controller = _controller()
        if controller:
            controller.fill_menu(menu, move)

    for i, title in enumerate(('Layers', 'Move to Layer', 'Change Active Layer')):
        button = W.QToolButton()
        button.setObjectName(('PlusLayers', 'PlusMoveToLayer', 'PlusChangeActiveLayer')[i])
        button.setAccessibleName(title)
        button.setText(title)
        button.setAutoRaise(True)
        button.setEnabled(False)
        if not i:
            button.setToolButtonStyle(C.Qt.ToolButtonTextBesideIcon)
            button.setIcon(_icon())
            button.clicked.connect(lambda: _controller() and _controller().open())
        else:
            button.setStyleSheet('QToolButton {padding-right: 10px;}')
            button.setPopupMode(W.QToolButton.InstantPopup)
            menu = W.QMenu(button)
            menu.aboutToShow.connect(lambda m=menu, move=i == 1: menu_for(m, move))
            button.setMenu(menu)
        row.addWidget(button)
    if panel._panel is not None:
        panel._panel.schedule()


def _button(text, tip):
    b = W.QToolButton()
    b.setText(text)
    b.setAutoRaise(True)
    b.setToolTip(tip)
    b.setAccessibleName(tip)
    return b


class LayerDelegate(W.QStyledItemDelegate):
    def paint(self, painter, option, index):
        layer = index.data(LAYER)
        if layer is None:
            return
        painter.save()
        r = option.rect.adjusted(1, 1, -2, -1)
        dark = _dark(self.parent())
        ink = G.QColor('#dbe5ef' if dark else '#425769')
        painter.setPen(C.Qt.NoPen)
        painter.setBrush(G.QColor('#36434d' if dark else '#e8edf2'))
        painter.drawRoundedRect(r, 3, 3)
        painter.setPen(ink)
        font = G.QFont(option.font)
        font.setBold(not layer.shown)
        font.setPointSizeF(max(8., font.pointSizeF() - .75))
        painter.setFont(font)
        label = r.adjusted(3, 0, -20, 0)
        name = painter.fontMetrics().elidedText(layer.name, C.Qt.ElideRight, max(0, label.width()))
        painter.drawText(label, C.Qt.AlignVCenter | C.Qt.AlignLeft, name)
        eye = panel._eye_icon(layer.shown, ink)
        eye.paint(painter, C.QRect(r.right()-18, r.center().y()-8, 18, 18))
        painter.restore()


class LayerDock(W.QDockWidget):
    def __init__(self, controller):
        super().__init__('Layers', controller.window)
        self.owner = controller
        self.setMinimumWidth(260)
        self.setObjectName('FreeCADPlusLayers')
        self.setAllowedAreas(C.Qt.LeftDockWidgetArea | C.Qt.RightDockWidgetArea)
        header = W.QWidget()
        header.setFixedHeight(max(28, header.fontMetrics().height()+10))
        header.setAutoFillBackground(True)
        header.setObjectName('LayersTitle')
        if not _dark(self):
            header.setStyleSheet('QWidget#LayersTitle {background:#edf1f5; border-top:1px solid #c4ccd4;}')
        bar = W.QHBoxLayout(header)
        bar.setContentsMargins(3, 0, 4, 0)
        bar.setSpacing(3)
        self.fold = _button('Layers', 'Expand or collapse Layers')
        self.fold.setToolButtonStyle(C.Qt.ToolButtonTextBesideIcon)
        self.fold.setIconSize(C.QSize(12, 12))
        self.fold.setStyleSheet('font-weight:600; background:transparent; border:none; padding:2px;')
        self.fold.clicked.connect(controller.toggle)
        bar.addWidget(self.fold)
        self.summary = W.QLabel()
        self.summary.setAlignment(C.Qt.AlignCenter)
        self.summary.setSizePolicy(W.QSizePolicy.Ignored, W.QSizePolicy.Preferred)
        bar.addWidget(self.summary, 1)
        self.show_all = _button('Show', 'Show hidden layers')
        self.show_all.setStyleSheet('padding:2px 7px; border:1px solid #abc2d6; border-radius:3px;')
        self.show_all.clicked.connect(lambda: controller.run(lambda model: model.show_all()))
        bar.addWidget(self.show_all)
        self.more = _button('⋯', 'Layer options')
        self.more.setStyleSheet('font-size:16px; padding:0 3px; border:none; background:transparent;')
        self.more.clicked.connect(self.options)
        bar.addWidget(self.more)
        self.setTitleBarWidget(header)
        self.table = W.QTreeWidget()
        self.table.setObjectName('PlusLayerList')
        self.table.setColumnCount(4)
        self.table.setHeaderHidden(True)
        if not _dark(self):
            self.table.setStyleSheet('QTreeWidget {background:#fafafa; border:0;}'
                                     'QTreeWidget::item {border-top:1px solid #e1e5e8;}')
        self.table.setRootIsDecorated(False)
        self.table.setHorizontalScrollBarPolicy(C.Qt.ScrollBarAlwaysOff)
        self.table.setIconSize(C.QSize(21, 21))
        self.table.header().setStretchLastSection(False)
        for i, width in ((0, 27), (2, 61), (3, 31)):
            self.table.header().setSectionResizeMode(i, W.QHeaderView.Fixed)
            self.table.setColumnWidth(i, width)
        self.table.header().setSectionResizeMode(1, W.QHeaderView.Stretch)
        self.table.setContextMenuPolicy(C.Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.options)
        self.table.itemClicked.connect(self.click)
        self.table.itemDoubleClicked.connect(self.activate)
        self.table.installEventFilter(self)
        self.setWidget(self.table)
        self.last = None

    def closeEvent(self, event):
        self.owner.dismiss()
        event.ignore()

    def eventFilter(self, obj, event):
        if obj == self.table and event.type() == C.QEvent.KeyPress:
            item = obj.currentItem()
            if item and event.key() in (C.Qt.Key_Return, C.Qt.Key_Enter, C.Qt.Key_Space):
                if event.key() == C.Qt.Key_Space:
                    self.click(item, 0)
                else:
                    self.activate(item, 1)
                return True
        return super().eventFilter(obj, event)

    def options(self, *args):
        item = self.table.currentItem()
        key = item.data(0, LAYER) if item else self.owner.model.active
        self.owner.options(key, self.more.mapToGlobal(self.more.rect().bottomLeft())
                           if self.sender() == self.more else G.QCursor.pos())

    def click(self, item, column):
        if column == 0:
            key = item.data(0, LAYER)
            self.owner.run(lambda model: self.owner.toggle_eye(model, key))

    def activate(self, item, column):
        if column != 0:
            key = item.data(0, LAYER)
            self.owner.run(lambda model: self.owner.activate(model, key))

    def update_rows(self, model, expanded):
        hidden = [row.name for row in model.rows.values() if not row.shown]
        text = ('All shown' if not hidden else hidden[0] + ' hidden' if len(hidden) == 1
                else f'{len(hidden)} hidden')
        self.summary.setText(text if len(text) < 20 else '1 hidden')
        self.summary.setToolTip(', '.join(hidden) if hidden else text)
        self.summary.setStyleSheet('font-weight:600;' if hidden else '')
        self.show_all.setVisible(bool(hidden))
        self.show_all.setText('Show' if len(hidden) == 1 else 'Show all')
        self.more.setVisible(expanded or not hidden)
        self.fold.setArrowType(C.Qt.DownArrow if expanded else C.Qt.RightArrow)
        rows = (model.root.Document.Name, tuple(model.rows.values()), model.active,
                model.counts, expanded)
        if self.last == rows:
            return
        self.last = rows
        old = self.table.currentItem()
        selected = old.data(0, LAYER) if old else None
        self.table.clear()
        height = max(25, self.fontMetrics().height()+7)
        for key, layer in model.rows.items():
            active = key == model.active
            status = '✓ Active' if active else '' if layer.shown else 'Hidden'
            item = W.QTreeWidgetItem(self.table, ['', layer.name, status, str(model.counts[key])])
            item.setData(0, LAYER, key)
            item.setToolTip(0, ('Hide ' if layer.shown else 'Show ') + layer.name)
            item.setToolTip(3, f'{model.counts[key]} objects')
            item.setIcon(0, panel._eye_icon(layer.shown, self.palette().text().color()))
            item.setSizeHint(0, C.QSize(27, height))
            item.setTextAlignment(3, C.Qt.AlignCenter)
            if active:
                font = item.font(1)
                font.setBold(True)
                item.setFont(1, font)
                item.setFont(2, font)
                item.setForeground(2, G.QBrush(G.QColor('#218451')))
            if selected == key:
                self.table.setCurrentItem(item)
        body = min(4, len(model.rows))*height + self.table.frameWidth()*2 if expanded else 0
        self.table.setVisible(expanded)
        self.table.setFixedHeight(body)
        self.setFixedHeight(body + self.titleBarWidget().height())


class LayerController:
    def __init__(self, components):
        self.components = components
        self.window = Gui.getMainWindow()
        self.history = components.trees[2]
        self.dock = self.model = self.binding = None
        self.forced = False
        self.delegate = None
        self.prefs = App.ParamGet('User parameter:BaseApp/Preferences/FreeCADPlus/Layers')
        self.expanded = self.prefs.GetBool('Expanded', False)
        self.closed = self.prefs.GetBool('Closed', False)

    def dispose(self):
        if self.dock:
            self.dock.hide()
            self.window.removeDockWidget(self.dock)
            self.dock.deleteLater()
            self.dock = None

    def sync(self, binding, active):
        doc = (active.Document if active else binding[0]) if binding else None
        if self.binding != (binding, doc):
            self.forced = False
        self.binding = binding, doc
        was_custom = self.model and len(self.model.rows) > 1
        self.model = layers.Catalog(document.validate(doc)) if doc else None
        enabled = self.model and len(self.model.rows) > 1
        if was_custom and not enabled:
            self.forced = False
        self.update_history(bool(enabled and active))
        self.present()

    def update_history(self, enabled):
        tree = self.history
        if self.delegate is None:
            if not enabled:
                return
            tree.setColumnCount(3)
            tree.header().setSectionResizeMode(2, W.QHeaderView.Interactive)
            tree.setColumnWidth(2, self.prefs.GetInt('ColumnWidth', 84))
            tree.header().sectionResized.connect(self.resized)
            tree.setHeaderLabels(['Object', '', 'Layer'])
            tree.header().setDefaultAlignment(C.Qt.AlignLeft | C.Qt.AlignVCenter)
            if not _dark(tree):
                tree.header().setStyleSheet('QHeaderView::section {background:#e3e8ee;'
                                            'color:#334655; font-weight:600; padding:2px 5px;'
                                            'border:0; border-bottom:1px solid #c8d1da;}')
            self.delegate = LayerDelegate(tree)
            tree.setItemDelegateForColumn(2, self.delegate)
        tree.setHeaderHidden(not enabled)
        tree.setColumnHidden(2, not enabled)
        if not enabled:
            return
        for item in self.components._maps[2].values():
            row = item.data(0, panel._ROLE)
            layer = None
            if row.kind == 'history':
                obj = panel.lookup(row.ref)
                if obj in self.model.units:
                    layer = self.model.rows[self.model.key(obj)]
            item.setData(2, LAYER, layer)
            hint = ''
            if layer:
                hint = layer.name + (' layer shown' if layer.shown else ' layer hidden')
                if not layer.shown:
                    hint += '. Click to show the layer.'
            item.setToolTip(2, hint)
            item.setData(2, C.Qt.AccessibleTextRole, hint)

    def resized(self, index, old, width):
        if index == 2 and width > 0:
            self.prefs.SetInt('ColumnWidth', width)

    def present(self):
        design = (ui_modes.modes()[0] == 'Plus' and toolbars._controller
                  and toolbars._controller.mode_workbench == 'PartDesignWorkbench')
        show = bool(self.model and design and not self.closed
                    and (self.forced or len(self.model.rows) > 1))
        if show and self.dock is None:
            self.dock = LayerDock(self)
            width = self.components.width()
            self.window.splitDockWidget(self.components, self.dock, C.Qt.Vertical)
            self.window.resizeDocks([self.components], [width], C.Qt.Horizontal)
        if self.dock:
            if show:
                self.dock.update_rows(self.model, self.expanded)
            self.dock.setVisible(show)
        self.selection_changed()

    def open(self):
        if self.model:
            self.closed, self.forced, self.expanded = False, True, True
            self.prefs.SetBool('Closed', False)
            self.present()
            self.dock.raise_()

    def toggle(self):
        self.expanded = not self.expanded
        self.prefs.SetBool('Expanded', self.expanded)
        self.present()

    def dismiss(self):
        self.closed = True
        self.prefs.SetBool('Closed', True)
        self.present()

    def selected(self, model):
        picks = []
        for entry in Gui.Selection.getSelectionEx('', 0):
            for sub in entry.SubElementNames or ('',):
                obj = entry.Object.getSubObject(sub, 1) if sub else entry.Object
                picks.append(obj)
        return model.checked(picks)

    def selection_changed(self):
        ribbon = toolbars._controller
        if not ribbon or not ribbon.enabled:
            return
        controls = ribbon.common
        button = controls.findChild(W.QToolButton, 'PlusLayers')
        if button is None:
            return
        pick = controls.findChild(W.QToolButton, 'PlusMoveToLayer')
        active = controls.findChild(W.QToolButton, 'PlusChangeActiveLayer')
        button.setEnabled(self.model is not None)
        active.setEnabled(self.model is not None)
        pick.setEnabled(False)
        hidden = sum(not r.shown for r in self.model.rows.values()) if self.model else 0
        button.setText(f'Layers  ·  {hidden} hidden' if hidden and self.closed else 'Layers')
        active.setToolTip('Active layer: ' + self.model.rows[self.model.active].name
                          if self.model else 'Change Active Layer')
        if self.model and len(self.model.rows) > 1:
            try:
                pick.setEnabled(bool(self.selected(self.model)))
            except ERRORS:
                pass

    def current(self):
        binding, doc = self.binding
        if not self.model or not binding or binding != self.components._current():
            raise ValueError('The current document changed. Reopen Layers.')
        owner, _ = self.components._context(*binding)
        if (owner.Document if owner else binding[0]) != doc:
            raise ValueError('The edited part changed. Reopen Layers.')
        if App.getActiveTransaction() or doc.HasPendingTransaction or Gui.Control.activeDialog():
            raise ValueError('Finish the current operation before changing layers.')
        return layers.Catalog(document.validate(doc))

    def run(self, fn):
        try:
            fn(self.current())
            self.components.schedule()
        except ERRORS as exc:
            self.components._message(str(exc))

    def fill_menu(self, menu, move):
        try:
            model = self.current()
            selection = self.selected(model) if move else ()
        except ERRORS as exc:
            menu.addAction(str(exc)).setEnabled(False)
            return
        if move:
            n = len(selection)
            menu.addAction(f'Move {n} object' + ('s' if n != 1 else '')).setEnabled(False)
            menu.addSeparator()
        for key, layer in model.rows.items():
            title = layer.name.replace('&', '&&') + ('' if layer.shown else ' (hidden)')
            if move:
                same = all(model.key(obj) == key for obj in selection)
                action = menu.addAction(title + (' (current)' if same else ''))
                action.setEnabled(not same)
                action.triggered.connect(lambda checked=False, k=key:
                    self.run(lambda m: self.move(m, selection, k)))
            else:
                action = menu.addAction(title)
                action.setCheckable(True)
                action.setChecked(key == model.active)
                action.triggered.connect(lambda checked=False, k=key:
                    self.run(lambda m: self.activate(m, k)))

    def confirm(self, title, message):
        dialog = W.QMessageBox(W.QMessageBox.Question, title, message, parent=self.window)
        dialog.setTextFormat(C.Qt.PlainText)
        yes = dialog.addButton(title.replace('&', '&&'), W.QMessageBox.AcceptRole)
        cancel = dialog.addButton(W.QMessageBox.Cancel)
        dialog.setDefaultButton(cancel)
        dialog.exec()
        approved = dialog.clickedButton() == yes
        dialog.deleteLater()
        return approved

    def move(self, model, selection, key):
        row = model.rows[key]
        if not row.shown and not self.confirm('Move to hidden layer',
                                             f'Moving to {row.name} will hide the selected objects.'):
            return
        n = model.move(selection, key)
        self.window.statusBar().showMessage(f'Moved {n} to {row.name}', 3500)

    def activate(self, model, key):
        row = model.rows[key]
        if row.shown or self.confirm('Show and activate', f'Show {row.name} and make it active?'):
            model.activate(key)

    def toggle_eye(self, model, key):
        row = model.rows[key]
        other = layers.BASE
        if model.active == key:
            other = next((k for k in model.rows if k != key), None)
            if not other:
                raise ValueError('Create another layer before hiding Base.')
            if not self.confirm('Hide active layer',
                                f'Hide {row.name} and make {model.rows[other].name} visible and active?'):
                return
        model.visibility(key, not row.shown, switch_to=other)

    def options(self, key, point):
        if not self.model or key not in self.model.rows:
            return
        menu = W.QMenu(self.window)
        try:
            menu.addAction('New layer…', lambda: self.run(lambda m: self.name_dialog(m)))
            rename = menu.addAction('Rename…')
            rename.setEnabled(key != layers.BASE)
            rename.triggered.connect(lambda: self.run(lambda m: self.name_dialog(m, key)))
            delete = menu.addAction('Delete…')
            delete.setEnabled(key != layers.BASE)
            delete.triggered.connect(lambda: self.run(lambda m: self.delete(m, key)))
            menu.addSeparator()
            activate = menu.addAction('Set Active')
            activate.setEnabled(key != self.model.active)
            activate.triggered.connect(lambda: self.run(lambda m: self.activate(m, key)))
            try:
                selection = self.selected(self.model)
            except ERRORS:
                selection = ()
            n = len(selection)
            title = f'Move {n} object' + ('s' if n != 1 else '') + ' to ' + self.model.rows[key].name
            move = menu.addAction(title)
            move.setEnabled(bool(n))
            move.triggered.connect(lambda: self.run(lambda m: self.move(m, selection, key)))
            menu.addSeparator()
            menu.addAction('Close Layers', self.dismiss)
            menu.exec(point)
        finally:
            menu.deleteLater()

    def name_dialog(self, model, key=None):
        dialog = W.QDialog(self.window)
        dialog.setWindowTitle('Rename layer' if key else 'New layer')
        layout = W.QVBoxLayout(dialog)
        layout.addWidget(W.QLabel('Name'))
        name = W.QLineEdit(model.rows[key].name if key else '')
        name.setMinimumWidth(275)
        layout.addWidget(name)
        name.selectAll()
        activate = W.QCheckBox('Make this layer active')
        if not key:
            layout.addWidget(activate)
        error = W.QLabel()
        error.setTextFormat(C.Qt.PlainText)
        error.setWordWrap(True)
        layout.addWidget(error)
        buttons = W.QDialogButtonBox(W.QDialogButtonBox.Ok | W.QDialogButtonBox.Cancel)
        buttons.button(W.QDialogButtonBox.Ok).setText('Rename layer' if key else 'Create layer')
        layout.addWidget(buttons)
        def save():
            try:
                if key:
                    model.rename(key, name.text())
                else:
                    model.create(name.text(), activate.isChecked())
                dialog.accept()
            except ERRORS as exc:
                error.setText(str(exc))
                name.setFocus()
        buttons.accepted.connect(save)
        buttons.rejected.connect(dialog.reject)
        dialog.exec()
        dialog.deleteLater()

    def delete(self, model, key):
        members = [obj.Label for obj in dict.fromkeys(model.units.values()) if model.key(obj) == key]
        affected = ', '.join(members[:4]) + ('…' if len(members) > 4 else '')
        details = f'Move {affected} to Base. Geometry will be kept.' if members else 'This layer is empty.'
        if self.confirm('Delete layer', f'Delete {model.rows[key].name}?\n{details}'):
            model.delete(key)

    def history_key(self, event):
        item = self.history.currentItem()
        if not item or self.history.currentColumn() != 2 or event.key() not in (
                C.Qt.Key_Space, C.Qt.Key_Enter, C.Qt.Key_Return):
            return False
        event.accept()
        if event.type() == C.QEvent.KeyPress and not event.isAutoRepeat():
            self.history_action(item)
        return True

    def explain_hidden(self, item):
        if self.delegate and not self.history.isColumnHidden(2):
            layer = item.data(2, LAYER)
            if layer and not layer.shown and item.data(0, panel._ROLE).visible:
                self.history_action(item)
                return True
        return False

    def history_action(self, item):
        layer = item.data(2, LAYER)
        if not layer:
            return
        row = item.data(0, panel._ROLE)
        def apply(model):
            obj = panel.lookup(row.ref)
            if obj not in model.units or model.key(obj) != layer.key or model.rows[layer.key] != layer:
                raise ValueError('The layer changed. Select the item again.')
            if layer.shown:
                self.open()
                for i in range(self.dock.table.topLevelItemCount()):
                    target = self.dock.table.topLevelItem(i)
                    if target.data(0, LAYER) == layer.key:
                        self.dock.table.setCurrentItem(target)
                        break
            elif self.confirm('Show ' + layer.name,
                              f'{obj.Label} is hidden by the {layer.name} layer.\n'
                              f'Showing this layer affects {model.counts[layer.key]} objects.'):
                model.visibility(layer.key, True)
        self.run(apply)
