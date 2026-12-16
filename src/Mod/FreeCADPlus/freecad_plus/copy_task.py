# SPDX-License-Identifier: LGPL-2.1-or-later
"""Copy / Extract controls in the shared derived-geometry task."""
from PySide6 import QtCore, QtWidgets
from . import copy_geometry as copy, derived_geometry as derived, quantity_fields
from .task_panel import controls


class CopyOptions:
    def __init__(self, task):
        self.task = task
        f = self.form = task.form
        self.pages = {}
        self.results = []
        feature = task.feature
        self.frozen = derived.copied(feature) and not feature.Associative
        if self.frozen:
            task.refs = [(feature, '')]
        f.browse.setEnabled(not self.frozen)
        f.faces.setChecked(bool(feature and feature.DerivedOperation == 'Extract'))
        f.associative.setChecked(not self.frozen)
        f.retain.setChecked(getattr(feature, 'RetainAppearances', True))
        f.unite.setChecked(getattr(feature, 'UniteBodies', False))
        self.mode()
        self.link_hint()
        f.bodies.toggled.connect(self.switch)
        f.associative.toggled.connect(self.link_hint)
        f.copies.valueChanged.connect(self.count_changed)

    def attach(self, ui):
        self.ui = ui
        self.scheduler = controls.PreviewScheduler(self.task.refresh, self.form)
        self.form.position.currentIndexChanged.connect(self.show_axes)
        self.form.offset.currentIndexChanged.connect(self.show_axes)
        self.task.active_dimension_keys = self.active_keys
        self.show_axes()
        self.ui.sections['Placement'].header.setChecked(False)
        self.position_title()
        self.ui.sections['Preview'].header.setChecked(False)

    def mode(self):
        f = self.form
        face = f.faces.isChecked()
        self.task.operation = 'Extract' if face else 'Copy'
        f.join.setVisible(face)
        f.join_hint.setVisible(face)
        f.unite.setVisible(not face)
        f.hint.setText('Select faces in the active component.' if face else
                       'Select solid or sheet bodies in the view or History.')
        f.faces.setEnabled(self.task.feature is None)
        f.bodies.setEnabled(self.task.feature is None)
        for widget in (f.associative, f.retain, f.join, f.remove, f.clear):
            widget.setEnabled(not self.frozen)
        if self.frozen:
            f.hint.setText('Adjust the placement of this independent body.')
            f.copies.setEnabled(False)

    def link_hint(self):
        self.form.link_hint.setText('Changes to the selected source update each copy.'
                                    if self.form.associative.isChecked() else
                                    'Creates an independent body with no source link.')

    def switch(self):
        from . import selection_scope
        self.task.pending.clear()
        self.task.pick_timer.stop()
        self.mode()
        self.task.clear_inputs()
        selection_scope.changed()

    def reset(self):
        self.frozen = False
        self.form.copies.setEnabled(True)
        self.task.names.drafts.clear()
        self.mode()
        self.form.copies.setValue(1)
        self.form.position.setCurrentIndex(0)
        self.form.offset.setCurrentIndex(0)
        for fields, _ in self.pages.values():
            for field in fields.values():
                field.setValue(0.)
            quantity_fields.restore_units(fields, {})
        self.position_title()

    def count_changed(self, count):
        f = self.form
        with QtCore.QSignalBlocker(f.position):
            old = f.position.currentIndex()
            f.position.clear()
            f.position.addItems([f'Copy {n+1}' for n in range(count)])
            f.position.setCurrentIndex(min(max(0, old), count-1))
        f.position.setVisible(count > 1)
        self.show_axes()
        self.task.fields()
        self.scheduler.request()

    def active_keys(self):
        return {f'{i}_{key}' for (i, _), (fields, _) in self.pages.items()
                if i < self.form.copies.value() for key in fields}

    def show_axes(self):
        f = self.form
        i, rotation = page = (f.position.currentIndex(), f.offset.currentIndex())
        if page not in self.pages:
            holder = QtWidgets.QWidget()
            layout = QtWidgets.QVBoxLayout(holder)
            layout.setContentsMargins(0, 0, 0, 0)
            f.axes.addWidget(holder)
            fields = {}
            initial = copy.coordinates(self.task.feature) if i == 0 else copy.ZERO
            for j, axis in enumerate('XYZ', 3 if rotation else 0):
                key = copy.AXES[j]
                field, _ = controls.dimension(layout, axis, value=initial[j], unit='deg' if rotation else 'mm')
                fields[key] = field
                self.ui.dimension(f'{i}_{key}', field, 'Placement')
                field.valueChanged.connect(self.changed)
            self.pages[page] = fields, holder
            if i == 0 and self.task.feature:
                quantity_fields.restore(self.task.feature, fields)
        for key, (_, holder) in self.pages.items():
            holder.setVisible(key == page)

    def changed(self):
        self.position_title()
        self.scheduler.request()

    def position_title(self):
        moved = any(any(values) for values in self.offsets())
        self.ui.sections['Placement'].header.setText('Placement' if moved else 'Placement · Original position')

    def offsets(self):
        for i in range(self.form.copies.value()):
            values = list(copy.coordinates(self.task.feature) if i == 0 else copy.ZERO)
            for rotation in (0, 1):
                fields, _ = self.pages.get((i, rotation), ({}, None))
                for key, field in fields.items():
                    values[copy.AXES.index(key)] = field.value()
            yield tuple(values)

    def metadata(self):
        return [quantity_fields.units({key: field for (n, _), (fields, _) in self.pages.items()
                                       if n == i for key, field in fields.items()})
                for i in range(self.form.copies.value())]

    def combined(self):
        return (self.form.join if self.form.faces.isChecked() else self.form.unite).isChecked()

    def fields(self):
        from .geometry_picker import caption as geometry_caption
        task, f = self.task, self.form
        refs = task.refs
        f.objects.clear()
        valid = bool(len(refs) >= 2 and not f.faces.isChecked() and
                     all(obj and hasattr(obj, 'Shape') and derived.solid_only(obj.Shape) for obj, _ in refs))
        f.unite.setEnabled(valid)
        if not valid:
            with QtCore.QSignalBlocker(f.unite):
                f.unite.setChecked(False)
        labels, rows = [], []
        used = {o.Label for o in task.owner_doc.Objects}
        counters = {}
        combined = self.combined()
        self.results.clear()
        for n in range(f.copies.value()):
            for i, (obj, sub) in enumerate(refs):
                title = geometry_caption(task.definition,obj) if obj else 'Missing source'
                if sub:
                    title += ' / ' + sub.split('.')[-1]
                if not combined or not i:
                    kind = 'body' if obj and not f.faces.isChecked() and obj.Shape.Solids else 'surface'
                    base = derived.label_for(kind, task.operation)
                    if task.feature and not labels:
                        name = task.feature.Label
                    else:
                        name = base
                        while name in used:
                            counters[base] = counters.get(base, 1) + 1
                            name = f'{base} ({counters[base]})'
                    used.add(name)
                    key = (n, 'combined') if combined else (n, obj.ID if obj else i, sub)
                    caption = 'Result name' if combined or len(refs) == 1 else title
                    if f.copies.value() > 1:
                        caption = f'Copy {n+1} · {caption}'
                    labels.append((key, caption, name))
                rows.append((title, i))
                self.results.append(len(labels)-1)
        for title, i in rows:
            item = QtWidgets.QTreeWidgetItem(f.objects, [title, ''])
            item.setToolTip(0, title)
            item.setData(0, QtCore.Qt.UserRole, i)
        task.names.sync(labels)
        task.name_changed()
        task.summary()

    def preview(self):
        if self.frozen:
            obj = self.task.feature
            return [(obj, obj.GeometryKind, copy.moved(obj.SnapshotShape, next(self.offsets())))]
        plans = copy.batches(self.task.definition, self.task.refs, self.form.faces.isChecked(),
                             self.combined(), self.task.feature)
        return [(values[0][0], values[0][1], copy.moved(shape, offset))
                for offset in self.offsets() for _, values, shape in plans]

    def save(self, names):
        f, task = self.form, self.task
        return copy.save(task.doc, task.refs, feature=task.feature, faces=f.faces.isChecked(),
                         combine=self.combined(), associative=f.associative.isChecked(),
                         retain=f.retain.isChecked(), offsets=list(self.offsets()),
                         metadata=self.metadata(), names=names)
