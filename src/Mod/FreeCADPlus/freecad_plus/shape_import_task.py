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
        self.names = QtWidgets.QTreeWidget(); self.names.setHeaderLabels(['Source structure', 'Imported name'])
        box.addWidget(self.names)
        note = QtWidgets.QLabel('Shapes are stored in this document. The source is unchanged.\n'
                               'Original CAD modeling steps are not reconstructed.')
        note.setWordWrap(True); box.addWidget(note)
        self.choose = QtWidgets.QPushButton('Choose another file…'); box.addWidget(self.choose)
        self.choose.clicked.connect(self.choose_file)
        self.organize = QtWidgets.QPushButton('Organize imported surfaces…'); box.addWidget(self.organize)
        self.organize.clicked.connect(self.organize_surfaces); self.organize.setEnabled(False)
        self.status = task_status.TaskStatus(); box.addWidget(self.status)
        self.errors = SectionErrors(self.status)
        self.controller = TaskController(self, report=self.errors.present, changed=self.action_state)
        self.completion = CompletionButtons(); self.completion.bind(self.controller)
        box.addWidget(self.completion)
        self.refresh_details()

    def refresh_details(self):
        plan = self.plan
        self.details.setText(f'{plan.filename.name}\nDestination: {plan.owner.Label} · {plan.target.Label}\n'
                             f'{len(plan.components)} part definitions · {len(plan.shapes)} shapes\n'
                             'Units: interpreted from the file by the native reader\n'
                             'STEP structure is retained; assembly merging and instance reduction are disabled for this import.')
        self.geometry.setEnabled(plan.flat and 'PlusFormat' not in plan.target.PropertiesList)
        self.note.setText('Adds separate geometry to the active part, or preserves source parts and instances. '
                          'Assemblies cannot be flattened by this import.')
        self.names.clear()
        from .shape_import import children
        def add(parent,source,seen):
            target=source.LinkedObject if source.TypeId=='App::Link' else source
            text=source.Label + (' · instance' if source.TypeId=='App::Link' else '')
            item=QtWidgets.QTreeWidgetItem(parent,[text,plan.names.get(target,target.Label)])
            if target not in seen:
                for child in children(target):add(item,child,seen|{target})
        for source in plan.roots:add(self.names,source,set())
        self.names.expandToDepth(1)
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
        self.organize.setEnabled(True)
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
                            'CAD geometry (*.step *.stp *.stpz *.iges *.igs *.brep *.brp)')
        if not filename: return
        try:
            from .shape_import import Plan, STEP_FORMATS
            import ImportGui, Part
            module = ImportGui if Path(filename).suffix.lower() in STEP_FORMATS else Part
            reader = getattr(module.insert, '_native_reader', module.insert)
            replacement = Plan(filename, self.plan.doc, reader)
            self.plan.close()
            self.plan = replacement; self.resources.add(replacement.close)
            self.pending = True; self.parts.setChecked(True)
            self.refresh_details(); self.errors.present(())
        except Exception as error:
            self.errors.present((Issue(str(error)),))

    def organize_surfaces(self):
        from . import document, editing, surface_groups, surface_group_task
        from PySide6 import QtCore
        try:
            if self.pending:raise ValueError('Apply the import first.')
            doc=self.plan.owner
            parts=[part for part in document.validate(doc).Definitions if surface_groups.inventory(part)]
            if not parts:raise ValueError('No loose surfaces were imported. Existing solids do not need sewing.')
            name,ok=QtWidgets.QInputDialog.getItem(self,'Organize imported surfaces','Source part',[p.Label for p in parts],0,False)
            if not ok:return
            target=parts[[p.Label for p in parts].index(name)]
            if not self.controller.done():return
            def open_task():
                App = __import__('FreeCAD')
                App.setActiveDocument(doc.Name);editing.edit_unused(doc,target,detached=True)
                surface_group_task.show()
            QtCore.QTimer.singleShot(0,open_task)
        except Exception as error:self.errors.present((Issue(str(error)),))
