# SPDX-License-Identifier: LGPL-2.1-or-later
"""Reference image task. Coin previews are independent of saved document objects."""
from . import result_names
from .feature_visibility import committing
import json
import math
import tempfile
from pathlib import Path
import FreeCAD as App, FreeCADGui as Gui
from PySide6 import QtCore, QtWidgets, QtGui
from pivy import coin
from . import document, editing, modeling, panel, reference_image as images
from .reference_image_ui import Form
from .task_panel.native_preview import units_per_pixel
from .task_panel.placement import offset_summary, plane_point, viewport_plane_point
from .quantity_fields import units, restore_units

_active=None


def image_points(points, width, height):
    return tuple(((u - .5) * width, (v - .5) * height, 0.) for u, v in points)


def rectangle_points(bounds):
    left, bottom, right, top = bounds
    return ((left, bottom), (right, bottom), (right, top), (left, top))


def rotation_badge():
    """Screen-sized rotation symbol, centered on the end of the stem."""
    image = QtGui.QImage(27, 27, QtGui.QImage.Format_RGBA8888)
    image.fill(QtCore.Qt.transparent)
    painter = QtGui.QPainter(image)
    painter.setRenderHint(QtGui.QPainter.Antialiasing)
    painter.setPen(QtGui.QPen(QtGui.QColor('#97dcff'), 2))
    painter.setBrush(QtGui.QColor('#096f9e'))
    painter.drawEllipse(QtCore.QRectF(1, 1, 25, 25))
    painter.setPen(QtGui.QPen(QtGui.QColor('white'), 1.7))
    painter.drawArc(QtCore.QRectF(7.5, 7.5, 12, 12), 15 * 16, 275 * 16)
    painter.drawPolyline(QtGui.QPolygonF([QtCore.QPointF(x, y) for x, y in
                                         ((12, 16), (16, 19), (12, 22))]))
    painter.end()
    icon = coin.SoImage()
    icon.image.setValue(coin.SbVec2s(27, 27), 4, bytes(image.mirrored().constBits()))
    icon.horAlignment = coin.SoImage.CENTER
    icon.vertAlignment = coin.SoImage.HALF
    return icon


