# SPDX-License-Identifier: LGPL-2.1-or-later
"""Shared panel adapter for the native sketch pattern handler and saved recipes."""
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore,QtWidgets
from . import sketch_pattern as pattern,sketch_pattern_linked as linked,sketch_pattern_edit as recipes,task_selection,editing
from .sketch_pattern_task import PatternTask,PatternControls
from .task_panel import GeometryPreview,Operation,Issue,ValidationFailure
from .task_panel.controls import Section
from .task_panel.lifecycle import InputRequired
from .task_panel.session import PanelUI,sectionize
from .task_panel.native_preview import LinearHandle,AngularHandle


class PatternPanel(PatternTask):
    def __init__(self,*args,**kwargs):
        self.shared_ready=False;self.document_closing=False;self.valid=False;self.epoch=0
        super().__init__(*args,**kwargs)
        self.form=self;self.doc=Gui.activeDocument().Document;self.source_doc=self.sketch.Document;self.view=Gui.activeDocument().activeView();self.scene=self.view.getSceneGraph()
        self.owner=self.sketch.getParentGeoFeatureGroup() or self.sketch
        self.world=self.frame();self.sections={}
        for name in ('d1','d2','angular','radial'):
            self.sections[name]=sectionize(self,getattr(self,name));self.sections[name].body.setContentsMargins(0,0,0,0)
        general=Section('Geometry');root=self.layout()
        # Move the existing top controls, keeping native options and identities.
        while root.count() and root.itemAt(0).widget() not in self.sections.values():
            item=root.takeAt(0)
            if item.widget():general.body.addWidget(item.widget())
            elif item.layout():item.layout().setParent(None);general.body.addLayout(item.layout())
        root.insertWidget(0,general);self.sections['Geometry']=general
        for button in (self.done,self.apply,self.cancel,self.remove,self.clear):button.clicked.disconnect();button.hide()
        self.shared=PanelUI(self,self,self.sections)
        self.done=self.shared.completion.done;self.apply=self.shared.completion.apply;self.cancel=self.shared.completion.cancel
        self.scheduler=self.shared.scheduler;self.backend=self.shared.backend;self.preview_controller=self.shared.preview
        self.visible=self.shared.visible;self.automatic=self.shared.automatic;self.display=self.shared.display
        self.items.removeEventFilter(self);self.items.viewport().removeEventFilter(self)
        old_ids=self.geometry_ids()
        picker=self.shared.picker('geometry',self.items,'Selected geometry',describe=lambda i:'Edge'+str(i+1));self.items=picker.field;self.items.setFixedHeight(65)
        picker.collector.replace(old_ids);picker.refresh()
        self.items.installEventFilter(self);self.items.viewport().installEventFilter(self)
        old_references=dict(self.references);self.references={};self.ref_keys={}
        for old,ref in old_references.items():
            key='ref'+str(len(self.ref_keys))
            picker=self.shared.picker(key,old,old.placeholderText(),multiple=False,describe=self.describe_ref)
            for container in (self,self.d1,self.d2,self.radial):
                for attr in ('center','reference','start','end'):
                    if getattr(container,attr,None) is old:setattr(container,attr,picker.field)
            self.references[picker.field]=ref;self.ref_keys[picker.field]=key
            picker.collector.replace([ref] if ref is not None else []);picker.refresh()
            picker.field.installEventFilter(self)
            picker.field.textChanged.connect(lambda text,f=picker.field:self.reference_text_changed(f,text))
        for name in ('d1','d2','angular','radial'):
            extent=getattr(self,name)
            for suffix in ('','2'):
                editor=self.shared.dimension(name+'.value'+suffix,getattr(extent,'value'+suffix),name)
                # The formula stack owns its backing spin box's visibility.
                editor.field.setVisible(editor.stack.currentWidget()==editor.field)
                editor.validityChanged.connect(self.formula_validity)
        self.activate_pick(self.items);self.shared_ready=True
        App.addDocumentObserver(self);self.shared.resources.add(lambda:App.removeDocumentObserver(self))
        self.sync();self.render()

    def frame(self):
        if not any(getattr(obj,'PlusFormat',None) for obj in self.doc.RootObjects):return self.sketch.getGlobalPlacement()
        owner,path=editing.context_path(self.doc,allow_native=True)
        if owner is None:return self.sketch.getGlobalPlacement()
        return editing.world_placement(self.doc,path).multiply(owner.getGlobalPlacement().inverse()).multiply(self.sketch.getGlobalPlacement())
    def check(self):
        gui=Gui.activeDocument();edit=gui.getInEdit() if gui else None
        if self.closed or edit is None or edit.Object!=self.sketch or gui.activeView()!=self.view:raise ValueError('Return to the sketch where this pattern was opened.')
    @staticmethod
    def describe_ref(ref):
        geo,pos=ref
        label=('Origin' if pos else 'X axis') if geo==-1 else 'Y axis' if geo==-2 else 'External '+str(-geo-2) if geo<0 else 'Edge'+str(geo+1)
        return label+(' · '+('center' if pos==3 else 'point '+str(pos)) if geo>=0 and pos else '')
    def activate_picker(self,key):
        self.activate_pick(self.items if key=='geometry' else next(field for field,value in self.ref_keys.items() if value==key))
    def eventFilter(self,obj,event):
        if not self.shared_ready:return super().eventFilter(obj,event)
        if event.type() in (QtCore.QEvent.ShortcutOverride,QtCore.QEvent.KeyPress,QtCore.QEvent.KeyRelease) and event.key()==QtCore.Qt.Key_Escape:
            if event.type()==QtCore.QEvent.KeyPress:self.shared.controller.cancel()
            event.accept();return True
        return False
    def reference_text_changed(self,field,text):
        if not text:
            self.references[field]=None
            self.shared.pickers[self.ref_keys[field]].collector.clear()
        self.sync()
    def picker_changed(self,key):
        if key!='geometry':
            field=next(field for field,value in self.ref_keys.items() if value==key);refs=self.shared.pickers[key].collector.references
            self.references[field]=refs[0] if refs else None
        self.sync()
    def add_geometry(self,name,shift=False):
        if not self.shared_ready:return super().add_geometry(name,shift)
        self.shared.pickers['geometry'].accept_pick(int(name[4:])-1,remove=shift)
    def remove_rows(self):self.shared.pickers['geometry'].remove_selected() if self.shared_ready else super().remove_rows()
    def clear_geometry(self):self.shared.pickers['geometry'].clear() if self.shared_ready else super().clear_geometry()
    def pick(self,geo,pos,remove=False):
        if not self.shared_ready:return super().pick(geo,pos,remove)
        if self.closed or geo==pattern.UNDEFINED:return
        if self.active_pick is self.items:
            if 0<=geo<self.sketch.GeometryCount:self.shared.pickers['geometry'].accept_pick(geo,remove=remove)
            return
        field=self.active_pick
        if field not in self.references or not field.isVisible():return
        try:
            ref=(geo,pos)
            if field in (self.d1.reference,self.d2.reference):pattern.direction(self.sketch,{'reference':ref})
            else:_,ref=pattern.point_reference(self.sketch,ref)
            self.shared.pickers[self.ref_keys[field]].accept_pick(ref,remove=remove)
        except Exception as error:self.shared.errors.present((Issue(str(error),self.reference_section(field)),))
    def reference_section(self,field):
        for name in ('d1','d2','radial'):
            extent=getattr(self,name)
            if field in [getattr(extent,key,None) for key in ('reference','start','end')]:return name
        return 'Geometry'
    def active_dimension_keys(self):
        return {name+'.value'+suffix for name in ('d1','d2','angular','radial') if getattr(self,name) in self.active_extents()
                for suffix in (('','2') if getattr(self,name).extent.currentIndex()==1 else ('',))}
    def sync(self,*args):
        if not self.shared_ready:return super().sync(*args)
        if not self.ready or self.closed:return
        PatternControls.sync(self)
        self.legacy_ready=self.apply.isEnabled() and not self.edit_error
        for name in ('d1','d2','angular','radial'):
            extent=getattr(self,name);self.sections[name].setVisible(extent in self.active_extents());extent.hide()
            for suffix in ('','2'):self.shared.editors[getattr(extent,'value'+suffix)].setVisible(not suffix or extent.extent.currentIndex()==1)
            if extent.kind=='linear':extent.picks.setFixedHeight(extent.picks.currentWidget().sizeHint().height())
        self.shared.schedule();self.action_state()
    def input_shape(self,ref):
        if isinstance(ref,int):return pattern.geometry(self.sketch,ref).toShape()
        geo,pos=ref
        if pos:return Part.Vertex(self.sketch.getPoint(geo,pos))
        if geo==-1:return Part.makeLine(App.Vector(-30,0,0),App.Vector(30,0,0))
        if geo==-2:return Part.makeLine(App.Vector(0,-30,0),App.Vector(0,30,0))
        return pattern.geometry(self.sketch,geo).toShape()
    def input_references(self):return self.geometry_ids()+[ref for field,ref in self.references.items() if ref is not None and field.isVisible()]
    def evaluate_preview(self):
        if self.edit_error:raise ValueError(self.edit_error)
        if not self.items.count():raise InputRequired('Select the geometry to pattern.')
        options=self.preview_options()
        if options is None:raise InputRequired('Choose the direction and center references.')
        self._helper_preview=[]
        self._preview=pattern.preview(self.sketch,self.geometry_ids(),options,not self.linked and self.lock.isChecked(),self._helper_preview)
        result=Part.makeCompound([g.toShape() for g in self._preview])
        # Preserve the existing partial-direction preview, but never validate it as final.
        complete=all(extent.valid() for extent in self.active_extents())
        return GeometryPreview(result=result if complete else None,overlay=result,error=None if complete else InputRequired('Complete the remaining direction to preview and apply the full pattern.'))
    def formula_validity(self,*args):
        # A focus change can re-announce a valid formula while the user
        # picks a reference. Do not clear the pick error with a stale redraw.
        if not self.shared_ready or self.closed:return
        invalid=bool(self.shared.issues())
        if invalid!=getattr(self,'_invalid_input',False):
            self._invalid_input=invalid
            self.shared.schedule()

    def discard_preview(self):
        self.valid=False
        self._preview=[]
        self._helper_preview=[]
        self.clear_helpers()
        self.shared.preview.invalidate()
        self.shared.backend.clear_geometry()

    def render(self,*,automatic=None,force=False):
        if not self.shared_ready or self.closed or self.shared.controller.busy:return
        try:
            self.check();self.world=self.frame()
            invalid=self.shared.issues()
            if invalid:
                self.discard_preview()
                self.shared.errors.present(invalid)
                self.action_state()
                return
            self.shared.preview.update(key=(tuple(self.geometry_ids()),repr(self.options()),self.linked,self.lock.isChecked(),self.epoch,str(self.world)),
                evaluate=self.evaluate_preview,inputs=self.input_references(),mode=self.shared.mode(),operation=Operation.TRANSFORM,
                automatic=self.automatic.isChecked() if automatic is None else automatic,refresh=force)
            self.valid=bool(self.shared.preview.geometry and self.shared.preview.geometry.result)
            issues=list(self.shared.issues());error=self.shared.preview.error
            if self.items.count() and error:
                issues.append(Issue(str(error), 'Geometry', pending=isinstance(error, InputRequired)))
            self.shared.errors.present(issues)
            if not issues:self.status.setText('Ready to create the pattern.' if self.valid else 'Choose geometry and pattern references.');self.status.show()
            if self.visible.isChecked() and self.shared.preview.geometry:self.update_helpers()
            else:self.clear_helpers()
            self.shared.update_handles();self.action_state();self.notify('preview')
        except Exception as error:self.valid=False;self.shared.errors.present((Issue(str(error),'Geometry'),));self.action_state()
    def get_preview(self):return [] if self.shared_ready else super().get_preview()
    def draw_guides(self,node):pass
    def has_pending(self):return bool(self.items.count())
    def action_state(self):
        if not self.shared_ready or self.closed:return
        valid=getattr(self,'legacy_ready',False) and not self.shared.issues()
        if self.visible.isChecked() and self.automatic.isChecked():valid=valid and self.valid
        self.shared.completion.set_state(valid=valid,pending=self.has_pending(),busy=self.shared.controller.busy)
    def flush(self):self.shared.flush()
    def validate(self):
        issues=list(self.shared.issues())
        if self.edit_error:issues.append(Issue(self.edit_error,'Geometry'))
        if not self.items.count():issues.append(Issue('Select the geometry to pattern.','Geometry'))
        for name in ('d1','d2','angular','radial'):
            extent=getattr(self,name)
            if extent in self.active_extents() and not extent.valid():issues.append(Issue('Complete the direction; symmetric patterns require an odd count.',name))
        if not issues:
            try:pattern.transforms(self.sketch,self.options())
            except Exception as error:issues.append(Issue(str(error),'Geometry'))
        return tuple(issues)
    def commit(self):
        try:
            self.updating=True;self.notify('preview')
            if self.linked:linked.save(self.sketch,self.geometry_ids(),self.options(),self.edit_group or None)
            elif self.edit_group:recipes.update(self.sketch,self.edit_group,self.geometry_ids(),self.options(),self.lock.isChecked())
            else:pattern.apply(self.sketch,self.geometry_ids(),self.options(),self.lock.isChecked())
            return True
        except Exception as error:
            import traceback
            App.Console.PrintError('Sketch Pattern Apply failed:\n'+traceback.format_exc())
            self.updating=False;self.notify('preview');raise ValidationFailure(Issue(str(error),'Geometry')) from error
    def reset_after_apply(self):
        self.reset_inputs();self.discard_preview();self.shared.backend.show_inputs([]);self.shared.clear_handles();task_selection.completed(self)
    def reset_inputs(self):
        super().reset_inputs()
        if self.shared_ready:
            self.shared.pickers['geometry'].collector.clear();self.shared.pickers['geometry'].refresh()
            for key in self.ref_keys.values():self.shared.pickers[key].collector.clear();self.shared.pickers[key].refresh()
            self.sync()
    def apply_pattern(self):return self.shared.controller.apply() if self.shared_ready else False
    def finish_pattern(self):return self.shared.controller.done()
    def discard_pending(self):pass
    def close(self):self.shared.close();self.notify('finish')
    def detach(self):
        if self.shared_ready:self.shared.close()
        super().detach()
    def slotChangedObject(self,obj,prop):
        if self.shared_ready and not self.closed and obj==self.sketch and prop in ('Geometry','Constraints','Placement'):
            self.epoch+=1;self.shared.schedule()
    def slotDeletedDocument(self,doc):
        if not self.closed and doc in (self.doc,self.source_doc):self.document_closing=True;self.detach()
    def create_handles(self):
        handles=[];ids=self.geometry_ids()
        if not ids:return handles
        center=pattern.geometry(self.sketch,ids[0]).toShape().BoundBox.Center
        dimensions=[(extent,suffix) for extent in self.active_extents()
                    for suffix in (('','2') if extent.extent.currentIndex()==1 else ('',))]
        for extent,suffix in dimensions:
            field=getattr(extent,'value'+suffix)
            if not self.shared.editable(field):continue
            values=self.extent_options(extent)
            count=getattr(extent,'count'+suffix).value();spacing=getattr(extent,'spacing'+suffix).currentIndex()
            sign=(-1 if extent.reverse.isChecked() else 1)*(-1 if suffix else 1)
            scale=(count-1 if spacing==0 else 1)*sign
            if extent.extent.currentIndex()==2:scale=abs(scale)/2
            if extent.kind=='linear':
                direction=pattern.direction(self.sketch,values)
                if isinstance(direction,tuple):direction=direction[0]
                point=self.world.multVec(center+direction*field.value()*scale);axis=self.world.Rotation.multVec(direction)
                handles.append(LinearHandle(self,read=field.value,write=lambda v,f=field:self.shared.drag(f,v),editable=lambda f=field:self.shared.editable(f),position=lambda p=point,d=axis:(p,d),scale=scale))
            elif extent.kind=='angular':
                origin,_=pattern.point_reference(self.sketch,self.references[self.center]);ray=center-origin
                if ray.Length<1e-7:ray=App.Vector(1,0,0)
                radius=max(10,ray.Length);ray.normalize()
                ray=App.Rotation(App.Vector(0,0,1),field.value()*scale).multVec(ray)
                position=(self.world.multVec(origin),self.world.Rotation.multVec(App.Vector(0,0,1)),self.world.Rotation.multVec(ray))
                handles.append(AngularHandle(self,read=field.value,write=lambda v,f=field:self.shared.drag(f,v),editable=lambda f=field:self.shared.editable(f),position=lambda p=position:p,radius=radius,scale=scale))
            else:
                origin,_=pattern.point_reference(self.sketch,self.references[self.center])
                anchor,_=pattern.point_reference(self.sketch,self.references[extent.reference]);direction=anchor-origin;direction.normalize()
                point=self.world.multVec(anchor+direction*field.value()*scale);axis=self.world.Rotation.multVec(direction)
                handles.append(LinearHandle(self,read=field.value,write=lambda v,f=field:self.shared.drag(f,v),editable=lambda f=field:self.shared.editable(f),position=lambda p=point,d=axis:(p,d),scale=scale))
        return handles
