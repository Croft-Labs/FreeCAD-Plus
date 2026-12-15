# SPDX-License-Identifier: LGPL-2.1-or-later
"""Name review for immediate commands; execution stays in the native command."""
import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtWidgets
from . import document,editing,geometry,result_names,feature_visibility,panel,task_selection
from .task_status import TaskStatus

BASES={'Part_Cut':'Cut','Part_Fuse':'Fusion','Part_Common':'Common','Part_Section':'Section',
       'Part_Compound':'Compound','Part_CompoundFilter':'CompoundFilter',
       'Part_JoinConnect':'Connect','Part_JoinEmbed':'Embed','Part_JoinCutout':'Cutout',
       'Part_Slice':'Slice','Part_SliceApart':'Slice','Part_BooleanFragments':'BooleanFragments',
       'Part_XOR':'XOR','Part_Defeaturing':'Defeatured','Part_ExplodeCompound':'Exploded'}
_active=None
_running=None


def dispatch(command):
    global _active
    if _running is not None:return False
    if Gui.Control.activeDialog():return False
    if command in ('Part_Cut','Part_Fuse','Part_Common'):
        from . import boolean_task
        if boolean_task.dispatch({'Part_Cut':'Subtract','Part_Fuse':'Union','Part_Common':'Intersection'}[command]):
            return True
    try:
        task=OperationTask(command)
    except (ValueError,RuntimeError,ReferenceError) as error:
        task_selection.clear_native()
        QtWidgets.QMessageBox.warning(Gui.getMainWindow(),'Ineligible geometry',str(error))
        return True
    _active=task;Gui.Control.showDialog(_active)
    panel.begin_feature_task(task)
    return True


def completed(command):
    """Called before Command's outer AutoTransaction commits, including Python commands."""
    task=_running
    if task is None or command!=task.command:return
    try:finish(task)
    except Exception as error:
        task.error=str(error)
        raise


def _inputs(command, owner, obj, sub):
    """Use owned Body links for tips, with one removable entry per output."""
    if command != 'Part_Compound':
        return [(obj, (sub,))]
    from . import extrude_outputs
    feature = obj.getSubObject(sub, 1) if sub else obj
    body = feature.getParentGeoFeatureGroup()
    if (body is None or body.TypeId != 'PartDesign::Body' or body not in owner.Group
            or body.Tip != feature):
        return [(obj, (sub,))]
    # A face pick addresses one body. Only a whole-feature selection spans
    # all the independent results represented by its shared history row.
    outputs = ((feature,) if sub and not sub.endswith('.') else
               extrude_outputs.whole_outputs(owner, feature))
    return [(output.getParentGeoFeatureGroup(), ('',)) for output in outputs]


def _compound_appearance(result):
    """Initialize a new compound's faces from its members in native link order."""
    from . import appearance

    if result.TypeId != 'Part::Compound' or 'ShapeAppearance' not in result.ViewObject.PropertiesList:
        return
    # Part::Compound::execute skips duplicate links and retains source order.
    # Unmapped geometry should keep FreeCAD's native appearance.
    materials = []
    for source in dict.fromkeys(result.Links):
        if source.TypeId == 'PartDesign::Body':
            source = source.Tip
        if source is None or not source.isDerivedFrom('Part::Feature'):
            return
        if appearance.face_count(source):
            materials.extend(appearance.materials(source))
    if materials and len(materials) == appearance.face_count(result):
        result.ViewObject.ShapeAppearance = materials


def finish(task):
    created=[o for o in task.owner.Document.Objects if o.ID not in task.before]
    # Compound tools historically group results at the root. Keep geometric
    # output in the component, as the existing Slice Apart adapter already does.
    groups=[o for o in created if o.TypeId=='App::DocumentObjectGroup']
    for group in groups:group.Group=[]
    for obj in created:
        if hasattr(obj,'Shape') and not document.owned_path(task.owner,obj):task.owner.addObject(obj)
    for group in groups:task.owner.Document.removeObject(group.Name)
    objects=[o for o in document.history(task.doc,task.owner) if o.ID not in task.before]
    if len(objects)!=len(task.labels):raise ValueError('The operation produced '+str(len(objects))+' results instead of '+str(len(task.labels))+'. Reopen it to review their names.')
    for obj,label in zip(objects,task.labels):result_names.assign(obj,label)
    task.owner.Document.recompute();document.validate(task.owner.Document)
    if any(hasattr(o,'Shape') and (o.Shape.isNull() or 'Invalid' in o.State) for o in objects):
        raise ValueError('The operation did not produce valid results. Correct the inputs and retry.')
    if task.command == 'Part_Compound':
        for result in objects:
            _compound_appearance(result)
    task.results=objects
    feature_visibility.save_transaction(task._visibility_operation)


