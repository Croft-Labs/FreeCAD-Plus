# SPDX-License-Identifier: LGPL-2.1-or-later
"""Secondary modeling presentation adapters; operation recipes/evaluators are unchanged."""
import FreeCAD as App
import FreeCADGui as Gui
import Part
import math
from contextlib import contextmanager
from PySide6 import QtCore
from . import planes, boolean
from .history_operations import selection_label
from .dressup_task import DressUpTask
from .thicken_task import ThickenTask
from .boolean_task import BooleanTask
from .task_panel import GeometryPreview, Issue, Operation
from .task_panel.modeling import ModelingPanel,visible_sources
from .task_panel.native_preview import LinearHandle, AngularHandle
from .task_panel.handle_geometry import dressup_frame


class SecondaryPanel(ModelingPanel):
    whole_profile_allowed=False

    def has_pending(self):return self.has_inputs() or self.feature is not None or not self.after_apply

    def hide_results(self,objects):return super().hide_results(visible_sources(self.owner,objects))

    def commit(self):
        self.evaluating=True
        try:return super().commit()
        finally:self.evaluating=False

    def configure_adapter(self):
        # Legacy forms discard Extrude fields; discard their collector registrations too.
        self.pickers={key:picker for key,picker in self.pickers.items() if key in self.fields}
        with QtCore.QSignalBlocker(self.display):
            self.display.clear();self.display.addItems(['Overlay','Show final result'])
        row=self.preview.layout.itemAt(1)
        if row and row.layout():
            for i in range(row.layout().count()):
                widget=row.layout().itemAt(i).widget()
                if widget:widget.show()

    def geometry_issue(self,error):
        text=str(error);lower=text.lower()
        section='Profile' if any(word in lower for word in ('select','edge','face','sheet')) else self.parameter_section
        if 'radius' in lower or 'distance' in lower:section=self.parameter_section
        return Issue(text,section)
    def selection_section(self):return 'Profile' if self.pick=='profile' else 'Operation'
    def idle_message(self):return 'Select '+self.selection_noun+'.'

    def linear_handle(self,field,point,direction,scale=1.):
        if not self.handle_editable(field):return ()
        position=(self.world.multVec(point),self.world.Rotation.multVec(direction))
        return (LinearHandle(self,read=lambda:self.values[field],write=lambda value:self.drag_dimension(field,value),
            editable=lambda:self.handle_editable(field),position=lambda:position,scale=scale),)


