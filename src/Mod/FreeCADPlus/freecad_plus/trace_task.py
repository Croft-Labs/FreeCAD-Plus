# SPDX-License-Identifier: LGPL-2.1-or-later
"""Image Trace workflow. Only profile commits change the document."""
from pathlib import Path
from tempfile import TemporaryDirectory

import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
from PySide6 import QtCore, QtGui, QtWidgets as W

from . import document, editing, feature_visibility, image_trace, modeling, panel, planes
from . import quantity_fields, reference_image as images, task_selection
from .task_panel import GeometryPreview, Issue, Operation, ValidationFailure
from .task_panel.placement import offset_summary, plane_point
from .trace_ui import TraceControls


_active = None


class TraceTask(QtCore.QObject, TraceControls):
    def __init__(self, feature=None):
        super().__init__()
        self.ready = self.closed = self.after_apply = self.valid = False
        self.internal_selection = self.document_closing = False
        self.feature = feature
        self.doc = Gui.activeDocument().Document
        self.owner, self.path = modeling._context(self.doc)
        owner = self.definition = self.owner
        self.context = modeling._routing_context(self.doc, owner, self.path)
        self.world = editing.world_placement(self.doc, self.path)
        self.view = Gui.activeDocument().activeView()
        self.scene = self.view.getSceneGraph()
        self.build_form()
        self.raster_key = self.texture = None
        self.temp = TemporaryDirectory()
        self.shared.resources.add(self.temp.cleanup)
        self.source_layer = coin.SoSeparator()
        self.shared.backend.root.insertChild(self.source_layer, 0)
        self.masks = []
        self.shared.resources.add(self.restore_masks)
        self.restore(feature)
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
        self.ready = True
        if feature is None:
            for item in selected:
                self.addSelection(*item)
        self.render()

    def restore(self, feature):
        cfg = image_trace.settings(feature) if feature else image_trace.DEFAULTS
        self.picking = None
        self.file_path = ''
        self.filename.clear()
        self.dxf_name.setText('Image Trace.dxf')
        self.ref.setCurrentIndex(0)
        while self.ref.count()>1:
            self.ref.removeItem(self.ref.count()-1)
        for obj in self.owner.Group:
            if images.is_image(obj):
                self.ref.addItem(obj.Label, obj.Name)
        self.plane.clear()
        for obj in images.supports(self.owner):
            title = obj.Role.replace('_',' ')+' (component)' if obj.TypeId == 'App::Plane' else obj.Label
            self.plane.addItem(title, obj.Name)
            if getattr(obj,'Role','') == 'XY_Plane':
                self.plane.setCurrentIndex(self.plane.count()-1)
        self.existing.setChecked(True)
        if feature and cfg['linked']:
            if feature.TraceSource:
                self.ref.setCurrentIndex(self.ref.findData(feature.TraceSource.Name))
        elif feature:
            self.load.setChecked(True)
            self.file_path = str(feature.TraceFile)
            self.filename.setText(feature.TraceFileName)
            self.plane.setCurrentIndex(self.plane.findData(feature.TracePlane.Name) if feature.TracePlane else -1)
        self.point = list(cfg['anchor'])
        self.anchor.grid.restore(self.point)
        self.anchor.show_point(self.point)
        self.anchor.custom.setChecked(cfg['custom'])
        self.anchor.preset.setChecked(not cfg['custom'])
        self.lock.setChecked(cfg['aspect'])
        for key in ('auto_threshold','auto_blur','corners','invert'):
            getattr(self,key).setChecked(cfg[key])
        for key in ('threshold','blur','specks'):
            getattr(self,key).setValue(cfg[key])
        for key, field in self.numbers.items():
            field.setValue(cfg[key])
        self.ratio = cfg['width']/cfg['height']
        if feature:
            self.shared.dimensions.restore(feature)
        for editor in self.shared.editors.values():
            editor.reload()
        self.refresh_form()

    def source_object(self):
        name = self.ref.currentData()
        if name and self.existing.isChecked():
            return self.owner.Document.getObject(name)

    def plane_object(self):
        name = self.plane.currentData()
        if name and self.load.isChecked():
            return self.owner.Document.getObject(name)

    def has_source(self):
        return bool(self.file_path if self.load.isChecked() else self.source_object())

    def active_dimension_keys(self):
        if self.existing.isChecked():
            return {'tolerance'}
        if self.export.isChecked():
            return {'width','height','tolerance'}
        return set(self.numbers)

    def config(self):
        cfg = dict(image_trace.DEFAULTS, linked=self.existing.isChecked(), anchor=self.point,
                   custom=self.anchor.custom.isChecked(), aspect=self.lock.isChecked())
        for key in self.active_dimension_keys():
            cfg[key] = self.numbers[key].value()
        for key in ('auto_threshold','auto_blur','corners','invert'):
            cfg[key] = getattr(self,key).isChecked()
        for key in ('threshold','blur','specks'):
            if not cfg.get('auto_'+key):
                cfg[key] = getattr(self,key).value()
        return cfg

    def set_file(self, filename):
        image = images.read_image(filename)
        self.file_path = str(filename)
        self.filename.setText(Path(filename).name)
        self.filename.setToolTip(self.file_path)
        self.dxf_name.setText(Path(filename).stem+'.dxf')
        self.ratio = image.width()/image.height()
        self.load.setChecked(True)
        self.dimension_changed('width')

    def choose_file(self):
        patterns = ' '.join('*.'+bytes(f).decode() for f in QtGui.QImageReader.supportedImageFormats())
        path,_ = W.QFileDialog.getOpenFileName(self.form, 'Choose image', '', 'Images ('+patterns+');;All files (*)')
        if path:
            try:
                self.set_file(path)
            except ValueError as exc:
                self.shared.errors.present((Issue(str(exc), 'Source'),))

    def dimension_changed(self, key):
        if not self.ready or self.closed:
            return
        if self.lock.isChecked() and key in ('width','height'):
            other = 'height' if key == 'width' else 'width'
            field = self.numbers[other]
            if self.shared.editable(field):
                self.ready = False
                field.setValue(self.numbers[key].value() * (1/self.ratio if key == 'width' else self.ratio))
                self.ready = True
        self.changed()

    def anchor_mode(self, custom):
        if self.ready and not custom:
            self.change_anchor(self.anchor.grid.anchor.checkedId())
        self.changed()

    def change_anchor(self, index):
        self.point = self.anchor.grid.point()
        self.anchor.show_point(self.point)
        self.changed()

    def ratio_changed(self, locked):
        if self.ready and locked and self.numbers['height'].value()>0:
            self.ratio = self.numbers['width'].value()/self.numbers['height'].value()
        self.changed()

    def start_pick(self, mode):
        self.pick_display = self.shared.display.currentIndex()
        self.shared.visible.setChecked(True)
        self.shared.display.setCurrentIndex(2)
        self.render(force=True)
        keys = ('x','y') if mode == 'anchor' else ('width','height')
        if not self.source_layer.getNumChildren() or not all(self.shared.editable(self.numbers[k]) for k in keys):
            self.shared.errors.present((Issue('Choose an image and unlock the required dimensions.', 'Source'),))
            return
        self.picking = mode
        self.points = []
        self.status.show()
        self.status.setText('Click inside the image.' if mode=='anchor' else 'Click the first calibration point.')

    def anchor_frame(self):
        return self.world.multiply(self.place)

    def apply_calibration(self, measured, known):
        if measured < 1e-8 or known <= 0:
            raise ValueError('Use two distinct points and a positive length.')
        self.set_pair(('width','height'), [self.effective[k]*known/measured for k in ('width','height')])

    def set_pair(self, keys, values):
        for key, value in zip(keys,values):
            field = self.numbers[key]
            if not self.shared.editable(field) or not field.minimum() <= value <= field.maximum():
                raise ValueError('The chosen dimensions must be editable and within range.')
        self.ready = False
        for key, value in zip(keys,values):
            self.numbers[key].setValue(value)
        self.ready = True
        self.changed()

    def pick_world(self, world):
        self.check()
        if not self.picking:
            return
        local = self.anchor_frame().inverse().multVec(world)
        uv = [.5+local.x/self.effective['width'], .5+local.y/self.effective['height']]
        if any(t < -1e-8 or t > 1+1e-8 for t in uv):
            raise ValueError('Pick a point inside the image.')
        if self.picking == 'anchor':
            support = self.world.multiply(images.support_placement(self.owner,self.plane_object()))
            offset = support.inverse().multVec(world)
            self.set_pair(('x','y'), (offset.x,offset.y))
            self.point = [max(0.,min(1.,t)) for t in uv]
            self.anchor.show_point(self.point)
        else:
            self.points.append(world)
            if len(self.points) == 1:
                self.status.setText('Click the second calibration point.')
                return
            self.picking = None
            value, ok = W.QInputDialog.getText(self.form, 'Calibrate image', 'Known distance (include units)', text='100 mm')
            if ok:
                q = App.Units.Quantity(value)
                if q.Unit != App.Units.Length:
                    raise ValueError('Enter a length with units.')
                self.apply_calibration((self.points[1]-self.points[0]).Length, q.Value)
        self.shared.display.setCurrentIndex(self.pick_display)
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
        except Exception as error:
            section = 'Placement' if self.anchor.custom.isChecked() and self.picking == 'anchor' else 'Image size'
            self.shared.errors.present((Issue(str(error), section),))

    @task_selection.picked
    def addSelection(self, doc, name, sub, *args):
        if self.closed or self.internal_selection or self.shared.controller.busy or self.picking:
            return
        try:
            self.check()
            obj,_ = planes.canonical(self.owner, [(App.getDocument(doc).getObject(name), sub)])[0]
            if images.is_image(obj):
                self.existing.setChecked(True)
                self.ref.setCurrentIndex(self.ref.findData(obj.Name))
            elif self.load.isChecked() and self.plane.findData(obj.Name)>=0:
                self.plane.setCurrentIndex(self.plane.findData(obj.Name))
        except Exception as exc:
            self.shared.errors.present((Issue(str(exc), 'Source'),))

    def check(self):
        if self.closed or not Gui.activeDocument() or Gui.activeDocument().activeView() != self.view:
            raise ValueError('Return to the original view.')
        if modeling._routing_context(self.doc, *modeling._context(self.doc)) != self.context:
            raise ValueError('The edited component changed. Reopen Image Trace.')

    def context_changed(self):
        if self.closed or self.shared.controller.busy:
            return
        try:
            self.check()
        except Exception:
            self.reject()

    def slotChangedObject(self, obj, prop):
        if self.ready and not self.closed and not self.shared.controller.busy and prop in (
                'Placement','ImageFile','XSize','YSize','AttachmentSupport','MapMode'):
            self.changed()

    def slotDeletedObject(self, obj):
        if self.closed or self.shared.controller.busy:
            return
        if obj == self.feature:
            self.reject()
        elif obj.Document == self.owner.Document:
            for combo in (self.ref,self.plane):
                index = combo.findData(obj.Name)
                if index>=0:
                    if index == combo.currentIndex():
                        combo.setCurrentIndex(-1)
                    combo.removeItem(index)

    def slotDeletedDocument(self, doc):
        if not self.closed and doc in (self.doc, self.owner.Document):
            self.document_closing = True
            self.reject()

    def changed(self, *args):
        if self.ready and not self.closed:
            self.picking = None
            self.valid = False
            self.refresh_form()
            self.action_state()
            self.shared.schedule()

    def prepare(self):
        ref, plane = self.source_object(), self.plane_object()
        cfg = self.config()
        if not self.has_source():
            raise ValueError('Choose a reference image or load an image file.')
        if self.export.isChecked() and not ref:
            self.place, self.effective = App.Placement(), cfg
        else:
            self.place, self.effective = image_trace.layout(self.owner,ref,plane,cfg)
        if self.make.isChecked():
            document.require_predecessors(self.owner,self.feature,[(ref or plane,'')])
        path = Path(ref.ImageFile if ref else self.file_path)
        key = (path,path.stat().st_mtime_ns)
        if key != self.raster_key:
            self.raster = images.read_image(path)
            self.raster_key = key
            self.texture = None
        detail = f'{self.raster.width()} × {self.raster.height()} px'
        if not ref and self.lock.isChecked():
            detail += '   ·   Aspect ratio locked'
        if ref:
            detail += f'   ·   {ref.XSize.UserString} × {ref.YSize.UserString}   ·   Follows reference image'
        self.info.setText(detail)

    def show_raster(self):
        if self.texture is None:
            png = Path(self.temp.name)/f'{self.raster.cacheKey()}.png'
            if not self.raster.save(str(png)):
                raise ValueError('Could not prepare the image preview.')
            self.texture = coin.SoTexture2()
            self.texture.filename = str(png)
            self.texture.model = coin.SoTexture2.MODULATE
        root = self.source_layer
        placement = self.anchor_frame()
        transform = coin.SoTransform()
        transform.translation = tuple(placement.Base)
        transform.rotation = tuple(placement.Rotation.Q)
        root.addChild(transform)
        style = coin.SoDrawStyle()
        style.style = coin.SoDrawStyle.FILLED
        style.setOverride(True)
        root.addChild(style)
        light = coin.SoLightModel()
        light.model = coin.SoLightModel.BASE_COLOR
        root.addChild(light)
        material = coin.SoMaterial()
        material.diffuseColor = (1, 1, 1)
        root.addChild(material)
        root.addChild(self.texture)
        coords = coin.SoCoordinate3()
        w, h = self.effective['width']/2, self.effective['height']/2
        coords.point.setValues(0, 4, [(-w,-h,0), (w,-h,0), (w,h,0), (-w,h,0)])
        root.addChild(coords)
        uv = coin.SoTextureCoordinate2()
        uv.point.setValues(0, 4, [(0,0), (1,0), (1,1), (0,1)])
        root.addChild(uv)
        face = coin.SoFaceSet()
        face.numVertices = 4
        root.addChild(face)

    def restore_masks(self):
        for node, original in self.masks:
            try:
                node.whichChild = original
            except (ReferenceError,RuntimeError):
                pass
        self.masks.clear()

    def evaluate_preview(self):
        self.traced = image_trace.calculate(self.raster,self.effective)
        for key in ('threshold','blur'):
            if self.effective['auto_'+key]:
                field = getattr(self,key)
                if field.value() != getattr(self.traced,key):
                    self.ready = False
                    field.setValue(getattr(self.traced,key))
                    self.ready = True
        shape = self.traced.shape.copy()
        shape.Placement = self.place
        return GeometryPreview(result=shape,overlay=shape)

    def render(self, *, automatic=None, force=False):
        if not self.ready or self.closed or self.shared.controller.busy:
            return
        ui = self.shared
        self.valid = False
        self.source_layer.removeAllChildren()
        self.restore_masks()
        try:
            self.check()
            self.world = editing.world_placement(self.doc,self.path)
            self.size.summary.setText(offset_summary((label,self.numbers[k]) for k,label in
                                      [('width','Width'),('height','Height')]))
            self.offsets.summary.setText(offset_summary((label,self.numbers[k]) for k,label in
                [('x','U'),('y','V'),('z','Offset'),('angle','Rotation')]))
            issues = list(ui.issues())
            message = 'Choose an image to trace.'
            if self.has_source():
                self.prepare()
                if ui.visible.isChecked():
                    for obj in (self.feature,self.source_object()):
                        if obj:
                            node = obj.ViewObject.SwitchNode
                            self.masks.append((node,node.whichChild.getValue()))
                            node.whichChild = -1
                    if ui.display.currentIndex()!=1:
                        self.show_raster()
                ui.preview.update(key=(self.raster_key,repr(self.effective),str(self.place)),
                                  evaluate=self.evaluate_preview,inputs=[],mode=ui.mode(),
                                  operation=Operation.NEW,refresh=force,
                                  automatic=ui.automatic.isChecked() if automatic is None else automatic)
                if ui.display.currentIndex()==2:
                    ui.backend.clear_geometry()
                if ui.preview.error:
                    issues.append(Issue(str(ui.preview.error),'Trace settings'))
                self.valid = ui.preview.geometry is not None and not issues
                if self.valid:
                    n,h = self.traced.regions,self.traced.holes
                    message = (f'{n+h} closed contour{"s" if n+h!=1 else ""}   ·   '
                               f'{n} region{"s" if n!=1 else ""}   ·   {h} hole{"s" if h!=1 else ""}')
                else:
                    message = 'Preview needs update.'
            else:
                ui.preview.invalidate()
                ui.backend.clear_geometry()
            ui.errors.present(issues)
            if not issues and not self.picking:
                self.status.setText(message)
                self.status.show()
        except Exception as exc:
            ui.preview.invalidate()
            ui.backend.clear_geometry()
            ui.errors.present((Issue(str(exc),'Source'),))
        self.action_state()

    def draw_guides(self, node):
        pass

    def has_pending(self):
        return self.has_source() or not self.after_apply

    def action_state(self, *args):
        if self.closed or not self.ready:
            return
        name = self.dxf_name if self.export.isChecked() else self.names.field
        valid = bool(name.text().strip() and self.has_source() and not self.shared.issues())
        if self.shared.visible.isChecked() and self.shared.automatic.isChecked():
            valid = valid and self.valid
        self.completion.set_state(valid=valid,pending=self.has_pending(),busy=self.shared.controller.busy)

    def flush(self):
        self.shared.flush()

    def validate(self):
        issues = list(self.shared.issues())
        try:
            if self.make.isChecked():
                self.names.value()
            elif not self.dxf_name.text().strip():
                raise ValueError('Enter a file name.')
        except ValueError as exc:
            issues.append(Issue(str(exc),'Output'))
        try:
            self.prepare()
            self.evaluate_preview()
        except Exception as exc:
            issues.append(Issue(str(exc),'Trace settings'))
        return issues

    def choose_destination(self):
        dialog = W.QFileDialog(self.form,'Export DXF')
        dialog.setAcceptMode(W.QFileDialog.AcceptSave)
        dialog.setNameFilter('Drawing exchange (*.dxf)')
        dialog.setDefaultSuffix('dxf')
        dialog.selectFile(self.dxf_name.text().strip())
        return dialog.selectedFiles()[0] if dialog.exec() else None

    def commit(self):
        if self.export.isChecked():
            from .trace_geometry import export_dxf
            filename = self.choose_destination()
            if not filename:
                raise ValidationFailure(Issue('Export canceled. Choose a destination to save the DXF.', 'Output'))
            if Path(filename).suffix.lower() != '.dxf':
                raise ValidationFailure(Issue('Choose a file name ending in .dxf.', 'Output'))
            self.check()
            export_dxf(filename,self.traced.paths,self.units.currentText())
            self.result = filename
            return True
        return self.save_profile()

    @feature_visibility.committing
    def save_profile(self):
        units = quantity_fields.units({k:self.numbers[k] for k in self.active_dimension_keys()})
        self.result = image_trace.save(self.doc,self.source_object(),self.file_path,self.plane_object(),
                                       self.config(),self.feature,self.names.value(),units)
        self.restore_masks()
        if self.owner.Document != self.doc:
            self.doc.recompute()
        return True

    def reset_after_apply(self):
        if self.export.isChecked():
            return
        self.source_layer.removeAllChildren()
        self.ready = False
        self.feature = None
        self.after_apply = True
        self.valid = False
        quantity_fields.restore_units(self.numbers,{})
        self.names.reset()
        self.shared.dimensions.context = (str(self.owner.Document.Uid), self.owner.Name, None, self.owner.Document.Name)
        for editor in self.shared.editors.values():
            editor.variable_context = self.shared.dimensions.context
        self.restore(None)
        feature_visibility.end(self)
        task_selection.completed(self)
        self.shared.preview.invalidate()
        self.shared.backend.clear_geometry()
        self.shared.backend.show_inputs([])
        self.shared.clear_handles()
        self.shared.display.setCurrentIndex(0)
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
    _active = TraceTask(feature)
    Gui.Control.showDialog(_active)
    panel.begin_feature_task(_active)
    return _active


class Command:
    def GetResources(self):
        return dict(MenuText='Image Trace', Pixmap='Draft_Wire',
                    ToolTip='Trace an image into a closed profile or export a DXF.')

    def IsActive(self):
        from .idle_tasks import eligible
        return eligible()

    def Activated(self):
        try:
            show()
        except Exception as exc:
            from .thicken_task import show_error
            show_error('Image Trace', str(exc))


def install():
    Gui.addCommand('FreeCADPlus_ImageTrace', Command())
