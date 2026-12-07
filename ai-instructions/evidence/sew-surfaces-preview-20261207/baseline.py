"""Empty standalone task fixture: baseline for a new, unimplemented utility."""
import sys
from PySide6 import QtWidgets
app = QtWidgets.QApplication([]); app.setStyle('Fusion')
window = QtWidgets.QWidget(); window.resize(700, 650)
layout = QtWidgets.QVBoxLayout(window)
layout.addWidget(QtWidgets.QLabel('Tasks'))
layout.addStretch()
window.show(); app.processEvents()
window.grab().save(sys.argv[1])
