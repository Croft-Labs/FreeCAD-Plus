# SPDX-License-Identifier: LGPL-2.1-or-later
"""Main-modeling UI adapters. Existing operation evaluators and persistence are unchanged."""
import math
import FreeCAD as App
from PySide6 import QtCore, QtWidgets
from pivy import coin
from . import axis_picker, planes, revolution, helix, sweep
from .revolve_task import RevolveTask
from .loft_task import LoftTask
from .loft_panel import LoftProfiles
from .loft_guide_panel import LoftGuides
from .sweep_task import SweepTask
from .twist_panel import TwistPanel
from .helix_task import HelixTask
from .selection_list import reference_key
from .task_panel import ReferenceCollector, Issue, GeometryPreview
from .task_panel.controls import GeometryField
from .task_panel.modeling import ModelingPanel
from .task_panel.native_preview import LinearHandle, AngularHandle


class MainModelingPanel(ModelingPanel):
    def evaluate_preview(self):
        try:return super().evaluate_preview()
        except self.engine.InvalidResult as error:
            return GeometryPreview(overlay=error.tool,error=error)


class RevolvePanel(MainModelingPanel, RevolveTask):
    def accepts_vertices(self):
        return self.pick in ('axis_start', 'axis_end') and self.axis.currentText() == axis_picker.TWO_POINTS

    def selection_references(self):
        links = revolution.active_links(self.links, self.axis.currentText())
        return list(self.refs) + list(links.values())

    def input_references(self):
        return [ref for ref in self.selection_references() if ref != self.links.get('target')]

    def update_layout(self):
        self.second.setVisible(self.sides.currentText()=='Two sides')
        self.start_row.setVisible(self.start_type.currentText()=='Reference')
        self.start_offset_row.setVisible(self.start_type.currentText()!='Profile plane')
        self.reverse.setEnabled(self.sides.currentText()!='Symmetric')
        two = self.axis.currentText() == axis_picker.TWO_POINTS
        axis_picker.show_fields(self.axis_row, self.axis_points, two, self.axis.currentText() == 'Selected axis / line')
        self.axis_summary.setVisible(not two)
        if ((self.pick in ('axis_start', 'axis_end') and not two)
                or (self.pick == 'axis' and self.axis.currentText() != 'Selected axis / line')):
            self.pick = 'profile'
        self.axis_summary.setText(self.axis.currentText() if self.axis.currentText()!='Selected axis / line'
                                  else self.fields['axis'].text() or 'Select a rotation axis.')
        for end in (self.end1,self.end2):
            end['length_row'].setVisible(end['kind'].currentText()=='Angle')
            end['limit_row'].setVisible(end['kind'].currentText()=='Up to face')
            end['offset_row'].setVisible(end['kind'].currentText()=='Up to face')
        self.end1['length_row'].findChild(QtWidgets.QLabel).setText(
            'Total rotation angle' if self.sides.currentText()=='Symmetric' else 'Rotation angle')
        self.start.header.setText('Start · '+self.start_type.currentText())

    def picker_changed(self, key):
        super().picker_changed(key)
        if key in ('axis_start', 'axis_end') and key not in self.links:
            self.activate_picker(key)
        elif key == 'axis_start' and key in self.links and 'axis_end' not in self.links:
            self.activate_picker('axis_end')

    def selection_section(self):
        return 'Axis of rotation' if self.pick in ('axis', 'axis_start', 'axis_end') else super().selection_section()

    def geometry_issue(self,error):
        text=str(error)
        if 'axis' in text.lower():return Issue(text,'Axis of rotation')
        return super().geometry_issue(error)

    def draw_guides(self,node):
        if not self.refs:return
        try:
            base,axis=revolution.rotation_axis(self.owner,self.refs,self.links,self.settings())
            shape=planes.shape(self.owner,self.refs[0]);span=max(10.,shape.BoundBox.DiagonalLength)
            projected=(shape.BoundBox.Center-base).dot(axis);center=base+axis*projected
            points=[self.world.multVec(center-axis*span),self.world.multVec(center+axis*span)]
            guide=coin.SoAnnotation();pick=coin.SoPickStyle();pick.style=coin.SoPickStyle.UNPICKABLE;guide.addChild(pick)
            ink=coin.SoBaseColor();ink.rgb=(.6,.25,.85);guide.addChild(ink)
            style=coin.SoDrawStyle();style.lineWidth=2;style.linePattern=0xF0F0;guide.addChild(style)
            coords=coin.SoCoordinate3();coords.point.setValues(0,2,[tuple(p) for p in points]);guide.addChild(coords)
            line=coin.SoLineSet();line.numVertices=2;guide.addChild(line);node.addChild(guide)
        except (ValueError,KeyError,RuntimeError):pass

    def create_handles(self):
        values=self.settings();base,axis=revolution.rotation_axis(self.owner,self.refs,self.links,values)
        shape=planes.shape(self.owner,self.refs[0]);center=shape.CenterOfMass
        origin=base+axis*(center-base).dot(axis);radial=center-origin
        if radial.Length<1e-7:return ()
        start=values['start_offset'] if values['start']!='Profile plane' else 0.
        if values['start']=='Reference':
            plane=shape.findPlane()
            if plane is None:return ()
            normal=plane.Axis;reference=planes.describe(self.owner,self.links['start'])[2]
            start+=math.degrees(math.atan2(axis.dot(normal.cross(reference)),normal.dot(reference)))
        radius=max(radial.Length+2.,shape.BoundBox.DiagonalLength*.6)
        direction=-1 if values['reverse'] and values['sides']!='Symmetric' else 1
        handles=[]
        for second,end in enumerate((self.end1,self.end2) if values['sides']=='Two sides' else (self.end1,)):
            field=end['length']
            if end['kind'].currentText()!='Angle' or not self.handle_editable(field):continue
            scale=direction*(-1 if second else 1)*(.5 if values['sides']=='Symmetric' else 1.)
            ray=App.Rotation(axis,start+self.values[field]*scale).multVec(radial).normalize()
            position=(self.world.multVec(origin),self.world.Rotation.multVec(axis),self.world.Rotation.multVec(ray))
            handles.append(AngularHandle(self,read=lambda f=field:self.values[f],write=lambda value,f=field:self.drag_dimension(f,value),
                editable=lambda f=field:self.handle_editable(f),position=lambda p=position:p,radius=radius,scale=scale))
        return handles


