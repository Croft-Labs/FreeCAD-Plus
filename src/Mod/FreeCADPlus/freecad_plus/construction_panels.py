# SPDX-License-Identifier: LGPL-2.1-or-later
"""Shared presentation adapters for the existing plane/placement solvers."""
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore,QtWidgets
from pivy import coin
from . import document,plane_task,sketch_task,planes,sketch_placement,editing,task_selection,feature_visibility,result_names
from .quantity_fields import units
from .selection_list import reference_key
from .task_panel import GeometryPreview,Operation,Issue,ValidationFailure
from .task_panel.controls import Section
from .task_panel.session import Layers, PanelUI, replace_widget
from .task_panel.native_preview import LinearHandle, geometry, units_per_pixel


class PlaneLayers(Layers):
    """The active datum is one unpickable pass above its references and model."""

    inputs_first = True

    def show_overlay(self, shape, style):
        self.draw_plane(shape, style.face)

    def show_result(self, shape):
        self.draw_plane(shape, (.7, .7, .7))

    def draw_plane(self, shape, color):
        # Separate annotations can reorder transparent surfaces relative to lines.
        # Blend in traversal order here, then draw the outline and local frame.
        front = coin.SoAnnotation()
        pick = coin.SoPickStyle()
        pick.style = coin.SoPickStyle.UNPICKABLE
        front.addChild(pick)
        depth = coin.SoDepthBuffer()
        depth.test = False
        depth.getField('write').setValue(False)
        front.addChild(depth)
        blend = coin.SoTransparencyType()
        blend.value = coin.SoTransparencyType.BLEND
        front.addChild(blend)

        face = shape.copy()
        face.Placement = self.task.world.multiply(face.Placement)
        fill = coin.SoSeparator()
        material = coin.SoMaterial()
        material.diffuseColor = color
        material.transparency = .3
        material.setOverride(True)
        fill.addChild(material)
        fill.addChild(geometry(face, 0))
        front.addChild(fill)

        outline = coin.SoSeparator()
        light = coin.SoLightModel()
        light.model = coin.SoLightModel.BASE_COLOR
        outline.addChild(light)
        ink = coin.SoBaseColor()
        ink.rgb = (1., .62, .04)
        ink.setOverride(True)
        outline.addChild(ink)
        width = coin.SoDrawStyle()
        width.lineWidth = 2
        outline.addChild(width)
        vertices = [tuple(v.Point) for v in face.OuterWire.OrderedVertexes]
        vertices.append(vertices[0])
        coords = coin.SoCoordinate3()
        coords.point.setValues(0, len(vertices), vertices)
        outline.addChild(coords)
        lines = coin.SoLineSet()
        lines.numVertices = len(vertices)
        outline.addChild(lines)
        front.addChild(outline)
        self.task.draw_guides(front)
        self.geometry.addChild(front)


