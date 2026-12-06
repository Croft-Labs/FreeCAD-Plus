# SPDX-License-Identifier: LGPL-2.1-or-later
"""Shared Boolean creation/edit task, with draft-only inputs and native previews."""
from . import task_selection
import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore, QtWidgets
from pivy import coin
from . import boolean, document, editing, extrude_task, modeling, planes
from .plane_task import label
from .selection_list import removing


class BooleanTask(extrude_task.ExtrudeTask):
    engine = boolean
    title = 'Boolean'
    icon = 'Part_Booleans'
    selection_noun = 'solids'

    def configure_form(self):
        for section in (self.operation, self.start, self.extent, self.advanced): section.hide()
        self.fields = {}; self.numbers = []; self.values = {}
        layout = self.form.layout()
        self.kind_section = self.section(layout, 'Boolean')
        layout.removeWidget(self.kind_section); layout.insertWidget(1, self.kind_section)
        row = QtWidgets.QHBoxLayout(); self.kind_section.layout.addLayout(row)
        self.kind_group = QtWidgets.QButtonGroup(self); self.kinds = {}
        for name in boolean.KINDS:
            button = QtWidgets.QRadioButton(name); self.kind_group.addButton(button)
            self.kinds[name] = button; row.addWidget(button); button.toggled.connect(self.changed)
        self.kinds['Union'].setChecked(True)
        self.explanation = label(''); self.kind_section.layout.addWidget(self.explanation)
        self.target_section = self.section(layout, 'Target solid')
        layout.removeWidget(self.target_section); layout.insertWidget(2, self.target_section)
        row = QtWidgets.QHBoxLayout(); self.target_section.layout.addLayout(row)
        self.target_field = QtWidgets.QLineEdit(); self.target_field.setReadOnly(True)
        self.target_field.setPlaceholderText('Click here, then pick the target solid')
        self.target_field.installEventFilter(self); row.addWidget(self.target_field,1)
        self.fields['target'] = self.target_field
        self.clear_target_button = QtWidgets.QPushButton('Clear'); row.addWidget(self.clear_target_button)
        self.clear_target_button.clicked.connect(lambda: self.clear_reference('target'))
        self.profile.header.setText('Tool solids')
        self.profile_hint.setText('Click solids to add. Shift-click to remove.\nA face or edge pick selects its whole solid.')
        self.profiles.setMinimumHeight(self.profiles.fontMetrics().height()*5+30)
        self.profiles.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)
        self.profiles.viewport().installEventFilter(self)
        for button in self.profile.findChildren(QtWidgets.QPushButton):
            if button.text() == 'Whole sketch': button.hide()
        self.swap = QtWidgets.QPushButton('Swap target with selected tool')
        self.profile.layout.addWidget(self.swap); self.swap.clicked.connect(self.swap_tool)
        self.profiles.itemSelectionChanged.connect(self.update_buttons)
        self.result_section = self.section(layout, 'Result')
        layout.removeWidget(self.result_section); layout.insertWidget(layout.indexOf(self.preview), self.result_section)
        self.keep = QtWidgets.QCheckBox('Keep tool bodies'); self.result_section.layout.addWidget(self.keep)
        self.keep.toggled.connect(self.changed)
        self.result_section.layout.addWidget(label('Keep tools as separate visible results.\nSource geometry always remains in History.'))
        self.result_section.layout.addWidget(self.refine); self.refine.show()
        self.result_section.layout.addWidget(label('Disconnected pieces become separate bodies.'))
        self.options = self.section(layout, 'Advanced', False)
        layout.removeWidget(self.options); layout.insertWidget(layout.indexOf(self.preview), self.options)
        self.tolerance_row, self.tolerance = self.numeric(self.options.layout, 'Fuzzy tolerance', 0.)
        self.tolerance.setProperty('PlusPreferenceDecimals', True); self.tolerance.setRange(0,1000)
        self.options.layout.addWidget(label('Default 0. Increase only to resolve small gaps.'))
        self.display.clear(); self.display.addItems(['Result','Inputs'])

    def mode(self): return 'Subtract' if self.kinds['Subtract'].isChecked() else 'Add'
    def output(self): return 'Solid'
    def update_target(self): pass
    def refresh_target(self): pass  # Both input roles are rendered together below.
    def quantity_fields(self): return {'Boolean_tolerance': self.tolerance}
    def settings(self):
        return dict(kind=next(k for k,b in self.kinds.items() if b.isChecked()),
                    keep=self.keep.isChecked(), refine=self.refine.isChecked(), tolerance=self.values[self.tolerance])
    def update_output(self):
        self.explanation.setText({'Union':'Combine the target and all tools.',
                                 'Intersection':'Keep only material common to the target and every tool.',
                                 'Subtract':'Remove all tool material from the target.'}[self.settings()['kind']])
        self.update_buttons()
    def update_buttons(self):
        self.swap.setEnabled(bool(self.links) and len(self.profiles.selectedItems()) == 1)
    def require_target(self):
        if self.links: return True
        self.status.setText('Pick the target solid.'); self.set_ok(False); return False
    def valid_target(self, obj):
        try: boolean.source(self.owner, (obj,''), self.feature); return True
        except (ValueError, RuntimeError, ReferenceError): return False
    def target_candidates(self):
        candidates = []
        for obj in self.owner.Group:
            candidate = obj.Tip if obj.TypeId == 'PartDesign::Body' else obj
            if candidate and self.valid_target(candidate): candidates.append(candidate)
        return candidates
    def load_feature(self, feature):
        self.refs = planes.flatten(feature.ProfileReferences); self.links = boolean.references(feature)
        v = boolean.settings(feature); self.kinds[v['kind']].setChecked(True)
        self.keep.setChecked(v['keep']); self.refine.setChecked(v['refine'])
        self.tolerance.setValue(v['tolerance']); self.values[self.tolerance] = self.tolerance.value()
        from .quantity_fields import restore
        restore(feature, self.quantity_fields()); self.pick = None
    def initial_selection(self, which):
        self.kinds[which if which in boolean.KINDS else 'Union'].setChecked(True)
        raw = [(e.Object,sub) for e in Gui.Selection.getSelectionEx('*',0) for sub in e.SubElementNames or ('',)]
        self.entry_error = ''
        self.pick = 'target'
        for ref in raw:
            try: self.intake(ref)
            except Exception as exc: self.entry_error = str(exc)
        if not raw:
            candidates = self.target_candidates()
            if len(candidates) == 1: self.links = {'target':(candidates[0],'')}; self.pick = 'profile'
    def intake(self, raw, remove=False):
        ref = boolean.source(self.owner, raw, self.feature)
        if self.pick == 'target':
            if remove:
                if self.links.get('target') == ref: self.links = {}
                return
            if ref in self.refs: raise ValueError('This solid is already a tool. Use Swap or remove it from the tools first.')
            self.links = {'target':ref}; self.pick = 'profile'
        else:
            if remove: self.refs = [r for r in self.refs if r != ref]; return
            if ref == self.links.get('target'): raise ValueError('The target cannot also be a tool.')
            if ref not in self.refs: self.refs.append(ref)
    def refresh_fields(self):
        selected = {self.profiles.row(item) for item in self.profiles.selectedItems()}
        self.profiles.clear()
        for i,(obj,_) in enumerate(self.refs):
            self.profiles.addItem(obj.Label)
            if i in selected: self.profiles.item(i).setSelected(True)
        self.target_field.setText(self.links['target'][0].Label if self.links else '')
        self.update_buttons()
    def clear_reference(self, key):
        self.links = {}; self.pick = 'target'; self.refresh_fields(); self.changed()
    def clear_profile(self): self.refs = []; self.pick = 'profile'; self.refresh_fields(); self.changed()
    def remove_profile(self):
        indices = {self.profiles.row(item) for item in self.profiles.selectedItems()}
        self.refs = [r for i,r in enumerate(self.refs) if i not in indices]
        self.refresh_fields(); self.changed()
    def swap_tool(self):
        items = self.profiles.selectedItems()
        if not self.links or len(items) != 1: return
        index = self.profiles.row(items[0]); target = self.links['target']
        self.links['target'] = self.refs[index]; self.refs[index] = target
        self.refresh_fields(); self.changed()
    def eventFilter(self, obj, event):
        if not self.ready or self.closed: return False
        if obj in (self.target_field,self.profiles,self.profiles.viewport()):
            if event.type() in (QtCore.QEvent.FocusIn,QtCore.QEvent.MouseButtonPress):
                self.pick = 'target' if obj is self.target_field else 'profile'
            if obj is not self.target_field and event.type() in (QtCore.QEvent.ShortcutOverride,QtCore.QEvent.KeyPress) and event.key() == QtCore.Qt.Key_Delete:
                if event.type() == QtCore.QEvent.KeyPress: self.remove_profile()
                event.accept(); return True
        return False
    def focus_changed(self, old, current):
        if self.closed or current is None or not self.form.isAncestorOf(current): return
        pick = ('target' if current is self.target_field else 'profile'
                if current is self.profiles or self.profiles.isAncestorOf(current) else None)
        if pick != self.pick:
            self.pick = pick
            if self.ready and self.automatic.isChecked(): self.render()
    @task_selection.picked
    def addSelection(self, doc, obj, sub, point=None):
        if self.closed or self.pick not in ('target','profile'): return
        try:
            self.check(); self.intake((App.getDocument(doc).getObject(obj),sub),removing())
            self.refresh_fields(); self.changed()
        except Exception as exc: self.status.setError(str(exc))
        finally: Gui.Selection.removeSelection(doc,obj,sub)
    def changed(self, *args):
        if not self.ready or self.closed: return
        self.update_output(); self.presentation.update_style()
        if self.automatic.isChecked(): self.render()
        else:
            self.clear_overlay(); self.clear_target(); self.valid = False; self.result_shape = None
            self.set_ok(bool(self.links and self.refs)); self.status.setText('Preview needs update.')
    def render(self, *args):
        if not self.ready or self.closed: return
        self.update_output(); self.clear_overlay(); self.clear_target(); self.valid = False; self.result_shape = None
        error = None
        try:
            self.check()
            self.result_shape, _, _ = boolean.evaluate(self.owner,self.refs,self.links,self.settings(),self.feature)
            self.valid = True; self.revisions += 1
            count = len(self.result_shape.Solids)
            self.status.setText(self.settings()['kind']+' preview · '+str(count)+(' body.' if count == 1 else ' separate bodies.'))
        except Exception as exc:
            error = exc
            if self.links and self.refs: self.status.setError(str(exc))
            else: self.status.setText('Pick the target solid.' if not self.links else 'Pick at least one different tool solid.')
        if self.visible.isChecked():
            self.world = editing.world_placement(self.doc,self.path)
            self.overlay = coin.SoSeparator(); pick = coin.SoPickStyle(); pick.style = coin.SoPickStyle.UNPICKABLE; self.overlay.addChild(pick)
            inputs = [*self.links.values(), *self.refs]
            try:
                if self.valid and self.display.currentText() == 'Result' and not self.pick:
                    self.add_shape(self.result_shape,(.65,.68,.70),0); self.showing_result = True
                    if self.keep.isChecked():
                        for ref in self.refs: self.add_shape(planes.shape(self.owner,ref),(.65,.68,.70),.35)
                else:
                    packed = App.ParamGet('User parameter:BaseApp/Preferences/View').GetUnsigned('SelectionColor',0x1CAD1CFF)
                    target_color = tuple(((packed >> shift) & 255)/255. for shift in (24,16,8))
                    if self.links: self.add_shape(planes.shape(self.owner,self.links['target']),target_color,.25)
                    color = ((.9,.15,.12) if self.mode() == 'Subtract' else (.9,.75,.1)) if not error else (.95,.25,.45)
                    for ref in self.refs: self.add_shape(planes.shape(self.owner,ref),color,.45)
                self.hide_results([obj for obj,_ in inputs] + boolean.outputs(self.feature))
                self.scene.addChild(self.overlay)
            except (ValueError,RuntimeError,ReferenceError): self.clear_overlay()
        self.set_ok(self.valid)
    def accept(self):
        controller = getattr(self.tolerance,'_formula_controller',None)
        if controller and (controller.dirty or getattr(self.tolerance,'_formula_error',None)) and not controller.commit():
            self.status.setError('Correct the fuzzy tolerance expression before accepting.'); return False
        return super().accept()


