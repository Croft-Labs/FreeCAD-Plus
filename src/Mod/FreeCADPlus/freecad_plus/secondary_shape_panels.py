# SPDX-License-Identifier: LGPL-2.1-or-later
"""Trim and whole-shape transformation adapters for the shared task contract."""
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore, QtWidgets
from . import axis_picker, planes, transforms, trim_body, document, task_selection
from .trim_task import TrimTask
from .transform_task import TransformTask
from .selection_list import removing, reference_key
from .task_panel import GeometryPreview, Operation
from .task_panel.standalone import StandalonePanel
from .task_panel.native_preview import LinearHandle, AngularHandle


def linear(task,field,point,direction,scale=1.):
    if not task.handle_editable(field):return ()
    position=(task.world.multVec(point),task.world.Rotation.multVec(direction))
    return (LinearHandle(task,read=field.value,write=lambda value:task.drag_dimension(field,value),
        editable=lambda:task.handle_editable(field),position=lambda:position,scale=scale),)


class TrimPanel(StandalonePanel,TrimTask):
    def commit_model(self):
        names=self.names.values()
        self.result=trim_body.save(self.doc,self.target,self.tools(),self.settings(commit=True),self.feature,
                                  result_name=names[0],second_name=names[1] if len(names)>1 else None)
    def reset_model(self):
        self.feature=None;self.target=None;self.refs=[];self.plane_ref=None;self.pick='target'
        self.form.reset()
        self.form.plane.setCurrentIndex(3)
        self.plane_actions.reset()
        self.names.reset();self.sync_names()

    @property
    def links(self):return {'target':self.target} if self.target else {}
    def configure_shared(self):
        form=self.form
        for label in form.findChildren(QtWidgets.QLabel):
            if label.text()=='Target body':label.hide()
        form.target=self.add_picker('target',form.target,multiple=False,title='Target body',removed=(form.clear_target,))
        form.surfaces=self.add_picker('tools',form.surfaces,title='Trimming surfaces',removed=(form.remove,form.clear))
        form.reference=self.add_picker('plane',form.reference,multiple=False,title='Datum plane')
        from .plane_child import attach
        self.plane_actions = attach(self, self.pickers['plane'], 'Trim / Split',
                                    lambda: self.plane_ref, self.use_plane)
        form.plane.hide()
        layout = form.plane_group.layout()
        for source in (form.plane, self.pickers['plane']):
            caption = layout.labelForField(source)
            if caption:
                caption.hide()
        if self.feature is None:
            form.plane.setCurrentIndex(3)
        self.add_dimension('offset',form.offset)
        form.plane.currentIndexChanged.connect(lambda:self.pickers['plane'].setEnabled(form.plane.currentIndex()==3))
        self.pickers['plane'].setEnabled(form.plane.currentIndex()==3)
    def use_plane(self, ref):
        self.plane_ref = ref
        self.form.plane.setCurrentIndex(3)
        self.fields()
        self.schedule()

    def activate_picker(self,key):self.pick=key
    def picker_changed(self,key):
        refs=list(self.pickers[key].collector.references)
        if key=='target':self.target=refs[0] if refs else None
        elif key=='plane':self.plane_ref=refs[0] if refs else None
        else:self.refs=refs
        self.fields()
    def sync_pickers(self):
        for field in self.plane_session.fields:
            field.refresh()
        for key,refs in [('target',[self.target] if self.target else []),('tools',self.refs),('plane',[self.plane_ref] if self.plane_ref else [])]:
            picker=self.pickers[key];picker.collector.replace(refs);picker.refresh()
    def has_inputs(self):return self.target is not None
    def source_references(self):return [self.target] if self.target else []
    def input_references(self):return self.source_references()+self.tools()
    def output_objects(self):return [self.feature,trim_body.second(self.feature)] if self.feature else []
    def extra_key(self):return None
    def preview_operation(self):return Operation.MODIFY if self.form.keep_both.isChecked() else Operation.SUBTRACT
    def evaluate_preview(self):
        self.evaluating=True
        try:
            if not self.target:raise ValueError('Choose a target body')
            keep,waste=trim_body.evaluate(self.owner,self.target,self.tools(),self.settings(),self.feature)
            both=self.form.keep_both.isChecked();other=trim_body.second(self.feature)
            if other and not both:trim_body.removable_body(other)
            self.revisions+=1
            return GeometryPreview(result=Part.makeCompound([keep,waste]) if both else keep,
                                   overlay=Part.makeCompound([keep,waste]) if both else waste)
        finally:self.evaluating=False
    @task_selection.picked
    def addSelection(self,doc,name,sub,*args):
        # Retain the original eligibility rules; a Shift pick only removes that same reference.
        if not self.shared_ready:return super().addSelection(doc,name,sub,*args)
        if self.closed or self.busy:return
        try:
            if self.pick == 'plane' and self.plane_actions.new.isChecked():
                return
            self.check();raw=(App.getDocument(doc).getObject(name),sub)
            if self.pick=='target':
                ref=transforms.source(self.owner,raw,self.feature)
                if not planes.shape(self.owner,ref).Solids:raise ValueError('Choose a solid target')
            else:
                ref=planes.canonical(self.owner,[raw])[0];document.require_predecessors(self.owner,self.feature,[ref])
                if self.pick=='plane':
                    if planes.describe(self.owner,ref)[0]!='plane':raise ValueError('Choose a datum plane')
                else:
                    shape=planes.shape(self.owner,ref)
                    if not shape.Faces or shape.Solids:raise ValueError('Choose a face or sheet')
            key=self.pick;self.pickers[key].accept_pick(ref)
            if key=='target' and not removing():self.pick='tools'
        except Exception as error:
            from .task_panel import Issue
            self.errors.present((Issue(str(error),'Parameters'),))
        finally:Gui.Selection.removeSelection(doc,name,sub)
    def create_handles(self):
        if self.form.mode.currentIndex()==1:
            index=self.form.plane.currentIndex()
            if index==3:_,origin,direction=planes.describe(self.owner,self.plane_ref)
            else:origin=App.Vector();direction=App.Vector(*((0,0,1),(0,1,0),(1,0,0))[index])
        else:
            face=planes.shape(self.owner,self.refs[0]).Faces[0]
            u0,u1,v0,v1=face.ParameterRange;origin=face.valueAt((u0+u1)/2,(v0+v1)/2);direction=face.normalAt((u0+u1)/2,(v0+v1)/2)
        center=planes.shape(self.owner,self.target).BoundBox.Center
        point=center+direction*((origin-center).dot(direction)+self.form.offset.value())
        return linear(self,self.form.offset,point,direction)


