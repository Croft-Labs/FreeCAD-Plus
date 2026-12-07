# SPDX-License-Identifier: LGPL-2.1-or-later
"""Optional guide collector; the common modeling panel owns lifecycle/preview."""
import FreeCAD as App
import FreeCADGui as Gui
from PySide6 import QtWidgets
from . import document, loft, loft_profiles, loft_guides, planes, task_selection
from .selection_list import reference_key
from .task_panel import ReferenceCollector, Issue
from .task_panel.controls import GeometryField


class LoftGuides:
    def install_profile_collector(self):
        super().install_profile_collector()
        layout=self.form.layout();self.guide_section=self.section(layout,'Guide curves · optional')
        layout.removeWidget(self.guide_section);layout.insertWidget(layout.indexOf(self.curve_section)+1,self.guide_section)
        hint=QtWidgets.QLabel('Select sketch curves or 3D Curves. Each guide must intersect every selected profile contour. Use at least two guides.');hint.setWordWrap(True)
        self.guide_section.layout.addWidget(hint)
        picker=GeometryField('Guide curves',ReferenceCollector(key=reference_key),describe=self.describe_guide)
        self.pickers['guides']=picker;self.guide_section.layout.addWidget(picker)
        picker.field.setObjectName('LoftGuideCurves');self.guides=picker.field
        picker.activated.connect(lambda:self.activate_picker('guides'))
        picker.changed.connect(lambda:self.picker_changed('guides'))
        self.guide_detail=QtWidgets.QLabel('No guides: use the standard Loft.');self.guide_detail.setWordWrap(True)
        self.guide_section.layout.addWidget(self.guide_detail)
        picker.field.currentRowChanged.connect(self.guide_selected)
        help_text=QtWidgets.QLabel('Missing an intersection? Finish or cancel this task, then edit the sketch or use Modeling → Surface → 3D Curve. Guided patches meet positionally; tangent continuity is not enforced.')
        help_text.setWordWrap(True);self.guide_section.layout.addWidget(help_text)

    def guide_checks(self,ref):
        if ref[0] is None:return ['Guide source is missing.']
        try:guide=loft_guides.Chain(planes.shape(self.owner,ref),'Guide')
        except Exception as error:return [str(error)]
        result=[]
        for i,row in enumerate(self.profile_rows):
            try:
                if row['source'] is None:raise ValueError('Select a profile.')
                shapes=loft.section_shapes(self.owner,row['source'],self.output(),None if self._legacy_profiles else row['curves'])
                if len(shapes)!=1:raise ValueError('Select one contour.')
                loft_guides.crossing(loft_guides.Chain(shapes[0],'Profile'),guide)
                result.append(f'Profile {i+1}: intersects')
            except Exception as error:result.append(f'Profile {i+1}: {error}')
        return result

    def describe_guide(self,ref):
        if ref[0] is None:return 'Missing guide source'
        checks=self.guide_checks(ref);count=sum(line.endswith(': intersects') for line in checks)
        return self.describe(ref)+f' · {count}/{len(self.profile_rows)} profiles'

    def guide_selected(self,index):
        if not hasattr(self,'guide_detail'):return
        refs=loft_guides.references(self.links)
        self.guide_detail.setText('\n'.join(self.guide_checks(refs[index])) if 0<=index<len(refs) else
                                 'Select a guide to inspect its profile intersections.' if refs else 'No guides: use the standard Loft.')

    def picker_references(self,key):
        return loft_guides.references(self.links) if key=='guides' else super().picker_references(key)

    def picker_changed(self,key):
        if key!='guides':return super().picker_changed(key)
        loft_guides.replace(self.links,list(self.pickers[key].collector.references))
        self.refresh_fields();self.pick='guides';self.changed()

    def refresh_fields(self):
        pick=getattr(self,'pick',None)
        super().refresh_fields()
        if pick=='guides':self.pick=pick
        if hasattr(self,'guide_detail'):self.guide_selected(self.guides.currentRow())

    def input_references(self):
        return super().input_references()+[ref for ref in loft_guides.references(self.links) if ref[0] is not None]

    def selection_section(self):
        return 'Guide curves · optional' if self.pick=='guides' else super().selection_section()

    def geometry_issue(self,error):
        return Issue(str(error),'Guide curves · optional') if isinstance(error,loft_guides.GuideError) else super().geometry_issue(error)

    @task_selection.picked
    def addSelection(self,doc,name,sub,*args):
        if self.closed:return
        if self.pick!='guides':return super().addSelection(doc,name,sub,*args)
        try:
            self.check();ref=planes.canonical(self.owner,[(App.getDocument(doc).getObject(name),sub)])[0]
            document.require_predecessors(self.owner,self.feature,[ref])
            loft_guides.Chain(planes.shape(self.owner,ref),'Guide')
            self.pickers['guides'].accept_pick(ref)
        except Exception as error:self.errors.present((Issue(str(error),'Guide curves · optional'),))
        finally:Gui.Selection.removeSelection(doc,name,sub)