class PlacementPanel:
    preview_layers = Layers

    def __init__(self,feature=None):
        self.shared_ready=False;self.document_closing=False;self.after_apply=False;self.finish_drawing=False;self.epoch=0
        super().__init__(feature)
        self.owner=self.definition;self.world=editing.world_placement(self.doc,self.path)
        sections={}
        for name in ('plane','frame','preview'):
            old=getattr(self,name);new=Section(old.header.text(),old.header.isChecked())
            while old.layout.count():
                item=old.layout.takeAt(0)
                if item.widget():new.body.addWidget(item.widget())
                elif item.layout():item.layout().setParent(None);new.body.addLayout(item.layout())
            replace_widget(self.form,old,new);setattr(self,name,new);sections[name]=new
        self.visible.hide();self.automatic.hide()
        self.shared=PanelUI(self,self.form,sections,preview=self.preview,layers=self.preview_layers)
        self.visible=self.shared.visible;self.automatic=self.shared.automatic;self.display=self.shared.display
        self.scheduler=self.shared.scheduler;self.backend=self.shared.backend;self.preview_controller=self.shared.preview;self.completion=self.shared.completion
        self.completion.done.clicked.disconnect();self.completion.done.clicked.connect(self.accept)
        self.shared.picker('plane',self.references,'Defining geometry',describe=lambda r:(str(self.refs.index(r)+1)+'. ' if self.reference_guidance else '')+self.title(r),reference_key=reference_key)
        self.shared.picker('origin',self.origin_ref,'Origin point',multiple=False,describe=self.title,reference_key=reference_key)
        self.shared.picker('axis',self.axis_ref,'Axis — line or two points',describe=self.title,reference_key=reference_key)
        for section in (self.plane,self.frame):
            for button in section.findChildren(QtWidgets.QPushButton):
                if button.text() in ('Remove','Clear','Clear axis') and button not in [b for p in self.shared.pickers.values() for b in (p.remove_button,p.clear_button)]:button.hide()
        self.references=self.shared.pickers['plane'].field;self.origin_ref=self.shared.pickers['origin'].field;self.axis_ref=self.shared.pickers['axis'].field
        self.axis_hint=QtWidgets.QLabel();self.axis_hint.setWordWrap(True);self.shared.pickers['axis'].layout().addWidget(self.axis_hint)
        self.references.setFixedHeight(65);self.axis_ref.setFixedHeight(55)
        self.shared.dimension('SketchPlaneOffset' if isinstance(self,sketch_task.SketchPlacementTask) else 'Offset',self.offset,'plane')
        if self.guided_methods:
            self.reference_ui.hide()
            self.setup_method()
        self.names.changed.connect(self.action_state)
        if not getattr(self,'origin_visibility',None):
            from .sketch_visibility import Planes
            self.origin_visibility=Planes(self.definition)
        if isinstance(self, sketch_task.SketchPlacementTask):
            from .plane_child import attach
            self.support_actions = attach(self, self.shared.pickers['plane'], 'Sketch',
                                          lambda: self.refs[0] if self.refs else None, self.use_plane)
        self.shared_ready=True;self.refresh_fields();self.render()
        task_selection.begin(self,highlight=False)

    def use_plane(self, ref):
        self.refs = [ref] if ref else []
        self.pick_target = 'plane'
        self.refresh_fields()
        self.update()

    def activate_picker(self,key):self.pick_target=key
    def picker_changed(self,key):
        setattr(self,{'plane':'refs','origin':'origin_refs','axis':'axis_refs'}[key],list(self.shared.pickers[key].collector.references))
        if key=='plane':self.normal_to_line=True
        self.refresh_fields();self.update()
    def refresh_fields(self):
        if not self.shared_ready:return super().refresh_fields()
        if hasattr(self, 'support_actions'):
            self.support_actions.refresh()
        for key,refs in (('plane',self.refs),('origin',self.origin_refs),('axis',self.axis_refs)):
            picker=self.shared.pickers[key];picker.collector.replace(refs);picker.refresh()
        self.references.setFixedHeight(65);self.axis_ref.setFixedHeight(55)
        self.origin_hint.setText('Selected point projected onto the plane.' if self.origin_refs else 'No point selected: universal origin projected onto the plane.')
        self.origin_ref.setPlaceholderText('Select a point');self.axis_hint.hide()
        if isinstance(self,sketch_task.SketchPlacementTask) and len(self.refs)==1:
            support=self.selected_plane_object();name=self.title(self.refs[0]);axis='X' if self.x_choice.isChecked() else 'Y'
            if not self.origin_refs:
                self.origin_ref.setPlaceholderText(name+' origin' if support else 'Projected part origin')
                self.origin_hint.setText(('Using the selected plane frame with offset.' if self.offset.value() else "Using the selected plane's origin.") if support else ('Part origin projected onto the offset sketch plane.' if self.offset.value() else 'Part origin projected onto the selected face.'))
            if not self.axis_refs:
                self.axis_hint.setText(name+' '+axis+' axis' if support else 'Projected part X' if axis=='X' else 'Y derived from projected part X');self.axis_hint.show()
    def update(self,*args):
        if self.shared_ready:self.shared.schedule()
    def numeric_left(self):
        self.committed_offset=self.offset.value()
        if self.shared_ready:self.shared.schedule()
    def addSelection(self,*args):
        if (getattr(self, 'support_actions', None) and self.pick_target == 'plane'
                and self.support_actions.new.isChecked()):
            return
        super().addSelection(*args)
        if self.shared_ready and self.status.error:
            self.shared.errors.present((Issue(self.status.text(),'plane' if self.pick_target=='plane' else 'frame'),))
    def clearSelection(self,*args):pass
    def removeSelection(self,doc,name,sub,*args):
        # Native selection/focus is transient. Only the shared collector's explicit
        # Remove/Clear or Shift-pick changes the retained task references.
        self.released_selections.discard((doc,name,sub))
    def slotChangedObject(self,obj,prop):
        if self.shared_ready and not self.closed and obj.Document==self.source_doc and prop in ('Shape','Placement','Geometry','Constraints'):
            self.epoch+=1;self.shared.schedule()
    def slotDeletedDocument(self,doc):
        if doc in (self.doc,self.source_doc):self.document_closing=True;self.reject()
    def input_shape(self,ref):
        shape=planes.shape(self.definition,ref)
        if shape.BoundBox.DiagonalLength>1e6:
            kind,*values=planes.describe(self.definition,ref)
            if kind=='line':return Part.makeLine(values[0]-values[1]*30,values[0]+values[1]*30)
            if kind=='plane':return Part.makePlane(60,45,values[0],values[1])
        return shape
    def evaluate_preview(self):
        self.committed_offset=self.offset.value();self.preview_placement=self.placement()
        left,bottom=planes.bounds('X' if self.x_choice.isChecked() else 'Y',self.flip.isChecked(),self.reverse_axis.isChecked())
        face=Part.makePlane(60,45,App.Vector(left,bottom,0));face.Placement=self.preview_placement.multiply(face.Placement)
        self.preview_offset=self.committed_offset;self.revisions+=1
        result=face
        if isinstance(self,sketch_task.SketchPlacementTask) and self.feature and not self.feature.Shape.isNull():
            result=self.feature.Shape.copy();result.Placement=self.preview_placement
        return GeometryPreview(result=result,overlay=face)
    def render(self,*,automatic=None,force=False):
        if getattr(self, 'plane_session', None) and self.plane_session.child:return
        if not self.shared_ready or self.closed or self.shared.controller.busy:return
        try:
            self.check();self.world=editing.world_placement(self.doc,self.path)
            refs=self.refs+self.origin_refs+self.axis_refs
            key=(tuple(reference_key(r) for r in refs),len(self.refs),len(self.origin_refs),self.offset.value(),self.x_choice.isChecked(),self.flip.isChecked(),self.reverse_axis.isChecked(),self.normal_to_line,self.epoch,str(self.world),str(self.plane_options()))
            self.shared.preview.update(key=key,evaluate=self.evaluate_preview,inputs=refs,mode=self.shared.mode(),operation=Operation.NEW,
                automatic=self.automatic.isChecked() if automatic is None else automatic,refresh=force)
            self.valid=bool(self.shared.preview.geometry and self.shared.preview.geometry.result)
            error=self.shared.preview.error;issues=list(self.shared.issues())
            if error and not isinstance(error,planes.IncompletePlane):issues.append(Issue(str(error),'plane'))
            self.shared.errors.present(issues)
            if not issues:
                self.status.setText(str(error) if error else 'Preview needs update.' if self.shared.preview.pending else 'Defined — plane position and normal are valid.');self.status.show()
            self.shared.update_handles();self.action_state()
        except Exception as error:self.valid=False;self.shared.errors.present((Issue(str(error),'plane'),));self.action_state()
    def draw_guides(self,node):
        fixed = isinstance(self, sketch_task.SketchPlacementTask) and self.feature is None
        frame=self.world.multiply(self.preview_placement);origin=frame.Base;local_color=(1.,.38,0.)
        if fixed:
            local = coin.SoSeparator()
            node.addChild(local)
            node = local
            shift = coin.SoTranslation()
            shift.translation = tuple(origin)
            node.addChild(shift)
            self.guide_origin = origin
            self.guide_scale = coin.SoScale()
            self.guide_scale.setName("SketchPlacementGuideScale")
            node.addChild(self.guide_scale)
            origin = App.Vector()
            self.resize_guides()
            if not hasattr(self, "guide_timer"):
                self.guide_timer = QtCore.QTimer(self.form)
                self.guide_timer.timeout.connect(self.resize_guides)
                self.shared.resources.add(self.guide_timer.stop)
                self.guide_timer.start(100)
        for title,vector in (('X',App.Vector(1,0,0)),('Y',App.Vector(0,1,0)),('Z',App.Vector(0,0,1))):
            axis=frame.Rotation.multVec(vector);part=coin.SoSeparator()
            depth=coin.SoDepthBuffer();depth.test=False;depth.write=False;part.addChild(depth)
            style=coin.SoDrawStyle();style.lineWidth=8 if fixed else 5;part.addChild(style)
            ink=coin.SoMaterial();ink.diffuseColor=local_color;part.addChild(ink)
            coords=coin.SoCoordinate3();coords.point.setValues(0,2,[tuple(origin),tuple(origin+axis*(108 if fixed else 12.6))]);part.addChild(coords)
            line=coin.SoLineSet();line.numVertices=2;part.addChild(line)
            shift=coin.SoTranslation();shift.translation=tuple(origin+axis*(124 if fixed else 14));part.addChild(shift)
            font=coin.SoFont();font.name='Arial:Bold';font.size=21 if fixed else 20;part.addChild(font)
            caption=coin.SoText2();caption.string=title;part.addChild(caption);node.addChild(part)
        dot=coin.SoSeparator();depth=coin.SoDepthBuffer();depth.test=False;depth.write=False;dot.addChild(depth)
        ink=coin.SoMaterial();ink.diffuseColor=local_color;dot.addChild(ink)
        shift=coin.SoTranslation();shift.translation=tuple(origin);dot.addChild(shift)
        sphere=coin.SoSphere();sphere.radius=10 if fixed else .45;dot.addChild(sphere);node.addChild(dot)
    def resize_guides(self):
        if self.document_closing:
            return
        factor = units_per_pixel(self.view, self.guide_origin)
        if abs(self.guide_scale.scaleFactor.getValue()[0] - factor) > factor * 1e-5:
            self.guide_scale.scaleFactor = (factor, factor, factor)

    def annotate_inputs(self,node):
        if not self.reference_guidance:return
        for index,ref in enumerate(self.refs,1):
            try:
                kind,*values=planes.describe(self.definition,ref)
                if kind not in ('point','line'):continue
                point=self.world.multVec(values[0])
                if kind=='line':point=self.world.multVec(self.input_shape(ref).CenterOfMass)
                label=coin.SoSeparator();pick=coin.SoPickStyle();pick.style=coin.SoPickStyle.UNPICKABLE;label.addChild(pick)
                ink=coin.SoMaterial();ink.diffuseColor=(1.,.6,.08);label.addChild(ink)
                shift=coin.SoTranslation();shift.translation=tuple(point+App.Vector(0,0,1.5));label.addChild(shift)
                font=coin.SoFont();font.size=16;label.addChild(font)
                caption=coin.SoText2();caption.string=str(index);label.addChild(caption);node.addChild(label)
            except (ValueError,RuntimeError):continue
    def create_handles(self):
        if self.guided_methods and 'Offset' not in self.active_dimension_keys():return ()
        if not self.shared.editable(self.offset):return ()
        frame=self.world.multiply(self.preview_placement);direction=frame.Rotation.multVec(App.Vector(0,0,-1 if self.flip.isChecked() else 1))
        return (LinearHandle(self,read=self.offset.value,write=lambda value:self.shared.drag(self.offset,value),editable=lambda:self.shared.editable(self.offset),position=lambda:(frame.Base,direction)),)
    def has_pending(self):
        if self.editing_support() and self.after_apply:
            return bool(self.refs)
        return bool(self.refs or self.feature) or not self.after_apply

    def editing_support(self):
        return self.feature is not None and isinstance(self, sketch_task.SketchPlacementTask)

    def action_state(self):
        if not self.shared_ready or self.closed:return
        valid=bool(self.refs) and not self.shared.issues() and bool(self.names.field.text().strip())
        if self.guided_methods and valid and not (self.visible.isChecked() and self.automatic.isChecked()):
            try:
                self.placement()
            except (ValueError, RuntimeError, ReferenceError):
                valid = False
        elif self.visible.isChecked() and self.automatic.isChecked():
            valid = valid and self.valid
        self.completion.set_state(valid=valid,pending=self.has_pending(),busy=self.shared.controller.busy)
    def flush(self):self.shared.flush();self.committed_offset=self.offset.value()
    def validate(self):
        issues=list(self.shared.issues())
        try:self.names.value();self.placement()
        except Exception as error:issues.append(Issue(str(error),'plane'))
        return tuple(issues)
    @feature_visibility.committing
    def commit(self):
        self.origin_visibility.restore()
        try:
            args=(self.refs,self.origin_refs,self.axis_refs,'X' if self.x_choice.isChecked() else 'Y',self.flip.isChecked())
            if isinstance(self,sketch_task.SketchPlacementTask):
                if self.finish_drawing and self.feature is None:
                    session = getattr(self, 'plane_session', None)
                    token = session.token if session and session.token else App.setActiveTransaction('Create a new sketch')
                    try:
                        self.result=self.definition.newObject('Sketcher::SketchObject','Sketch001');result_names.assign(self.result,self.names.value())
                        sketch_placement.configure(self.result,*args,offset=self.committed_offset,normal_to_line=self.normal_to_line,quantity_units=units({'SketchPlaneOffset':self.offset}))
                        self.source_doc.recompute()
                        if 'Invalid' in self.result.State:raise ValueError('The sketch could not be recomputed')
                        self.drawing_transaction=token;self._continue_history=True
                    except Exception:App.closeActiveTransaction(True,token);raise
                else:
                    self.result = sketch_placement.save(
                        self.doc, *args, feature=self.feature, offset=self.committed_offset,
                        normal_to_line=self.normal_to_line,
                        result_name=None if self.editing_support() else self.names.value(),
                        quantity_units=units({'SketchPlaneOffset':self.offset}),
                    )
            else:
                self.result = self.save_plane(args[3], args[4])
            return True
        except Exception as error:
            self.origin_visibility.apply();raise ValidationFailure(Issue(str(error),'plane')) from error
    def reset_after_apply(self):
        # Apply on Attach Sketch continues to target the original sketch.
        if not self.editing_support():
            self.feature = None
            self.names.reset()
        self.refs = []
        self.origin_refs = []
        self.axis_refs = []
        self.after_apply = True
        if hasattr(self, 'support_actions'):
            self.support_actions.reset()
        self.refresh_fields()
        self.shared.preview.invalidate()
        self.shared.backend.clear_geometry()
        self.shared.backend.show_inputs([])
        self.shared.clear_handles()
        self.shared.dimensions.context=(str(self.source_doc.Uid),self.owner.Name,None,self.source_doc.Name)
        for editor in self.shared.editors.values():editor.variable_context=self.shared.dimensions.context;editor.reload()
        feature_visibility.end(self);task_selection.completed(self)
        if not self.finish_drawing:self.origin_visibility.apply()
    def discard_pending(self):pass
    def close(self):
        self.shared.close();super().reject()
        if hasattr(self,'drawing_transaction'):QtCore.QTimer.singleShot(0,lambda:self.enter_drawing(self.drawing_transaction))
    def apply(self):return self.shared.controller.apply()
    def accept(self):
        self.finish_drawing=isinstance(self,sketch_task.SketchPlacementTask) and self.feature is None and bool(self.refs)
        result=self.shared.controller.done()
        if not result:self.finish_drawing=False
        return result
    def reject(self):return self.shared.controller.cancel() if self.shared_ready else super().reject()
    def getStandardButtons(self):return 0


