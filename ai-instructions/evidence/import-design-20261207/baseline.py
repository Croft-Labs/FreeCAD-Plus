"""Source-informed History failure reconstruction; fictional data, no CAD operations."""
import sys
from PySide6 import QtWidgets

app = QtWidgets.QApplication([])
app.setStyle('Fusion')
window = QtWidgets.QWidget()
window.setWindowTitle('Components')
window.resize(700, 580)
layout = QtWidgets.QVBoxLayout(window)
layout.addWidget(QtWidgets.QLabel('Components'))
tabs = QtWidgets.QTabWidget()
for label in ('Parts', 'Assembly', 'History'):
    tree = QtWidgets.QTreeWidget()
    tree.setHeaderHidden(True)
    tabs.addTab(tree, label)
tabs.setCurrentIndex(2)
layout.addWidget(tabs)
error = QtWidgets.QLabel('Document contains content outside component ownership')
error.setWordWrap(True)
layout.addWidget(error)
window.show()
app.processEvents()
if not window.grab().save(sys.argv[1]):
    raise RuntimeError('Unable to save preview')
