# SPDX-License-Identifier: LGPL-2.1-or-later
import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtWidgets,QtCore,QtTest
from freecad_plus import document,hierarchy,external,part_copy,file_actions,variables,quantity_links


class TestPartCopy(unittest.TestCase):
    def setUp(self):
        self.before=set(App.listDocuments())
        self.doc=document.new_document('CopyHost');self.root=document.validate(self.doc)
        self.source=self.root.Definitions[0];self.source.Label='Bracket'
        self.body=self.source.newObject('PartDesign::Body','Body')
        self.sketch=self.body.newObject('Sketcher::SketchObject','Profile')
        self.sketch.addGeometry(Part.Circle(App.Vector(),App.Vector(0,0,1),2),False)
        self.pad=self.body.newObject('PartDesign::Pad','Pad');self.pad.Profile=self.sketch;self.pad.Length=5
        self.doc.recompute()
        self.output=Path(os.environ['PLUS_TEST_DIR']);self.output.mkdir(exist_ok=True)

    def tearDown(self):
        Gui.Selection.clearSelection()
        for name in reversed(list(App.listDocuments())):
            if name not in self.before:App.closeDocument(name)

    def copied_pad(self,part):return next(o for o in part.OutListRecursive if o.TypeId=='PartDesign::Pad')

    def test_plus_extrude_revolve_copy_recompute_outside_active_component(self):
        from freecad_plus import editing,extrusion,revolution,planes
        editing.edit((self.root.Group[0],))
        profile=self.source.newObject('Sketcher::SketchObject','ExtrudeProfile')
        profile.addGeometry(Part.Circle(App.Vector(5,0,0),App.Vector(0,0,1),1));self.doc.recompute()
        ext=extrusion.save(self.doc,[(profile,'')],{},dict(extrusion.DEFAULTS,length=4))
        turn=self.source.newObject('Sketcher::SketchObject','RevolveProfile')
        turn.addGeometry(Part.Circle(App.Vector(5,0,0),App.Vector(0,0,1),1));self.doc.recompute()
        rev=revolution.save(self.doc,[(turn,'')],{},dict(revolution.DEFAULTS,angle=180))
        unrelated=hierarchy.create_definition(self.doc,'Unrelated')
        occurrence=hierarchy.add_instance(self.root,unrelated);editing.edit((occurrence,))
        def camera_pose():
            node=Gui.activeDocument().activeView().getCameraNode()
            return (tuple(node.position.getValue()),tuple(node.orientation.getValue().getValue()),node.height.getValue())
        context=editing.context_path(self.doc);camera=camera_pose()
        before=set(self.doc.Objects);copied=part_copy.copy(self.doc,self.source,'Combined copy')
        self.assertEqual(editing.context_path(self.doc),context)
        self.assertEqual(camera_pose(),camera)
        self.assertFalse(any('Invalid' in o.State for o in set(self.doc.Objects)-before))
        for engine,original,field,value in ((extrusion,ext,'length',7),(revolution,rev,'angle',90)):
            clone=next(o for o in copied.OutListRecursive if getattr(o,engine.VERSION,0)==1)
            old_shape=original.Shape.copy();setattr(clone,engine.PREFIX+field,value);self.doc.recompute()
            self.assertEqual(getattr(clone,engine.ERROR),'');self.assertTrue(clone.Shape.isValid())
            self.assertAlmostEqual(original.Shape.Volume,old_shape.Volume)
            self.assertNotAlmostEqual(clone.Shape.Volume,old_shape.Volume)
            # Stored validation still rejects foreign sources; interactive picks
            # still require the actively edited component.
            with self.assertRaises(ValueError):
                engine.validate(copied,[(profile,'')],engine.references(clone),engine.settings(clone),clone,stored=True)
            with self.assertRaises(ValueError):
                engine.validate(copied,planes.flatten(clone.ProfileReferences),engine.references(clone),engine.settings(clone),clone)
        name=copied.Name;path=self.output/'combined-copy.cadprt';document.save_document(self.doc,path)
        App.closeDocument(self.doc.Name);self.doc=document.open_document(path);copied=self.doc.getObject(name)
        for obj in copied.OutListRecursive:
            if getattr(obj,'PlusExtrudeVersion',0) or getattr(obj,'PlusRevolveVersion',0):obj.touch()
        self.doc.recompute();self.assertFalse(any('Invalid' in o.State for o in copied.OutListRecursive))

    def test_copy_keeps_sketch_properties_and_named_diameter_expression(self):
        import Sketcher
        with document.transaction(self.doc, 'Bind diameter to sketch property'):
            self.sketch.addProperty('App::PropertyLength', 'PitchLength')
            self.sketch.PitchLength = 12
            self.sketch.addProperty('App::PropertyInteger', 'ToothCount')
            self.sketch.ToothCount = 20
            index = self.sketch.addConstraint(Sketcher.Constraint('Diameter', 0, 12.))
            self.sketch.renameConstraint(index, 'Envelope')
            self.sketch.setExpression('Constraints.Envelope', 'PitchLength')
        copied = part_copy.copy(self.doc, self.source, 'Independent profile')
        pad = self.copied_pad(copied)
        profile = pad.Profile[0]
        with document.transaction(self.doc, 'Resize the copied profile'):
            profile.PitchLength = 17
        self.assertEqual(profile.ToothCount, 20)
        self.assertEqual(profile.ExpressionEngine, self.sketch.ExpressionEngine)
        # Display tessellation can undershoot a circle's diameter. Check the
        # exact driving dimension and the resulting solid independently.
        self.assertAlmostEqual(self.sketch.getDatum(index).Value, 12)
        self.assertAlmostEqual(profile.getDatum(index).Value, 17)
        self.assertAlmostEqual(pad.Shape.Volume / self.pad.Shape.Volume, (17 / 12) ** 2)
        self.assertTrue(pad.Shape.isValid())

    def test_native_history_independence_undo_redo(self):
        before=set(self.doc.Objects);instances=list(self.root.Group);count=self.doc.UndoCount
        copied=part_copy.copy(self.doc,self.source,'Bracket variant');pad=self.copied_pad(copied)
        self.assertEqual(copied.Label,'Bracket variant');self.assertEqual(list(self.root.Group),instances)
        self.assertEqual(self.doc.UndoCount,count+1);self.assertNotEqual(pad.Profile[0],self.sketch)
        self.assertTrue(pad.Shape.isValid());self.assertFalse(copied.Visibility)
        with document.transaction(self.doc,'Edit copy'):pad.Length=8
        self.assertAlmostEqual(pad.Shape.Volume/self.pad.Shape.Volume,8/5)
        with document.transaction(self.doc,'Edit original'):self.pad.Length=3
        self.assertEqual(pad.Length.Value,8)
        self.doc.undo();self.doc.undo();self.doc.undo();self.assertEqual(set(self.doc.Objects),before)
        self.doc.redo();self.assertEqual(len(self.root.Definitions),2)

    def test_shared_children_and_materials_mesh(self):
        import Mesh
        child=hierarchy.create_definition(self.doc,'Spacer')
        mesh=child.newObject('Mesh::Feature','Mesh');mesh.Mesh=Mesh.Mesh([((0,0,0),(1,0,0),(0,1,0))])
        mesh.ViewObject.ShapeColor=(.2,.4,.6);mesh.Placement.Base=App.Vector(1,2,3)
        for x in (10,20):hierarchy.add_instance(self.source,child,App.Placement(App.Vector(x,0,0),App.Rotation()))
        from freecad_plus import appearance
        appearance.apply(self.source,[(self.pad,None)],color=(.7,.3,.2));self.doc.recompute()
        copied=part_copy.copy(self.doc,self.source,'Bracket copy');links=[o for o in copied.Group if o.TypeId=='App::Link']
        self.assertEqual([o.LinkPlacement.Base.x for o in links],[10,20])
        self.assertEqual(links[0].LinkedObject,links[1].LinkedObject);self.assertNotEqual(links[0].LinkedObject,child)
        other=next(o for o in links[0].LinkedObject.Group if o.TypeId=='Mesh::Feature')
        self.assertEqual(other.Mesh.CountFacets,1);self.assertEqual(other.Placement,mesh.Placement)
        self.assertEqual(tuple(other.ViewObject.ShapeColor),tuple(mesh.ViewObject.ShapeColor))
        self.assertEqual([tuple(m.DiffuseColor) for m in appearance.materials(self.copied_pad(copied))],
                         [tuple(m.DiffuseColor) for m in appearance.materials(self.pad)])

    def test_names_and_rollback(self):
        before=set(self.doc.Objects);undo=self.doc.UndoCount
        for name in ('','  '):
            with self.assertRaises(ValueError):part_copy.copy(self.doc,self.source,name)
        self.assertEqual(set(self.doc.Objects),before);self.assertEqual(undo,self.doc.UndoCount)
        part_copy.copy(self.doc,self.source,part_copy.default_name(self.doc,self.source))
        self.assertEqual(part_copy.default_name(self.doc,self.source),'Bracket copy (2)')
        before=set(self.doc.Objects);undo=self.doc.UndoCount
        with patch.object(part_copy,'remap_metadata',side_effect=ValueError('unsupported reference')):
            with self.assertRaises(ValueError):part_copy.copy(self.doc,self.source,'Failed copy')
        self.assertEqual(set(self.doc.Objects),before);self.assertEqual(undo,self.doc.UndoCount)

    def test_variables_and_saved_dimension_references(self):
        draft=variables.Draft(self.doc,self.source);row=draft.add('Depth','5 mm')
        with document.transaction(self.doc,'Variables'):draft.apply()
        row=next(r for r in variables.rows(self.doc) if r['name']=='Depth')
        ref=variables.ref(row,self.doc);units={'@reference:Length':json.dumps(ref),'Length':'mm'}
        from freecad_plus.quantity_fields import save
        with document.transaction(self.doc,'Bind'):save(self.pad,units)
        copied=part_copy.copy(self.doc,self.source,'Parametric copy');pad=self.copied_pad(copied)
        rows=variables.rows(self.doc);self.assertEqual(len(rows),2)
        self.assertEqual(len({r['id'] for r in rows}),2);self.assertEqual(len({r['name'] for r in rows}),2)
        clone=next(r for r in rows if r['id']!=row['id'])
        ref=json.loads(pad.QuantityPresentationUnits['@reference:Length'])
        self.assertEqual(ref['object'],clone['object']);self.assertEqual(ref['variable'],clone['id'])
        self.assertEqual(quantity_links.resolve(ref,self.doc,pad)[0].Name,clone['object'])
        with document.transaction(self.doc,'Change copied variable'):setattr(self.doc.getObject(clone['object']),clone['property'],9)
        self.assertEqual(pad.Length.Value,9);self.assertEqual(self.pad.Length.Value,5)
        draft=variables.Draft(self.doc);draft.rename(clone['id'],'CopyDepth')
        with document.transaction(self.doc,'Rename copied variable'):draft.apply()
        self.assertEqual(self.pad.Length.Value,5);self.assertEqual(pad.Length.Value,9)
        document.save_document(self.doc,self.output/'variable-copy.cadprt')

    def test_imported_source_targets_host_and_remains_independent(self):
        document.save_document(self.doc,self.output/'Original.cadprt')
        host=document.new_document('Destination');document.validate(host).Definitions[0].Label='Destination'
        document.save_document(host,self.output/'Destination.cadprt');external.import_file(host,self.doc)
        before=Path(self.doc.FileName).read_bytes();objects=[(o.Name,o.ID) for o in self.doc.Objects]
        copied=part_copy.copy(host,self.source,'Imported copy');pad=self.copied_pad(copied)
        self.assertEqual(copied.Document,host);self.assertTrue(all(o.Document==host for o in copied.OutListRecursive))
        pad.Length=8;host.recompute();self.assertEqual(self.pad.Length.Value,5)
        self.assertEqual(before,Path(self.doc.FileName).read_bytes());self.assertEqual(objects,[(o.Name,o.ID) for o in self.doc.Objects])
        document.save_document(host,self.output/'imported-copy.cadprt')

    def test_dialog_name_only_cancel_and_validation(self):
        from freecad_plus.part_copy_ui import CopyPartDialog
        before=set(self.doc.Objects);undo=self.doc.UndoCount
        form=CopyPartDialog(self.doc,self.source,lambda:None)
        self.assertEqual(form.source_label.text(),'Copying: Bracket')
        self.assertEqual(form.source_label.textFormat(),QtCore.Qt.PlainText)
        self.assertTrue(form.source_label.wordWrap())
        self.assertEqual(len(form.findChildren(QtWidgets.QLineEdit)),1)
        self.assertFalse(form.findChildren(QtWidgets.QCheckBox));self.assertFalse(form.findChildren(QtWidgets.QListWidget))
        self.assertEqual(form.name.text(),'Bracket copy');form.name.setText(' bracket ')
        self.assertTrue(form.create.isEnabled())
        form.name.setText(' ');self.assertFalse(form.create.isEnabled())
        form.name.setText('Variant');self.assertTrue(form.create.isEnabled())
        form.reject();self.assertEqual(set(self.doc.Objects),before);self.assertEqual(undo,self.doc.UndoCount)
        form=CopyPartDialog(self.doc,self.source,lambda:None);form.accept()
        self.assertEqual(form.result(),QtWidgets.QDialog.Accepted);self.assertEqual(form.copied.Label,'Bracket copy')

    def test_stale_dialog_and_pending_transaction_rejected(self):
        from freecad_plus.part_copy_ui import CopyPartDialog
        def stale():raise ValueError('The active file changed; reopen Copy part')
        before=set(self.doc.Objects);form=CopyPartDialog(self.doc,self.source,stale);form.accept()
        self.assertIsNone(form.copied);self.assertEqual(set(self.doc.Objects),before);form.reject()
        self.doc.openTransaction('Pending')
        try:
            with self.assertRaises(ValueError):part_copy.copy(self.doc,self.source,'Variant')
        finally:self.doc.abortTransaction()

    def test_expression_metadata_and_imported_variables(self):
        from freecad_plus.quantity_fields import save
        draft=variables.Draft(self.doc,self.source);draft.add('Height','5 mm')
        with document.transaction(self.doc,'Variables'):draft.apply()
        row=next(r for r in variables.rows(self.doc) if r['name']=='Height')
        expr=row['object']+'.'+row['property']+' * 2'
        ref=dict(document=str(self.doc.Uid),expression=expr,entered=expr,context=self.pad.Name)
        with document.transaction(self.doc,'Formula'):save(self.pad,{'@reference:Length':json.dumps(ref)})
        document.save_document(self.doc,self.output/'FormulaOriginal.cadprt')
        host=document.new_document('FormulaHost');document.validate(host).Definitions[0].Label='Formula host'
        document.save_document(host,self.output/'FormulaHost.cadprt');external.import_file(host,self.doc)
        copied=part_copy.copy(host,self.source,'Formula copy');pad=self.copied_pad(copied)
        ref=json.loads(pad.QuantityPresentationUnits['@reference:Length'])
        self.assertEqual(ref['document'],str(host.Uid));self.assertEqual(ref['context'],pad.Name)
        self.assertEqual(quantity_links.resolve(ref,host,pad)[2].Value,10)
        var=next(r for r in variables.rows(host) if r['name']=='Height')
        with document.transaction(host,'Change copied formula'):setattr(host.getObject(var['object']),var['property'],8)
        self.assertEqual(pad.Length.Value,16);self.assertEqual(self.pad.Length.Value,10)

    def test_actual_menu_and_panel_context_preserved(self):
        from freecad_plus import panel,editing,part_copy_ui
        dock=panel.show_panel();dock.refresh();dock.tabs.setCurrentIndex(0)
        tree=dock.trees[0];tree.expandAll()
        item=next(i for i in dock._maps[0].values() if i.data(0,panel._ROLE).kind=='model' and i.data(0,panel._ROLE).ref==panel.identity(self.source))
        tree.setCurrentItem(item);row=item.data(0,panel._ROLE)
        before_context=editing.context_path(self.doc);camera=Gui.activeDocument().activeView().getCamera()
        original=QtWidgets.QMenu;labels=[]
        class Menu(original):
            def exec_(self,*args):
                labels.extend(a.text() for a in self.actions() if not a.isSeparator())
                action=next(a for a in self.actions() if a.text()=='Copy part…')
                action.trigger();return action
        def accept(form):
            form.name.setText('Menu copy');form.accept();return form.result()
        with patch.object(QtWidgets,'QMenu',Menu),patch.object(part_copy_ui.CopyPartDialog,'exec',accept):
            dock._menu(tree,tree.visualItemRect(item).center())
        self.assertLess(labels.index('Add to active component…'),labels.index('Copy part…'))
        self.assertLess(labels.index('Copy part…'),labels.index('Open in new window'))
        copied=next(p for p in self.root.Definitions if p.Label=='Menu copy')
        self.assertEqual(editing.context_path(self.doc),before_context)
        self.assertEqual(Gui.activeDocument().activeView().getCamera(),camera)
        self.assertEqual(dock.tabs.currentIndex(),0)
        self.assertEqual(tree.currentItem().data(0,panel._ROLE).ref,panel.identity(copied))

    def test_named_dependency_collision_is_resolved(self):
        child=hierarchy.create_definition(self.doc,'Child');hierarchy.add_instance(self.source,child)
        copied=part_copy.copy(self.doc,self.source,'Child (2)')
        copied_child=next(o.LinkedObject for o in copied.Group if o.TypeId=='App::Link')
        self.assertEqual(copied.Label,'Child (2)');self.assertEqual(copied_child.Label,'Child (3)')

    def test_plus_boolean_history_and_references(self):
        from freecad_plus import boolean,editing
        editing.edit((self.root.Group[0],))
        body=self.source.newObject('PartDesign::Body','ToolBody');tool=body.newObject('PartDesign::Feature','Tool')
        tool.Shape=Part.makeBox(1,1,10);self.doc.recompute()
        result=boolean.save(self.doc,[(tool,'')],{'target':(self.pad,'')},dict(boolean.DEFAULTS,kind='Subtract'))
        copied=part_copy.copy(self.doc,self.source,'Boolean copy')
        copy_result=next(o for o in copied.OutListRecursive if getattr(o,'PlusBooleanVersion',0)==1)
        self.assertTrue(copy_result.Shape.isValid());self.assertEqual(copy_result.BooleanError,'')
        self.assertNotEqual(copy_result.Target,result.Target)
        self.assertAlmostEqual(copy_result.Shape.Volume,result.Shape.Volume)
        states=json.loads(copy_result.BooleanVisibility)
        self.assertTrue(all(self.doc.getObject(n).ID==state[0] for n,state in states.items()))
        document.save_document(self.doc,self.output/'boolean-copy.cadprt')

    def test_pattern_recipe_references_and_group_identity(self):
        from freecad_plus import transforms,editing
        editing.edit((self.root.Group[0],))
        draft=variables.Draft(self.doc,self.source);draft.add('Pitch','10 mm')
        with document.transaction(self.doc,'Variables'):draft.apply()
        row=next(r for r in variables.rows(self.doc) if r['name']=='Pitch')
        step=dict(kind='Linear pattern',axis=0,count=2,value=10,measure=0,
                  units={'@reference:value':json.dumps(variables.ref(row,self.doc))})
        results=transforms.save(self.doc,[(self.pad,'')],[step],False)
        copied=part_copy.copy(self.doc,self.source,'Pattern copy')
        outputs=[o for o in copied.OutListRecursive if 'TransformGroup' in o.PropertiesList]
        self.assertEqual(len(outputs),2);self.assertEqual(len({o.TransformGroup for o in outputs}),1)
        self.assertNotEqual(outputs[0].TransformGroup,results[0].TransformGroup)
        values=transforms.settings(outputs[0]);ref=json.loads(values[0]['units']['@reference:value'])
        source,prop,value=quantity_links.resolve(ref,self.doc,outputs[0])
        self.assertNotEqual(source.Name,row['object'])
        with document.transaction(self.doc,'Change copied pitch'):setattr(source,prop,15)
        self.assertEqual(transforms.settings(outputs[0])[0]['value'],15)
        self.assertEqual(transforms.settings(results[0])[0]['value'],10)
        with self.assertRaises(ValueError):
            transforms.evaluate(copied,[(self.pad,'')],[step],False,outputs[0],stored=True)
        document.save_document(self.doc,self.output/'pattern-copy.cadprt')


