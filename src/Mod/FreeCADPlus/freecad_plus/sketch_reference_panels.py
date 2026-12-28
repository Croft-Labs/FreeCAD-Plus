# SPDX-License-Identifier: LGPL-2.1-or-later
"""Shared embedded collectors; native external-geometry saves remain unchanged."""
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore,QtWidgets
from . import projections,intersections,derived_geometry,planes,editing,task_selection,extrusion
from .projection_task import ProjectionTask
from .intersection_task import IntersectionTask
from .selection_list import reference_key
from .task_panel import GeometryPreview,Operation,Issue,ValidationFailure
from .task_panel.controls import Section
from .task_panel.session import PanelUI,register_sketch_workflow


class ReferencePanel:
    def __init__(self,*args,**kwargs):
        self.shared_ready=False;self.document_closing=False;self.valid=False;self.epoch=0
        super().__init__(*args,**kwargs)
        self.owner=derived_geometry.owner(self.sketch);self.source_doc=self.sketch.Document;self.scene=self.view.getSceneGraph()
        self.doc=Gui.activeDocument().Document;self.world=self.frame()
        if isinstance(self,IntersectionTask):
            # Retire its drawing, but let the native host close/delete its timer
            # exactly once. Closing it here leaves reject() with a deleted timer.
            self.preview.clear();self.preview.timer.stop();self.visible.hide()
        root=self.form.layout();section=Section('Sources')
        for button in (self.done,self.apply_button,self.cancel,self.remove,self.clear):button.clicked.disconnect();button.hide()
        while root.count():
            item=root.takeAt(0)
            if item.widget():section.body.addWidget(item.widget())
            elif item.layout():item.layout().setParent(None);section.body.addLayout(item.layout())
        root.addWidget(section)
        self.shared=PanelUI(self,self.form,{'Sources':section})
        self.shared.resources.add(register_sketch_workflow(self.form))
        picker=self.shared.picker('sources',self.sources,'Selected sources',describe=lambda r:r[0].Label+('.'+Part.splitSubname(r[1])[2] if r[1] else ''),reference_key=reference_key)
        self.sources=picker.field;self.sources.setMinimumHeight(100)
        self.visible=self.shared.visible;self.automatic=self.shared.automatic;self.display=self.shared.display
        self.done=self.shared.completion.done;self.apply_button=self.shared.completion.apply;self.cancel=self.shared.completion.cancel
        self.scheduler=self.shared.scheduler;self.backend=self.shared.backend;self.preview_controller=self.shared.preview
        self.shared_ready=True;self.fields()
        task_selection.begin(self,highlight=False)
    def frame(self):
        owner,path=editing.context_path(self.doc,allow_native=True)
        if owner!=self.owner:raise ValueError('The active component changed; reopen this task')
        return editing.world_placement(self.doc,path)
    def check(self):
        gui=Gui.activeDocument();edit=gui.getInEdit() if gui else None
        if self.closed or edit is None or edit.Object!=self.sketch or gui.activeView()!=self.view:raise ValueError('Return to the sketch where this tool was opened.')
        self.frame()
    def activate_picker(self,key):pass
    def picker_changed(self,key):self.refs=list(self.shared.pickers[key].collector.references);self.fields()
    def fields(self):
        if not self.shared_ready:return super().fields()
        self.shared.pickers['sources'].collector.replace(self.refs);self.shared.pickers['sources'].refresh();self.shared.schedule()
        if isinstance(self,ProjectionTask):
            for i in range(self.sources.count()):self.sources.item(i).setIcon(Gui.getIcon('Sketcher_Projection'))
    def refresh(self,*args):
        if self.shared_ready:self.shared.schedule()
    def remove_rows(self):self.shared.pickers['sources'].remove_selected()
    def clear_rows(self):self.shared.pickers['sources'].clear()
    def input_shape(self,ref):return planes.shape(self.owner,ref)
    def draw_guides(self,node):pass
    def create_handles(self):return ()
    def evaluate_preview(self):
        if not self.refs:raise ValueError('Select source geometry.')
        if isinstance(self,IntersectionTask):shapes=intersections.section(self.owner,self.sketch,self.refs)
        else:
            # Evaluate projection through the same native addExternal implementation
            # on isolated copies. No speculative geometry is added to the edited sketch.
            frame=self.owner.getGlobalPlacement().inverse().multiply(self.sketch.getGlobalPlacement())
            shapes=[]
            with extrusion.kernel_document() as scratch:
                target=scratch.addObject('Sketcher::SketchObject','ProjectionPreview');target.Placement=frame
                target.ArcFitTolerance=self.sketch.ArcFitTolerance
                for ref in self.refs:
                    obj,sub=projections.canonical(self.sketch,ref)
                    shape=planes.shape(self.owner,(obj,sub))
                    source=scratch.addObject('Part::Feature','Source');source.Shape=shape
                    element='Face1' if shape.ShapeType=='Face' else 'Edge1' if shape.ShapeType=='Edge' else 'Vertex1' if shape.ShapeType=='Vertex' else ''
                    target.addExternal(source.Name,element,self.defining,False)
                scratch.recompute()
                for index,tag,ref in target.externalGeometryInfo():
                    shape=target.ExternalGeo[-index-1].toShape();shape.Placement=frame.multiply(shape.Placement);shapes.append(shape)
        result=Part.makeCompound(shapes)
        return GeometryPreview(result=result,overlay=result)
    def render(self,*,automatic=None,force=False):
        if not self.shared_ready or self.closed or self.shared.controller.busy:return
        try:
            self.check();self.world=self.frame()
            key=(tuple(reference_key(r) for r in self.refs),str(self.sketch.getGlobalPlacement()),str(self.world),self.epoch)
            self.shared.preview.update(key=key,evaluate=self.evaluate_preview,inputs=self.refs,mode=self.shared.mode(),operation=Operation.NEW,
                automatic=self.automatic.isChecked() if automatic is None else automatic,refresh=force)
            self.valid=bool(self.shared.preview.geometry and self.shared.preview.geometry.result)
            error=self.shared.preview.error
            self.shared.errors.present((Issue(str(error),'Sources'),) if self.refs and error else ())
            if not error or not self.refs:self.status.setText(str(len(self.refs))+' linked sources selected.' if self.refs else 'Select source geometry.');self.status.show()
            self.action_state()
        except Exception as error:self.valid=False;self.shared.errors.present((Issue(str(error),'Sources'),));self.action_state()
    def addSelection(self,*args):
        super().addSelection(*args)
        if self.shared_ready and self.status.error:self.shared.errors.present((Issue(self.status.text(),'Sources'),))
    def slotChangedObject(self,obj,prop):
        if self.shared_ready and not self.closed and obj.Document==self.owner.Document and prop in ('Shape','Placement','Geometry','Constraints'):
            self.epoch+=1;self.shared.schedule()
    def slotDeletedObject(self,obj):
        if self.closed or obj.Document!=self.owner.Document:return
        if obj==self.sketch:self.reject();return
        self.refs=[ref for ref in self.refs if ref[0]!=obj];self.fields()
    def has_pending(self):return bool(self.refs)
    def action_state(self):
        if not self.shared_ready or self.closed:return
        valid=bool(self.refs)
        if self.visible.isChecked() and self.automatic.isChecked():valid=valid and self.valid
        self.shared.completion.set_state(valid=valid,pending=self.has_pending(),busy=self.shared.controller.busy)
    def flush(self):self.shared.flush()
    def validate(self):
        try:self.evaluate_preview();return ()
        except Exception as error:return (Issue(str(error),'Sources'),)
    def commit(self):
        self.busy=True
        try:
            if isinstance(self,ProjectionTask):
                self.result=projections.save(self.sketch,self.refs,self.group,self.defining)
                # Apply and Done rebuild the task layout and the native Elements list.
                group=projections.PREFIX+self.result
                QtCore.QTimer.singleShot(0,lambda: reveal_projection(group))
            else:intersections.apply(self.owner,self.sketch,self.refs)
            return True
        except Exception as error:raise ValidationFailure(Issue(str(error),'Sources')) from error
        finally:self.busy=False
    def reset_after_apply(self):
        if isinstance(self,ProjectionTask):self.group=None
        self.refs=[];self.shared.preview.invalidate();self.shared.backend.clear_geometry();self.shared.backend.show_inputs([])
        task_selection.completed(self);self.fields()
    def discard_pending(self):pass
    def close(self):self.shared.close();super().reject(reset_handler=getattr(self,'reset_handler',True))
    def apply(self):return self.shared.controller.apply()
    def accept(self):return self.shared.controller.done()
    def reject(self,*args,reset_handler=True):
        self.reset_handler=reset_handler
        return self.shared.controller.cancel() if self.shared_ready else super().reject(reset_handler=reset_handler)
    def slotDeletedDocument(self,doc):
        if not self.closed and doc in (self.doc,self.source_doc):self.document_closing=True;self.reject()


def reveal_projection(group):
    dock=Gui.getMainWindow().findChild(QtWidgets.QDockWidget,'Tasks')
    elements=dock.findChild(QtWidgets.QListWidget,'listWidgetElements') if dock else None
    if elements is None:
        return
    for index in range(elements.count()):
        row=elements.item(index)
        if row.data(QtCore.Qt.UserRole+1)==group and not row.isHidden():
            elements.scrollToItem(row)
            return


class ProjectionPanel(ReferencePanel,ProjectionTask):pass
class IntersectionPanel(ReferencePanel,IntersectionTask):pass