def show(feature=None, which='Union'):
    if Gui.Control.activeDialog(): raise ValueError('Finish the current task first.')
    feature = boolean.primary(feature)
    if feature is not None and not boolean.is_boolean(feature): raise ValueError('This Boolean uses its native editor.')
    from .secondary_panels import BooleanPanel
    task = BooleanPanel(feature,which); extrude_task._active = task
    Gui.Control.showDialog(task); task.changed()
    if getattr(task,'entry_error',''): task.status.setError(task.entry_error)
    from . import panel
    panel.begin_feature_task(task); return task


def dispatch(which='Union', native_non_solids=True):
    if native_non_solids:
        for entry in Gui.Selection.getSelectionEx('*',0):
            for sub in entry.SubElementNames or ('',):
                obj = entry.Object.getSubObject(sub,1) if sub else entry.Object
                if obj is not None and hasattr(obj,'Shape') and not obj.Shape.Solids: return False
    try: show(which=which)
    except Exception as exc:
        from .thicken_task import show_error
        show_error('Boolean',str(exc))
    return True


class Command:
    def GetResources(self): return dict(MenuText='Boolean',ToolTip='Union, intersect or subtract solid bodies',Pixmap='Part_Booleans')
    def IsActive(self): return Gui.activeDocument() is not None and not Gui.Control.activeDialog()
    def Activated(self):
        if not any('PlusFormat' in o.PropertiesList for o in Gui.activeDocument().Document.Objects): Gui.runCommand('Part_Boolean')
        else: dispatch(native_non_solids=False)


def install(): Gui.addCommand('FreeCADPlus_Boolean',Command())
