# SPDX-License-Identifier: LGPL-2.1-or-later
"""Combined Sweep task with independent section and path collectors."""
from . import task_selection
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore, QtWidgets
from . import document, extrude_task, loft_task, modeling, planes, sweep
from .plane_task import buttons, label
from .selection_list import SelectionList, removing, reference_key


class SweepTask(extrude_task.ExtrudeTask):
    engine = sweep
    title = 'Sweep'
    icon = 'PartDesign_AdditivePipe'
    selection_noun = 'sections'
    move_section = loft_task.LoftTask.move_section
    sections_moved = loft_task.LoftTask.sections_moved
    changed = loft_task.LoftTask.changed
    pick_region = loft_task.LoftTask.pick_region

    def configure_form(self):
        self.profile.header.setText('Sections')
        self.start.hide();self.extent.hide();self.advanced.hide()
        self.fields = {'target': self.fields['target']};self.numbers = [];self.values = {}
        self.profile_mode = self.combo(self.profile.layout, 'Profile mode', ['Constant', 'Multisection'])
        mode_row = self.profile.layout.takeAt(self.profile.layout.count() - 1)
        self.profile.layout.insertItem(0, mode_row)
        for button in self.profile.findChildren(QtWidgets.QPushButton):button.hide()
        buttons(self.profile.layout, [('Up', lambda:self.move_section(-1)), ('Down', lambda:self.move_section(1)),
                                      ('Remove', self.remove_profile), ('Clear', self.clear_profile)])
        self.profiles.setDragDropMode(QtWidgets.QAbstractItemView.InternalMove)
        self.profiles.model().rowsMoved.connect(self.sections_moved)
        layout = self.form.layout()
        self.collectors = {}
        self.path_section = self.section(layout, 'Sweep path')
        layout.removeWidget(self.path_section);layout.insertWidget(layout.indexOf(self.preview), self.path_section)
        self.collector(self.path_section.layout, 'path')
        self.options = self.section(layout, 'Sweep options')
        layout.removeWidget(self.options);layout.insertWidget(layout.indexOf(self.preview), self.options)
        self.orientation = self.combo(self.options.layout, 'Orientation', sweep.ORIENTATIONS)
        self.transition = self.combo(self.options.layout, 'Corners', sweep.TRANSITIONS)
        self.auxiliary_row = QtWidgets.QWidget();aux = QtWidgets.QVBoxLayout(self.auxiliary_row);aux.setContentsMargins(0,0,0,0)
        aux.addWidget(label('Auxiliary path'));self.collector(aux, 'auxiliary')
        self.curvilinear = QtWidgets.QCheckBox('Match path length ratios');self.curvilinear.setChecked(True)
        self.curvilinear.toggled.connect(self.changed);aux.addWidget(self.curvilinear)
        self.options.layout.addWidget(self.auxiliary_row)
        self.binormal_row = QtWidgets.QWidget();row = QtWidgets.QHBoxLayout(self.binormal_row);row.setContentsMargins(0,0,0,0)
        self.binormal = {}
        for axis, value in (('x',1.), ('y',0.), ('z',0.)):
            _, field = self.numeric(row, axis.upper(), value, '')
            self.binormal[axis] = field
        self.options.layout.addWidget(self.binormal_row)
        self.options.layout.addWidget(self.refine);self.refine.show()

    def collector(self, layout, role):
        layout.addWidget(label('Click to add path edges or a whole sketch; Shift-click to remove.'))
        field = SelectionList();field.installEventFilter(self);layout.addWidget(field)
        field.setObjectName('Sweep' + role.title());self.collectors[role] = field
        buttons(layout, [('Remove', lambda:self.remove_path(role)), ('Clear', lambda:self.remove_path(role, True))])

    def usable_geometry(self, obj, sheet=False):return super().usable_geometry(obj, True)

    def initial_selection(self, which):
        # Reuse the shared target/section entry policy, including open sections.
        loft_task.LoftTask.initial_selection(self, 'SubtractiveLoft' if which == 'SubtractivePipe' else
                                            'AdditiveLoft' if which == 'AdditivePipe' else 'Loft')

    def quantity_fields(self):
        return {sweep.PREFIX + 'binormal_' + axis: field for axis, field in self.binormal.items()}

    def settings(self):
        return dict(output=self.output(), operation=self.mode(), profile_mode=self.profile_mode.currentText(),
                    orientation=self.orientation.currentText(), transition=self.transition.currentText(),
                    curvilinear=self.curvilinear.isChecked(), refine=self.refine.isChecked(),
                    **{'binormal_' + axis:self.values[field] for axis, field in self.binormal.items()})

    def load_feature(self, feature):
        self.refs = planes.flatten(feature.ProfileReferences);self.links = sweep.references(feature)
        values = sweep.settings(feature)
        self.outputs[values['output']].setChecked(True);self.modes[values['operation']].setChecked(True)
        for name in ('profile_mode', 'orientation', 'transition'):getattr(self, name).setCurrentText(values[name])
        for name in ('curvilinear', 'refine'):getattr(self, name).setChecked(values[name])
        for axis, field in self.binormal.items():
            field.setValue(values['binormal_' + axis]);self.values[field] = field.value()
        from .quantity_fields import restore
        restore(feature, self.quantity_fields())

    def refresh_fields(self):
        super().refresh_fields()
        for i in range(len(self.refs)):self.profiles.item(i).setData(QtCore.Qt.UserRole, i)
        for role, field in self.collectors.items():
            field.clear()
            for obj, sub in sweep.path_references(self.links, role):
                field.addItem(obj.Label + ' · ' + (Part.splitSubname(sub)[2] or 'All curves'))

    def update_output(self):
        super().update_output()
        sheet = self.output() == 'Sheet';multi = self.profile_mode.currentText() == 'Multisection'
        self.profile_hint.setText(('Select open or closed section curves.' if sheet else 'Select closed section profiles.') +
                                 (' Select in path order; drag rows or use Up / Down.' if multi else ' Constant uses one section.'))
        for button in self.profile.findChildren(QtWidgets.QPushButton):
            if button.text() in ('Up', 'Down'):button.setEnabled(multi)
        self.profiles.setDragDropMode(QtWidgets.QAbstractItemView.InternalMove if multi else QtWidgets.QAbstractItemView.NoDragDrop)
        self.auxiliary_row.setVisible(self.orientation.currentText() == 'Auxiliary')
        self.binormal_row.setVisible(self.orientation.currentText() == 'Binormal')
        with QtCore.QSignalBlocker(self.display):self.display.setItemText(0, 'Sweep preview' if sheet else 'Tool volume')

    def eventFilter(self, obj, event):
        role = next((role for role, field in getattr(self, 'collectors', {}).items() if obj is field), None)
        if role is None:return super().eventFilter(obj, event)
        if event.type() in (QtCore.QEvent.FocusIn, QtCore.QEvent.MouseButtonPress):
            self.pick = role
            if self.presentation:self.presentation.update_style()
        if event.type() in (QtCore.QEvent.ShortcutOverride, QtCore.QEvent.KeyPress) and event.key() == QtCore.Qt.Key_Delete:
            event.accept()
            if event.type() == QtCore.QEvent.KeyPress:self.remove_path(role)
            return True
        return False

    def focus_changed(self, old, current):
        if self.closed or current is None or not self.form.isAncestorOf(current):return
        role = next((role for role, field in self.collectors.items() if current is field or field.isAncestorOf(current)), None)
        if role is None:return super().focus_changed(old, current)
        self.pick = role;self.presentation.update_style()

    def remove_path(self, role, clear=False):
        refs = sweep.path_references(self.links, role);row = self.collectors[role].currentRow()
        if clear:refs = []
        elif row >= 0:refs.pop(row)
        sweep.set_path(self.links, refs, role);self.refresh_fields();self.changed()

    def highlight_profile(self):
        refs = self.refs
        try:
            self.refs = refs + sweep.path_references(self.links)
            if self.orientation.currentText() == 'Auxiliary':self.refs += sweep.path_references(self.links, 'auxiliary')
            super().highlight_profile()
        finally:self.refs = refs

    @task_selection.picked
    def addSelection(self, doc, name, sub, *args):
        if self.closed:return
        if self.pick == 'target':return super().addSelection(doc, name, sub, *args)
        try:
            self.check()
            if not removing() and not self.require_target():
                Gui.Selection.removeSelection(doc, name, sub);return
            ref = planes.canonical(self.owner, [(App.getDocument(doc).getObject(name), sub)])[0]
            role = self.pick
            if role == 'profile':ref = sweep.profile_reference(ref)
            else:ref = sweep.path_reference(ref)
            refs = list(self.refs) if role == 'profile' else sweep.path_references(self.links, role)
            if removing():
                if role != 'profile' and Part.splitSubname(ref[1])[2].startswith('Edge') and (ref[0], '') in refs:
                    refs.remove((ref[0], ''));refs.extend((ref[0], 'Edge' + str(i + 1)) for i in range(len(ref[0].Shape.Edges)))
                refs = [old for old in refs if reference_key(old) != reference_key(ref)]
            elif not any(reference_key(old) == reference_key(ref) for old in refs):
                document.require_predecessors(self.owner, self.feature, [ref])
                if role == 'profile':sweep.section_shapes(self.owner, ref, self.output())
                else:sweep.path_edges(self.owner, ref)
                if role != 'profile' and not ref[1]:refs = [old for old in refs if old[0] != ref[0]]
                if role == 'profile' or not ref[1] or (ref[0], '') not in refs:refs.append(ref)
            if role == 'profile':self.refs = refs
            else:sweep.set_path(self.links, refs, role)
            self.refresh_fields();self.changed();Gui.Selection.removeSelection(doc, name, sub)
        except Exception as exc:self.status.setError(str(exc))


