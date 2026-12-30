# SPDX-License-Identifier: LGPL-2.1-or-later
"""Extrude UI adapter; calculation and persistence remain in extrusion."""
import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore, QtWidgets
from . import document, planes, sketch_regions, task_selection
from .selection_list import removing, reference_key
from .task_panel import Issue
import Part
from pivy import coin
from .task_panel.native_preview import branch
from .extrude_task import ExtrudeTask
from .task_panel.modeling import ModelingPanel, SourceDisplay, NativePreview
from .task_panel.native_preview import LinearHandle
from .task_panel.native_preview import AngularHandle
from .task_panel.handle_geometry import edge_frame


class ExtrudeLimit:
    """One attachment slot with independent face/plane and whole-shape drafts."""

    def __init__(self, task, key, title):
        from .plane_child import PlaneField
        self.task = task
        self.key = key
        self.picker = task.pickers[key]
        self.mode = self.condition()
        self.drafts = {}
        self.controls = [self.picker.layout().itemAt(0).widget(), self.picker.field,
                         self.picker.clear_button]
        self.controls[0].setText('Limiting shape')
        self.picker.field.setPlaceholderText('Pick a shape in the view or History')
        self.picker.field.setAccessibleName(title + ' shape')
        self.actions = PlaneField(task, 'Extrude', self.support,
                                lambda ref: task.use_plane(key, ref), self.picker.layout(),
                                activate=self.picker.activated.emit)
        self.picker.plane_actions = self.actions
        self.actions.existing.setText('Existing face or plane')
        self.actions.field.setAccessibleName(title + ' face or plane')
        self.actions.field.setPlaceholderText('Pick a face or plane')
        self.actions.field.setMaximumWidth(self.picker.field.maximumWidth())
        self.actions.clear_action.setToolTip('Clear ' + title.lower())
        self.actions.field.installEventFilter(task)
        self.picker.changed.connect(self.refresh)
        self.refresh()

    def condition(self):
        if self.key == 'start':
            return 'Reference' if self.task.start_type.currentText() == 'Reference' else None
        if self.key == 'secondlimit' and self.task.sides.currentText() != 'Two sides':
            return None
        end = self.task.end1 if self.key == 'limit' else self.task.end2
        kind = end['kind'].currentText()
        return kind if kind in ('Up to face', 'Up to shape') else None

    def support(self):
        if self.mode in ('Reference', 'Up to face'):
            return self.task.links.get(self.key)
        return None

    def refresh(self):
        shape = self.mode == 'Up to shape'
        for control in self.controls:
            control.setVisible(shape)
        self.actions.setVisible(bool(self.mode) and not shape)
        if self.mode and not shape:
            self.actions.refresh()
            self.actions.field.setToolTip(self.actions.field.text() or
                                          'Select a face in the view or a plane in the view or History.')

    def sync(self):
        mode = self.condition()
        if self.mode == mode:
            return
        # Never pass a hidden face as the limiting solid, or vice versa.
        if self.mode:
            previous = self.task.links.pop(self.key, None)
            if previous:
                self.drafts[self.mode] = previous
        self.mode = mode
        ref = self.drafts.pop(mode, None)
        if ref:
            self.task.links[self.key] = ref
        self.task.refresh_fields()
        if mode and (mode == 'Up to shape' or self.actions.existing.isChecked()):
            self.task.activate_picker(self.key)
        elif self.task.pick == self.key:
            self.task.activate_picker('profile')

    def reset(self):
        self.drafts.clear()
        self.actions.reset()
        self.refresh()


