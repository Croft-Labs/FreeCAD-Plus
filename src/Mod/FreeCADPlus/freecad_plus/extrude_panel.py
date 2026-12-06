# SPDX-License-Identifier: LGPL-2.1-or-later
"""Extrude UI adapter; calculation and persistence remain in extrusion."""
import FreeCAD as App
from PySide6 import QtWidgets
from . import planes
from .extrude_task import ExtrudeTask
from .task_panel.modeling import ModelingPanel, SourceDisplay, NativePreview
from .task_panel.native_preview import LinearHandle


class ExtrudePanel(ModelingPanel, ExtrudeTask):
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

    def handle_axis(self):
        if self.output()=='Solid':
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
            if not task.handle_editable(field):continue
            handles.append(LinearHandle(task, read=lambda f=field:task.values[f],
                write=lambda value,f=field:task.drag_dimension(f,value), editable=lambda f=field:task.handle_editable(f),
                position=lambda p=worldpoint,a=worldaxis:(p,a), scale=scale))
        return handles