def show(feature=None, which='Sweep'):
    if Gui.Control.activeDialog():raise ValueError('Finish the current task first.')
    if feature is not None and not sweep.is_sweep(feature):raise ValueError('This feature uses the native editor.')
    from .modeling_panels import SweepPanel
    task = SweepPanel(feature, which);extrude_task._active = task
    Gui.Control.showDialog(task);task.render()
    if getattr(task, 'entry_error', ''):task.status.setError(task.entry_error)
    from . import panel
    panel.begin_feature_task(task)
    return task


def dispatch(which):
    modeling._context(Gui.activeDocument().Document)
    show(which=which)
    return True


class Command:
    def GetResources(self):
        return dict(MenuText='Sweep', ToolTip='Sweep section profiles along a path into a solid or sheet', Pixmap='PartDesign_AdditivePipe')

    def IsActive(self):return Gui.activeDocument() is not None and not Gui.Control.activeDialog()

    def Activated(self):
        try:
            if not any('PlusFormat' in obj.PropertiesList for obj in Gui.activeDocument().Document.Objects):
                Gui.runCommand('PartDesign_AdditivePipe');return
            show()
        except Exception as exc:
            from .thicken_task import show_error
            show_error('Sweep', str(exc))


def install():Gui.addCommand('FreeCADPlus_Sweep', Command())
