# SPDX-License-Identifier: LGPL-2.1-or-later
"""The same four editable/read-only fields in both FreeCAD PLM browsers."""
import sqlite3

from PySide6 import QtCore as C, QtGui as G, QtWidgets as W

from croft_plm.widget import WorkspaceTab
from . import plm_purchasing as data, procurement
from dataclasses import replace


HEADERS = ('Product link', 'Pack cost', 'Items/pack', 'Cost/item')
KEY = C.Qt.UserRole + 42
LABEL = KEY + 1
ERRORS = (ValueError, OSError, sqlite3.Error)


class Columns(W.QStyledItemDelegate):
    """Keep the original revision selection and double-click actions on all other columns."""
    changed = C.Signal()

    def __init__(self, view, catalog):
        super().__init__(view)
        self.view, self.catalog = view, catalog
        self.viewport = view.viewport()
        view.destroyed.connect(self._closed)
        self.start = None
        self.records = {}
        self.inherited = {}
        view.installEventFilter(self)
        view.viewport().installEventFilter(self)
        view.clicked.connect(self.click)

    def _closed(self, *args):
        self.view = self.viewport = self.start = None

    def load(self, start):
        self.start = start
        if start is None:
            return
        for col in range(start, start + len(HEADERS)):
            self.view.setItemDelegateForColumn(col, self)
        self.records = data.purchases(self.catalog)
        self.inherited = {}
        for pid,record in procurement.read(self.catalog).items():
            if not record.source:continue
            source=self.catalog.revision(record.source)['part_id']
            url=self.records.get((source,None),data.Purchase()).url
            if url:self.inherited[pid,None]=url

    def displayed(self, identity):
        value=self.records.get(identity,data.Purchase())
        if not value.url and identity in self.inherited:
            return replace(value,url=self.inherited[identity])
        return value

    def fill(self, first, row):
        model = self.view.model()
        identity = data.key(row)
        value = self.displayed(identity)
        labels = value.cells()
        hints = [value.url or 'Product URL', 'Price for one pack in USD', 'Number of items in one pack',
                 'Pack cost divided by items per pack']
        for offset, raw in enumerate((labels[0], value.cost, value.count, value.each)):
            col = self.start + offset
            index = first.siblingAtColumn(col)
            # Numeric Qt values also give the existing header sort a numeric key.
            if offset in (1, 3) and raw is not None:
                raw = float(raw)
            model.setData(index, raw, C.Qt.DisplayRole)
            model.setData(index, identity, KEY)
            model.setData(index, labels[offset], LABEL)
            model.setData(index, labels[offset], C.Qt.AccessibleTextRole)
            model.setData(index, int(C.Qt.AlignCenter), C.Qt.TextAlignmentRole)
            link = '#78c9ff' if self.view.palette().base().color().lightness() < 128 else '#12679e'
            color = '#8494a4' if labels[offset] == '—' else link if offset == 0 else None
            model.setData(index, G.QBrush(G.QColor(color)) if color else None, C.Qt.ForegroundRole)
            if offset == 0:
                font = self.view.font()
                font.setUnderline(bool(value.url))
                model.setData(index, font, C.Qt.FontRole)
            hint = hints[offset]
            if offset < 3 and not self.catalog.read_only:
                if offset==0 and identity in self.inherited and not self.records.get(identity,data.Purchase()).url:
                    hint += '\nInherited from the purchased source. Clear an override to restore it.'
                hint += '\nF2 to edit or Ctrl+V to paste. Clear to remove.'
            model.setData(index, hint, C.Qt.ToolTipRole)

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        if index.data(LABEL) is not None:
            option.text = index.data(LABEL)
            option.features |= W.QStyleOptionViewItem.HasDisplay

    def click(self, index):
        if (index.column() == self.start and index.data(KEY)
                and not W.QApplication.keyboardModifiers() & C.Qt.ControlModifier):
            url = self.displayed(index.data(KEY)).url
            if url and not G.QDesktopServices.openUrl(C.QUrl(url)):
                self.error('The product link could not be opened.')

    def error(self, message):
        W.QMessageBox.warning(self.view, 'Purchasing details', str(message))

    def commit_text(self, index, raw):
        identity = index.data(KEY)
        previous = self.records.get(identity, data.Purchase())
        try:
            value = previous.edited(index.column() - self.start, raw)
            if value != previous:
                data.save(self.catalog, identity, previous, value)
                self.changed.emit()
        except ERRORS as error:
            self.error(error)

    def createEditor(self, parent, option, index):
        if self.catalog.read_only or not index.data(KEY) or index.column() - self.start >= 3:
            return None
        return W.QLineEdit(parent)

    def setEditorData(self, editor, index):
        value = self.records.get(index.data(KEY), data.Purchase())
        raw = (value.url, value.cost, value.count)[index.column() - self.start]
        editor.setText('' if raw is None else str(raw))
        editor.selectAll()

    def setModelData(self, editor, model, index):
        self.commit_text(index, editor.text())

    def eventFilter(self, obj, event):
        # Viewport and editor teardown can outlive the wrapped C++ tree.
        if self.view is None:
            return False
        if obj is not self.view and obj is not self.viewport:
            return super().eventFilter(obj, event)
        if self.start is None:
            return False
        double = event.type() == C.QEvent.MouseButtonDblClick and event.button() == C.Qt.LeftButton
        if not double and event.type() != C.QEvent.KeyPress:
            return False
        # Return can bubble from QLineEdit while Qt is queuing its commit.
        # Do not start another editor or follow the link being entered.
        if self.view.state() == W.QAbstractItemView.EditingState:
            return not double and event.key() in (C.Qt.Key_Return, C.Qt.Key_Enter)
        index = self.view.indexAt(event.position().toPoint()) if double else self.view.currentIndex()
        if not index.isValid() or not index.data(KEY):
            return False
        offset = index.column() - self.start
        if not double and event.matches(G.QKeySequence.Copy):
            value = self.displayed(index.data(KEY))
            W.QApplication.clipboard().setText(value.url if not offset else index.data(LABEL))
            return True
        if not double and event.key() in (C.Qt.Key_Return, C.Qt.Key_Enter):
            if offset == 0 and self.displayed(index.data(KEY)).url:
                self.click(index)
            elif offset < 3 and not self.catalog.read_only:
                self.view.edit(index)
            return True
        if not self.catalog.read_only and offset < 3:
            if not double and event.matches(G.QKeySequence.Paste):
                self.commit_text(index, W.QApplication.clipboard().text())
                return True
            if double or event.key() == C.Qt.Key_F2:
                # Clicking an existing link opens it. F2 edits the underlying URL.
                if not double or offset or not self.displayed(index.data(KEY)).url:
                    self.view.edit(index)
                return True
        return double