class OperationTask:
    def __init__(self,command):
        self.feature = None
        self.command=command;self.doc=App.ActiveDocument;self.owner,self.path=editing.context_path(self.doc)
        self.selection=[]
        for entry in Gui.Selection.getSelectionEx('',0):
            for sub in entry.SubElementNames or ('',):
                try:geometry.require_part_boolean_inputs(self.doc,[(entry.Object,sub)])
                except (ValueError,RuntimeError,ReferenceError):continue
                for ref in _inputs(command, self.owner, entry.Object, sub):
                    if ref not in self.selection:
                        self.selection.append(ref)
        if not self.selection:raise ValueError('Select eligible geometry in the edited component.')
        self.objects=list(dict.fromkeys(o.getSubObject(sub,1) if sub else o
                                       for o,subs in self.selection for sub in subs or ('',)))
        self.before={o.ID for o in self.owner.Document.Objects}
        self.form=QtWidgets.QWidget();self.form.setWindowTitle(Gui.Command.get(command).getInfo()['menuText'].replace('&',''))
        layout=QtWidgets.QVBoxLayout(self.form);layout.addWidget(QtWidgets.QLabel('Component: '+self.owner.Label))
        self.sources=sources=QtWidgets.QListWidget();sources.addItems([o.Label for o in self.objects]);sources.setMaximumHeight(130);layout.addWidget(sources)
        self.names=result_names.Names(layout,self.owner,section=True)
        labels=self.defaults();self.names.sync([(i,'Result name' if len(labels)==1 else 'Result '+str(i+1),name) for i,name in enumerate(labels)])
        self.status=TaskStatus('Ready. Names are saved with the operation in one Undo step.');layout.addWidget(self.status)
        layout.addStretch();self.results=[];self.closed=False
        from .task_panel.remaining import command
        command(self)
        self.busy=False
        Gui.Selection.addObserver(self,0)

    def refresh_inputs(self):
        self.objects=list(dict.fromkeys(o.getSubObject(sub,1) if sub else o
                          for o,subs in self.selection for sub in subs or ('',)))
        self.sources.clear()
        self.sources.addItems([obj.Label+(' / '+subs[0] if subs and subs[0] else '') for obj,subs in self.selection])
        if not self.selection:self.names.sync([]);self.status.setText('Select geometry for another operation.');return
        try:
            labels=self.defaults()
            self.names.sync([(i,'Result name' if len(labels)==1 else 'Result '+str(i+1),name) for i,name in enumerate(labels)])
            self.status.setText('Ready. Names are saved with the operation in one Undo step.')
        except (ValueError,RuntimeError,ReferenceError) as error:self.status.setError(str(error))

    def addSelection(self,doc,name,sub,*args):
        if self.closed or self.busy:return
        self.pick(doc,name,sub)

    @task_selection.picked
    def pick(self,doc,name,sub):
        try:
            from .selection_list import removing
            obj=App.getDocument(doc).getObject(name)
            geometry.require_part_boolean_inputs(self.doc,[(obj,sub)])
            for ref in _inputs(self.command, self.owner, obj, sub):
                if removing():self.selection=[r for r in self.selection if r!=ref]
                elif ref not in self.selection:self.selection.append(ref)
            self.refresh_inputs()
        except (ValueError,RuntimeError,ReferenceError) as error:self.status.setError(str(error))

    def remove_inputs(self):
        rows={self.sources.row(item) for item in self.sources.selectedItems()}
        self.selection=[ref for i,ref in enumerate(self.selection) if i not in rows];self.refresh_inputs()

    def clear_inputs(self):self.selection=[];self.refresh_inputs()

    def defaults(self):
        base=BASES[self.command]
        if self.command=='Part_ExplodeCompound':
            if len(self.objects)!=1:raise ValueError('Select one compound to explode.')
            return result_names.defaults(self.owner,[self.objects[0].Label+'.'+str(i) for i in range(len(self.objects[0].Shape.childShapes(False,False)))])
        if self.command=='Part_SliceApart':
            from BOPTools import SplitAPI
            if len(self.objects)<2:raise ValueError('Select a base and at least one slicing tool.')
            shape=SplitAPI.slice(self.objects[0].Shape,[o.Shape for o in self.objects[1:]],'Split')
            label=result_names.defaults(self.owner,[base])[0]
            return [label,*result_names.defaults(self.owner,[label+'.'+str(i) for i in range(len(shape.childShapes(False,False)))])]
        return result_names.defaults(self.owner,[base]*(len(self.objects) if self.command=='Part_Defeaturing' else 1))

    @feature_visibility.committing
    def commit(self):
        global _running
        self._visibility_operation = None
        self.busy=True
        try:
            if App.ActiveDocument!=self.doc or editing.context_path(self.doc)!=(self.owner,self.path):raise ValueError('The active component changed. Reopen the operation.')
            self.labels=self.names.values()
            self.before={o.ID for o in self.owner.Document.Objects};self.results=[];self.error=''
            Gui.Selection.clearSelection()
            for obj,subs in self.selection:
                for sub in subs or ('',):Gui.Selection.addSelection(obj,sub)
            _running=self
            self._visibility_operation = feature_visibility.before_transaction(self.owner.Document)
            Gui.runCommand(self.command)
            if not self.results:raise ValueError(self.error or 'The operation was not completed. Correct the inputs and retry.')
            feature_visibility.after_transaction(self._visibility_operation, True)
            self._visibility_operation = None
            return True
        except (ValueError,RuntimeError,ReferenceError) as error:
            self.status.setError(str(error));return False
        finally:
            feature_visibility.after_transaction(self._visibility_operation, False)
            _running=None
            self.busy=False

    def reject(self):
        global _active
        self.closed=True
        Gui.Selection.removeObserver(self)
        panel.end_feature_task(self)
        if _active is self:_active=None;Gui.Control.closeDialog()
        return True

    def getStandardButtons(self):return QtWidgets.QDialogButtonBox.Ok|QtWidgets.QDialogButtonBox.Cancel
    def isAllowedAlterDocument(self):return False
    def isAllowedAlterSelection(self):return True
