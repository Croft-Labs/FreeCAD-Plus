# SPDX-License-Identifier: LGPL-2.1-or-later
"""Plus-owned tasks for physical materials, live mass properties and surface patches."""
import json
import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtCore as C,QtWidgets as W
from pivy import coin
from . import (modeling, panel, planes, result_names, editing, task_selection, document,
               physical_material as pm, surface_finish as sf, appearance, geometry_picker)
from .task_panel.native_panel import NativePanel
from .task_panel.controls import PreviewScheduler
from .task_panel import Operation, scene_style
from .task_status import TaskStatus
from .selection_list import removing

ASSIGN='Assign Material'
MASS='Mass Properties'
LIBRARY='Material Library'
_active=None


def combo(items):
    field=W.QComboBox()
    field.addItems(items)
    return field


def number(value=0.,minimum=0.):
    field=W.QDoubleSpinBox()
    field.setDecimals(5)
    field.setRange(minimum,1e9)
    field.setValue(value)
    return field


def line(*items):
    box=W.QHBoxLayout()
    for widget in items:box.addWidget(widget,1)
    return box


def sample(parent,density):
    d=W.QDialog(parent)
    d.setWindowTitle('Measure sample density')
    layout=W.QFormLayout(d)
    fields=[number(10.,.00001) for i in range(4)]
    for label,f in zip(('Length (mm)','Width (mm)','Height (mm)','Mass (g)'),fields):layout.addRow(label,f)
    accept=W.QDialogButtonBox(W.QDialogButtonBox.Ok|W.QDialogButtonBox.Cancel)
    accept.accepted.connect(d.accept)
    accept.rejected.connect(d.reject)
    layout.addRow(accept)
    if d.exec():density.setValue(pm.sample_density(fields[-1].value(),[v.value() for v in fields[:3]]))