class ExtrudePanel(ModelingPanel, ExtrudeTask):
    def __init__(self, feature=None, which='Pad'):
        self.region_keys = []
        self.region_cache = None
        self.hover_node = None
        self.hover_key = None
        super().__init__(feature, which)
        self.limits = {
            key: ExtrudeLimit(self, key, title)
            for key, title in (('start', 'Start'), ('limit', 'First end'), ('secondlimit', 'Second end'))
        }
        kind = coin.SoLocation2Event.getClassTypeId()
        token = self.view.addEventCallbackPivy(kind, self.hover_region)
        self.resources.add(lambda: None if self.document_closing else self.view.removeEventCallbackPivy(kind, token))
        self.resources.add(self.clear_hover)
        self.region_viewport = self.view.graphicsView().viewport()
        self.region_viewport.installEventFilter(self)
        self.resources.add(lambda: None if self.document_closing else self.region_viewport.removeEventFilter(self))

    def addSelection(self, doc, name, sub, *args):
        limit = getattr(self, 'limits', {}).get(self.pick)
        if limit:
            self.pick_limit(doc, name, sub, limit)
            return
        super().addSelection(doc, name, sub, *args)

    @task_selection.picked
    def pick_limit(self, doc, name, sub, limit):
        if self.closed or not limit.mode or (limit.mode != 'Up to shape' and limit.actions.new.isChecked()):
            return
        try:
            self.check()
            obj = App.getDocument(doc).getObject(name)
            ref = planes.canonical(self.owner, [(obj, sub)])[0]
            if limit.mode == 'Up to shape':
                # A click on a solid reports its face. Keep the entire shape
                # so the kernel finds the nearest intersecting surface.
                ref = (ref[0], '')
            if removing():
                current = self.links.get(limit.key)
                if current and reference_key(ref) == reference_key(current):
                    self.use_plane(limit.key, None)
                return
            document.require_predecessors(self.owner, self.feature, [ref])
            if limit.key == 'start':
                if planes.describe(self.owner, ref)[0] != 'plane':
                    raise ValueError('Select a planar start face or plane.')
            elif limit.mode == 'Up to shape':
                if not planes.shape(self.owner, ref).Faces:
                    raise ValueError('Select a solid or sheet to limit the extrusion.')
            elif len(planes.shape(self.owner, ref).Faces) != 1:
                raise ValueError('Select one face or plane. Use Up to shape for a complete solid.')
            self.use_plane(limit.key, ref)
        except (ValueError, RuntimeError, ReferenceError, Part.OCCError) as error:
            self.status.setError(str(error))
            self.errors.present((*self.dimension_fields.issues(), Issue(str(error), self.selection_section())))

    def use_plane(self, key, ref):
        if ref:
            self.links[key] = ref
        else:
            self.links.pop(key, None)
        self.refresh_fields()
        self.changed()

    def reset_after_apply(self):
        super().reset_after_apply()
        for limit in self.limits.values():
            limit.reset()
        # Apply starts another extrusion, even if the last click set an end face.
        self.activate_picker('profile')
        self.profile.header.setChecked(True)
        self.profiles.setFocus()
        panel = self.profiles.parentWidget()
        while panel:
            if isinstance(panel, QtWidgets.QScrollArea):
                panel.ensureWidgetVisible(self.pickers['profile'])
                break
            panel = panel.parentWidget()

    def refresh_fields(self):
        super().refresh_fields()
        for limit in getattr(self, 'limits', {}).values():
            limit.refresh()

    def eventFilter(self, watched, event):
        if event.type() in (QtCore.QEvent.KeyPress, QtCore.QEvent.ShortcutOverride) and event.key() == QtCore.Qt.Key_Delete:
            for limit in getattr(self, 'limits', {}).values():
                if watched is limit.actions.field:
                    if event.type() == QtCore.QEvent.KeyPress:
                        limit.actions.clear()
                    event.accept()
                    return True
        if watched is getattr(self,'region_viewport',None):
            if event.type()==QtCore.QEvent.Leave:self.clear_hover()
            return False
        return super().eventFilter(watched,event)

    def load_feature(self, feature):
        super().load_feature(feature)
        stored = self.engine.settings(feature)['regions']
        self.region_keys = stored.split(',') if stored else []
        if self.region_keys and self.refs:
            self.refs = [(self.refs[0][0], 'Region'+str(i+1)) for i in range(len(self.region_keys))]

    def selected_keys(self):
        if not sketch_regions.selected(self.refs):
            return []
        return [self.region_keys[int(sub[6:])-1] for _,sub in self.refs]

    def settings(self):
        return dict(super().settings(), regions=','.join(self.selected_keys()))

    def describe(self, ref):
        if ref[1].startswith('Region'):
            return ref[0].Label + ' · Region ' + ref[1][6:]
        return super().describe(ref)

    def input_references(self):
        return [ref for ref in super().input_references() if not ref[1].startswith('Region')]

    def cells(self, sketch):
        identity = (sketch, self.epoch)
        if self.region_cache is None or self.region_cache[0] != identity:
            self.region_cache = identity, sketch_regions.partition(self.owner, sketch)
        return self.region_cache[1]

    def draw_guides(self, node):
        keys = self.selected_keys()
        if keys and self.output()=='Solid':
            try:
                shape = sketch_regions.merged(self.cells(self.refs[0][0]), keys)
                node.addChild(branch(shape,self.world,(.13,.56,.96),(.08,.37,.78),transparency=.38,overlay=True))
            except (ValueError,RuntimeError,Part.OCCError):
                pass  # The evaluator reports obsolete boundaries on the profile field.

    def region_under_pointer(self, x, y):
        if self.closed or self.pick!='profile' or self.output()!='Solid' or not self.target_ready():
            return
        if self.refs and not self.refs[0][0].isDerivedFrom('Sketcher::SketchObject'):
            return
        hit = self.view.getObjectInfo((x,y))
        if hit and str(hit.get('Component','')).startswith(('Edge','Vertex')):
            return
        if self.refs:
            sketch = self.refs[0][0]
        else:
            candidates = []
            for obj in self.source_doc.Objects:
                if obj.isDerivedFrom('Sketcher::SketchObject') and obj.Visibility:
                    route = document.owned_path(self.owner,obj)
                    if route and all(child.Visibility for child in route):
                        candidates.append(obj)
                        if len(candidates)>1:return
            if not candidates:return
            sketch = candidates[0]
        point = sketch_regions.ray_point(self, sketch, x, y)
        if point is None:
            return
        cells = self.cells(sketch)
        key = sketch_regions.pick(cells, point)
        if key:
            return sketch, key, cells[key]

    def clear_hover(self):
        if self.hover_node is not None and not self.document_closing and self.scene.findChild(self.hover_node)>=0:
            self.scene.removeChild(self.hover_node)
        self.hover_node = self.hover_key = None

    def hover_region(self, callback):
        if getattr(self, 'plane_session', None) and self.plane_session.child:return
        if self.closed or self.evaluating or not self.ready:return
        try:
            x,y = callback.getEvent().getPosition().getValue()
            hit = self.region_under_pointer(int(x),int(y))
            if hit and hit[1] not in self.selected_keys():
                if self.hover_key == (hit[0],hit[1],self.epoch):return
                self.clear_hover()
                self.hover_node = branch(hit[2],self.world,(1.,.71,.15),(1.,.61,.03),transparency=.35,overlay=True)
                self.scene.addChild(self.hover_node)
                self.hover_key = (hit[0],hit[1],self.epoch)
            else:self.clear_hover()
        except (ValueError,RuntimeError,ReferenceError,Part.OCCError):
            self.clear_hover()

    def pick_region_at(self, x, y, remove=False):
        if getattr(self, 'plane_session', None) and self.plane_session.child:return False
        if self.output()!='Solid':
            return super().pick_region_at(x,y,remove)
        if self.closed or self.pick!='profile' or self.evaluating:return False
        try:
            self.check()
            hit = self.region_under_pointer(x,y)
            if not hit:return False
            sketch,key,_ = hit
            document.require_predecessors(self.owner,self.feature,[(sketch,'')])
            if not sketch_regions.selected(self.refs):
                if remove:return False
                self.region_keys=[]
                self.refs=[]
            if key not in self.region_keys:
                if remove:return False
                self.region_keys.append(key)
            ref=(sketch,'Region'+str(self.region_keys.index(key)+1))
            if remove or ref in self.refs:
                if ref in self.refs:self.refs.remove(ref)
            else:
                self.refs.append(ref)
            self.clear_hover()
            self.refresh_fields()
            self.changed()
            return True
        except (ValueError,RuntimeError,Part.OCCError) as exc:
            self.status.setError(str(exc))
            return True

    def changed(self,*args):
        self.clear_hover()
        super().changed(*args)

    def update_output(self):
        if self.output()!='Solid' and sketch_regions.selected(self.refs):
            self.refs = []
            self.region_keys = []
        super().update_output()
        if self.output() == 'Solid':
            self.profile_hint.setText('Click inside a sketch region to add or remove it. You can also select a whole sketch, Text, Image Trace, or face.')

    def overlay_hidden_sources(self):
        from .extrude_outputs import others
        return super().overlay_hidden_sources() + others(self.feature)

    def result_hidden_sources(self):
        from .extrude_outputs import others
        return super().result_hidden_sources() + others(self.feature)

    def evaluate_preview(self):
        geometry = super().evaluate_preview()
        self.cut_count = None
        if self.output() == 'Solid' and self.mode() == 'Subtract' and len(geometry.overlay.Solids) > 1:
            target = planes.shape(self.owner, self.links['target'])
            cutters = geometry.overlay.Solids
            try:
                hits = sum(1 for solid in cutters if target.BoundBox.intersect(solid.BoundBox)
                           and target.common(solid).Volume > 1e-7)
                self.cut_count = hits, len(cutters)
            except Exception:
                pass  # Informational counts must not invalidate an already successful cut.
        return geometry

    def success_message(self):
        if self.output() == 'Solid' and self.valid:
            if self.mode() == 'New Solid' and len(self.result_shape.Solids) > 1:
                return f'Result preview · {len(self.result_shape.Solids)} separate bodies.'
            if self.mode() == 'Subtract' and getattr(self, 'cut_count', None):
                hits, total = self.cut_count
                if 0 < hits < total:
                    if total == 2:
                        return '1 of 2 volumes cuts the target. The other misses it.'
                    return f'{hits} of {total} volumes cut the target.'
        return super().success_message()

    def update_layout(self):
        two=self.sides.currentText()=='Two sides';self.second.setVisible(two);self.taper2_row.setVisible(two)
        self.start_row.setVisible(self.start_type.currentText()=='Reference')
        self.start_offset_row.setVisible(self.start_type.currentText()!='Profile plane')
        self.direction_row.setVisible(self.direction.currentIndex()==1)
        self.direction_label.setText('Direction: '+self.direction.currentText());self.measure.setEnabled(self.direction.currentIndex()==1)
        for end in (self.end1,self.end2):
            kind=end['kind'].currentText();end['length_row'].setVisible(kind=='Length')
            end['limit_row'].setVisible(kind in ('Up to face','Up to shape'))
            end['offset_row'].setVisible(kind in ('Up to face','Up to shape','To first','To last'))
        self.end1['length_row'].findChild(QtWidgets.QLabel).setText('Total length' if self.sides.currentText()=='Symmetric' else 'Length')
        self.start.header.setText('Start · '+self.start_type.currentText())
        for limit in getattr(self, 'limits', {}).values():
            limit.sync()

    def handle_axis(self):
        if self.output()=='Solid':
            if sketch_regions.selected(self.refs):
                placement=self.owner.getGlobalPlacement().inverse().multiply(self.refs[0][0].getGlobalPlacement())
            else:
                _,placement,_=self.engine.profile_shape(self.owner,self.refs)
            normal=placement.Rotation.multVec(App.Vector(0,0,1))
        elif self.refs[0][0].isDerivedFrom('Sketcher::SketchObject'):
            obj=self.refs[0][0];placement=self.owner.getGlobalPlacement().inverse().multiply(obj.getGlobalPlacement())
            normal=placement.Rotation.multVec(App.Vector(0,0,1))
        else:
            plane=planes.shape(self.owner,self.refs[0]).findPlane();normal=plane.Axis if plane else None
        axis=planes.describe(self.owner,self.links['direction'])[2] if 'direction' in self.links else normal
        axis=App.Vector(axis).normalize()
        return normal, -axis if self.reverse.isChecked() else axis

    def create_handles(self):
        task=self;handles=[]
        normal, axis = task.handle_axis()
        shape = task.tool_shape
        if shape is None:return handles
        points = [v.Point for v in shape.Vertexes]
        for second, end in enumerate((task.end1,task.end2) if task.sides.currentText()=='Two sides' else (task.end1,)):
            if end['kind'].currentText()!='Length':continue
            field = end['length']; direction = axis * (-1 if second else 1)
            top = max(p.dot(direction) for p in points)
            cap = [p for p in points if abs(p.dot(direction)-top)<1e-6]
            point = sum(cap, App.Vector())/len(cap)
            worldpoint = task.world.multVec(point); worldaxis = task.world.Rotation.multVec(direction)
            factor = abs(normal.dot(axis)) if normal is not None and task.measure.currentIndex()==1 else 1.
            scale = (0.5 if task.sides.currentText()=='Symmetric' else 1.)/factor
            if task.handle_editable(field):
                handles.append(LinearHandle(task, read=lambda f=field:task.values[f],
                    write=lambda value,f=field:task.drag_dimension(f,value), editable=lambda f=field:task.handle_editable(f),
                    position=lambda p=worldpoint,a=worldaxis:(p,a), scale=scale))
            field=task.taper2 if second else task.taper
            if task.handle_editable(field):
                # Separate angle control at a cap boundary, with positive rotation
                # leaning outward for the kernel's positive taper convention. It
                # never changes length mapping or the taper calculation.
                try:
                    profile,_,_=task.engine.profile_shape(task.owner,task.refs,task.settings()['regions'])
                    face=profile.Faces[0]
                    _,inward=edge_frame(face.OuterWire.Edges[0],face)
                except (ValueError,RuntimeError):
                    continue  # Open/nonplanar sheet profiles do not support taper.
                angular_axis=direction.cross(-inward).normalize()
                radial=App.Rotation(angular_axis,task.values[field]).multVec(direction)
                anchor=min(cap,key=lambda p:p.dot(inward))
                center=task.world.multVec(anchor)
                angular_axis=task.world.Rotation.multVec(angular_axis)
                radial=task.world.Rotation.multVec(radial)
                handles.append(AngularHandle(task,read=lambda f=field:task.values[f],
                    write=lambda value,f=field:task.drag_dimension(f,value),editable=lambda f=field:task.handle_editable(f),
                    position=lambda p=center,a=angular_axis,r=radial:(p,a,r),radius=max(1.,shape.BoundBox.DiagonalLength*.12)))
        return handles
