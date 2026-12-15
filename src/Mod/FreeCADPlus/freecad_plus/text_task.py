# SPDX-License-Identifier: LGPL-2.1-or-later
"""Text creation and in-place History editing."""
import FreeCAD as App
import FreeCADGui as Gui
import Part
from pivy import coin
from PySide6 import QtCore, QtWidgets as W
from . import document, editing, feature_visibility, modeling, panel, planes, result_names
from . import task_selection, text_profile as text
from .selection_list import reference_key, removing
from .task_panel import GeometryPreview, Operation
from .task_panel.placement import AnchorPicker, offset_summary, plane_point
from .task_panel.native_preview import LinearHandle
from .task_panel.controls import Section, GeometryField, dimension
from .task_status import TaskStatus
from .task_panel import ReferenceCollector, Issue
from .task_panel.session import PanelUI


_active = None


def attachment_label(ref):
    """Display the local face number while keeping the mapped reference intact."""
    obj, sub = ref
    element = Part.splitSubname(sub)[2] if sub else ''
    return obj.Label + (' · ' + element if element else '')


class TextTask(QtCore.QObject):
    def __init__(self, feature=None):
        super().__init__()
        self.ready = self.closed = self.after_apply = self.valid = False
        self.internal_selection = self.document_closing = False
        self.epoch = 0
        self.feature = feature
        self.doc = Gui.activeDocument().Document
        self.owner, self.path = modeling._context(self.doc)
        owner = self.definition = self.owner
        self.context = modeling._routing_context(self.doc, owner, self.path)
        self.world = editing.world_placement(self.doc, self.path)
        self.view = Gui.activeDocument().activeView()
        self.scene = self.view.getSceneGraph()
        self.form = W.QWidget()
        self.form.setWindowTitle('Text')
        layout = W.QVBoxLayout(self.form)
        layout.setContentsMargins(9, 6, 9, 6)
        layout.setSpacing(3)
        layout.addWidget(W.QLabel('Component: ' + owner.Label))
        layout.addWidget(W.QLabel('<b>Text</b>'))
        self.sections = {}
        self.fields = []

        def section(title):
            box = Section(title)
            self.sections[title] = box
            layout.addWidget(box)
            return box.body

        def qty(box, section_name, title, value, unit='mm'):
            field, editor = dimension(box, title, value=value, unit=unit)
            editor.parentWidget().layout().itemAt(0).widget().setMinimumWidth(86)
            self.fields.append((title, field, editor, section_name))

        attachment = section('Attachment')
        self.plane = GeometryField('Plane or planar face', ReferenceCollector(key=reference_key, multiple=False),
                                   describe=attachment_label)
        attachment.addWidget(self.plane)

        content = section('Text and font')
        self.edit = W.QPlainTextEdit()
        self.edit.setAccessibleName('Text')
        self.edit.setPlaceholderText('Enter text')
        self.edit.setFixedHeight(70)
        self.edit.setLineWrapMode(W.QPlainTextEdit.NoWrap)
        content.addWidget(self.edit)
        content.addWidget(W.QLabel('Shift+Enter for a new line'))
        font_row = W.QHBoxLayout()
        content.addLayout(font_row)
        label = W.QLabel('Font')
        label.setMinimumWidth(86)
        font_row.addWidget(label)
        self.fonts = W.QComboBox()
        self.fonts.addItems(list(text.FONTS))
        self.fonts.setCurrentText('Arial Bold')
        label.setBuddy(self.fonts)
        font_row.addWidget(self.fonts, 1)
        qty(content, 'Text and font', 'Cap height', 8)
        qty(content, 'Text and font', 'Line spacing', 12)
        self.fields[-1][1].setToolTip('Distance between baselines')
        content.addWidget(W.QLabel('Line spacing is measured between baselines.'))
        align = W.QHBoxLayout()
        content.addLayout(align)
        self.alignment = W.QButtonGroup(self.form)
        for i, name in enumerate(('Left', 'Center', 'Right')):
            button = W.QPushButton(name)
            button.setCheckable(True)
            button.setStyleSheet('QPushButton:checked { background: palette(highlight); color: palette(highlighted-text); border-radius: 3px; }')
            button.setAccessibleName('Align ' + name.lower())
            self.alignment.addButton(button, i)
            align.addWidget(button)
        self.alignment.button(1).setChecked(True)

        position = section('Placement')
        self.picker = AnchorPicker('text block')
        self.grid = self.picker.grid
        self.picking = False
        position.addWidget(self.picker)
        self.anchor = self.grid.anchor
        self.offsets = Section('Offsets and rotation', False)
        position.addWidget(self.offsets)
        self.sections['Offsets and rotation'] = self.offsets
        for axis, value, unit in [('X offset', 0, 'mm'), ('Y offset', 0, 'mm'), ('Rotation', 0, 'deg')]:
            qty(self.offsets.body, 'Offsets and rotation', axis, value, unit)
        self.offsets.summary.setText('X  0 mm     Y  0 mm     Rotation  0°')
        self.offsets.summary.show()
        self.offsets.header.toggled.connect(self.offsets.summary.setHidden)

        preview = section('Preview')
        self.names = result_names.Names(preview, owner, 'Text', feature)
        self.status = TaskStatus()
        layout.addWidget(self.status)
        self.shared = PanelUI(self, self.form, self.sections, preview=self.sections['Preview'])
        self.completion = self.shared.completion
        self.scheduler = self.shared.scheduler
        self.numbers = {}
        for key, (_, field, editor, group) in zip(text.DIMENSIONS, self.fields):
            self.numbers[key] = field
            self.shared.dimensions.add(key, field, editor, section=group, errors=self.shared.errors)
            self.shared.editors[field] = editor
            editor.validityChanged.connect(self.action_state)
            # Formula edits update the backing quantity with its signals blocked.
            # Schedule the preview after the editor evaluates the user's input.
            editor.formula.textChanged.connect(self.changed)
            field.valueChanged.connect(self.changed)
            field.committed.connect(self.changed)
        self.plane.changed.connect(self.changed)
        self.fonts.currentIndexChanged.connect(self.changed)
        self.edit.textChanged.connect(self.changed)
        self.anchor.idClicked.connect(self.changed)
        self.picker.custom.toggled.connect(self.anchor_mode)
        self.picker.pick.clicked.connect(self.start_pick)
        self.alignment.idClicked.connect(self.changed)
        self.names.changed.connect(self.action_state)
        self.load(feature)
        self.mask = None
        if feature:
            node = feature.ViewObject.SwitchNode
            self.mask = node, node.whichChild.getValue()
            node.whichChild = -1
            self.shared.resources.add(self.restore_mask)
        event = coin.SoMouseButtonEvent.getClassTypeId()
        callback = self.view.addEventCallbackPivy(event, self.click)
        self.shared.resources.add(lambda: self.view.removeEventCallbackPivy(event, callback))
        selected = [(e.DocumentName, e.ObjectName, sub) for e in Gui.Selection.getSelectionEx('*', 0)
                    for sub in e.SubElementNames or ('',)]
        Gui.Selection.addObserver(self)
        self.shared.resources.add(lambda: Gui.Selection.removeObserver(self))
        App.addDocumentObserver(self)
        self.shared.resources.add(lambda: App.removeDocumentObserver(self))
        editing.add_context_observer(self.context_changed)
        self.shared.resources.add(lambda: editing.remove_context_observer(self.context_changed))
        feature_visibility.begin(self)
        self.shared.resources.add(lambda: feature_visibility.end(self))
        task_selection.begin(self, highlight=False)
        self.shared.resources.add(lambda: task_selection.end(self))
        self.origin_visibility = None
        self.ready = True
        if feature is None:
            for item in selected:
                self.addSelection(*item)
        self.render()

    def load(self, feature):
        cfg = text.settings(feature) if feature else text.DEFAULTS
        self.edit.setPlainText(cfg['text'])
        self.fonts.setCurrentText(cfg['font'])
        self.alignment.button(cfg['alignment']).setChecked(True)
        self.grid.restore(cfg['anchor'])
        self.custom_point = list(cfg['anchor'])
        self.picker.show_point(self.custom_point)
        self.picker.custom.setChecked(cfg['custom'])
        self.picker.preset.setChecked(not cfg['custom'])
        self.picking = False
        for key, field in self.numbers.items():
            field.setValue(cfg[key])
        if feature:
            self.shared.dimensions.restore(feature)
        for editor in self.shared.editors.values():
            editor.reload()
        ref = text.support(feature) if feature else None
        self.plane.collector.replace([ref] if ref and ref[0] else [])
        self.plane.refresh()

    def config(self):
        return dict(text=self.edit.toPlainText(), font=self.fonts.currentText(),
                    alignment=self.alignment.checkedId(), custom=self.picker.custom.isChecked(),
                    anchor=self.custom_point if self.picker.custom.isChecked() else self.grid.point(),
                    **{k: f.value() for k, f in self.numbers.items()})

    def anchor_mode(self, custom):
        if not self.ready:
            return
        if custom:
            self.custom_point = self.grid.point()
            self.picker.show_point(self.custom_point)
        self.changed()

    def start_pick(self):
        self.render(force=True)
        if not self.valid or not self.shared.visible.isChecked():
            self.shared.errors.present((Issue('Show a valid text preview before picking a point.', 'Placement'),))
            return
        if not all(self.shared.editable(self.numbers[key]) for key in ('x', 'y')):
            self.shared.errors.present((Issue('Unlock X and Y offsets before picking a new anchor.', 'Placement'),))
            return
        self.picking = True
        self.status.setText('Click the anchor point inside the text block.')

    def anchor_frame(self):
        return self.world.multiply(text.placement(self.owner, self.input_references()[0], self.config(), self.feature))

    def pick_world(self, world):
        self.check()
        if not self.picking or not self.valid:
            return
        ref = self.input_references()[0]
        local = self.anchor_frame().inverse().multVec(world)
        u, v = self.custom_point
        width, height = self.size
        point = [u + local.x / width, v + local.y / height]
        if any(t < -1e-8 or t > 1+1e-8 for t in point):
            raise ValueError('Pick a point inside the text block.')
        # Offsets refer to the anchor in unrotated support coordinates. Move
        # that origin to the pick so changing the pivot does not move the text.
        offset = self.world.multiply(text.frame(self.owner, ref, self.feature)).inverse().multVec(world)
        values = [(self.numbers['x'], offset.x), (self.numbers['y'], offset.y)]
        if any(not self.shared.editable(field) or not field.minimum() <= value <= field.maximum()
               for field, value in values):
            raise ValueError('The picked point requires editable offsets within range.')
        self.picking = False
        self.custom_point = [max(0., min(1., t)) for t in point]
        self.picker.show_point(self.custom_point)
        for field, value in values:
            field.setValue(value)
        self.render(force=True)

    def click(self, callback):
        if self.closed or not self.picking:
            return
        event = callback.getEvent()
        if event.getState() != coin.SoButtonEvent.DOWN or event.getButton() != coin.SoMouseButtonEvent.BUTTON1:
            return
        callback.setHandled()
        try:
            self.pick_world(plane_point(self.view, event, self.anchor_frame()))
        except (ValueError, RuntimeError, ReferenceError) as error:
            self.shared.errors.present((Issue(str(error), 'Placement'),))

    def input_references(self):
        return self.plane.collector.references

    def input_shape(self, ref):
        shape = planes.shape(self.owner, ref)
        if shape.BoundBox.DiagonalLength > 1e6:
            _, origin, normal = planes.describe(self.owner, ref)
            return Part.makePlane(60, 45, origin, normal)
        return shape

    def draw_guides(self, node):
        pass

    @task_selection.picked
    def addSelection(self, doc, name, sub, *args):
        if self.closed or self.internal_selection or self.shared.controller.busy or self.picking:
            return
        try:
            self.check()
            ref = text.canonical(self.owner, (App.getDocument(doc).getObject(name), sub))
            remove = removing()
            if not remove:
                document.require_predecessors(self.owner, self.feature, [ref])
                text.frame(self.owner, ref)
            self.plane.accept_pick(ref, remove=remove)
        except Exception as error:
            self.shared.errors.present((Issue(str(error), 'Attachment'),))

    def check(self):
        if self.closed or not Gui.activeDocument() or Gui.activeDocument().activeView() != self.view:
            raise ValueError('Return to the original view.')
        if modeling._routing_context(self.doc, *modeling._context(self.doc)) != self.context:
            raise ValueError('The edited component changed. Reopen Text.')

    def context_changed(self):
        if self.closed or self.shared.controller.busy:
            return
        try:
            self.check()
        except Exception:
            self.reject()

    def slotChangedObject(self, obj, prop):
        if self.ready and not self.closed and obj.Document == self.owner.Document and prop in (
                'Shape', 'Placement', 'Geometry', 'Constraints'):
            self.epoch += 1
            self.shared.schedule()

    def slotDeletedObject(self, obj):
        if not self.closed and not self.shared.controller.busy:
            if obj == self.feature:
                self.reject()
            elif any(ref[0] == obj for ref in self.input_references()):
                self.plane.clear()

    def slotDeletedDocument(self, doc):
        if not self.closed and doc in (self.doc, self.owner.Document):
            self.document_closing = True
            self.reject()

    def changed(self, *args):
        if self.ready and not self.closed:
            self.picking = False
            self.valid = False
            self.action_state()
            self.shared.schedule()

    def evaluate_preview(self):
        cfg = self.config()
        shape, self.size = text.solve(self.owner, self.input_references()[0], cfg, self.feature)
        return GeometryPreview(result=shape, overlay=shape)

    def render(self, *, automatic=None, force=False):
        if not self.ready or self.closed or self.shared.controller.busy:
            return
        ui = self.shared
        try:
            self.check()
            self.world = editing.world_placement(self.doc, self.path)
            refs = self.input_references()
            cfg = self.config()
            self.offsets.summary.setText(offset_summary((label, self.numbers[k])
                for k, label in [('x','X'), ('y','Y'), ('rotation','Rotation')]))
            if not refs and self.origin_visibility is None:
                from .sketch_visibility import Planes
                self.origin_visibility = Planes(self.owner)
                self.shared.resources.add(self.origin_visibility.restore)
            elif self.origin_visibility:
                if refs:
                    self.origin_visibility.restore()
                elif self.origin_visibility.closed:
                    self.origin_visibility.apply()
            ready = bool(refs and cfg['text'].strip())
            issues = list(ui.issues())
            if ready:
                ui.preview.update(key=(repr(cfg), reference_key(refs[0]), self.epoch, str(self.world)),
                                  evaluate=self.evaluate_preview, inputs=refs, mode=ui.mode(),
                                  operation=Operation.NEW, refresh=force,
                                  automatic=ui.automatic.isChecked() if automatic is None else automatic)
                if ui.preview.error:
                    issues.append(Issue(str(ui.preview.error), 'Text and font'))
            else:
                ui.preview.invalidate()
                ui.backend.clear_geometry()
                ui.backend.show_inputs(refs)
            self.valid = ready and ui.preview.geometry is not None and not issues
            if not self.valid or not ui.visible.isChecked():
                self.picking = False
            if self.mask:
                self.mask[0].whichChild = -1
            ui.errors.present(issues)
            if not issues:
                message = 'Select a plane or planar face and enter text.'
                if not refs and self.feature and self.feature.TextError:
                    message = 'The original support could not be restored. Select the intended plane or planar face.'
                if ready:
                    message = 'Closed profiles ready for Extrude.' if self.valid else 'Preview needs update.'
                self.status.setText('Click the anchor point inside the text block.' if self.picking else message)
                self.status.show()
            ui.update_handles()
        except Exception as exc:
            self.valid = False
            ui.errors.present((Issue(str(exc), 'Attachment'),))
        self.action_state()

    def create_handles(self):
        height = self.numbers['height']
        if not self.shared.editable(height):
            return ()
        frame = self.anchor_frame()
        u, v = self.config()['anchor']
        w, h = self.size
        point = frame.multVec(App.Vector((1-u)*w + .35*height.value(), (1-v)*h, 0))
        direction = frame.Rotation.multVec(App.Vector(0,1,0))
        return (LinearHandle(self, read=height.value, write=lambda value: self.shared.drag(height, value),
                             editable=lambda: self.shared.editable(height), position=lambda: (point, direction)),)

    def has_pending(self):
        return bool(self.feature or self.input_references() or self.edit.toPlainText()) or not self.after_apply

    def action_state(self, *args):
        if not self.closed and self.ready:
            valid = bool(self.names.field.text().strip() and self.input_references()
                         and self.edit.toPlainText().strip() and not self.shared.issues())
            if self.shared.visible.isChecked() and self.shared.automatic.isChecked():
                valid = valid and self.valid
            self.completion.set_state(valid=valid, pending=self.has_pending(), busy=self.shared.controller.busy)

    def flush(self):
        self.shared.flush()

    def validate(self):
        issues = list(self.shared.issues())
        refs = self.input_references()
        try:
            self.names.value()
        except ValueError as exc:
            issues.append(Issue(str(exc), 'Preview'))
        if not refs:
            issues.append(Issue('Select a plane or planar face.', 'Attachment'))
        else:
            try:
                text.solve(self.owner, refs[0], self.config(), self.feature)
            except Exception as exc:
                issues.append(Issue(str(exc), 'Text and font'))
        return issues

    def restore_mask(self):
        if self.mask:
            try:
                self.mask[0].whichChild = self.mask[1]
            except (ReferenceError, RuntimeError):
                pass
            self.mask = None

    @feature_visibility.committing
    def commit(self):
        self.result = text.save(self.doc, self.input_references()[0], self.config(), self.feature,
                                self.names.value(), self.shared.dimensions.metadata())
        self.restore_mask()
        return True

    def reset_after_apply(self):
        self.ready = False
        self.feature = None
        self.after_apply = True
        self.valid = False
        self.names.reset()
        self.shared.dimensions.context = (str(self.owner.Document.Uid), self.owner.Name, None, self.owner.Document.Name)
        for editor in self.shared.editors.values():
            editor.variable_context = self.shared.dimensions.context
        self.load(None)
        feature_visibility.end(self)
        task_selection.completed(self)
        self.shared.preview.invalidate()
        self.shared.backend.clear_geometry()
        self.shared.backend.show_inputs([])
        self.shared.clear_handles()
        self.ready = True
        feature_visibility.begin(self)
        self.shared.scheduler.request()

    def discard_pending(self): pass

    def close(self):
        global _active
        self.closed = True
        self.shared.close()
        Gui.Control.closeDialog()
        panel.end_feature_task(self)
        _active = None

    def getStandardButtons(self): return 0
    def apply(self): return self.shared.controller.apply()
    def accept(self): return self.shared.controller.done()
    def reject(self): return self.shared.controller.cancel()


def show(feature=None):
    global _active
    if Gui.Control.activeDialog():
        raise ValueError('Finish the current task first.')
    _active = TextTask(feature)
    Gui.Control.showDialog(_active)
    panel.begin_feature_task(_active)
    return _active


class Command:
    def GetResources(self):
        return dict(MenuText='Text', Pixmap='Draft_ShapeString',
                    ToolTip='Create an editable text profile on a plane or planar face.')

    def IsActive(self):
        from .idle_tasks import eligible
        return eligible()

    def Activated(self):
        try:
            show()
        except Exception as exc:
            from .thicken_task import show_error
            show_error('Text', str(exc))


def install():
    Gui.addCommand('FreeCADPlus_Text', Command())