class ImageTask(QtCore.QObject):
    def __init__(self,feature=None):
        super().__init__()
        self.doc=Gui.activeDocument().Document
        self.owner,self.path=modeling._context(self.doc)
        if feature and (not images.is_image(feature) or feature not in self.owner.Group):
            raise ValueError('Edit an image owned by the active component')
        self.view=Gui.activeDocument().activeView();self.scene=self.view.getSceneGraph()
        self.viewport=self.view.graphicsView().viewport()
        self.context=(self.doc,self.view,panel.identity(self.owner),tuple(panel.identity(o) for o in self.path))
        self.feature=feature;self.feature_id=panel.identity(feature) if feature else None
        self.revision=self.feature_revision() if feature else None
        self.closed=False;self.busy=True;self.overlay=None;self.pick_mode=None;self.points=[]
        self.anchor=[.5,.5];self.filename='';self.image=None;self.old_placement=None
        self.frame_pending = False
        self.crop_fit_pending = False
        self.drag = None
        self.matches = []
        self.rotation_badge = rotation_badge()
        self.crop_drag = None
        self.temp=tempfile.TemporaryDirectory(prefix='freecad-plus-image-')
        self.texture=None;self.mask=None
        self.form=Form(self.owner)
        self.preview_material = None
        self.form.alpha.setValue(0)  # New images are opaque. load() restores edits.
        self.names=result_names.add_before(self.form,self.owner,'Reference image',feature,self.form.status)
        self.timer=QtCore.QTimer(self);self.timer.setSingleShot(True);self.timer.timeout.connect(self.refresh)
        self.populate_planes()
        if feature is None:
            self.form.plane.setCurrentIndex(self.form.plane.count()-1)
        self.form.browse.clicked.connect(self.browse)
        self.form.plane.currentIndexChanged.connect(self.change_support)
        self.form.anchor_buttons.idClicked.connect(self.change_anchor_preset)
        self.form.pick_anchor.clicked.connect(lambda:self.start_pick('anchor'))
        self.form.pick_points.clicked.connect(lambda:self.start_pick('calibration'))
        self.form.known.committed.connect(self.calibrate)
        self.form.custom.toggled.connect(self.change_anchor_mode)
        self.form.calibrate.toggled.connect(self.stop_pick)
        self.form.align.clicked.connect(lambda: self.start_pick('align'))
        self.form.restore.clicked.connect(self.restore_proportions)
        for index, button in enumerate(self.form.mirrors):
            button.toggled.connect(lambda checked, axis=index: self.mirror(axis))
        self.form.trim_crop.clicked.connect(self.trim_crop)
        self.form.reset_crop.clicked.connect(lambda: self.set_crop(images.FULL_IMAGE))
        for field in self.form.margins:
            field.valueChanged.connect(self.schedule)
        for field in [self.form.width,self.form.height,*self.form.positions,self.form.angle,*self.form.rotations]:
            field.valueChanged.connect(self.schedule)
            field.committed.connect(self.schedule)
        self.form.alpha.valueChanged.connect(self.update_transparency)
        for field in (self.form.flip, self.form.aspect, self.form.preview):
            field.toggled.connect(self.schedule)
        self.form.done.clicked.connect(self.accept);self.form.apply.clicked.connect(self.apply);self.form.cancel.clicked.connect(self.reject)
        if feature:
            try:self.load(feature)
            except Exception:self.temp.cleanup();raise
            self.mask=(feature.ViewObject.SwitchNode,feature.ViewObject.SwitchNode.whichChild.getValue())
            self.mask[0].whichChild=-1
        self.callback=self.view.addEventCallbackPivy(coin.SoMouseButtonEvent.getClassTypeId(),self.click)
        Gui.Selection.addObserver(self,0)
        App.addDocumentObserver(self);editing.add_context_observer(self.schedule)
        self.mdi=Gui.getMainWindow().findChild(QtWidgets.QMdiArea)
        if self.mdi:self.mdi.subWindowActivated.connect(self.schedule)
        self.busy=False
        from .task_panel.remaining import image
        sections = image(self).sections
        from .plane_child import PlaneField
        self.form.plane.hide()
        self.plane_actions = PlaneField(self, 'Reference Image', self.support_ref, self.use_plane,
                                        sections['Plane / attachment'].body)
        self.form.plane.currentIndexChanged.connect(self.plane_actions.refresh)
        self.plane_actions.field.setToolTip('Select a plane in the view or History. Clear the field for free placement.')
        self.plane_actions.new.toggled.connect(self.schedule)
        self.plane_actions.new.toggled.connect(self.support_hint)
        self.crop_section = sections['Crop']
        self.crop_section.header.setChecked(False)
        self.crop_section.header.toggled.connect(self.change_crop_mode)
        self.form.preview.toggled.connect(self.stop_pick)
        QtWidgets.QApplication.instance().installEventFilter(self)
        self.offsets = sections['Offsets and rotation']
        sections['Plane / attachment'].header.setChecked(False)
        sections['Display'].header.setChecked(False)
        self.anchor_section = sections['Placement']
        self.anchor_section.header.setChecked(False)
        self.offsets.header.setText('Move and rotate')
        self.form.align.setToolTip('Pick two image points, then their two targets. Targets project onto the image plane.')
        self.offsets.header.setChecked(True)
        self.offsets.summary.hide()
        self.form.align.setEnabled(bool(self.image))
        self.form.restore.setEnabled(bool(self.image))
        self.form.layout().setSizeConstraint(QtWidgets.QLayout.SetMinimumSize)
        self.offsets.header.toggled.connect(self.offsets.summary.setHidden)
        self.anchor_label()
        self.offset_summary()
        # The native host can discard the dialog without calling reject().
        self.form.destroyed.connect(self._form_destroyed)

    def offset_summary(self):
        fields = [(label.text(), field) for label, field in zip(self.form.position_labels, self.form.positions)]
        if self.form.plane.currentData() is None:
            fields.extend(zip(('RX', 'RY', 'RZ'), self.form.rotations))
        else:
            fields.append(('Rotation', self.form.angle))
        summary = offset_summary(fields)
        if self.form.plane.currentData() is not None and self.form.flip.isChecked():
            summary += '     Flipped'
        self.offsets.summary.setText(summary)

    def feature_revision(self):
        o=self.feature
        return (o.ImageSettings,str(o.ImageFile),images.source_file(o),o.XSize.Value,o.YSize.Value,o.ViewObject.Transparency,
                str(o.AttachmentSupport),str(o.AttachmentOffset),str(o.MapMode))

    def populate_planes(self, selected=None):
        self.form.plane.clear()
        for obj in images.supports(self.owner, consumer=self.feature, selected=selected):
            title=obj.Role.replace('_',' ')+' (component)' if obj.TypeId=='App::Plane' else obj.Label
            if getattr(obj, 'PlusLocalPlane', False):
                title = 'This image’s plane'
            self.form.plane.addItem(title,panel.identity(obj))
        self.form.plane.addItem('Free placement',None)
        self.form.mode_changed(self.form.plane.currentIndex())

    def support_ref(self):
        obj = self.support()
        return (obj, '') if obj else None

    def addSelection(self, doc, name, sub, *args):
        if self.closed or self.busy or self.pick_mode or self.plane_actions.new.isChecked():
            return
        from . import task_selection
        try:
            self.accept_support(App.getDocument(doc).getObject(name), sub)
        finally:
            with task_selection.guarded(self):
                Gui.Selection.removeSelection(doc, name, sub)
            task_selection.changed(self)

    def accept_support(self, obj, sub):
        from . import planes
        try:
            self.check()
            ref = planes.canonical(self.owner, [(obj, sub)])[0]
            support = ref[0]
            if support not in images.supports(self.owner, consumer=self.feature):
                raise ValueError('Choose a component plane in the view or History.')
            document.require_predecessors(self.owner, self.feature, [ref])
            if self.support() != support:
                self.use_plane((support, ''))
        except (ValueError, RuntimeError, ReferenceError) as error:
            self.form.status.setError(str(error))

    def pick_preview_plane(self, position):
        # An image press starts a possible drag, so the view never sees the
        # click. Resolve the object at the press point once a drag is ruled out.
        if not self.plane_actions.existing.isChecked():
            return
        hit = self.view.getObjectInfo(position)
        if not hit or hit.get('Document') != self.owner.Document.Name:
            return
        parent = hit.get('ParentObject')
        if parent and hit.get('SubName'):
            self.accept_support(parent, hit['SubName'])
        elif hit.get('Object'):
            self.accept_support(self.owner.Document.getObject(hit['Object']), hit.get('Component', ''))

    def use_plane(self, ref):
        plane = ref[0] if ref else None
        self.busy = True
        try:
            with QtCore.QSignalBlocker(self.form.plane):
                self.populate_planes(plane)
                wanted = panel.identity(plane) if plane else ()
                index = next(i for i in range(self.form.plane.count())
                             if tuple(self.form.plane.itemData(i) or ()) == wanted)
                self.form.plane.setCurrentIndex(index)
            self.form.mode_changed(index)
        finally:
            self.busy = False
        self.change_support()
        self.plane_actions.refresh()
        self.support_hint()

    def support(self):
        ref=self.form.plane.currentData()
        if ref=='missing':raise ValueError('The attached plane was removed. Choose another plane or Free placement.')
        return panel.lookup(ref) if ref else None

    def length_fields(self):
        return dict(width=self.form.width,height=self.form.height,known=self.form.known,
                    **dict(zip(('x','y','z'),self.form.positions)),
                    **dict(zip(('rx','ry','rz'),self.form.rotations)),angle=self.form.angle)

    def state(self):
        free=self.support() is None
        state = dict(anchor=list(self.anchor),custom=self.form.custom.isChecked(),
                    position=[f.value() for f in self.form.positions],
                    rotation=[f.value() for f in self.form.rotations] if free else [0.,0.,self.form.angle.value()],
                    flip=self.form.flip.isChecked(),aspect=self.form.aspect.isChecked(),
                    units=units(self.length_fields()),calibration_distance=self.form.known.value())
        state['mirror_x'], state['mirror_y'] = self.mirror_flags()
        margins = self.margins()
        if margins != images.FULL_IMAGE:
            state['crop'] = list(margins)
        return state

    def load(self,feature):
        state=images.settings(feature)
        self.set_file(images.source_file(feature),resize=False)
        if 'crop' in state and tuple(state['source_pixels']) != (self.image.width(), self.image.height()):
            raise ValueError('The embedded original image has different pixel dimensions.')
        for button, checked in zip(self.form.mirrors, images.mirrors(state)):
            button.setChecked(checked)
        self.set_crop(state.get('crop', images.FULL_IMAGE))
        self.form.file.setText(feature.ImageName)
        support=feature.AttachmentSupport[0][0] if feature.MapMode!='Deactivated' and feature.AttachmentSupport else None
        wanted=panel.identity(support) if support else None
        index=next((i for i in range(self.form.plane.count())
                    if (tuple(self.form.plane.itemData(i)) if self.form.plane.itemData(i) else None)==wanted),-1)
        if feature.MapMode!='Deactivated' and support is None:
            self.form.plane.addItem('Missing plane — choose a replacement','missing');index=self.form.plane.count()-1
        self.form.plane.setCurrentIndex(index)
        if index<0:raise ValueError('The attached plane is unavailable')
        self.form.aspect.setChecked(False)
        width, height = (images.source_dimensions(feature, state) if 'crop' in state
                         else (feature.XSize.Value, feature.YSize.Value))
        self.form.width.setValue(width);self.form.height.setValue(height)
        self.form.aspect.setChecked(state['aspect']);self.form.flip.setChecked(state['flip'])
        for f,v in zip(self.form.positions,state['position']):f.setValue(v)
        for f,v in zip(self.form.rotations,state['rotation']):f.setValue(v)
        self.form.angle.setValue(state['rotation'][2]);self.anchor=state['anchor']
        self.form.known.setValue(state.get('calibration_distance',100))
        restore_units(self.length_fields(),state.get('units',{}))
        self.form.custom.setChecked(state['custom']);self.form.preset.setChecked(not state['custom'])
        self.form.alpha.setValue(feature.ViewObject.Transparency)
        self.form.picker.grid.restore(self.anchor)
        self.anchor_label()
        self.form.setWindowTitle('Edit reference image')

    def check(self):
        if self.closed:raise ValueError('This task is closed')
        if not Gui.activeDocument():raise ValueError('The file was closed')
        owner,path=modeling._context(Gui.activeDocument().Document)
        current=(Gui.activeDocument().Document,Gui.activeDocument().activeView(),panel.identity(owner),tuple(panel.identity(o) for o in path))
        if current!=self.context:raise ValueError('The active component or view changed. Cancel and reopen this task.')
        if self.feature_id and (panel.lookup(self.feature_id)!=self.feature or self.feature_revision()!=self.revision):
            raise ValueError('This image changed outside the task. Cancel and reopen its editor.')

    def set_file(self,filename,resize=True):
        image=images.read_image(filename)
        self.stop_pick()
        for button in self.form.mirrors:
            button.setChecked(False)
        self.filename=str(filename);self.image=image
        self.form.file.setText(Path(filename).name);self.form.file.setToolTip(str(filename))
        self.form.ratio=image.width()/image.height()
        self.form.crop_group.setEnabled(True)
        for field, extent in zip(self.form.margins, (image.width(), image.width(), image.height(), image.height())):
            field.setMaximum(extent - 1)
        self.set_crop(images.FULL_IMAGE)
        if resize:
            self.form.aspect.setChecked(False)
            self.form.width.setValue(100);self.form.height.setValue(100/self.form.ratio)
            self.form.aspect.setChecked(True)
        # Normalize supported Qt image formats for Coin, including embedded image paths.
        png=Path(self.temp.name)/('image-'+str(len(list(Path(self.temp.name).glob('*.png'))))+'.png')
        if not image.save(str(png)):raise ValueError('Could not prepare the image preview')
        self.texture=coin.SoTexture2();self.texture.filename=str(png);self.texture.model=coin.SoTexture2.MODULATE
        self.frame_pending = True
        self.points=[];self.form.points.clear();self.schedule()

    def browse(self):
        filters='Images ('+' '.join('*.'+bytes(f).decode() for f in QtGui.QImageReader.supportedImageFormats())+');;All files (*)'
        filename,_=QtWidgets.QFileDialog.getOpenFileName(self.form,'Choose reference image','',filters)
        if filename:
            try:self.check();self.set_file(filename)
            except (ValueError,RuntimeError) as error:self.form.status.setError(str(error))

    def margins(self):
        return tuple(field.value() for field in self.form.margins)

    def set_crop(self, margins):
        for field, value in zip(self.form.margins, margins):
            blocker = QtCore.QSignalBlocker(field)
            field.setValue(value)
            del blocker
        self.schedule()

    def restore_proportions(self):
        if self.image:
            w = self.form.width.value()
            self.set_size(w, w * self.image.height() / self.image.width())

    def mirror_flags(self):
        return tuple(button.isChecked() for button in self.form.mirrors)

    def mirror(self, axis):
        margins = list(self.margins())
        i = 2 * axis
        margins[i], margins[i + 1] = margins[i + 1], margins[i]
        self.set_crop(margins)
        self.stop_pick()

    def trim_crop(self):
        if self.image is None:
            return
        rect = images.alpha_rectangle(self.image.mirrored(*self.mirror_flags()))
        if rect is None:
            self.form.crop_status.setError('The source image is fully transparent.')
            self.form.crop_status.show()
            return
        x, y, w, h = rect.getRect()
        self.set_crop((x, self.image.width() - x - w, y, self.image.height() - y - h))

    def crop_rectangle(self):
        return images.crop_rectangle(self.margins(), self.image.width(), self.image.height())

    def change_crop_mode(self, expanded):
        self.stop_pick()
        self.crop_fit_pending = expanded
        self.schedule()

    @staticmethod
    def crop_handles(bounds):
        left, bottom, right, top = bounds
        center_x, center_y = (left + right) / 2, (bottom + top) / 2
        return ((left, center_y), (right, center_y), (center_x, top), (center_x, bottom))

    def screen_point(self, world):
        # Use the same adjusted camera volume as the viewport's mouse rays.
        # The native world-to-screen helper omits the portrait adjustment.
        camera = self.view.getCameraNode()
        eye = App.Vector(*camera.position.getValue().getValue())
        local = self.view.getCameraOrientation().inverted().multVec(world - eye)
        scale = 1. / units_per_pixel(self.view, world)
        ratio = self.viewport.devicePixelRatioF()
        return (round((self.viewport.width() * .5 + local.x * scale) * ratio),
                round((self.viewport.height() * .5 + local.y * scale) * ratio))

    def hit_crop_handle(self, position, ratio):
        bounds = images.crop_bounds(self.crop_rectangle(), self.image.width(), self.image.height())
        width, height = self.form.width.value(), self.form.height.value()
        placement = self.world_placement()
        x, y = position
        limit = 10 * ratio
        nearest, best = None, limit * limit
        for index, point in enumerate(image_points(self.crop_handles(bounds), width, height)):
            px, py = self.screen_point(placement.multVec(App.Vector(*point)))
            distance = (px - x) ** 2 + (py - y) ** 2
            if distance < best:
                nearest, best = index, distance
        return nearest

    def bounds(self):
        return images.crop_bounds(self.crop_rectangle(), self.image.width(), self.image.height())

    def grips(self, bounds, placement, width, height):
        corners = rectangle_points(bounds)
        sides = self.crop_handles(bounds)
        points = [App.Vector(*xyz) for xyz in image_points(corners + sides, width, height)]
        # Reproject the stem at the current zoom so its length stays in screen pixels.
        screen = self.screen_point
        x, y = screen(placement.multVec(points[6]))
        cx, cy = screen(placement.multVec((points[0] + points[2]) * .5))
        span = math.hypot(x - cx, y - cy)
        if span > 1 and abs(self.view.getCameraOrientation().multVec(App.Vector(0, 0, 1)).dot(
                placement.Rotation.multVec(App.Vector(0, 0, 1)))) > 1e-8:
            length = 36 * self.viewport.devicePixelRatioF() / span
            end = round(x + (x - cx) * length), round(y + (y - cy) * length)
            # View3DInventorPy.getPoint accepts signed 16-bit screen coordinates.
            # At high zoom the rotation grip can lie far beyond the viewport.
            if all(-32768 <= pixel <= 32767 for pixel in end):
                points.append(placement.inverse().multVec(viewport_plane_point(self.view, end, placement)))
        return points

    def handles(self, bounds, placement, width, height):
        overlay = coin.SoAnnotation()
        overlay.addChild(coin.SoTexture2())
        points = self.grips(bounds, placement, width, height)
        color = coin.SoMaterial()
        color.diffuseColor = (.08, .65, .95)
        color.transparency = 0.
        overlay.addChild(color)
        coords = coin.SoCoordinate3()
        outline = points[:4] + [points[0]]
        if len(points) == 9:
            outline.extend((points[6], points[8]))
        coords.point.setValues(0, len(outline), [tuple(p) for p in outline])
        overlay.addChild(coords)
        style = coin.SoDrawStyle()
        style.lineWidth = 2
        overlay.addChild(style)
        lines = coin.SoLineSet()
        counts = [5, 2] if len(points) == 9 else [5]
        lines.numVertices.setValues(0, len(counts), counts)
        overlay.addChild(lines)
        markers = coin.SoCoordinate3()
        markers.point.setValues(0, len(points), [tuple(p) for p in points])
        overlay.addChild(markers)
        for rgb, size in (((.04, .54, .89), 9), ((1., 1., 1.), 5)):
            ink = coin.SoMaterial()
            ink.diffuseColor = rgb
            overlay.addChild(ink)
            pixels = coin.SoMarkerSet()
            shapes = [getattr(coin.SoMarkerSet, f'SQUARE_FILLED_{size}_{size}')] * 8
            if len(points) == 9:
                shapes.append(getattr(coin.SoMarkerSet, f'CIRCLE_FILLED_{size}_{size}'))
            pixels.markerIndex.setValues(0, len(points), shapes)
            pixels.numPoints = len(points)
            overlay.addChild(pixels)
        if len(points) == 9:
            shift = coin.SoTranslation()
            shift.translation = tuple(points[8])
            overlay.addChild(shift)
            overlay.addChild(self.rotation_badge)
        return overlay

    def begin_drag(self, position, ratio):
        placement = self.world_placement()
        w, h = self.form.width.value(), self.form.height.value()
        bounds = self.bounds()
        points = self.grips(bounds, placement, w, h)
        x, y = position
        distances = []
        for point in points:
            px, py = self.screen_point(placement.multVec(point))
            distances.append(math.hypot(px - x, py - y))
        start = placement.inverse().multVec(viewport_plane_point(self.view, position, placement))
        anchor = App.Vector(*image_points([self.anchor], w, h)[0])
        handle = distances.index(min(distances))
        if distances[handle] > (14 if handle == 8 else 9) * ratio:
            left, bottom, right, top = bounds
            if not (left <= start.x / w + .5 <= right and bottom <= start.y / h + .5 <= top):
                return False
            handle = None
        elif (points[handle] - anchor).Length < 1e-9:
            raise ValueError('This handle is at the anchor. Drag another handle.')
        self.drag_origin = position
        self.drag_moved = False
        self.drag = (placement, start, anchor, handle, points, w, h, self.state())
        return True

    def set_size(self, w, h):
        f = self.form
        if not all(field.minimum() <= value <= field.maximum()
                   for field, value in ((f.width, w), (f.height, h))):
            raise ValueError('Image size is outside the supported range.')
        with QtCore.QSignalBlocker(f.width), QtCore.QSignalBlocker(f.height):
            f.width.setValue(w)
            f.height.setValue(h)
        f.update_ratio()
        if f.aspect.isChecked():
            f.ratio = w / h
        self.schedule()

    def transform(self, state, w, h, delta, angle, scale=None):
        attached = self.support() is not None
        rotation = images.local_placement(w, h, state, attached).Rotation
        position = App.Vector(*state['position']) + rotation.multVec(delta)
        if any(abs(value) > 100000 for value in position):
            raise ValueError('Image position is outside the supported range.')
        if scale is not None:
            self.set_size(w * scale, h * scale)
        for field, value in zip(self.form.positions, position):
            if abs(value - field.value()) > 1e-10:
                field.setValue(value)
        if angle is not None:
            if attached:
                value = state['rotation'][2] + (-angle if state['flip'] else angle)
                self.form.angle.setValue(math.fmod(value, 360.) if abs(value) > 360 else value)
            else:
                turned = rotation.multiply(App.Rotation(App.Vector(0, 0, 1), angle))
                for field, value in zip(self.form.rotations, reversed(turned.getYawPitchRoll())):
                    field.setValue(value)
        self.schedule()

    def drag_image(self, position):
        placement, start, anchor, index, points, w, h, state = self.drag
        current = placement.inverse().multVec(viewport_plane_point(self.view, position, placement))
        delta = current - start
        if index is None:
            self.transform(state, w, h, delta, None)
        elif index == 8:
            angle = self.turn(start - anchor, current - anchor)
            self.transform(state, w, h, App.Vector(), angle)
        else:
            lever = points[index] - anchor
            horizontal = index not in (6, 7) and abs(lever.x) > 1e-9
            vertical = index not in (4, 5) and abs(lever.y) > 1e-9
            if not horizontal and not vertical:
                raise ValueError('Choose a handle away from the anchor.')
            if self.form.aspect.isChecked():
                axis = App.Vector(lever.x if horizontal else 0, lever.y if vertical else 0, 0)
                factor = 1 + delta.dot(axis) / axis.dot(axis)
                self.set_size(w * factor, h * factor)
            else:
                self.set_size(w * (1 + delta.x / lever.x) if horizontal else w,
                              h * (1 + delta.y / lever.y) if vertical else h)

    @staticmethod
    def turn(first, second):
        if min(first.Length, second.Length) < 1e-9:
            raise ValueError('Choose two distinct points.')
        return math.degrees(math.atan2(first.cross(second).z, first.dot(second)))

    def align_point(self, point):
        if len(self.matches) in (1, 3):
            if (point - self.matches[-1]).Length < 1e-9:
                raise ValueError('Choose two distinct points.')
        self.matches.append(point)
        if len(self.matches) < 4:
            self.form.status.setText(self.pick_hint())
            self.schedule()
            return
        a, b, c, d = self.matches
        angle = self.turn(b - a, d - c)
        factor = (d - c).Length / (b - a).Length
        w, h = self.form.width.value(), self.form.height.value()
        anchor = App.Vector(*image_points([self.anchor], w, h)[0])
        rotated = App.Rotation(App.Vector(0, 0, 1), angle)
        delta = c + rotated.multVec(anchor - a) * factor - anchor
        self.stop_pick()
        state = self.state()
        self.transform(state, w, h, delta, angle, factor)

    def pick_hint(self):
        if self.pick_mode == 'align':
            return ('Pick the first image point.', 'Pick the second image point.',
                    'Pick the first target on the plane.', 'Pick the second target on the plane.')[len(self.matches)]
        if self.pick_mode == 'anchor':
            return 'Click the anchor point on the image.'
        return 'Click two image points, then enter their known distance.'

    def cancel_drag(self):
        if self.crop_drag is not None:
            self.set_crop(self.initial_crop)
        if self.drag and self.drag_moved:
            state = self.drag[-1]
            if self.drag[3] not in (None, 8):
                self.set_size(*self.drag[5:7])
            if self.drag[3] is None:
                for field, value in zip(self.form.positions, state['position']):
                    field.setValue(value)
            elif self.drag[3] == 8:
                if self.support() is None:
                    for field, value in zip(self.form.rotations, state['rotation']):
                        field.setValue(value)
                else:
                    self.form.angle.setValue(state['rotation'][2])
            restore_units(self.length_fields(), state['units'])
        self.stop_pick()
        self.schedule()

    def eventFilter(self, watched, event):
        if self.closed or self.form is None or getattr(self, 'plane_session', None) and self.plane_session.child:
            return False
        event_type = event.type()
        if event_type in (QtCore.QEvent.ShortcutOverride, QtCore.QEvent.KeyPress):
            if event.key() == QtCore.Qt.Key_Escape and (self.drag or self.crop_drag is not None or self.pick_mode):
                event.accept()
                if event_type == QtCore.QEvent.KeyPress:
                    self.cancel_drag()
                return True
            if event.key() in (QtCore.Qt.Key_Return, QtCore.Qt.Key_Enter) and not event.modifiers():
                for editor in self.shared_panel.editors.values():
                    if watched == editor.formula and not QtWidgets.QApplication.activePopupWidget():
                        event.accept()
                        if event_type == QtCore.QEvent.KeyPress and editor.commit():
                            self.form.focusNextChild()
                        return True
        if watched == self.viewport and event_type in (QtCore.QEvent.Wheel, QtCore.QEvent.Resize,
                                                        QtCore.QEvent.MouseButtonRelease):
            self.schedule()
        if watched != self.viewport or self.pick_mode:
            return False
        move, release = QtCore.QEvent.MouseMove, QtCore.QEvent.MouseButtonRelease
        press = (QtCore.QEvent.MouseButtonPress, QtCore.QEvent.MouseButtonDblClick)
        if event_type not in (*press, move, release):
            return False
        if not (self.image and self.form.preview.isChecked()):
            return False
        if event_type == move:
            if not event.buttons() & QtCore.Qt.LeftButton:
                self.drag = self.crop_drag = None
                return False
        elif event.button() != QtCore.Qt.LeftButton:
            return False
        pos = event.position()
        ratio = self.viewport.devicePixelRatioF()
        position = round(pos.x() * ratio), round((self.viewport.height() - pos.y()) * ratio) - 1
        try:
            if event_type in press:
                self.check()
                if not self.crop_section.header.isChecked():
                    return self.begin_drag(position, ratio)
                self.initial_crop = self.margins()
                self.crop_drag = self.hit_crop_handle(position, ratio)
                if self.crop_drag is not None:
                    self.check()
                    return True
            elif self.drag:
                self.check()
                # Image handles use precise movement. A body click may drift
                # slightly between press and release, especially with a pen.
                dx = abs(position[0] - self.drag_origin[0])
                dy = abs(position[1] - self.drag_origin[1])
                threshold = 1 if self.drag[3] is not None else QtWidgets.QApplication.startDragDistance() * ratio
                if self.drag_moved or dx + dy >= max(1, threshold):
                    self.drag_image(position)
                    self.drag_moved = True
                if event_type == release:
                    self.drag = None
                    if not self.drag_moved:
                        self.pick_preview_plane(self.drag_origin)
                return True
            elif self.crop_drag is not None:
                self.drag_crop(position)
                if event_type == release:
                    self.crop_drag = None
                return True
        except (ValueError, RuntimeError, ReferenceError) as error:
            if event_type == release:
                self.cancel_drag()
            self.form.status.setError(str(error))
            return True
        return False

    def drag_crop(self, position):
        self.check()
        placement = self.world_placement()
        point = placement.inverse().multVec(viewport_plane_point(self.view, position, placement))
        u = point.x / self.form.width.value() + .5
        v = point.y / self.form.height.value() + .5
        index = self.crop_drag
        extent = self.image.width() if index < 2 else self.image.height()
        margin = round((u, 1. - u, 1. - v, v)[index] * extent)
        limit = extent - self.margins()[index ^ 1] - 1
        self.form.margins[index].setValue(max(0, min(limit, margin)))

    def anchor_label(self):
        self.form.picker.show_point(self.anchor)
        if hasattr(self, 'anchor_section'):
            name = self.form.picker.location.text().split(':')[-1].strip()
            self.anchor_section.header.setText(f'Anchor ({name.lower()})')

    def set_anchor(self,anchor):
        before=images.local_placement(self.form.width.value(),self.form.height.value(),self.state(),self.support() is not None)
        self.anchor=list(anchor)
        position=images.anchor_position(before,self.form.width.value(),self.form.height.value(),self.anchor)
        self.busy=True
        for field,value in zip(self.form.positions,(position.x,position.y,position.z)):field.setValue(value)
        self.busy=False;self.anchor_label();self.refresh()

    def change_anchor_preset(self,index):
        try:self.set_anchor([(index%3)*.5,1-(index//3)*.5])
        except (ValueError,RuntimeError) as error:self.form.status.setError(str(error))

    def change_anchor_mode(self,custom):
        if self.busy:return
        self.stop_pick()
        if not custom:self.change_anchor_preset(self.form.anchor_buttons.checkedId())
        else:self.anchor_label()

    def support_hint(self, *args):
        if not self.busy:
            self.form.attached_hint.setVisible(
                not self.plane_actions.new.isChecked() or self.form.plane.currentData() is not None)

    def change_support(self,*args):
        if self.busy:return
        self.support_hint()
        self.stop_pick();self.schedule()

    def stop_pick(self,*args):
        self.pick_mode=None
        self.drag=None
        self.matches=[]
        self.crop_drag=None
        self.schedule()

    def start_pick(self,mode):
        try:
            self.check()
            if not self.image:raise ValueError('Choose an image first')
            if not self.form.preview.isChecked():raise ValueError('Enable Show preview before picking image points')
            self.crop_section.header.setChecked(False)
            self.stop_pick()
            self.pick_mode=mode
            self.schedule()
            if mode=='calibration':self.points=[];self.form.points.clear()
            self.form.status.setText(self.pick_hint())
        except (ValueError,RuntimeError) as error:self.form.status.setError(str(error))

    def pick_world(self,world):
        self.check()
        p=self.world_placement().inverse().multVec(world)
        if self.pick_mode == 'align' and len(self.matches) >= 2:
            self.align_point(App.Vector(p.x, p.y, 0))
            return
        uv=[p.x/self.form.width.value()+.5,p.y/self.form.height.value()+.5]
        left, bottom, right, top = images.crop_bounds(self.crop_rectangle(), self.image.width(), self.image.height())
        if not left <= uv[0] <= right or not bottom <= uv[1] <= top:
            raise ValueError('Pick a point inside the retained image.')
        if self.pick_mode == 'align':
            self.align_point(App.Vector(p.x, p.y, 0))
        elif self.pick_mode=='anchor':self.set_anchor(uv);self.pick_mode=None
        elif self.pick_mode=='calibration':
            self.points.append(uv);self.form.points.addItem(f'Point {len(self.points)}: {uv[0]*100:.2f}%, {uv[1]*100:.2f}%')
            if len(self.points)==2:self.pick_mode=None;self.calibrate()

    def click(self,callback):
        if getattr(self, 'plane_session', None) and self.plane_session.child:return
        if self.closed or self.pick_mode is None:return
        event=callback.getEvent()
        if event.getButton()!=coin.SoMouseButtonEvent.BUTTON1:return
        if event.getState()!=coin.SoButtonEvent.DOWN:return
        try:
            callback.setHandled()
            self.check()
            if self.pick_mode == 'align' and len(self.matches) >= 2:
                hit = self.view.getObjectInfo(tuple(event.getPosition().getValue()))
                if hit and all(axis in hit for axis in 'xyz'):
                    self.pick_world(App.Vector(*(hit[axis] for axis in 'xyz')))
                    return
            self.pick_world(plane_point(self.view, event, self.world_placement()))
        except (ValueError,RuntimeError,ReferenceError) as error:self.form.status.setError(str(error))

    def calibrate(self,*args):
        if self.busy or len(self.points)!=2:return
        try:
            self.check();a,b=self.points
            distance=math.hypot((a[0]-b[0])*self.form.width.value(),(a[1]-b[1])*self.form.height.value())
            if distance<1e-9:raise ValueError('Choose two distinct image points')
            factor=self.form.known.value()/distance
            self.busy=True;locked=self.form.aspect.isChecked();self.form.aspect.setChecked(False)
            self.form.width.setValue(self.form.width.value()*factor);self.form.height.setValue(self.form.height.value()*factor)
            self.form.aspect.setChecked(locked);self.busy=False;self.refresh()
        except (ValueError,RuntimeError) as error:self.busy=False;self.form.status.setError(str(error))

    def world_placement(self):
        local=images.placement(self.owner,self.support(),self.form.width.value(),self.form.height.value(),self.state())
        return editing.world_placement(self.doc,self.path).multiply(local)

    def crop_source_fits(self, placement, width, height):
        viewport = self.view.graphicsView().viewport()
        ratio = viewport.devicePixelRatioF()
        pad = 12 * ratio
        for point in image_points(rectangle_points((0., 0., 1., 1.)), width, height):
            x, y = self.screen_point(placement.multVec(App.Vector(*point)))
            if not (pad <= x <= viewport.width() * ratio - pad and pad <= y <= viewport.height() * ratio - pad):
                return False
        return True

    def frame_image(self, placement, padding=1.12):
        """Face the plane and fit only the image, retaining the projection mode."""
        camera = self.view.getCameraNode()
        viewport = self.view.graphicsView().viewport()
        if min(viewport.width(), viewport.height()) <= 0:
            return
        rotation = placement.Rotation
        if self.support() is not None:
            # Align to the support axes while keeping the image's in-plane rotation visible.
            angle = self.form.angle.value()
            unroll = angle if self.form.flip.isChecked() else -angle
            rotation = rotation.multiply(App.Rotation(App.Vector(0, 0, 1), unroll))
        axes = rotation.inverted().multiply(placement.Rotation)
        x = axes.multVec(App.Vector(self.form.width.value(), 0, 0))
        y = axes.multVec(App.Vector(0, self.form.height.value(), 0))
        width = abs(x.x) + abs(y.x)
        height = abs(x.y) + abs(y.y)
        aspect = viewport.width() / viewport.height()
        # Coin's adjusted camera keeps its nominal span along the shorter axis.
        span = max(width / max(1., aspect), height * min(1., aspect)) * padding
        if isinstance(camera, coin.SoPerspectiveCamera):
            distance = span / (2 * math.tan(camera.heightAngle.getValue() / 2))
        elif isinstance(camera, coin.SoOrthographicCamera):
            camera.height = span
            distance = max(camera.focalDistance.getValue(), span)
        else:
            return
        camera.orientation = tuple(rotation.Q)
        camera.position = tuple(placement.Base + rotation.multVec(App.Vector(0, 0, distance)))
        camera.focalDistance = distance
        self.frame_pending = False

    def alignment_markers(self):
        overlay = coin.SoAnnotation()
        overlay.addChild(coin.SoTexture2())
        if self.matches:
            coords = coin.SoCoordinate3()
            coords.point.setValues(0, len(self.matches), [tuple(point) for point in self.matches])
            overlay.addChild(coords)
            color = coin.SoMaterial()
            color.diffuseColor = (1., .67, .08)
            color.transparency = 0.
            overlay.addChild(color)
            markers = coin.SoMarkerSet()
            markers.markerIndex.setValue(coin.SoMarkerSet.CIRCLE_FILLED_9_9)
            markers.numPoints = len(self.matches)
            overlay.addChild(markers)
        return overlay

    def anchor_marker(self, width, height):
        """Draw the selected anchor in screen pixels at its exact image position."""
        marker = coin.SoAnnotation()
        marker.addChild(coin.SoTexture2())
        point = coin.SoCoordinate3()
        point.point.set1Value(0, (self.anchor[0] - .5) * width,
                              (self.anchor[1] - .5) * height, 0.)
        marker.addChild(point)
        for rgb, bitmap in (((1., 1., 1.), coin.SoMarkerSet.CIRCLE_FILLED_9_9),
                            ((.08, .43, .84), coin.SoMarkerSet.CIRCLE_FILLED_5_5)):
            color = coin.SoMaterial()
            color.diffuseColor = rgb
            color.transparency = 0.
            marker.addChild(color)
            pixels = coin.SoMarkerSet()
            pixels.markerIndex.setValue(bitmap)
            pixels.numPoints = 1
            marker.addChild(pixels)
        return marker

    def crop_overlay(self, bounds, width, height):
        left, bottom, right, top = bounds
        overlay = coin.SoAnnotation()
        overlay.addChild(coin.SoTexture2())
        shade = coin.SoMaterial()
        shade.diffuseColor = (.06, .08, .12)
        shade.transparency = .48
        overlay.addChild(shade)
        bands = ((0., 0., left, 1.), (right, 0., 1., 1.),
                 (left, 0., right, bottom), (left, top, right, 1.))
        points = [point for band in bands if band[0] < band[2] and band[1] < band[3]
                  for point in rectangle_points(band)]
        if points:
            coords = coin.SoCoordinate3()
            coords.point.setValues(0, len(points), image_points(points, width, height))
            overlay.addChild(coords)
            faces = coin.SoFaceSet()
            faces.numVertices.setValues(0, len(points) // 4, [4] * (len(points) // 4))
            overlay.addChild(faces)
        color = coin.SoMaterial()
        color.diffuseColor = (.23, .67, 1.)
        color.transparency = 0.
        overlay.addChild(color)
        corners = rectangle_points(bounds)
        coords = coin.SoCoordinate3()
        coords.point.setValues(0, 5, image_points((*corners, corners[0]), width, height))
        overlay.addChild(coords)
        line = coin.SoLineSet()
        line.numVertices.setValue(5)
        overlay.addChild(line)
        markers = coin.SoCoordinate3()
        markers.point.setValues(0, 4, image_points(self.crop_handles(bounds), width, height))
        overlay.addChild(markers)
        handles = coin.SoMarkerSet()
        handles.markerIndex.setValues(0, 4, [coin.SoMarkerSet.SQUARE_FILLED_9_9] * 4)
        handles.numPoints = 4
        overlay.addChild(handles)
        return overlay

    def update_transparency(self, percent):
        # Changing opacity does not require rebuilding the texture or handles.
        if not self.closed and not self.busy and self.preview_material is not None:
            self.preview_material.transparency = percent / 100.

    def clear_preview(self):
        self.preview_material = None
        if self.overlay:
            self.scene.removeChild(self.overlay);self.overlay=None

    def refresh(self):
        if getattr(self, 'plane_session', None) and self.plane_session.child:return
        if self.closed or self.busy or self.form is None:return
        self.clear_preview()
        try:
            self.check()
            if self.plane_actions.new.isChecked() and not self.support():
                # Keep the picker in view while the user defines a new support.
                self.form.done.setEnabled(False)
                self.form.apply.setEnabled(False)
                self.form.status.setText('Create the plane to continue.')
                return
            self.offset_summary()
            ready=bool(self.filename)
            self.form.align.setEnabled(ready)
            self.form.restore.setEnabled(ready)
            for button in self.form.mirrors:
                button.setEnabled(ready)
            self.form.done.setEnabled(ready);self.form.apply.setEnabled(ready)
            if not ready:
                self.form.crop_kept.clear()
                self.form.crop_status.hide()
                self.form.status.setText('Choose an image.')
                return
            try:
                retained = self.crop_rectangle()
            except ValueError as error:
                self.form.done.setEnabled(False)
                self.form.apply.setEnabled(False)
                self.form.crop_kept.clear()
                self.form.crop_status.setError(str(error))
                self.form.crop_status.show()
                return
            self.form.crop_status.hide()
            self.form.crop_kept.setText(f'{retained.width()} × {retained.height()} px retained')
            bounds = images.crop_bounds(retained, self.image.width(), self.image.height())
            cropping = self.crop_section.header.isChecked()
            placement=self.world_placement()
            self.form.status.setText(self.pick_hint() if self.pick_mode else 'Ready. One Undo step.')
            if not self.form.preview.isChecked():return
            w, h = self.form.width.value(), self.form.height.value()
            if cropping and (self.crop_fit_pending or self.frame_pending):
                if self.frame_pending or not self.crop_source_fits(placement, w, h):
                    self.frame_image(placement, padding=1.3)
                self.crop_fit_pending = False
            elif self.frame_pending:
                self.frame_image(placement, padding=1.18)
            root=coin.SoSeparator();pick=coin.SoPickStyle();pick.style=coin.SoPickStyle.UNPICKABLE;root.addChild(pick)
            transform=coin.SoTransform();transform.translation=tuple(placement.Base);transform.rotation=tuple(placement.Rotation.Q);root.addChild(transform)
            style=coin.SoDrawStyle();style.style=coin.SoDrawStyle.FILLED;style.setOverride(True);root.addChild(style)
            light=coin.SoLightModel();light.model=coin.SoLightModel.BASE_COLOR;root.addChild(light)
            material=coin.SoMaterial();material.diffuseColor=(1,1,1);material.transparency=self.form.alpha.value()/100.;root.addChild(material)
            root.addChild(self.texture)
            points = rectangle_points((0., 0., 1., 1.) if cropping else bounds)
            coords=coin.SoCoordinate3();coords.point.setValues(0,4,image_points(points,w,h));root.addChild(coords)
            uv=coin.SoTextureCoordinate2();mx, my = self.mirror_flags()
            texture_points = [(1 - u if mx else u, 1 - v if my else v) for u, v in points]
            uv.point.setValues(0,4,texture_points);root.addChild(uv)
            face=coin.SoFaceSet();face.numVertices=4;root.addChild(face)
            if cropping:
                root.addChild(self.crop_overlay(bounds, w, h))
            else:
                if not self.pick_mode:
                    root.addChild(self.handles(bounds, placement, w, h))
                if self.pick_mode == 'align':
                    root.addChild(self.alignment_markers())
                root.addChild(self.anchor_marker(w, h))
            self.scene.addChild(root);self.overlay=root
            self.preview_material = material
            if self.mask:self.mask[0].whichChild=-1
        except (ValueError,RuntimeError,ReferenceError,TypeError) as error:
            self.form.done.setEnabled(False);self.form.apply.setEnabled(False);self.form.status.setError(str(error))

    def schedule(self,*args):
        if getattr(self, 'plane_session', None) and self.plane_session.child:return
        if not self.closed and not self.busy:self.timer.start(0)
    slotChangedObject=schedule
    slotRecomputedDocument=schedule
    slotDeletedObject=schedule
    def slotDeletedDocument(self,doc):
        if doc in (self.doc,self.owner.Document):self.reject()

    def restore_mask(self):
        if self.mask:
            try:self.mask[0].whichChild=self.mask[1]
            except (RuntimeError,ReferenceError):pass
            self.mask=None

    @committing
    def commit(self):
        self.check()
        if self.plane_actions.new.isChecked() and not self.support():
            raise ValueError('Create a plane before applying the image.')
        if not self.filename:raise ValueError('Choose an image first')
        for field in self.length_fields().values():
            if not field.hasAcceptableInput():raise ValueError('Enter a valid length, such as 0.25 in.')
            field.interpretText()
        for field in self.form.margins:
            if not field.hasAcceptableInput():
                raise ValueError('Enter a whole number of pixels for each crop margin.')
            field.interpretText()
        self.crop_rectangle()
        self.busy=True
        try:
            result=images.save(self.doc,self.filename,self.support(),self.form.width.value(),self.form.height.value(),self.state(),self.form.alpha.value(),self.feature,result_name=self.names.value())
            self.restore_mask()
            if self.owner.Document!=self.doc:self.doc.recompute()
            return result
        finally:self.busy=False

    def apply(self):
        try:
            self.result=self.commit();self.clear_preview();self.stop_pick();self.busy=True
            self.feature=None;self.feature_id=None;self.revision=None;self.filename='';self.image=None;self.texture=None
            self.anchor=[.5,.5];self.points=[];self.form.points.clear();self.form.file.clear();self.form.file.setToolTip('')
            self.set_crop(images.FULL_IMAGE)
            self.crop_section.header.setChecked(False)
            self.form.crop_group.setEnabled(False)
            for button in self.form.mirrors:
                button.setChecked(False)
            self.populate_planes()
            self.form.plane.setCurrentIndex(self.form.plane.count()-1)
            self.plane_actions.reset()
            self.form.attached_hint.show()
            self.form.aspect.setChecked(False);self.form.ratio=1
            for key, field in self.length_fields().items():
                field.setSuffix('deg' if key in ('rx', 'ry', 'rz', 'angle') else 'mm')
            self.form.width.setValue(100);self.form.height.setValue(100);self.form.aspect.setChecked(True)
            for field in [*self.form.positions,self.form.angle,*self.form.rotations]:field.setValue(0)
            self.form.flip.setChecked(False);self.form.preset.setChecked(True);self.form.anchor_buttons.button(4).setChecked(True)
            self.anchor_label()
            self.form.alpha.setValue(0);self.form.preview.setChecked(True);self.form.calibrate.setChecked(False);self.form.known.setValue(100)
            self.form.setWindowTitle('Reference image');self.names.reset();self.busy=False;self.refresh()
            if panel._panel:panel._panel.refresh()
            return True
        except (ValueError,RuntimeError,ReferenceError,TypeError) as error:
            self.busy=False;self.form.status.setError(str(error));return False

    def accept(self):
        try:self.result=self.commit()
        except (ValueError,RuntimeError,ReferenceError,TypeError) as error:self.form.status.setError(str(error));return False
        self.reject();return True

    @QtCore.Slot()
    def _form_destroyed(self):
        # Never close a newer dialog from a delayed destruction notification.
        self._dispose(close_dialog=False)

    def reject(self):
        return self._dispose(close_dialog=True)

    def _dispose(self, *, close_dialog):
        global _active
        if self.closed:return True
        self.closed=True;self.timer.stop()
        if self.plane_session.child:
            self.plane_session.release_child()
        else:
            Gui.Selection.removeObserver(self)
        self.clear_preview();self.restore_mask()
        self.view.removeEventCallbackPivy(coin.SoMouseButtonEvent.getClassTypeId(),self.callback)
        QtWidgets.QApplication.instance().removeEventFilter(self)
        App.removeDocumentObserver(self);editing.remove_context_observer(self.schedule)
        if self.mdi:
            try:self.mdi.subWindowActivated.disconnect(self.schedule)
            except RuntimeError:pass
        self.texture=None;self.temp.cleanup()
        if _active is self:
            _active = None
            if close_dialog:
                Gui.Control.closeDialog()
        panel.end_feature_task(self)
        if panel._panel:panel._panel.refresh()
        self.deleteLater();return True

    def getStandardButtons(self):return 0
    def isAllowedAlterDocument(self):return False
    def isAllowedAlterSelection(self):return True
    def isAllowedAlterView(self):return True


def show(feature=None):
    global _active
    if Gui.Control.activeDialog():raise ValueError('Finish the current task first')
    task=ImageTask(feature);_active=task
    try:Gui.Control.showDialog(task);panel.begin_feature_task(task);task.refresh()
    except Exception:task.reject();raise
    return task


class Command:
    def GetResources(self):return dict(MenuText='Reference image',ToolTip='Add an image on a fundamental or created plane',Pixmap='image-plane')
    def IsActive(self):
        from .idle_tasks import eligible
        return eligible()
    def Activated(self):
        try:show()
        except (ValueError,RuntimeError,ReferenceError) as error:
            from .thicken_task import show_error
            show_error('Reference image',str(error))


def install():Gui.addCommand('Plus_ReferenceImage',Command())