class LoftPanel(TwistPanel, LoftGuides, LoftProfiles, MainModelingPanel, LoftTask):
    ordered_profiles=True

    def geometry_issue(self,error):
        issue=super().geometry_issue(error)
        return Issue(issue.message,'Loft options') if issue.section in ('Extent','Direction and taper') else issue


class SweepPanel(TwistPanel, MainModelingPanel, SweepTask):
    ordered_profiles=True

    def collector(self,layout,role):
        layout.addWidget(QtWidgets.QLabel('Click to add path edges or a whole sketch; Shift-click to remove.'))
        picker=GeometryField('Selected '+role,ReferenceCollector(key=reference_key),describe=self.describe)
        self.pickers[role]=picker;self.collectors[role]=picker.field
        picker.field.setObjectName('Sweep'+role.title());layout.addWidget(picker)
        picker.activated.connect(lambda:self.activate_picker(role))
        picker.changed.connect(lambda:self.picker_changed(role))

    def picker_references(self,key):
        return sweep.path_references(self.links,key) if key in ('path','auxiliary') else super().picker_references(key)

    def picker_changed(self,key):
        if key not in ('path','auxiliary'):return super().picker_changed(key)
        sweep.set_path(self.links,list(self.pickers[key].collector.references),key)
        self.refresh_fields();self.changed()

    def remove_path(self,role,clear=False):
        self.pickers[role].clear() if clear else self.pickers[role].remove_selected()

    def selection_section(self):
        return {'path':'Sweep path','auxiliary':'Sweep options'}.get(self.pick,super().selection_section())

    def geometry_issue(self,error):
        text=str(error);lower=text.lower()
        if any(word in lower for word in ('auxiliary','binormal','orientation','corner')):return Issue(text,'Sweep options')
        if 'path' in lower:return Issue(text,'Sweep path')
        issue=super().geometry_issue(error)
        return Issue(text,'Sweep options') if issue.section in ('Extent','Direction and taper') else issue


class HelixPanel(MainModelingPanel, HelixTask):
    def selection_section(self):
        return 'Helix axis' if self.pick=='axis' else super().selection_section()

    def geometry_issue(self,error):
        text=str(error);lower=text.lower()
        if 'axis' in lower:return Issue(text,'Helix axis')
        if 'tolerance' in lower:return Issue(text,'Advanced')
        issue=super().geometry_issue(error)
        return Issue(text,'Helix parameters') if issue.section in ('Extent','Direction and taper') else issue

    def create_handles(self):
        values=helix.dimensions(self.settings());base,axis=helix.rotation_axis(self.owner,self.refs,self.links,values)
        if values['reverse']:axis=-axis
        key='pitch' if self.definition.currentIndex()==1 else 'height';field=self.dimensions[key]
        if not self.handle_editable(field):return ()
        center=planes.shape(self.owner,self.refs[0]).CenterOfMass
        point=base+axis*((center-base).dot(axis)+values['height'])
        worldpoint=self.world.multVec(point);worldaxis=self.world.Rotation.multVec(axis)
        scale=values['turns'] if key=='pitch' else 1.
        return (LinearHandle(self,read=lambda:self.values[field],write=lambda value:self.drag_dimension(field,value),
            editable=lambda:self.handle_editable(field),position=lambda:(worldpoint,worldaxis),scale=scale),)