class Task(C.QObject):
    reference_guidance=True
    def __init__(self,mode,feature=None):
        super().__init__()
        self.doc=Gui.activeDocument().Document
        self.owner,self.path=modeling._context(self.doc)
        self.view=Gui.activeDocument().activeView()
        self.world=editing.world_placement(self.doc,self.path)
        self.mode,self.feature=mode,feature
        self.patch=mode in (sf.CAP,sf.BLEND)
        self.refs=planes.flatten(feature.PatchSources) if feature else []
        self.busy=self.closed=False
        self.overlay=None
        self.form=form=W.QWidget()
        form.setWindowTitle(mode)
        layout=W.QVBoxLayout(form)
        label=W.QLabel(self.owner.Label)
        label.setWordWrap(True)
        label.setTextFormat(C.Qt.PlainText)
        layout.addWidget(label)
        self.sources=W.QListWidget()
        self.sources.setSelectionMode(W.QAbstractItemView.ExtendedSelection)
        self.sources.setMaximumHeight(115)
        layout.addWidget(self.sources)
        self.options=W.QFormLayout()
        self.options.setRowWrapPolicy(W.QFormLayout.WrapLongRows)
        layout.addLayout(self.options)
        self.status=form.status=TaskStatus()
        self.scheduler=PreviewScheduler(self.refresh,form,120)
        if self.patch:self.surface_options()
        elif mode==MASS:self.mass_options()
        else:self.material_options()
        layout.addWidget(self.status)
        if self.patch:self.names=result_names.add_before(form,self.owner,mode,feature,self.status)
        ui=NativePanel(self,commit=self.commit,pending=self.pending,reset=self.reset,title=mode)
        self.picker=ui.picker('sources',self.sources,references=lambda:self.refs,remove=self.remove,clear=self.clear,
                               title='Geometry' if self.patch else 'Bodies')
        if mode==LIBRARY:self.picker.hide()
        for box in form.findChildren(W.QComboBox):box.currentIndexChanged.connect(self.schedule)
        for box in form.findChildren(W.QCheckBox):box.toggled.connect(self.schedule)
        if not self.patch and mode!=MASS:self.advanced.toggled.connect(self.schedule)
        for widget in form.findChildren(W.QDoubleSpinBox):widget.valueChanged.connect(self.schedule)
        for widget in form.findChildren(W.QLineEdit):widget.textChanged.connect(self.schedule)
        self.fields()
        App.addDocumentObserver(self)
        Gui.Selection.addObserver(self,0)

    def surface_options(self):
        cfg=json.loads(self.feature.PatchSettings) if self.feature else {}
        self.orders=[]
        for i in range(2 if self.mode==sf.BLEND else 1):
            field=combo(list(sf.ORDERS))
            field.setCurrentText(cfg.get('orders',['G1','G1'])[i])
            self.options.addRow(['First edge','Second edge'][i] if self.mode==sf.BLEND else 'Continuity',field)
            self.orders.append(field)
        if self.mode==sf.CAP:
            self.fullness=number(cfg.get('fullness',100),50)
            self.fullness.setMaximum(150)
            self.fullness.setDecimals(1)
            self.fullness.setSuffix(' %')
            self.options.addRow('Nose fullness',self.fullness)
            self.tilt=[]
            for name in ('yaw','pitch'):
                field=number(cfg.get(name,0),-30)
                field.setMaximum(30)
                field.setDecimals(2)
                field.setSuffix('°')
                field.setToolTip('Aim the normal at the tip relative to the rim centerline and local up direction.')
                self.options.addRow('Tip '+name,field)
                self.tilt.append(field)
        else:
            self.extents=[]
            for i,distance in enumerate(cfg.get('extents',[0,0])):
                field=number(distance)
                field.setSuffix(' mm')
                field.setToolTip('Trim back from this edge along the middle of its support surface.')
                self.options.addRow(('First setback','Second setback')[i],field)
                self.extents.append(field)
            self.join=W.QCheckBox('Join trimmed sheets and blend')
            self.join.setChecked(cfg.get('join',self.feature is None))
            self.options.addRow(self.join)
        hint=W.QLabel('Pick two free edges, then optional guide curves.' if self.mode==sf.BLEND else
                      'Pick the rim edges, then an optional tip vertex and guide curves.')
        hint.setWordWrap(True)
        self.options.addRow(hint)
        self.preview=W.QCheckBox('Show surface in view')
        self.preview.setChecked(True)
        self.options.addRow(self.preview)

    def mass_options(self):
        self.scope=combo(['Assembly','Component only','Selected bodies'])
        self.options.addRow('Measure',self.scope)
        self.marker=W.QCheckBox('Show CG in view')
        self.marker.setChecked(True)
        self.options.addRow(self.marker)
        self.frames=[None]+[o for o in self.owner.Group if o.TypeId in ('PartDesign::CoordinateSystem','App::CoordinateSystem')]
        self.axes=combo(['Component origin']+[o.Label for o in self.frames[1:]])
        self.options.addRow('Coordinates',self.axes)
        self.summary=W.QLabel()
        self.summary.setWordWrap(True)
        self.summary.setTextInteractionFlags(C.Qt.TextSelectableByMouse)
        self.options.addRow(self.summary)
        self.breakdown=W.QTreeWidget()
        self.breakdown.setHeaderLabels(['Result','g','%'])
        self.breakdown.header().setSectionResizeMode(0,W.QHeaderView.Stretch)
        self.breakdown.setColumnWidth(1,80)
        self.breakdown.setColumnWidth(2,50)
        self.breakdown.setMaximumHeight(155)
        self.options.addRow(self.breakdown)
        self.override=combo(['Keep measurement','Set measured mass','Set mass and local CG','Clear measurement'])
        self.options.addRow('Component',self.override)
        current=json.loads(getattr(self.owner,'PlusMeasuredMass','') or '{}')
        self.grams=number(current.get('grams',0.))
        self.coords=[number(v,-1.e9) for v in current.get('cg') or (0.,0.,0.)]
        self.options.addRow('Mass (g)',self.grams)
        for axis,w in zip('XYZ',self.coords):self.options.addRow('Local '+axis+' (mm)',w)
        self.override.currentIndexChanged.connect(self.toggle_measure)
        self.toggle_measure()

    def toggle_measure(self):
        self.options.setRowVisible(self.grams,self.override.currentIndex() in (1,2))
        for f in self.coords:self.options.setRowVisible(f,self.override.currentIndex()==2)

    def material_options(self):
        from . import material_library
        self.families={k:dict(v) for k,v in pm.LIBRARY.items()}
        self.custom=material_library.records()
        self.families['Custom'].update({k:v['density'] for k,v in self.custom.items()})
        self.family=combo(list(self.families))
        self.grade=combo([])
        self.grade.setEditable(True)
        self.density=number(2700.,.00001)
        self.natural=W.QCheckBox('Apply natural appearance')
        self.options.addRow('Material',self.family)
        self.options.addRow('Grade or construction',self.grade)
        self.options.addRow('Density (kg/m³)',self.density)
        calc=W.QPushButton('Calculate density from sample…')
        calc.clicked.connect(lambda:sample(self.form,self.density))
        self.options.addRow(calc)
        self.options.addRow(self.natural)
        self.properties={}
        self.advanced=W.QGroupBox('Engineering properties')
        self.advanced.setCheckable(True)
        form=W.QFormLayout(self.advanced)
        labels=("Young's modulus","Poisson's ratio","Yield strength","Thermal conductivity","Specific heat",
                "Thermal expansion","HSS cutting speed","Carbide cutting speed","Unit cutting force","Chip thickness exponent")
        form.setRowWrapPolicy(W.QFormLayout.WrapLongRows)
        for label,(field,suffix) in zip(labels,pm.UNITS.items()):
            widget=W.QLineEdit()
            widget.setPlaceholderText(suffix or ('Ratio' if field=='PoissonRatio' else 'Exponent'))
            self.properties[field]=(widget,suffix)
            form.addRow(label,widget)
        self.extra=W.QPlainTextEdit()
        self.extra.setPlaceholderText('Finish = anodized\nThickness = 3 mm')
        self.extra.setMaximumHeight(78)
        self.extra.setTabChangesFocus(True)
        self.extra.textChanged.connect(self.schedule)
        form.addRow('Custom properties',self.extra)
        def expand(show):
            form.setRowVisible(self.extra,show)
            for widget,_ in self.properties.values():form.setRowVisible(widget,show)
        self.advanced.toggled.connect(expand)
        self.advanced.setChecked(False)
        expand(False)
        self.options.addRow(self.advanced)
        self.action=combo(['Assign to selected bodies','Assign to component bodies','Remove paint','New CAM job with material','New FEM analysis with material'])
        if self.mode==LIBRARY:
            self.action.setVisible(False)
            self.family.setCurrentText('Custom')
            self.family.setEnabled(False)
            self.options.addRow(W.QLabel('Save under a unique custom grade name.'))
        else:self.options.addRow('Action',self.action)
        self.family.currentTextChanged.connect(self.reload)
        self.grade.currentTextChanged.connect(self.preset)
        self.reload()

    def reload(self):
        self.grade.clear()
        self.grade.addItems(list(self.families[self.family.currentText()]))

    def preset(self):
        grade=self.grade.currentText()
        family=self.family.currentText()
        if grade in self.families[family]:
            self.density.setValue(self.families[family][grade])
            data=self.custom.get(grade,{}) if family=='Custom' else {}
            self.load_extra(data)
            for key,(widget,_) in self.properties.items():widget.setText(data.get('properties',{}).get(key,''))

    def load_extra(self,data):
        custom=data.get('custom',{})
        self.extra.setPlainText('\n'.join(f'{name} = {value}' for name,value in custom.items()))
        self.advanced.setChecked(bool(custom or data.get('properties')))

    def data(self):
        props={}
        if self.advanced.isChecked():
            for key,(field,suffix) in self.properties.items():
                text=field.text().strip()
                if not text:continue
                try:float(text)
                except ValueError:pass
                else:text=(text+' '+suffix).strip()
                pm.check_property(key,text)
                props[key]=text
        name=self.grade.currentText().strip()
        if not name:raise ValueError('Enter a material grade or name.')
        return dict(family=self.family.currentText(),grade=name,density=self.density.value(),
                    natural=self.natural.isChecked(),properties=props,
                    custom=pm.custom_properties(self.extra.toPlainText()) if self.advanced.isChecked() else {})

    def pending(self):
        if self.mode==MASS:return self.override.currentIndex()!=0
        if self.mode==LIBRARY:return True
        return bool(self.refs) or (not self.patch and self.action.currentIndex()==1)

    def settings(self):
        cfg=dict(mode=self.mode,orders=[box.currentText() for box in self.orders])
        if self.mode==sf.CAP:
            cfg.update(fullness=self.fullness.value(),yaw=self.tilt[0].value(),pitch=self.tilt[1].value())
        else:
            cfg.update(extents=[w.value() for w in self.extents],join=self.join.isChecked())
        return cfg

    def targets(self):
        return pm.results(self.owner) if self.action.currentIndex()==1 else [o for o,_ in self.refs]

    def check(self):
        if self.closed or not Gui.activeDocument() or self.view!=Gui.activeDocument().activeView():
            raise ValueError('The active view changed. Reopen this task.')
        owner,path=modeling._context(self.doc)
        if owner!=self.owner or tuple(path)!=tuple(self.path):
            raise ValueError('The active component changed. Reopen this task.')

    @task_selection.picked
    def addSelection(self,doc,name,sub,*args):
        if self.busy or self.closed or self.mode==LIBRARY:return
        self.busy=True
        try:
            self.check()
            obj=App.getDocument(doc).getObject(name)
            ref=planes.canonical(self.owner,[(obj,sub)])[0]
            if not self.patch:
                source=pm.obj_tip(ref[0])
                if source not in appearance.results(self.owner,True):
                    raise ValueError('Select an owned solid or sheet body.')
                ref=(source,'')
            if removing():self.refs=[r for r in self.refs if r!=ref]
            elif ref not in self.refs:self.refs.append(ref)
            if self.mode==MASS:self.scope.setCurrentIndex(2)
            if self.mode==ASSIGN and len(self.refs)==1:
                data=pm.assignment(ref[0])
                if data:
                    self.family.setCurrentText(data['family'])
                    self.grade.setCurrentText(data['grade'])
                    self.density.setValue(data['density'])
                    self.natural.setChecked(data.get('natural',False))
                    self.load_extra(data)
                    for k,(field,_) in self.properties.items():field.setText(data.get('properties',{}).get(k,''))
            Gui.Selection.removeSelection(doc,name,sub)
            self.fields()
        except Exception as e:self.status.setError(str(e))
        finally:self.busy=False

    def fields(self):
        self.sources.clear()
        for obj,sub in self.refs:
            label=obj.Label if self.patch else geometry_picker.caption(self.owner,obj)
            self.sources.addItem(label+(' / '+sub if sub else ''))
        self.picker.refresh()
        self.schedule()

    def remove(self):
        for row in sorted((self.sources.row(i) for i in self.sources.selectedItems()),reverse=True):self.refs.pop(row)
        self.fields()

    def clear(self):
        self.refs=[]
        self.fields()

    def reset(self):
        if self.mode==MASS:self.override.setCurrentIndex(0)
        elif self.patch:
            self.feature=None
            self.names.reset()
        self.clear()

    def schedule(self,*args):
        if not self.closed:self.scheduler.request()

    def clear_preview(self):
        if self.overlay is not None:
            scene=self.view.getSceneGraph()
            if scene.findChild(self.overlay)>=0:scene.removeChild(self.overlay)
            self.overlay=None

    def measure(self):
        selected=[o for o,_ in self.refs] if self.scope.currentIndex()==2 else None
        rows=pm.contributions(self.owner,selected,self.scope.currentIndex()==0)
        center=pm.center(rows)
        grams=sum(r.grams or 0 for r in rows)
        area=sum(r.area for r in rows)
        volume=sum(r.volume for r in rows)
        self.breakdown.clear()
        for r in rows:
            W.QTreeWidgetItem(self.breakdown,[r.name,'Missing' if r.grams is None else f'{r.grams:.3f}',
                                              f'{100*r.grams/grams:.1f}' if center is not None and r.grams else '—'])
        self.summary.setText(f'Volume  {volume:,.2f} mm³\nSurface area  {area:,.2f} mm²')
        if center is None:
            self.status.setText('Assign density to all solids to calculate CG.' if rows else 'Select bodies to measure.')
            return
        frame=self.frames[self.axes.currentIndex()]
        local=frame.Placement.inverse().multVec(center) if frame else center
        xyz=',  '.join(f'{v:.3f}' for v in local)
        self.summary.setText(self.summary.text()+f'\nMass  {grams:,.3f} g\nWeight  {grams*.00980665:,.4f} N\nCG (mm)  {xyz}')
        self.status.setText('References and excluded occurrences omitted.')
        if self.marker.isChecked():
            # CG normally lies inside a solid. Draw after the opaque scene.
            group=coin.SoAnnotation()
            style=coin.SoPickStyle()
            style.style=coin.SoPickStyle.UNPICKABLE
            group.addChild(style)
            move=coin.SoTranslation()
            move.translation.setValue(*tuple(self.world.multVec(center)))
            group.addChild(move)
            mat=coin.SoBaseColor()
            mat.rgb=(1.,.45,.02)
            group.addChild(mat)
            ball=coin.SoSphere()
            ball.radius=max(.1,volume**(1/3)*.04)
            group.addChild(ball)
            self.overlay=group

    def refresh(self):
        if self.closed or self.busy:return
        self.busy=True
        try:
            self.check()
            self.clear_preview()
            self.shared_panel.geometry_valid=True
            if self.mode==MASS:self.measure()
            elif self.patch:
                if not self.refs:self.status.setText('Select the boundary geometry.')
                else:
                    metrics={}
                    s=sf.evaluate(self.owner,self.refs,self.settings(),self.feature,metrics)
                    if self.preview.isChecked():self.overlay=scene_style.shape(self,s,self.world,Operation.NEW)
                    text=(f'Surface area  {s.Area:.2f} mm²\n'
                          f'Peak curvature  {metrics["curvature"]:.4g} /mm')
                    if any(box.currentText()!='G0' for box in self.orders):
                        text+=f'\nTangency error  {metrics["tangency"]:.3f}°'
                    if any(box.currentText()=='G2' for box in self.orders):
                        text+=f'\nG2 curvature gap  {metrics["gap"]:.4g} /mm'
                    self.status.setText(text)
            else:
                data=self.data()
                if self.mode==LIBRARY:self.status.setText('Save a reusable custom material in this profile.')
                else:
                    if self.action.currentIndex() in (3,4):
                        self.status.setText('A new native document will use a snapshot of one solid and its assigned material.')
                        return
                    v=sum(abs(o.Shape.Volume) for o in self.targets() if o.Shape.Solids)
                    self.status.setText(f'Estimated mass  {v*data["density"]/1e6:.3f} g' if self.targets() else 'Select one or more bodies.')
            if self.overlay is not None:self.view.getSceneGraph().addChild(self.overlay)
        except Exception as e:
            self.shared_panel.geometry_valid=False
            self.status.setError(str(e))
        finally:
            self.busy=False
            self.shared_panel.action_state()

    def commit(self):
        self.busy=True
        try:
            self.check()
            if self.patch:
                self.result=sf.save(self.owner,self.refs,self.settings(),self.names.value(),self.feature)
            elif self.mode==MASS:
                mode=self.override.currentIndex()
                pm.override(self.owner,self.grams.value() if mode in (1,2) else None,
                            [f.value() for f in self.coords] if mode==2 else None)
            elif self.mode==LIBRARY:
                from . import material_library
                material_library.save(self.data())
            else:
                mode=self.action.currentIndex()
                if mode==2:pm.reveal(self.owner,self.targets())
                elif mode in (3,4):
                    from . import material_library
                    self.result=material_library.transfer(self.owner,self.targets(),mode==3)
                else:pm.assign(self.owner,self.targets(),self.data())
            self.clear_preview()
            if panel._panel:panel._panel.refresh()
            return True
        except Exception as e:
            self.status.setError(str(e))
            return False
        finally:self.busy=False

    def reject(self):
        global _active
        if self.closed:return True
        self.closed=True
        self.scheduler.close()
        self.clear_preview()
        Gui.Selection.removeObserver(self)
        App.removeDocumentObserver(self)
        if _active is self:
            _active=None
            Gui.Control.closeDialog()
        panel.end_feature_task(self)
        self.deleteLater()
        return True

    def slotChangedObject(self,obj,prop):
        if self.mode==MASS and prop in ('Shape','Placement','LinkPlacement','PlusPhysicalMaterial','PlusMeasuredMass'):
            self.schedule()
    def slotDeletedDocument(self,doc):
        if doc in (self.doc,self.owner.Document):self.reject()
    def getStandardButtons(self):return 0
    def isAllowedAlterSelection(self):return True
    def isAllowedAlterView(self):return True
    def isAllowedAlterDocument(self):return False