class TransformPanel(StandalonePanel,TransformTask):
    def selection_references(self):
        return self.input_references()

    def accepts_vertices(self):
        if not isinstance(self.pick_step, tuple):
            return False
        step, role = self.pick_step
        return (step in self.form.steps and step.reference.currentIndex() == axis_picker.POINT_MODE
                and self.pickers[step, role].isVisible())

    def step_changed(self, index):
        self.pick_step = None
        task_selection.changed(self)

    def geometry_issue(self,error):
        from .task_panel import Issue
        step=next((step for step in self.form.steps if step.reference.currentIndex()==3 and not step.ref),None)
        return Issue(str(error),'Step '+str(id(step)) if step else 'Parameters')
    def commit_model(self):
        settings=self.settings(commit=True)
        shapes=transforms.evaluate(self.owner,self.refs,settings,self.form.merge.isChecked(),self.feature)
        self.update_names(len(shapes))
        self.results=transforms.save(self.doc,self.refs,settings,self.form.merge.isChecked(),self.kind,None,self.feature,
                                    result_labels=self.names.values())
    def reset_model(self):
        self.feature=None;self.refs=[];self.form.reset();self.names.drafts.clear();self.update_names(1)
        for step in self.form.steps:
            step.ref = step.start_ref = step.end_ref = None
            if hasattr(step, 'plane_actions'):
                step.reference.setCurrentIndex(3)
                step.plane_actions.reset()
        self.pick_step=None

    @property
    def links(self):return {}
    def configure_shared(self):
        if hasattr(self.form, 'stack'):
            self.form.stack.currentChanged.connect(self.step_changed)
        self.form.objects=self.add_picker('sources',self.form.objects,title='Selected bodies / sheets',removed=(self.form.remove,self.form.clear))
        self.form.objects.setFixedHeight(100)
        for group in self.form.findChildren(QtWidgets.QGroupBox):
            if group.title() in ('Result','Transformations — applied in order'):self.sectionize(group,group.title())
        self.register_steps()
    def register_steps(self):
        active={field for step in self.form.steps for field in step.length_fields().values()}
        for field in list(self.editors):
            if field not in active:
                key=self.dimension_keys.pop(field);self.dimension_fields.entries.pop(key,None)
                section=self.errors.fields
                for token in [token for token in section if token[1]==key]:
                    self.errors._field_messages.pop(token,None);self.errors.fields.pop(token,None)
                self.editors.pop(field)
        for key in list(self.pickers):
            if isinstance(key, tuple):
                if key[0] not in self.form.steps:
                    if self.pick_step == key:
                        self.pick_step = None
                    self.pickers.pop(key)
                continue
            if key!='sources' and key not in self.form.steps:
                if key is self.pick_step:
                    self.pick_step = None
                if hasattr(key, 'plane_actions'):
                    self.plane_session.fields.remove(key.plane_actions)
                self.pickers.pop(key);section='Step '+str(id(key))
                self.sections.pop(section,None);self.errors.sections.pop(section,None)
        for step in self.form.steps:
            section='Step '+str(id(step));self.sectionize(step,section)
            if step not in self.pickers:
                step.pick=self.add_picker(step,step.pick,multiple=False,title='Plane / axis reference')
                if step.kind == 'Mirror':
                    from .plane_child import attach
                    step.plane_actions = attach(self, self.pickers[step], 'Mirror',
                                                lambda s=step: s.ref,
                                                lambda ref, s=step: self.use_plane(s, ref))
                    step.reference.hide()
                    layout = step.reference.parentWidget().layout()
                    if isinstance(layout, QtWidgets.QFormLayout):
                        for source in (step.reference, self.pickers[step]):
                            caption = layout.labelForField(source)
                            if caption:
                                caption.hide()
                    if not self.feature:
                        step.reference.setCurrentIndex(3)
                else:
                    for role, field, title in zip(('start_ref', 'end_ref'), step.point_fields,
                                                  axis_picker.POINT_TITLES):
                        self.add_picker((step, role), field, multiple=False, title=title)
                    step.reference.currentIndexChanged.connect(lambda i, s=step: self.axis_mode(s))
                    self.axis_mode(step)
            for key,field in step.length_fields().items():self.add_dimension(str(id(step))+'.'+key,field,section)
    def axis_mode(self, step):
        mode = step.reference.currentIndex()
        points = [self.pickers[step, role] for role in ('start_ref', 'end_ref')]
        axis_picker.show_fields(self.pickers[step], points, mode == axis_picker.POINT_MODE, mode == 3)
        form = step.reference.parentWidget()
        form.layout().invalidate()
        form.setMinimumHeight(form.layout().sizeHint().height())
        if self.pick_step is step:
            self.pick_step = None
        elif isinstance(self.pick_step, tuple) and self.pick_step[0] is step:
            self.pick_step = None

    def connect_steps(self,*args):
        super().connect_steps(*args)
        if self.shared_ready:self.register_steps()
    def sync_pickers(self):
        self.register_steps()
        for key,picker in self.pickers.items():
            if isinstance(key, tuple):
                step, role = key
                ref = getattr(step, role)
                refs = [ref] if ref else []
            else:
                refs=self.refs if key=='sources' else ([key.ref] if key.ref else [])
            picker.collector.replace(refs);picker.refresh()
            if key != 'sources' and hasattr(key, 'plane_actions'):
                key.plane_actions.refresh()

    def use_plane(self, step, ref):
        step.ref = ref
        step.reference.setCurrentIndex(3)
        self.fields()
        self.schedule()

    def activate_picker(self,key):self.pick_step=None if key=='sources' else key
    def picker_changed(self,key):
        refs=list(self.pickers[key].collector.references)
        if key=='sources':self.refs=refs
        elif isinstance(key, tuple):
            step, role = key
            setattr(step, role, refs[0] if refs else None)
            if not refs:
                self.pick_step = key
            elif role == 'start_ref' and not step.end_ref:
                self.pick_step = (step, 'end_ref')
            else:
                self.pick_step = None
        else:key.ref=refs[0] if refs else None
        self.fields();self.schedule()
    def has_inputs(self):return bool(self.refs)
    def source_references(self):return self.refs
    def input_references(self):
        refs = list(self.refs)
        for step in self.form.steps:
            if step.reference.currentIndex() == axis_picker.POINT_MODE:
                refs.extend(ref for ref in (step.start_ref, step.end_ref) if ref)
            elif step.reference.currentIndex() == 3 and step.ref:
                refs.append(step.ref)
        return refs
    def output_objects(self):
        return [obj for obj in self.owner.Document.Objects if self.feature and getattr(obj,'TransformGroup',None)==self.feature.TransformGroup]
    def extra_key(self):return self.form.merge.isChecked()
    def preview_operation(self):return Operation.TRANSFORM
    def evaluate_preview(self):
        self.evaluating=True
        try:
            shapes,copies=transforms.evaluate(self.owner,self.refs,self.settings(),self.form.merge.isChecked(),self.feature,with_copies=True)
            self.update_names(len(shapes));self.revisions+=1
            return GeometryPreview(result=Part.makeCompound(shapes),overlay=Part.makeCompound(copies[len(self.refs):]))
        finally:self.evaluating=False
    @task_selection.picked
    def addSelection(self,doc,name,sub,*args):
        if not self.shared_ready:return super().addSelection(doc,name,sub,*args)
        if self.closed or self.busy:return
        try:
            self.check();raw=(App.getDocument(doc).getObject(name),sub);step=self.pick_step
            if isinstance(step, tuple):
                current, role = step
                if current not in self.form.steps or current.reference.currentIndex() != axis_picker.POINT_MODE:
                    return
                ref = planes.canonical(self.owner, [raw])[0]
                document.require_predecessors(self.owner, self.feature, [ref])
                if not removing():
                    other = current.end_ref if role == 'start_ref' else current.start_ref
                    axis_picker.validate_pick(self.owner, ref, other)
                self.pickers[step].accept_pick(ref)
            elif step is not None and step in self.form.steps:
                if step.kind == 'Mirror' and step.plane_actions.new.isChecked():
                    return
                ref=planes.canonical(self.owner,[raw])[0];document.require_predecessors(self.owner,self.feature,[ref])
                if planes.describe(self.owner,ref)[0]!=('plane' if step.kind=='Mirror' else 'line'):raise ValueError('Choose the indicated plane or straight axis')
                self.pickers[step].accept_pick(ref)
                if not removing() and step.kind != 'Mirror':self.pick_step=None
            else:self.pickers['sources'].accept_pick(transforms.source(self.owner,raw,self.feature))
        except Exception as error:
            from .task_panel import Issue
            self.errors.present((Issue(str(error),'Parameters'),))
        finally:Gui.Selection.removeSelection(doc,name,sub)
    def reset_dimensions(self):self.register_steps();super().reset_dimensions()
    def create_handles(self):
        handles=[]
        center=planes.shape(self.owner,self.refs[0]).BoundBox.Center
        for step in self.form.steps:
            index=step.reference.currentIndex();mirror=step.kind=='Mirror';polar=step.kind=='Polar pattern'
            origin=App.Vector(*(field.value() for field in step.center)) if polar else App.Vector()
            if index == axis_picker.POINT_MODE:
                origin, direction = axis_picker.through(self.owner, step.start_ref, step.end_ref)
            elif index==3:_,origin,direction=planes.describe(self.owner,step.ref)
            else:direction=App.Vector(*(((0,0,1),(0,1,0),(1,0,0)) if mirror else ((1,0,0),(0,1,0),(0,0,1)))[index])
            field=step.offset if mirror else step.value
            if mirror:
                handles.extend(linear(self,field,center+direction*((origin-center).dot(direction)+field.value()),direction));continue
            sign=-1 if step.reverse.isChecked() else 1
            if not polar:
                scale=step.count.value()-1 if step.measure.currentIndex()==0 else 1.
                handles.extend(linear(self,field,center+direction*field.value()*sign*scale,direction*sign,scale));continue
            if not self.handle_editable(field):continue
            radial=center-origin-direction*(center-origin).dot(direction)
            if radial.Length<1e-7:radial=direction.cross(App.Vector(1,1,1))
            radius=max(10.,radial.Length);radial.normalize()
            scale=sign*(step.count.value()-1 if step.measure.currentIndex()==1 else 1.)
            ray=App.Rotation(direction,field.value()*scale).multVec(radial)
            position=(self.world.multVec(origin),self.world.Rotation.multVec(direction),self.world.Rotation.multVec(ray))
            handles.append(AngularHandle(self,read=field.value,write=lambda value,f=field:self.drag_dimension(f,value),
                editable=lambda f=field:self.handle_editable(f),position=lambda p=position:p,radius=radius,scale=scale))
        return handles
