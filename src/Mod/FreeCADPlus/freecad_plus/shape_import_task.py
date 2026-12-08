# SPDX-License-Identifier: LGPL-2.1-or-later
"""Shared completion/validation around a staged native CAD import."""
from pathlib import Path
from PySide6 import QtCore, QtWidgets
import FreeCADGui as Gui
from . import task_status
from .task_panel import TaskController, ResourceScope, Issue
from .task_panel.controls import CompletionButtons, Section, SectionErrors


class Review(QtWidgets.QDialog):
    def __init__(self, plan):
        super().__init__(Gui.getMainWindow())
        self.setWindowTitle('Import CAD geometry')
        self.setObjectName('PlusShapeImportReview')
        self.resize(760, 600)
        self.plan, self.created = plan, []
        self.imported_parts = []
        self.pending = True
        self.resources = ResourceScope(); self.resources.add(plan.close)
        box = QtWidgets.QVBoxLayout(self)
        self.details = QtWidgets.QLabel(); self.details.setWordWrap(True)
        box.addWidget(self.details)
        self.tabs = QtWidgets.QTabWidget(); box.addWidget(self.tabs)
        structure = QtWidgets.QWidget(); first = QtWidgets.QVBoxLayout(structure)
        self.tabs.addTab(structure, '1 · Structure')
        modes = Section('Import as'); first.addWidget(modes)
        self.parts = QtWidgets.QRadioButton('Parts and assembly — preserve source structure')
        self.parts.setChecked(True); modes.body.addWidget(self.parts)
        self.geometry = QtWidgets.QRadioButton('Geometry in active part'); modes.body.addWidget(self.geometry)
        self.solid_parts = QtWidgets.QCheckBox('Make each solid its own part'); first.addWidget(self.solid_parts)
        self.solid_parts.setToolTip('Create child parts beneath each source part and remove the redundant original compound. Loose geometry is retained.')
        self.solid_parts.toggled.connect(self.part_option_changed)
        self.note = QtWidgets.QLabel(); self.note.setWordWrap(True); first.addWidget(self.note)
        self.names = QtWidgets.QTreeWidget(); self.names.setHeaderLabels(['Source structure', 'Imported name', 'Geometry'])
        first.addWidget(self.names)
        second = QtWidgets.QWidget(); groups_box = QtWidgets.QVBoxLayout(second)
        self.tabs.addTab(second, '2 · Groups')
        self.group_note = QtWidgets.QLabel(); self.group_note.setWordWrap(True); groups_box.addWidget(self.group_note)
        self.group_sources = QtWidgets.QTreeWidget(); self.group_sources.setHeaderLabels(['Source geometry', 'Solids', 'Faces'])
        groups_box.addWidget(self.group_sources)
        third = QtWidgets.QWidget(); sew_box = QtWidgets.QVBoxLayout(third)
        self.tabs.addTab(third, '3 · Sew / Solid')
        self.sew_note = QtWidgets.QLabel(); self.sew_note.setWordWrap(True); sew_box.addWidget(self.sew_note)
        self.to_groups = QtWidgets.QPushButton('Continue to surface groups'); sew_box.addWidget(self.to_groups)
        self.to_groups.clicked.connect(lambda: self.tabs.setCurrentIndex(1))
        sew_box.addStretch()
        note = QtWidgets.QLabel('Shapes are stored in this document. The source is unchanged.\n'
                               'Original CAD modeling steps are not reconstructed.')
        note.setWordWrap(True); box.addWidget(note)
        self.choose = QtWidgets.QPushButton('Choose another file…'); box.addWidget(self.choose)
        self.choose.clicked.connect(self.choose_file)
        self.organize = QtWidgets.QPushButton(); box.addWidget(self.organize)
        self.organize.clicked.connect(self.organize_surfaces)
        self.status = task_status.TaskStatus(); box.addWidget(self.status)
        self.errors = SectionErrors(self.status)
        self.controller = TaskController(self, report=self.errors.present, changed=self.action_state)
        self.completion = CompletionButtons(); self.completion.bind(self.controller)
        box.addWidget(self.completion)
        self.refresh_details()

    def exec(self):
        # Native Open/Import still owns a busy cursor while our review waits.
        # Balance just our override; never pop a caller's cursor stack.
        from .file_workflows import _cursor
        with _cursor(QtCore.Qt.ArrowCursor):
            return super().exec()

    def refresh_details(self):
        plan = self.plan
        shapes = [o for o in plan.shapes if o in plan.nodes]
        self.solid_count = sum(len(o.Shape.Solids) for o in shapes)
        self.face_count = sum(len(o.Shape.Faces) for o in shapes)
        from .surface_groups import shape_members
        self.surface_count = sum(sub.startswith('Face') for o in shapes for sub in shape_members(o.Shape))
        self.details.setText(f'{plan.filename.name}\nDestination: {plan.owner.Label} · {plan.target.Label}\n'
                             f'{len(plan.components)} part definitions · {len(plan.shapes)} shapes\n'
                             f'{self.solid_count} solids · {self.face_count} faces · {self.surface_count} faces available for surface grouping\n'
                             'Units: interpreted from the file by the native reader\n'
                             'STEP structure is retained; assembly merging and instance reduction are disabled for this import.')
        self.geometry.setEnabled(plan.flat and 'PlusFormat' not in plan.target.PropertiesList)
        self.note.setText('Adds separate geometry to the active part, or preserves source parts and instances. '
                          'Assemblies cannot be flattened by this import.')
        self.names.clear()
        self.source_items=[];self.part_preview=[]
        self.group_sources.clear()
        for obj in shapes:
            QtWidgets.QTreeWidgetItem(self.group_sources, [obj.Label, str(len(obj.Shape.Solids)), str(len(obj.Shape.Faces))])
        from .shape_import import children
        def add(parent,source,seen):
            target=source.LinkedObject if source.TypeId=='App::Link' else source
            text=source.Label + (' · instance' if source.TypeId=='App::Link' else '')
            shape = getattr(target, 'Shape', None)
            topology = (f'{len(shape.Solids)} solids · {len(shape.Faces)} faces' if shape is not None else '')
            item=QtWidgets.QTreeWidgetItem(parent,[text,plan.names.get(target,target.Label),topology])
            if shape is not None and target.isDerivedFrom('Part::Feature'):self.source_items.append((target,item))
            if target not in seen:
                for child in children(target):add(item,child,seen|{target})
        for source in plan.roots:add(self.names,source,set())
        self.names.expandToDepth(1)
        self.names.resizeColumnToContents(0)
        self.solid_parts.setEnabled(bool(self.solid_count))
        self.part_option_changed()
        self.update_stages()
        self.action_state()

    def part_option_changed(self):
        if not hasattr(self,'solid_count'):return
        for item in getattr(self,'part_preview',[]):
            if item.parent():item.parent().removeChild(item)
        self.part_preview=[]
        if self.solid_parts.isChecked():
            self.parts.setChecked(True);self.geometry.setEnabled(False)
            self.note.setText(f'Create {self.solid_count} child parts beneath the source parts. Geometry, placements and colors are retained. '
                'The redundant original compound is removed; loose surfaces remain in their source part. '
                'Apply imports and creates the child parts together; Cancel before Apply creates nothing.')
            for source,item in self.source_items:
                for i in range(len(source.Shape.Solids)):
                    child=QtWidgets.QTreeWidgetItem(item,[f'Solid{i+1}','New child part','1 existing solid'])
                    self.part_preview.append(child)
                item.setExpanded(True)
        elif self.pending:
            self.geometry.setEnabled(self.plan.flat and 'PlusFormat' not in self.plan.target.PropertiesList)
            self.note.setText('Preserve source parts and instances. Individual solids can be organized in Groups without changing their source hierarchy.')

    def update_stages(self):
        if self.surface_count or self.solid_count:
            self.group_note.setText('Organize individual solids and loose surfaces inside their source part. Expand/collapse, visibility, '
                'show only, adjacent objects, move/copy and Find groups are available in the organizer.\n'
                + ('Import and organize geometry applies this import, then opens stage 2.' if self.pending else
                   'The import is complete. Open stage 2 to organize geometry groups.'))
            self.sew_note.setText('First organize and apply surface groups in stage 2. Then choose confirmed groups '
                'in stage 3 to preview sewing or make solid bodies. Existing solids need no sewing.')
        else:
            self.group_note.setText(f'{self.solid_count} existing solids are preserved in their source structure. '
                'No loose surface objects are available for surface grouping. '
                'Solid compounds remain intact; this surface organizer does not split them into parts.')
            self.sew_note.setText('No sewing is needed for existing solids. There are no loose surface groups to process. '
                'Use Done or Apply to finish importing the source structure.' if self.pending else
                'Import complete. Existing solids were preserved; no surface sewing is needed.')
        if not self.surface_count:
            self.sew_note.setText('Existing solids need no sewing. Organize them individually in stage 2, then use Done. '
                                 'Only loose surfaces are processed by stage 3.')
        self.organize.setText('Import and organize geometry…' if self.pending else 'Organize imported geometry…')
        self.to_groups.setEnabled(bool(self.surface_count or self.solid_count))

    def has_pending(self): return self.pending
    def flush(self): pass
    def validate(self):
        if not self.pending: return ()
        try: self.plan.check()
        except Exception as error: return (Issue(str(error)),)
        return ()
    def commit(self):
        from . import document, surface_groups
        from .file_workflows import _cursor
        before = set(self.plan.owner.Objects)
        with _cursor(QtCore.Qt.WaitCursor):
            self.created.extend(self.plan.commit(self.geometry.isChecked(),solid_parts=self.solid_parts.isChecked()))
        added = set(self.plan.owner.Objects) - before
        self.imported_parts = [p for p in document.validate(self.plan.owner).Definitions
                               if any(obj in added for obj, sub in surface_groups.inventory(p))]
        return True
    def reset_after_apply(self):
        self.pending = False
        self.plan.close()
        self.note.setText('Import complete. Continue to Groups, choose another file, or Done to close.')
        self.parts.setEnabled(False); self.geometry.setEnabled(False);self.solid_parts.setEnabled(False)
        self.update_stages()
    def discard_pending(self): self.plan.close()
    def close(self):
        self.resources.close()
        QtWidgets.QDialog.accept(self)
    def reject(self): self.controller.cancel()
    def action_state(self):
        if hasattr(self, 'completion'):
            self.completion.set_state(valid=True, pending=self.pending, busy=self.controller.busy)
            self.choose.setEnabled(not self.controller.busy)
            self.organize.setEnabled(not self.controller.busy and bool(self.surface_count or self.solid_count)
                                     and (self.pending or bool(self.imported_parts)))

    def choose_file(self):
        filename, _ = QtWidgets.QFileDialog.getOpenFileName(self, 'Import CAD geometry', '',
                            'CAD geometry (*.step *.stp *.stpz *.iges *.igs *.brep *.brp)')
        if not filename: return
        try:
            from .shape_import import Plan, STEP_FORMATS
            import ImportGui, Part
            module = ImportGui if Path(filename).suffix.lower() in STEP_FORMATS else Part
            reader = getattr(module.insert, '_native_reader', module.insert)
            from .file_workflows import _cursor
            with _cursor(QtCore.Qt.WaitCursor):
                replacement = Plan(filename, self.plan.doc, reader)
            self.plan.close()
            self.plan = replacement; self.resources.add(replacement.close)
            self.pending = True; self.parts.setEnabled(True); self.parts.setChecked(True)
            with QtCore.QSignalBlocker(self.solid_parts):self.solid_parts.setChecked(False)
            self.imported_parts = []; self.tabs.setCurrentIndex(0)
            self.refresh_details(); self.errors.present(())
        except Exception as error:
            self.errors.present((Issue(str(error)),))

    def organize_surfaces(self):
        from . import editing, surface_group_task
        try:
            if self.pending and not self.controller.apply():return
            doc=self.plan.owner
            parts=self.imported_parts
            if not parts:raise ValueError('No imported solids or loose surfaces are available to organize.')
            target=parts[0]
            if len(parts)>1:
                name,ok=QtWidgets.QInputDialog.getItem(self,'Organize imported geometry','Source part',[p.Label for p in parts],0,False)
                if not ok:return
                target=parts[[p.Label for p in parts].index(name)]
            if not self.controller.done():return
            def open_task():
                try:
                    App = __import__('FreeCAD')
                    App.setActiveDocument(doc.Name);editing.edit_unused(doc,target,detached=True)
                    surface_group_task.show()
                except Exception as error:
                    from .thicken_task import show_error
                    show_error('Surface groups',str(error))
            QtCore.QTimer.singleShot(0,open_task)
        except Exception as error:self.errors.present((Issue(str(error)),))
