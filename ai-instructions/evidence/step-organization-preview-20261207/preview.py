"""Two-tier STEP workflow proposal. Fictional data; no CAD/actions connected."""
import sys
from pathlib import Path
from PySide6 import QtWidgets as W, QtGui as G

app = W.QApplication([])
app.setStyle('Fusion')
app.setFont(G.QFont('Segoe UI', 10))
window = W.QWidget(); window.resize(1080, 790)
window.setStyleSheet('''QWidget {background:#202124;color:#ededed;} QGroupBox {border:1px solid #555;border-radius:4px;margin-top:16px;padding:12px;} QGroupBox::title {subcontrol-origin:margin;left:12px;} QTreeWidget,QTableWidget,QLineEdit {background:#292b2e;alternate-background-color:#252629;} QPushButton {background:#36393e;border:1px solid #666;border-radius:3px;padding:7px;} QPushButton:disabled {color:#888;} QHeaderView::section {background:#35383d;padding:6px;border:0;} QTabBar::tab {padding:10px;background:#303236;} QTabBar::tab:selected {background:#42634e;}''')
layout = W.QVBoxLayout(window)
title = W.QLabel('STEP import · structure and body recovery')
title.setFont(G.QFont('Segoe UI', 15, G.QFont.Bold)); layout.addWidget(title)
layout.addWidget(W.QLabel('pump.step    •    Destination: Current assembly    •    Original file and source geometry preserved'))
tabs = W.QTabWidget(); layout.addWidget(tabs)

def label(text):
    widget = W.QLabel(text); widget.setWordWrap(True); return widget

def actions(box, names):
    line = W.QHBoxLayout()
    for name in names: line.addWidget(W.QPushButton(name))
    box.addLayout(line)

structure = W.QWidget(); s = W.QVBoxLayout(structure)
tabs.addTab(structure, '1  Preserve source structure')
s.addWidget(label('Use the assembly and part identities declared by STEP. Surface recovery is optional and stays inside its source part.'))
tree = W.QTreeWidget(); tree.setHeaderLabels(['Source structure', 'Geometry', 'Import as'])
root = W.QTreeWidgetItem(tree, ['Pump', 'Assembly', 'Assembly'])
for row in [['Cover', '1 valid solid', 'Part + body'], ['Shaft · instance 1', '1 valid solid', 'Shared part instance'], ['Shaft · instance 2', 'Same definition, different placement', 'Shared part instance'], ['Surface bundle', '312 separate surfaces; body membership missing', 'Part + imported surfaces']]:
    W.QTreeWidgetItem(root, row)
tree.expandAll(); tree.header().setSectionResizeMode(W.QHeaderView.ResizeToContents)
s.addWidget(tree)
box = W.QGroupBox('Import summary'); summary = W.QVBoxLayout(box)
summary.addWidget(label('3 part definitions · 4 part instances · names and placements retained'))
summary.addWidget(label('Existing valid solids need no sewing. Surface bundle can be imported now and organized later.'))
summary.addWidget(label('If no source hierarchy exists, retain the loose surfaces in an unassigned collection. Do not invent one part per surface.'))
s.addWidget(box)
actions(s, ['Inspect source', 'Import structure and surfaces', 'Import and review surfaces…', 'Cancel'])

manage = W.QWidget(); m = W.QVBoxLayout(manage)
tabs.addTab(manage, '2  Organize surfaces and make bodies')
m.addWidget(label('Scope: Pump / Surface bundle    •    312 surfaces    •    12 proposed groups'))
m.addWidget(label('Illustrated review state: 8 groups confirmed and ready · 2 confirmed with open edges · 2 need membership review'))
split = W.QHBoxLayout(); m.addLayout(split, 1)
left = W.QVBoxLayout(); split.addLayout(left, 3)
table = W.QTableWidget(12, 4); table.setHorizontalHeaderLabels(['Group', 'Faces', 'Membership', 'Geometry status'])
counts = [36,32,28,24,20,16,40,32,28,24,18,14]
for i, count in enumerate(counts):
    vals = [f'Group {i+1:02}', str(count), 'Confirmed suggestion' if i < 10 else 'Suggestion · review',
            'Solid ready' if i < 8 else ('4 open edges' if i == 8 else '2 open edges' if i == 9 else 'Ambiguous seams')]
    for col, value in enumerate(vals): table.setItem(i, col, W.QTableWidgetItem(value))
table.setSelectionBehavior(W.QAbstractItemView.SelectRows); table.setEditTriggers(W.QAbstractItemView.NoEditTriggers)
table.verticalHeader().hide(); table.setAlternatingRowColors(True)
table.horizontalHeader().setSectionResizeMode(W.QHeaderView.ResizeToContents)
table.horizontalHeader().setStretchLastSection(True); table.selectRow(8)
left.addWidget(table)
actions(left, ['Find groups', 'Isolate', 'Show all'])
actions(left, ['Split group…', 'Merge groups…', 'Move surfaces…'])
left.addWidget(label('Suggestions use topology and matching boundaries. Touching or similarly colored surfaces may belong to different bodies.'))
right = W.QGroupBox('Group 09'); r = W.QVBoxLayout(right); split.addWidget(right, 2)
r.addWidget(label('28 surfaces · membership confirmed\nSuggested from matching boundaries; no source body ID.'))
actions(r, ['Highlight surfaces', 'Show open edges'])
r.addWidget(label('Result name')); r.addWidget(W.QLineEdit('RecoveredBody009'))
mode = W.QHBoxLayout(); sheet = W.QRadioButton('Sewn surface'); solid = W.QRadioButton('Solid body')
sheet.setChecked(True); mode.addWidget(sheet); mode.addWidget(solid); r.addLayout(mode)
r.addWidget(label('Maximum joining tolerance'))
t = W.QHBoxLayout(); t.addWidget(W.QLineEdit('0.001 mm')); t.addWidget(W.QPushButton('fx')); r.addLayout(t)
warning = label('4 open edges remain. Keep a sewn surface, or repair the group before making a solid.'); warning.setStyleSheet('color:#ffcb80;'); r.addWidget(warning)
preview = W.QCheckBox('Show preview'); preview.setChecked(True); r.addWidget(preview)
combo = W.QComboBox(); combo.addItems(['Overlay', 'Show final result']); r.addWidget(combo)
recompute = W.QCheckBox('Recompute on update'); recompute.setChecked(True); r.addWidget(recompute)
actions(r, ['Update preview'])
actions(r, ['Keep unassigned', 'Confirm membership'])
r.addStretch()
m.addWidget(label('Outputs stay within Surface bundle. Creating separate child parts is an explicit organization choice.'))
actions(m, ['Create 8 confirmed solids…', 'Apply selected group', 'Done', 'Cancel'])
m.addWidget(label('Bulk review lists the 8 outputs before commit. The 4 unresolved groups and all imported sources remain available.'))
window.show(); app.processEvents(); window.grab().save(sys.argv[1])
tabs.setCurrentIndex(1); app.processEvents()
window.grab().save(str(Path(sys.argv[1]).with_name('surface-groups.png')))
