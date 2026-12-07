# SPDX-License-Identifier: LGPL-2.1-or-later
"""Shared completion/validation around a staged native CAD import."""
from pathlib import Path
from PySide6 import QtWidgets
import FreeCADGui as Gui
from . import task_status
from .task_panel import TaskController, ResourceScope, Issue
from .task_panel.controls import CompletionButtons, Section, SectionErrors


class Review(QtWidgets.QDialog):
    def __init__(self, plan):
        super().__init__(Gui.getMainWindow())
        self.setWindowTitle('Import CAD geometry')
        self.setObjectName('PlusShapeImportReview')
        self.resize(620, 510)
        self.plan, self.created = plan, []
        self.pending = True
        self.resources = ResourceScope(); self.resources.add(plan.close)
        box = QtWidgets.QVBoxLayout(self)
        self.details = QtWidgets.QLabel(); self.details.setWordWrap(True)
        box.addWidget(self.details)
        modes = Section('Import as'); box.addWidget(modes)
        self.parts = QtWidgets.QRadioButton('Parts and assembly — preserve source structure')
        self.parts.setChecked(True); modes.body.addWidget(self.parts)
        self.geometry = QtWidgets.QRadioButton('Geometry in active part'); modes.body.addWidget(self.geometry)
        self.note = QtWidgets.QLabel(); self.note.setWordWrap(True); box.addWidget(self.note)
        self.names = QtWidgets.QTreeWidget(); self.names.setHeaderLabels(['Source part', 'Imported name'])
        box.addWidget(self.names)
        note = QtWidgets.QLabel('Shapes are stored in this document. The source is unchanged.\n'
                               'Original CAD modeling steps are not reconstructed.')
        note.setWordWrap(True); box.addWidget(note)
        self.choose = QtWidgets.QPushButton('Choose another file…'); box.addWidget(self.choose)
        self.choose.clicked.connect(self.choose_file)
        self.status = task_status.TaskStatus(); box.addWidget(self.status)
        self.errors = SectionErrors(self.status)
        self.controller = TaskController(self, report=self.errors.present, changed=self.action_state)
        self.completion = CompletionButtons(); self.completion.bind(self.controller)
        box.addWidget(self.completion)
        self.refresh_details()

    def refresh_details(self):
        plan = self.plan
        self.details.setText(f'{plan.filename.name}\nDestination: {plan.owner.Label} · {plan.target.Label}\n'
                             f'{len(plan.nodes)} part definitions · {len(plan.shapes)} shapes\n'
                             'Units: interpreted from the file by the native reader')
        self.geometry.setEnabled(plan.flat and 'PlusFormat' not in plan.target.PropertiesList)
        self.note.setText('Adds separate geometry to the active part, or preserves source parts and instances. '
                          'Assemblies cannot be flattened by this import.')
        self.names.clear()
        for source, label in plan.names.items():
            QtWidgets.QTreeWidgetItem(self.names, [source.Label, label])
        self.names.resizeColumnToContents(0)
        self.action_state()

    def has_pending(self): return self.pending
    def flush(self): pass
    def validate(self):
        if not self.pending: return ()
        try: self.plan.check()
        except Exception as error: return (Issue(str(error)),)
        return ()
    def commit(self):
        self.created.extend(self.plan.commit(self.geometry.isChecked()))
        return True
    def reset_after_apply(self):
        self.pending = False
        self.plan.close()
        self.note.setText('Import complete. Choose another file, or Done to close.')
    def discard_pending(self): self.plan.close()
    def close(self):
        self.resources.close()
        QtWidgets.QDialog.accept(self)
    def reject(self): self.controller.cancel()
    def action_state(self):
        if hasattr(self, 'completion'):
            self.completion.set_state(valid=True, pending=self.pending, busy=self.controller.busy)
            self.choose.setEnabled(not self.controller.busy)

    def choose_file(self):
        filename, _ = QtWidgets.QFileDialog.getOpenFileName(self, 'Import CAD geometry', '',
                            'CAD geometry (*.step *.stp *.iges *.igs *.brep *.brp)')
        if not filename: return
        try:
            from .shape_import import Plan
            import ImportGui, Part
            module = ImportGui if Path(filename).suffix.lower() in ('.step', '.stp') else Part
            reader = getattr(module.insert, '_native_reader', module.insert)
            replacement = Plan(filename, self.plan.doc, reader)
            self.plan.close()
            self.plan = replacement; self.resources.add(replacement.close)
            self.pending = True; self.parts.setChecked(True)
            self.refresh_details(); self.errors.present(())
        except Exception as error:
            self.errors.present((Issue(str(error)),))