class DressUpPanel(SecondaryPanel,DressUpTask):
    profile_caption='Selected edges / faces'
    parameter_section='Parameters'

    def success_message(self):return self.settings()['kind']+' preview · one solid.'
    def idle_message(self):return 'Pick edges or faces from one solid, or explicitly choose Use all edges.'

    @contextmanager
    def native_evaluation(self):
        # A failed save can render again before unwinding. Suspend only once so
        # nested evaluation cannot register the same observer twice on recovery.
        depth=getattr(self,'_native_evaluation_depth',0)
        self._native_evaluation_depth=depth+1
        from . import feature_visibility
        session=feature_visibility._active if depth==0 else None
        if session is not None and session.token is self:
            # Hidden native scratch documents also emit App visibility notifications
            # during teardown. Neither observer may dereference those dying objects.
            App.removeDocumentObserver(session);Gui.removeDocumentObserver(session)
        else:session=None
        try:yield
        finally:
            self._native_evaluation_depth=depth
            if session is not None and feature_visibility._active is session and not session.closed:
                App.addDocumentObserver(session);Gui.addDocumentObserver(session)

    def install_profile_collector(self):
        super().install_profile_collector()
        button=self.pickers['profile'].clear_button
        button.clicked.disconnect();button.clicked.connect(self.clear_profile)

    def clear_profile(self):
        picker = self.pickers['profile']
        # All edges disables the list until the task has reset its scope.
        restore = picker.clear_button.hasFocus() and self.all_edges.isChecked()
        DressUpTask.clear_profile(self)
        if restore:
            picker.field.setFocus()
    def has_inputs(self):return bool(self.refs) or bool(self.links) and self.all_edges.isChecked()
    def preview_operation(self):return Operation.MODIFY
    def preview_target(self):return None
    def refresh_fields(self):
        super().refresh_fields()
        self.solid_label.setText('Solid: '+selection_label(self.links['target'][0],self.owner) if self.links else 'Solid: pick an edge or face')
        self.pickers['profile'].set_clear_enabled(bool(self.links or self.refs))

    def input_references(self):
        if self.all_edges.isChecked() and self.links:
            obj,sub=self.links['target'];shape=planes.shape(self.owner,(obj,sub))
            return [(obj,sub+'Edge'+str(i+1)) for i in range(len(shape.Edges))]
        return self.refs

    def evaluate_preview(self):
        with self.native_evaluation():geometry=super().evaluate_preview()
        source=planes.shape(self.owner,self.links['target'])
        # Local changed material exposes the new blend boundaries over the unchanged source.
        # These booleans are presentation only; the native dress-up result is never replaced.
        try:overlay=Part.makeCompound([source.cut(geometry.result),geometry.result.cut(source)])
        except (RuntimeError,ValueError):overlay=geometry.result
        return GeometryPreview(result=geometry.result,overlay=overlay)

    def commit(self):
        with self.native_evaluation():return super().commit()

    def create_handles(self):
        if not self.links:return ()
        source=planes.shape(self.owner,self.links['target'])
        names=[sub for _,sub in self.refs]
        if (self.kinds['Fillet'].isChecked() and not self.all_edges.isChecked() and names
                and self.settings()['continuation']=='CollinearProfile1'
                and all(name.startswith('Edge') for name in names)):
            # Use the same profile-owning ridge as the accepted continuation recipe,
            # even when its short neighbour was clicked first. Read-only topology;
            # neither the references nor the evaluator's selection are changed.
            from . import fillet_continuation
            ridges=[fillet_continuation._ridge(source,edge) for edge in source.Edges]
            anchors=[name for name in names if len(fillet_continuation._chain(source,int(name[4:])-1,ridges))>1]
            if anchors:names=anchors+[name for name in names if name not in anchors]
        point,first,second=dressup_frame(source,names,self.all_edges.isChecked())
        if self.kinds['Fillet'].isChecked():
            field=self.dimensions['radius']
            scale=1/math.tan(first.getAngle(second)/2)
            return self.linear_handle(field,point+first*self.values[field]*scale,first,scale)
        if self.flip.isChecked():first,second=second,first
        field=self.dimensions['distance'];distance=self.values[field]
        handles=list(self.linear_handle(field,point+first*distance,first))
        if self.chamfer.currentText()=='Two distances':
            field=self.dimensions['distance2']
            handles.extend(self.linear_handle(field,point+second*self.values[field],second))
        elif self.chamfer.currentText()=='Distance and angle':
            field=self.dimensions['angle']
            if self.handle_editable(field):
                axis=-first.cross(second).normalize()
                ray=App.Rotation(axis,self.values[field]).multVec(-first)
                center=self.world.multVec(point+first*distance)
                axis=self.world.Rotation.multVec(axis);ray=self.world.Rotation.multVec(ray)
                handles.append(AngularHandle(self,read=lambda:self.values[field],
                    write=lambda value:self.drag_dimension(field,value),editable=lambda:self.handle_editable(field),
                    position=lambda:(center,axis,ray),radius=max(distance,1.)))
        return handles

    def reset_after_apply(self):
        with QtCore.QSignalBlocker(self.all_edges):self.all_edges.setChecked(False)
        super().reset_after_apply()


