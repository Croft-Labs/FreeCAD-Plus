# SPDX-License-Identifier: LGPL-2.1-or-later
"""Two display columns. Tree clients still find labels and row identities at index 0."""
from PySide6 import QtCore, QtGui, QtWidgets

from . import naming, part_identity

NAME, NUMBER = 0, 1
PART_ROWS = frozenset(("model", "assembly", "occurrence", "instance_group", "unused"))
ASC, DESC = QtCore.Qt.AscendingOrder, QtCore.Qt.DescendingOrder


def caption(number, revision):
    return f"{number} · {revision}" if revision else number


def status_icon(icon, status, *, badge_only=False):
    """Retain the component glyph and add a color-and-shape lifecycle badge."""
    if not status:
        return icon
    pixels = 24 if badge_only else 40
    pixmap = QtGui.QPixmap(pixels, pixels)
    pixmap.setDevicePixelRatio(2)
    pixmap.fill(QtCore.Qt.transparent)
    painter = QtGui.QPainter(pixmap)
    painter.setRenderHint(QtGui.QPainter.Antialiasing)
    if badge_only:
        painter.translate(-9, -9)
    else:
        icon.paint(painter, QtCore.QRect(0, 0, 17, 17))
    color = {'checkout': '#8ed4ff', 'draft': '#ffcd79', 'released': '#a7e6ae'}.get(status, '#c5cbd4')
    painter.setPen(QtGui.QPen(QtGui.QColor('#283341'), 0.8))
    painter.setBrush(QtGui.QColor(color))
    painter.drawRoundedRect(QtCore.QRectF(9.5, 9.5, 10, 10), 2, 2)
    mark = QtGui.QPen(QtGui.QColor('#152735'), 1.35)
    mark.setCapStyle(QtCore.Qt.RoundCap)
    painter.setPen(mark)
    if status == 'checkout':
        painter.drawLine(12, 17, 17, 12)
        painter.drawLine(13, 12, 17, 12)
        painter.drawLine(17, 12, 17, 16)
    elif status == 'released':
        painter.drawLine(12, 14, 14, 16)
        painter.drawLine(14, 16, 17, 12)
    elif status == 'draft':
        painter.setBrush(QtGui.QColor('#152735'))
        painter.drawEllipse(QtCore.QPointF(14.5, 14.5), 1, 1)
    else:
        painter.drawLine(12, 15, 17, 15)
    painter.end()
    return QtGui.QIcon(pixmap)


def status_legend(parent):
    legend = QtWidgets.QWidget(parent)
    layout = QtWidgets.QHBoxLayout(legend)
    layout.setContentsMargins(4, 0, 4, 0)
    layout.setSpacing(5)
    for status, text in (('checkout', 'Checked out'), ('draft', 'Draft'), ('released', 'Released')):
        icon = QtWidgets.QLabel()
        icon.setPixmap(status_icon(QtGui.QIcon(), status, badge_only=True).pixmap(12, 12))
        layout.addWidget(icon)
        layout.addWidget(QtWidgets.QLabel(text))
    layout.addStretch()
    return legend


def configure(panel, tree, assembly):
    tree.setIconSize(QtCore.QSize(20, 20))
    tree.setColumnCount(2)
    tree.setHeaderLabels(["Part Name", "Part Number"])
    tree.setHeaderHidden(False)
    tree.setAlternatingRowColors(True)
    tree.setStyleSheet("QTreeView::item { min-height: 26px; }")
    tree.setTreePosition(NUMBER)
    tree.setIndentation(16)
    header = tree.header()
    header.setStretchLastSection(False)
    header.moveSection(NUMBER, 0)
    header.setSectionsMovable(False)
    header.setSectionResizeMode(NUMBER, QtWidgets.QHeaderView.Interactive)
    header.setSectionResizeMode(NAME, QtWidgets.QHeaderView.Stretch)
    header.setMinimumSectionSize(85)
    tree.setColumnWidth(NUMBER, max(132, tree.fontMetrics().horizontalAdvance('P-WWWWWWWW · V00-A') +
                                    (60 if assembly else 37)))
    header.setMinimumHeight(30)
    if header.palette().window().color().lightness() > 150:
        header.setStyleSheet("QHeaderView::section {background:#eef1f4; color:#1b2835;"
                             "font-weight:600; padding-left:7px; border:0;"
                             "border-right:1px solid #bbc7d2; border-bottom:1px solid #c4ced7;}")
    header.setDefaultAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
    header.setSortIndicator(NAME if assembly else NUMBER, ASC)
    header.setSortIndicatorShown(True)
    header.setSectionsClickable(False)
    header.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
    header.customContextMenuRequested.connect(lambda point: sort_menu(panel, tree, point))


def sort_menu(panel, tree, point):
    header = tree.header()
    column = header.logicalIndexAt(point)
    if column not in (NAME, NUMBER):
        return
    menu = QtWidgets.QMenu(header)
    try:
        choices = {}
        for title, direction in (('Sort A–Z', ASC), ('Sort Z–A', DESC)):
            action = menu.addAction(title)
            action.setCheckable(True)
            action.setChecked(column == header.sortIndicatorSection() and
                              direction == header.sortIndicatorOrder())
            choices[action] = direction
        chosen = menu.exec(header.viewport().mapToGlobal(point))
        if chosen in choices and not panel._closed:
            header.setSortIndicator(column, choices[chosen])
            panel.refresh()
    finally:
        menu.deleteLater()


def ordered(header, rows, lookup):
    """Only reorder sibling definitions. Keep collectors and instance ordinals fixed."""
    if len(rows) < 2:
        return rows
    def fields(row):
        if row.kind == 'member':
            return row.number, row.label
        part = lookup(row.ref)
        return part_identity.number(part), part_identity.name(part)

    kinds = PART_ROWS | {'member'}
    items = [(row, fields(row)) for row in rows if row.kind in kinds]
    if len(items) < 2:
        return rows
    # Stable ties by part number even for descending name order. Occurrences
    # of one part stay in the same relative order as the source assembly.
    by_name = header.sortIndicatorSection() == NAME
    descending = header.sortIndicatorOrder() == DESC
    items.sort(key=lambda pair: naming.key(pair[1][0]),
               reverse=descending and not by_name)
    if by_name:
        items.sort(key=lambda pair: naming.key(pair[1][1]), reverse=descending)
    sorted_rows = iter(row for row, part in items)
    return [next(sorted_rows) if row.kind in kinds else row for row in rows]
