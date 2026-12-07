# SPDX-License-Identifier: LGPL-2.1-or-later
"""Shared presentation adapters for the existing plane/placement solvers."""
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore,QtWidgets
from pivy import coin
from . import plane_task,sketch_task,planes,sketch_placement,editing,task_selection,feature_visibility,result_names
from .quantity_fields import units
from .selection_list import reference_key
from .task_panel import GeometryPreview,Operation,Issue,ValidationFailure
from .task_panel.controls import Section
from .task_panel.session import PanelUI,replace_widget
from .task_panel.native_preview import LinearHandle


class PlacementPanel:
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
        self.shared=PanelUI(self,self.form,sections,preview=self.preview)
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
        self.names.changed.connect(self.action_state)
        if not getattr(self,'origin_visibility',None):
            from .sketch_visibility import Planes
            self.origin_visibility=Planes(self.definition)
        self.shared_ready=True;self.refresh_fields();self.render()
        task_selection.begin(self,highlight=False)

    def activate_picker(self,key):self.pick_target=key
    def picker_changed(self,key):
        setattr(self,{'plane':'refs','origin':'origin_refs','axis':'axis_refs'}[key],list(self.shared.pickers[key].collector.references))
        if key=='plane':self.normal_to_line=True
        self.refresh_fields();self.update()
    def refresh_fields(self):
        if not self.shared_ready:return super().refresh_fields()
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
        if not self.shared_ready or self.closed or self.shared.controller.busy:return
        try:
            self.check();self.world=editing.world_placement(self.doc,self.path)
            refs=self.refs+self.origin_refs+self.axis_refs
            key=(tuple(reference_key(r) for r in refs),len(self.refs),len(self.origin_refs),self.offset.value(),self.x_choice.isChecked(),self.flip.isChecked(),self.reverse_axis.isChecked(),self.normal_to_line,self.epoch,str(self.world))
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
        # Preserve the existing local-frame orange axes and origin marker.
        frame=self.world.multiply(self.preview_placement);origin=frame.Base;local_color=(1.,.38,0.)
        for title,vector in (('X',App.Vector(1,0,0)),('Y',App.Vector(0,1,0)),('Z',App.Vector(0,0,1))):
            axis=frame.Rotation.multVec(vector);part=coin.SoSeparator()
            depth=coin.SoDepthBuffer();depth.test=False;depth.write=False;part.addChild(depth)
            style=coin.SoDrawStyle();style.lineWidth=5;part.addChild(style)
            ink=coin.SoMaterial();ink.diffuseColor=local_color;part.addChild(ink)
            coords=coin.SoCoordinate3();coords.point.setValues(0,2,[tuple(origin),tuple(origin+axis*12.6)]);part.addChild(coords)
            line=coin.SoLineSet();line.numVertices=2;part.addChild(line)
            shift=coin.SoTranslation();shift.translation=tuple(origin+axis*14);part.addChild(shift)
            font=coin.SoFont();font.name='Arial:Bold';font.size=20;part.addChild(font)
            caption=coin.SoText2();caption.string=title;part.addChild(caption);node.addChild(part)
        dot=coin.SoSeparator();depth=coin.SoDepthBuffer();depth.test=False;depth.write=False;dot.addChild(depth)
        ink=coin.SoMaterial();ink.diffuseColor=local_color;dot.addChild(ink)
        shift=coin.SoTranslation();shift.translation=tuple(origin);dot.addChild(shift)
        sphere=coin.SoSphere();sphere.radius=.45;dot.addChild(sphere);node.addChild(dot)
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
        if not self.shared.editable(self.offset):return ()
        frame=self.world.multiply(self.preview_placement);direction=frame.Rotation.multVec(App.Vector(0,0,-1 if self.flip.isChecked() else 1))
        return (LinearHandle(self,read=self.offset.value,write=lambda value:self.shared.drag(self.offset,value),editable=lambda:self.shared.editable(self.offset),position=lambda:(frame.Base,direction)),)
    def has_pending(self):return bool(self.refs or self.feature) or not self.after_apply
    def action_state(self):
        if not self.shared_ready or self.closed:return
        valid=bool(self.refs) and not self.shared.issues() and bool(self.names.field.text().strip())
        if self.visible.isChecked() and self.automatic.isChecked():valid=valid and self.valid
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
                    token=App.setActiveTransaction('Create a new sketch')
                    try:
                        self.result=self.definition.newObject('Sketcher::SketchObject','Sketch001');result_names.assign(self.result,self.names.value())
                        sketch_placement.configure(self.result,*args,offset=self.committed_offset,normal_to_line=self.normal_to_line,quantity_units=units({'SketchPlaneOffset':self.offset}))
                        self.source_doc.recompute()
                        if 'Invalid' in self.result.State:raise ValueError('The sketch could not be recomputed')
                        self.drawing_transaction=token;self._continue_history=True
                    except Exception:App.closeActiveTransaction(True,token);raise
                else:self.result=sketch_placement.save(self.doc,*args,feature=self.feature,offset=self.committed_offset,normal_to_line=self.normal_to_line,result_name=self.names.value(),quantity_units=units({'SketchPlaneOffset':self.offset}))
            else:self.result=planes.save(self.doc,self.refs,self.committed_offset,self.origin_refs,self.axis_refs,args[3],args[4],self.feature,reversed_axis=self.reverse_axis.isChecked(),normal_to_line=self.normal_to_line,quantity_units=units({'Offset':self.offset}),result_name=self.names.value())
            return True
        except Exception as error:
            self.origin_visibility.apply();raise ValidationFailure(Issue(str(error),'plane')) from error
    def reset_after_apply(self):
        self.feature=None;self.refs=[];self.origin_refs=[];self.axis_refs=[];self.after_apply=True
        self.names.reset();self.refresh_fields();self.shared.preview.invalidate();self.shared.backend.clear_geometry();self.shared.backend.show_inputs([]);self.shared.clear_handles()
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


class PlanePanel(PlacementPanel,plane_task.PlaneTask):pass
class SketchPlacementPanel(PlacementPanel,sketch_task.SketchPlacementTask):pass