class ThickenPanel(SecondaryPanel,ThickenTask):
    profile_caption='Selected sheets / faces'
    parameter_section='Thickness'

    def geometry_issue(self,error):
        return Issue(str(error),'Operation') if 'target' in str(error).lower() else super().geometry_issue(error)

    def describe(self,ref):return selection_label(ref[0],self.owner)+' · '+(ref[1] or 'Whole sheet')

    def update_output(self):pass
    def update_layout(self):
        self.direction_hint.setText('Half of the total thickness on each side of the sheet.'
            if self.normal.currentText()=='Symmetric' else 'Thickness follows the sheet surface normals.')

    def evaluate_preview(self):
        try:return super().evaluate_preview()
        except self.engine.InvalidResult as error:return GeometryPreview(overlay=error.tool,error=error)

    def create_handles(self):
        face=planes.shape(self.owner,self.refs[0]).Faces[0]
        u0,u1,v0,v1=face.ParameterRange;u=(u0+u1)/2;v=(v0+v1)/2
        direction=face.normalAt(u,v);scale=.5 if self.normal.currentText()=='Symmetric' else 1.
        if self.normal.currentText()=='Opposite normal':direction=-direction
        return self.linear_handle(self.amount,face.valueAt(u,v)+direction*self.values[self.amount]*scale,direction,scale)


class BooleanPanel(SecondaryPanel,BooleanTask):
    profile_caption='Selected tool solids'
    parameter_section='Boolean'

    def success_message(self):
        count=len(self.result_shape.Solids)
        return self.settings()['kind']+' preview · '+str(count)+(' body.' if count==1 else ' separate bodies.')
    def idle_message(self):return 'Pick the target solid.' if not self.links else 'Pick at least one different tool solid.'

    def geometry_issue(self,error):
        text=str(error);lower=text.lower()
        return Issue(text,'Advanced' if 'tolerance' in lower else 'Target solid' if 'target' in lower else
                     'Profile' if 'tool' in lower else 'Boolean')

    def describe(self,ref):return selection_label(ref[0],self.owner)

    def configure_adapter(self):
        super().configure_adapter()
        self.target_field.removeEventFilter(self)
        self.target_field.hide();self.clear_target_button.hide()
        picker=self.reference(self.target_section.layout,'Target solid','target','Pick the target solid')
        self.target_field=picker.field

    def install_profile_collector(self):
        super().install_profile_collector()
        self.profiles.itemSelectionChanged.connect(self.update_buttons)

    def refresh_fields(self):
        selected={self.profiles.row(item) for item in self.profiles.selectedItems()}
        super().refresh_fields()
        for index in selected:
            if index<self.profiles.count():self.profiles.item(index).setSelected(True)
        self.update_buttons()
    def input_references(self):return self.refs+([self.links['target']] if 'target' in self.links else [])
    def input_color(self,reference):
        # Full-solid input outlines coincide with the Boolean preview boundaries.
        # Keep their role colors visible instead of painting over them in orange.
        geometry=self.preview_controller.geometry
        if self.visible.isChecked() and self.display.currentIndex()==0 and geometry and geometry.result is not None:
            from .task_panel.preview import ADD_TARGET_STYLE,overlay_style
            if reference==self.links.get('target'):
                if self.preview_operation()==Operation.ADD:return ADD_TARGET_STYLE.edge
            elif not self.kinds['Intersection'].isChecked():return overlay_style(self.preview_operation()).edge
        return super().input_color(reference)
    def selection_section(self):return 'Target solid' if self.pick=='target' else 'Profile'
    def overlay_hidden_sources(self):return boolean.outputs(self.feature) if self.feature else []
    def result_hidden_sources(self):return self.overlay_hidden_sources()+[ref[0] for ref in self.input_references()]
    def extra_result_shapes(self):return [planes.shape(self.owner,ref) for ref in self.refs] if self.keep.isChecked() else ()
    def evaluate_preview(self):
        geometry=super().evaluate_preview()
        overlay=geometry.result if self.kinds['Intersection'].isChecked() else Part.makeCompound([planes.shape(self.owner,ref) for ref in self.refs])
        return GeometryPreview(result=geometry.result,overlay=overlay)