def verify_fresh_process(directory):
    path=Path(directory)
    doc=document.open_document(path/'variable-copy.cadprt');doc.recompute()
    rows=variables.rows(doc);assert len({r['id'] for r in rows})==2
    copy=next(p for p in document.validate(doc).Definitions if p.Label=='Parametric copy')
    pad=next(o for o in copy.OutListRecursive if o.TypeId=='PartDesign::Pad')
    assert pad.Length.Value==9 and pad.Shape.isValid()
    ref=json.loads(pad.QuantityPresentationUnits['@reference:Length']);assert quantity_links.resolve(ref,doc,pad)[2].Value==9
    doc=document.open_document(path/'boolean-copy.cadprt');doc.recompute()
    results=[o for o in doc.Objects if getattr(o,'PlusBooleanVersion',0)==1]
    assert len(results)==2 and all(o.Shape.isValid() and not o.BooleanError for o in results)
    from freecad_plus import transforms
    doc=document.open_document(path/'pattern-copy.cadprt')
    for obj in doc.Objects:
        if 'TransformGroup' in obj.PropertiesList:obj.touch()
    doc.recompute()
    results=[o for o in doc.Objects if 'TransformGroup' in o.PropertiesList]
    assert len(results)==4 and all(o.Shape.isValid() and not o.GeometryError for o in results)
    assert sorted(transforms.settings(o)[0]['value'] for o in results)==[10,10,15,15]
    return True