class PlanePanel(PlacementPanel, plane_task.PlaneTask):
    """Map each model pick to a typed slot, independent of selection order."""
    guided_methods = True
    preview_layers = PlaneLayers

    def set_previous_visible(self, shown):
        # The feature edit session restores visibility for Save, Cancel and Done.
        # The feature itself is excluded from its saved History input scene.
        if self.feature is not None:
            feature_visibility.toggle(self.definition, [(self.feature,)], shown)

    def setup_method(self):
        from .quantity_fields import restore
        self.previous_position = None
        if self.feature is not None:
            box = QtWidgets.QCheckBox('Show previous position')
            box.setObjectName('PlanePreviousPosition')
            row = self.preview.body
            row.insertWidget(row.indexOf(self.visible)+1, box)
            box.toggled.connect(self.set_previous_visible)
            self.previous_position = box
        self.method_box = QtWidgets.QComboBox()
        self.method_box.setObjectName('PlaneMethod')
        self.method_box.setAccessibleName('Plane method')
        self.method_box.setMaxVisibleItems(len(planes.METHODS))
        for key, (title, _) in planes.METHODS.items():
            self.method_box.addItem(title, key)
        method = getattr(self.feature, 'PlaneMethod', None)
        if not method and self.refs:
            method = planes.method_for(self.definition, self.refs, self.normal_to_line)
            if not self.feature and method == 'Offset':
                method = 'ParallelPoint'
        if method:
            self.method_box.setCurrentIndex(self.method_box.findData(method))
        self.plane.header.setText('References')
        group = Section('Method')
        group.body.addWidget(self.method_box)
        body = self.plane.parentWidget().layout()
        body.insertWidget(body.indexOf(self.plane), group)
        self.method_group = group
        self.help = plane_task.label('')
        self.plane.body.insertWidget(0, self.help)
        self.fields = []
        for index in range(3):
            placeholder = QtWidgets.QLineEdit()
            self.plane.body.insertWidget(index + 1, placeholder)
            picker = self.shared.picker('ref' + str(index), placeholder, 'Reference',
                                        multiple=False, describe=self.title, reference_key=reference_key)
            picker.field.setObjectName('PlaneReference' + str(index))
            # Keep each single-reference field and Clear button on one row.
            row = picker.layout().itemAt(2).layout()
            row.insertWidget(0, picker.field, 1)
            self.fields.append(picker)
        self.plane.body.insertWidget(2, self.quick_planes)
        self.angle = plane_task.number(self.angle_box.layout(), 'Angle', 45, ' deg')
        if self.method == 'Angle' and hasattr(self.feature, 'PlaneAngle'):
            self.angle.setValue(self.feature.PlaneAngle.Value)
            restore(self.feature, {'PlaneAngle': self.angle})
        self.shared.dimension('PlaneAngle', self.angle, 'plane')
        self.offset.setObjectName('PlaneDistance')
        self.angle.setObjectName('PlaneAngle')
        # Preserve previously supported offsets on older multi-input constructions.
        self.legacy_offset = bool(self.feature and self.feature.Offset.Value and
                                  self.method != 'Offset')
        self.configure_method()
        self.method_box.currentIndexChanged.connect(self.change_method)

    @property
    def method(self):
        return self.method_box.currentData()

    def configure_method(self, *, changing=False):
        self.roles = planes.METHODS[self.method][1].split()
        titles = {
            'ParallelPoint': ['Reference plane', 'Through point'],
            'Offset': ['Reference plane'],
            'ThreePoints': ['Point 1', 'Point 2', 'Point 3'],
            'TwoLines': ['Line 1', 'Line 2'],
            'ThroughLine': ['Line in plane', 'Through point'],
            'NormalLine': ['Normal direction', 'Through point'],
            'Midplane': ['Plane 1', 'Plane 2'],
            'Angle': ['Reference plane', 'Rotation axis'],
            'NormalCurve': ['Curve', 'Point on curve'],
        }[self.method]
        self.help.setText({
            'ParallelPoint': 'Pick the plane and point in either order.',
            'Offset': 'Pick a plane or flat face, then set the gap.',
            'ThreePoints': 'Pick three points that are not in a line.',
            'TwoLines': 'Use intersecting or distinct parallel lines.',
            'ThroughLine': 'Pick a line and a point off the line.',
            'NormalLine': 'The line sets the plane normal.',
            'Midplane': 'Pick two distinct parallel planes.',
            'Angle': 'Pick a rotation axis in the reference plane.',
            'NormalCurve': 'The curve tangent sets the plane normal.',
        }[self.method])
        hints = {'plane': 'Pick a plane or flat face', 'point': 'Pick a point or vertex',
                 'curve': 'Pick a curve or curved edge', 'line': 'Pick a line or straight edge'}
        self.slots_by_role = [None] * len(self.roles)
        self.active_slot = None
        for index, picker in enumerate(self.fields):
            picker.setVisible(index < len(self.roles))
            if index < len(self.roles):
                picker.layout().itemAt(0).widget().setText(titles[index])
                picker.field.setAccessibleName(titles[index])
                picker.field.setPlaceholderText(hints[self.roles[index]])
        self.quick_planes.setVisible('plane' in self.roles)
        self.distance_box.setVisible('Offset' in self.active_dimension_keys())
        self.angle_box.setVisible(self.method == 'Angle')
        self.normal_to_line = self.method == 'NormalLine'
        self.pick_target = 'plane'
        # A saved definition must load intact. Once the user switches methods,
        # the old inputs are candidates for the new slots, just like preselection.
        for ref in self.refs:
            try:
                self.put_reference(ref)
            except ValueError:
                if self.feature is not None and not changing:
                    raise
        self.refs = [ref for ref in self.slots_by_role if ref]

    def change_method(self):
        self.legacy_offset = False
        self.configure_method(changing=True)
        self.refresh_fields()
        self.render()

    def put_reference(self, ref):
        kind = planes.describe(self.definition, ref, allow_curve=True)[0]
        if kind not in self.roles:
            raise ValueError(self.help.text())
        if ref in self.slots_by_role:
            return
        indices = [i for i, role in enumerate(self.roles) if role == kind]
        # Explicit field focus disambiguates repeated types such as Plane 2.
        # Different types still route automatically in either pick order.
        if self.active_slot in indices:
            index = self.active_slot
        else:
            index = next((i for i in indices if self.slots_by_role[i] is None), None)
        if index is None:
            if len(indices) > 1:
                raise ValueError('Clear a reference before picking a replacement.')
            index = indices[0]
        self.slots_by_role[index] = ref
        self.active_slot = None

    def sync_refs(self):
        self.refs = [ref for ref in self.slots_by_role if ref]
        self.refresh_fields()
        self.render()

    def choose(self, name):
        role = name.replace(' ', '_')
        obj = next(o for o in self.definition.Origin.OriginFeatures if o.Role == role)
        try:
            self.put_reference((obj, ''))
            self.pick_target = 'plane'
            self.sync_refs()
        except ValueError as error:
            self.shared.errors.present((Issue(str(error), 'plane'),))

    def activate_picker(self, key):
        self.active_slot = int(key[-1]) if key.startswith('ref') else None
        self.pick_target = 'plane' if self.active_slot is not None else key

    def picker_changed(self, key):
        if not key.startswith('ref'):
            return super().picker_changed(key)
        self.active_slot = int(key[-1])
        self.slots_by_role[self.active_slot] = None
        self.pick_target = 'plane'
        self.sync_refs()

    def refresh_fields(self):
        super().refresh_fields()
        if not self.shared_ready:
            return
        for picker, ref in zip(self.fields, self.slots_by_role):
            picker.collector.replace([ref] if ref else [])
            picker.refresh()
            picker.clear_button.setVisible(bool(ref))
            picker.field.setStyleSheet('' if ref or self.pick_target != 'plane' else
                                       'QLineEdit { border: 1px solid #50a8fa; }')
        if self.method in ('ParallelPoint', 'NormalCurve', 'NormalLine') and not self.origin_refs:
            self.origin_hint.setText('Using the defining point as the origin.')

    def active_dimension_keys(self):
        if self.method == 'Angle':
            return {'PlaneAngle'}
        return {'Offset'} if self.method == 'Offset' or self.legacy_offset else set()

    def placement(self):
        if 'Offset' not in self.active_dimension_keys():
            self.committed_offset = 0
        return super().placement()

    def save_plane(self, axis, flipped):
        fields = {'Offset': self.offset, 'PlaneAngle': self.angle}
        return planes.save(self.doc, self.refs, self.committed_offset, self.origin_refs,
                           self.axis_refs, axis, flipped, self.feature,
                           reversed_axis=self.reverse_axis.isChecked(), normal_to_line=self.normal_to_line,
                           quantity_units=units({k: fields[k] for k in self.active_dimension_keys()}),
                           result_name=self.names.value(), method=self.method, angle=self.angle.value(),
                           transaction=self.destination.session.stage if hasattr(self, 'destination') else document.transaction)

    def reset_after_apply(self):
        if self.previous_position is not None:
            self.previous_position.hide()
        self.slots_by_role = [None] * len(self.roles)
        self.active_slot = None
        self.pick_target = 'plane'
        super().reset_after_apply()

    def plane_options(self):
        return dict(method=self.method, angle=self.angle.value())

class SketchPlacementPanel(PlacementPanel,sketch_task.SketchPlacementTask):pass