def show(mode,feature=None):
    global _active
    if Gui.Control.activeDialog():raise ValueError('Finish the current task first.')
    initial=[(e.DocumentName,e.ObjectName,s) for e in Gui.Selection.getSelectionEx('*',0) for s in e.SubElementNames or ('',)]
    task=Task(mode,feature)
    _active=task
    try:
        Gui.Control.showDialog(task)
        panel.begin_feature_task(task)
        if not feature:
            for args in initial:task.addSelection(*args)
        task.refresh()
        return task
    except Exception:
        task.reject()
        raise


class Command:
    def __init__(self,name,icon):self.name,self.icon=name,icon
    def IsActive(self):
        return bool(App.ActiveDocument and not Gui.Control.activeDialog() and not Gui.activeDocument().getInEdit())
    def GetResources(self):
        return dict(MenuText=self.name,ToolTip=self.name+' in the active component',Pixmap=self.icon)
    def Activated(self):
        try:show(self.name)
        except Exception as e:
            from .thicken_task import show_error
            show_error(self.name,str(e))


def install():
    from . import material_texture, material_library
    material_texture.install()
    material_library.install()
    for name,icon in [(ASSIGN,'Std_SetAppearance'),(MASS,'Std_Measure'),(LIBRARY,'Material_Edit'),
                      (sf.CAP,'Surface_Filling'),(sf.BLEND,'Surface_GeomFillSurface')]:
        Gui.addCommand('FreeCADPlus_'+name.replace(' ',''),Command(name,icon))
