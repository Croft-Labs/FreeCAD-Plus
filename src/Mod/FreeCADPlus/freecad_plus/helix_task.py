# SPDX-License-Identifier: LGPL-2.1-or-later
"""Combined Helix creation/editing, using the shared precision-preserving fields."""
import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore,QtWidgets
from . import extrude_task,helix,loft_task,modeling,planes
from .plane_task import label


class HelixTask(extrude_task.ExtrudeTask):
    engine=helix
    title='Helix'
    icon='PartDesign_AdditiveHelix'

    def configure_form(self):
        self.start.hide();self.extent.hide();self.advanced.hide()
        self.fields={'target':self.fields['target']};self.numbers=[];self.values={}
        layout=self.form.layout()
        def before_preview(title,expanded=True):
            section=self.section(layout,title,expanded);layout.removeWidget(section);layout.insertWidget(layout.indexOf(self.preview),section);return section
        self.axis_section=before_preview('Helix axis')
        self.axis=self.combo(self.axis_section.layout,'Axis',helix.AXES)
        self.axis_row=self.reference(self.axis_section.layout,'Axis / line','axis','Pick a straight edge or datum axis')
        self.axis_section.layout.addWidget(label('Radius comes from the profile’s distance to the axis.'))
        self.parameters=before_preview('Helix parameters')
        self.definition=self.combo(self.parameters.layout,'Define by',helix.DEFINITIONS)
        self.dimension_rows={};self.dimensions={}
        for key,title,suffix in [('pitch','Pitch',' mm'),('height','Height',' mm'),('turns','Turns',''),('angle','Cone angle',' °'),('growth','Growth per turn',' mm')]:
            row,field=self.numeric(self.parameters.layout,title,helix.DEFAULTS[key],suffix)
            field.setProperty('PlusPreferenceDecimals',True)
            field.setRange(-89.99,89.99) if key=='angle' else field.setRange(-100000 if key=='growth' else 0,100000)
            self.dimension_rows[key]=row;self.dimensions[key]=field
        self.calculated=label('');self.parameters.layout.addWidget(self.calculated)
        row=QtWidgets.QHBoxLayout();self.parameters.layout.addLayout(row)
        self.left=QtWidgets.QCheckBox('Left handed');self.reversed=QtWidgets.QCheckBox('Reverse direction')
        for control in (self.left,self.reversed):row.addWidget(control);control.toggled.connect(self.changed)
        self.parameters.layout.addWidget(self.refine);self.refine.show()
        self.outside=QtWidgets.QCheckBox('Remove outside of profile');self.parameters.layout.addWidget(self.outside)
        self.outside.toggled.connect(self.changed);self.outside.setToolTip('Keep target material inside the helical tool.')
        self.native_options=before_preview('Advanced',False)
        _,self.tolerance=self.numeric(self.native_options.layout,'Fusion tolerance factor',.1,'');self.tolerance.setMinimum(.1)
        self.tolerance.setProperty('PlusPreferenceDecimals',True)
        self.native_options.layout.addWidget(label('Increase only if the helical solid fails to merge cleanly.'))

    def initial_selection(self,which):
        loft_task.LoftTask.initial_selection(self,'SubtractiveLoft' if which=='SubtractiveHelix' else 'AdditiveLoft' if which=='AdditiveHelix' else 'Helix')

    def quantity_fields(self):return {helix.PREFIX+key:field for key,field in dict(self.dimensions,tolerance=self.tolerance).items()}

    def settings(self):
        return dict(output=self.output(),operation=self.mode(),axis=self.axis.currentText(),definition=self.definition.currentText(),
                    left=self.left.isChecked(),reverse=self.reversed.isChecked(),outside=self.outside.isChecked(),
                    tolerance=self.values[self.tolerance],refine=self.refine.isChecked(),
                    **{key:self.values[field] for key,field in self.dimensions.items()})

    def load_feature(self,feature):
        self.refs=planes.flatten(feature.ProfileReferences);self.links=helix.references(feature);v=helix.settings(feature)
        self.outputs[v['output']].setChecked(True);self.modes[v['operation']].setChecked(True)
        self.axis.setCurrentText(v['axis']);self.definition.setCurrentText(v['definition'])
        for key,field in dict(self.dimensions,tolerance=self.tolerance).items():field.setValue(v[key]);self.values[field]=field.value()
        for key,widget in [('left',self.left),('reverse',self.reversed),('outside',self.outside),('refine',self.refine)]:widget.setChecked(v[key])
        from .quantity_fields import restore
        restore(feature,self.quantity_fields())

    def update_output(self):
        super().update_output();sheet=self.output()=='Sheet'
        self.profile_hint.setText('Select open or closed profile curves.' if sheet else 'Select a closed sketch region or planar face.')
        self.axis_row.setVisible(self.axis.currentText()=='Selected axis / line')
        mode=self.definition.currentIndex();active=(('pitch','height','angle'),('pitch','turns','angle'),('height','turns','angle'),('height','turns','growth'))[mode]
        for key,row in self.dimension_rows.items():row.setVisible(key in active)
        self.outside.setVisible(not sheet and self.mode()=='Subtract');self.native_options.setVisible(not sheet)
        with QtCore.QSignalBlocker(self.display):self.display.setItemText(0,'Helix preview' if sheet else 'Tool volume')
        try:
            v=helix.dimensions(self.settings());key=('turns','height','pitch','pitch')[mode]
            from .sketch_dimension import places
            unit=self.dimensions[key]._unit;factor=App.Units.Quantity('1 '+unit).Value
            amount=f'{v[key]/factor:.{places(unit)}f}'+(' '+unit if unit else '')
            self.calculated.setText('Calculated: '+amount+(' turns' if key=='turns' else ' pitch' if key=='pitch' else ' height')+(' · flat spiral' if mode==3 and v['height']==0 else ''))
        except ValueError:self.calculated.setText('Enter valid dimensions to calculate the helix.')

    changed=loft_task.LoftTask.changed


def show(feature=None,which='Helix'):
    if Gui.Control.activeDialog():raise ValueError('Finish the current task first.')
    if feature is not None and not helix.is_helix(feature):raise ValueError('This feature uses the native editor.')
    from .modeling_panels import HelixPanel
    task=HelixPanel(feature,which);extrude_task._active=task;Gui.Control.showDialog(task);task.render()
    if getattr(task,'entry_error',''):task.status.setError(task.entry_error)
    from . import panel
    panel.begin_feature_task(task)
    return task

def dispatch(which):
    modeling._context(Gui.activeDocument().Document);show(which=which);return True

class Command:
    def GetResources(self):return dict(MenuText='Helix',ToolTip='Create a solid or sheet Helix',Pixmap='PartDesign_AdditiveHelix')
    def IsActive(self):return Gui.activeDocument() is not None and not Gui.Control.activeDialog()
    def Activated(self):
        try:
            if not any('PlusFormat' in o.PropertiesList for o in Gui.activeDocument().Document.Objects):Gui.runCommand('PartDesign_AdditiveHelix');return
            show()
        except Exception as exc:
            from .thicken_task import show_error
            show_error('Helix',str(exc))

def install():Gui.addCommand('FreeCADPlus_Helix',Command())