class PurchasingTab(WorkspaceTab):
    """FreeCAD extension of the unchanged shared Croft workspace."""

    def refresh(self, reset=False):
        super().refresh(reset)
        if not hasattr(self, 'pricing') or self.pricing.view is not self.tree:
            self.pricing = Columns(self.tree, self.w.c)
        if self.view not in ('Components', 'All files', 'Related files'):
            self.pricing.load(None)
            return
        first = self.tree.columnCount()
        self.tree.setColumnCount(first + len(HEADERS))
        self.pricing.load(first)
        header = self.tree.headerItem()
        for offset, (name, width) in enumerate(zip(HEADERS, (98, 88, 94, 90))):
            col = first + offset
            header.setText(col, name)
            header.setTextAlignment(col, C.Qt.AlignCenter)
            self.tree.setColumnWidth(col, width)
        # Preserve usable part names even when the pane needs horizontal scrolling.
        self.fit_name()
        iterator = W.QTreeWidgetItemIterator(self.tree)
        while iterator.value():
            node = iterator.value()
            node.setFlags(node.flags() | C.Qt.ItemIsEditable)
            self.pricing.fill(self.tree.indexFromItem(node), node.data(0, C.Qt.UserRole))
            iterator += 1

    def fit_name(self):
        fixed = sum(self.tree.columnWidth(c) for c in range(self.tree.columnCount()) if c != 1)
        if self.tree.viewport().width() >= fixed + 190:
            self.tree.header().setSectionResizeMode(1, W.QHeaderView.Stretch)
        else:
            self.tree.header().setSectionResizeMode(1, W.QHeaderView.Interactive)
            self.tree.setColumnWidth(1, 190)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, 'pricing') and self.pricing.start is not None:
            self.fit_name()

    def poll(self):
        if self.tree.state() != W.QAbstractItemView.EditingState:
            super().poll()
