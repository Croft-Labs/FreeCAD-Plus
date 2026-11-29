# SPDX-License-Identifier: LGPL-2.1-or-later
import json,os,unittest
from pathlib import Path
import FreeCAD as App,FreeCADGui as Gui
from PySide6 import QtCore,QtTest,QtWidgets
from freecad_plus import document,hierarchy,editing,panel,display,isolation,assembly_ui,assembly_visibility as eyes

def settle():Gui.updateGui();QtTest.QTest.qWait(120)

class TestAssemblyVisibility(unittest.TestCase):
    def setUp(self):
        self.before=set(App.listDocuments());self.output=Path(os.environ['PLUS_TEST_DIR'])
        self.doc=document.new_document('AssemblyVisibility');self.root=document.validate(self.doc)
        self.owner=self.root.Definitions[0];self.owner.Label='Pump assembly';self.top=self.root.Group[0]
        self.parts=[];self.links=[]
        for i,name in enumerate(('Housing','Rotor','Drive unit','Cover','Seal','Inlet','Outlet','Guard')):
            part=hierarchy.create_definition(self.doc,name);part.newObject('Part::Box','Solid')
            link=hierarchy.add_instance(self.owner,part,App.Placement(App.Vector(i*20,0,0),App.Rotation()))
            display.set_state(self.owner,link,part_type='Full Component',shown=i<3)
            self.parts.append(part);self.links.append(link)
        self.children=[]
        for i,name in enumerate(('Coupling','Bearing')):
            part=hierarchy.create_definition(self.doc,name);part.newObject('Part::Box','Solid')
            link=hierarchy.add_instance(self.parts[2],part,App.Placement(App.Vector(i*20,20,0),App.Rotation()))
            display.set_state(self.parts[2],link,part_type='Full Component',shown=i==0);self.children.append(link)
        for part in self.root.Definitions:part.Origin.Visibility=False
        self.doc.recompute();editing.edit((self.top,));self.dock=panel.show_panel()
        self.dock.activate_assembly(self.owner,(self.top,));assembly_ui.set_all(self.dock,False)
        self.dock.tabs.setCurrentIndex(1);self.tree=self.dock.trees[1];self.tree.expandAll();settle()
        self.view=Gui.activeDocument().activeView()
        self.doc.clearUndos()

    def tearDown(self):
        Gui.Selection.clearSelection()
        for name in reversed(list(App.listDocuments())):
            if name not in self.before:App.closeDocument(name)
        settle()

    def top_item(self):return self.tree.topLevelItem(0)
    def row(self,link):return next(i for i in self.dock._maps[1].values() if i.data(0,panel._ROLE).kind=='occurrence' and i.data(0,panel._ROLE).path[-1]==panel.identity(link))
    def hit(self,x,y=1):return self.view.getObjectInfoRay(App.Vector(x+1,y,30),App.Vector(0,0,-1))
    def count(self):return sum(self.hit(i*20) is not None for i in range(8))
    def click(self,item):
        self.tree.scrollToItem(item);settle();rect=eyes.eye_rect(self.tree,item);self.assertIsNotNone(rect)
        QtTest.QTest.mouseClick(self.tree.viewport(),QtCore.Qt.LeftButton,pos=rect.center());settle()
    def snapshot(self):return [(o.Name,o.ID,o.Visibility) for o in self.doc.Objects]

    def test_root_three_zero_three_native_visibility_and_undo(self):
        self.assertEqual(self.count(),3);flags=[display.state(o) for o in self.links+self.children]
        before=self.snapshot();context=editing.context_path(self.doc);selected=self.tree.selectedItems();undo=self.doc.UndoCount
        self.click(self.top_item());self.assertFalse(display.state(self.owner)[1]);self.assertEqual(self.count(),0)
        self.assertTrue(self.top_item().isExpanded());self.assertEqual(flags,[display.state(o) for o in self.links+self.children])
        self.assertEqual(self.snapshot(),before);self.assertEqual(context,editing.context_path(self.doc));self.assertEqual(selected,self.tree.selectedItems())
        self.assertEqual(self.doc.UndoCount,undo+1)
        self.doc.undo();settle();self.assertEqual(self.count(),3)
        self.doc.redo();settle();self.assertEqual(self.count(),0)
        self.click(self.top_item());self.assertEqual(self.count(),3)
        self.assertEqual(flags,[display.state(o) for o in self.links+self.children])

    def test_nested_hide_disables_descendant_eyes_and_restores_choices(self):
        branch=self.row(self.links[2]);child=self.row(self.children[0]);self.assertIsNotNone(self.hit(40,21))
        states=[display.state(o) for o in self.children];self.click(branch)
        self.assertIsNone(self.hit(40,21));self.assertIsNone(self.hit(60,21))
        value=child.data(0,panel._ROLE+4);self.assertEqual(value[:2],(False,False));self.assertIn('Drive unit',value[2])
        undo=self.doc.UndoCount;self.click(child);self.assertEqual(self.doc.UndoCount,undo)
        self.click(branch);self.assertIsNotNone(self.hit(40,21));self.assertIsNone(self.hit(60,21))
        self.assertEqual(states,[display.state(o) for o in self.children])

    def test_active_descendant_cannot_escape_hidden_ancestor(self):
        editing.edit((self.top,self.links[2],self.children[0]));self.dock.refresh();settle()
        context=editing.context_path(self.doc);self.assertIsNotNone(self.hit(40,21))
        self.click(self.row(self.links[2]));self.assertIsNone(self.hit(40,21));self.assertEqual(editing.context_path(self.doc),context)
        self.click(self.row(self.links[2]));self.assertIsNotNone(self.hit(40,21))
        self.click(self.top_item());self.assertEqual(self.count(),0);self.assertIsNone(self.hit(40,21))
        self.click(self.top_item());self.assertIsNotNone(self.hit(40,21))

    def test_root_cannot_collapse_keyboard_refresh_and_nested_arrows(self):
        root=self.top_item();self.tree.setCurrentItem(root)
        for key in (QtCore.Qt.Key_Left,QtCore.Qt.Key_Minus):QtTest.QTest.keyClick(self.tree,key);settle();self.assertTrue(root.isExpanded())
        root.setExpanded(False);settle();self.assertTrue(root.isExpanded())
        self.tree.collapseAll();settle();self.assertTrue(root.isExpanded())
        branch=self.row(self.links[2]);branch.setExpanded(True);rect=eyes.eye_rect(self.tree,branch)
        point=QtCore.QPoint(rect.left()-self.tree.indentation()//2,rect.center().y())
        QtTest.QTest.mouseClick(self.tree.viewport(),QtCore.Qt.LeftButton,pos=point);settle();self.assertFalse(branch.isExpanded())
        self.dock.refresh();self.assertTrue(root.isExpanded());self.assertFalse(branch.isExpanded())
        self.tree.setCurrentItem(root);QtTest.QTest.keyClick(self.tree,QtCore.Qt.Key_Space);settle();self.assertFalse(display.state(self.owner)[1])
        QtTest.QTest.keyClick(self.tree,QtCore.Qt.Key_Space);settle();self.assertTrue(display.state(self.owner)[1])
        controls=self.tree.itemWidget(root,1).findChildren(QtWidgets.QToolButton);self.assertEqual(len(controls),4)

    def test_isolated_unused_root_respects_visibility(self):
        unused=hierarchy.create_definition(self.doc,'Unused assembly');hierarchy.add_instance(unused,self.parts[0])
        unused.Origin.Visibility=False;self.dock.refresh();self.dock.activate_assembly(unused)
        editing.edit_unused(self.doc,unused);self.dock.refresh();settle()
        session=isolation.current(self.view);self.assertIsNotNone(session)
        from pivy import coin
        self.click(self.top_item());self.assertEqual(session.preview.whichChild.getValue(),coin.SO_SWITCH_NONE)
        self.click(self.top_item());self.assertEqual(session.preview.whichChild.getValue(),coin.SO_SWITCH_ALL)

    def test_selected_assembly_below_hidden_parent_does_not_reveal_it(self):
        self.click(self.row(self.links[2]));self.dock.activate_assembly(self.parts[2],(self.top,self.links[2]));settle()
        self.assertIsNone(self.hit(40));self.assertIsNone(self.hit(40,21))
        self.assertEqual(self.top_item().data(0,panel._ROLE+4)[:2],(False,False))
        self.assertTrue(self.top_item().isExpanded())

    def test_repeated_occurrence_preserves_other_branch(self):
        other=hierarchy.add_instance(self.owner,self.parts[2],App.Placement(App.Vector(200,0,0),App.Rotation()))
        display.set_state(self.owner,other,part_type='Full Component');self.dock.refresh();settle()
        self.assertIsNotNone(self.hit(200,21));self.click(self.row(self.links[2]))
        self.assertIsNone(self.hit(40,21));self.assertIsNotNone(self.hit(200,21))
        self.assertTrue(display.state(other)[1]);self.assertTrue(display.state(self.children[0])[1])

    def test_save_hidden_root_without_rewriting_native_visibility(self):
        before=self.snapshot();self.click(self.top_item());document.save_document(self.doc,self.output/'assembly-visibility.cadprt')
        (self.output/'visibility-expected.json').write_text(json.dumps(dict(owner=self.owner.Name,top=self.top.Name,
            children=[o.Name for o in self.links],snapshot=before)))

    def test_imported_root_visibility_belongs_to_source(self):
        from freecad_plus import external
        source=document.new_document('ExternalAssembly');owner=document.validate(source).Definitions[0]
        owner.Label='External assembly';owner.Origin.Visibility=False
        part=hierarchy.create_definition(source,'External child');part.newObject('Part::Box','Solid');part.Origin.Visibility=False
        child=hierarchy.add_instance(owner,part);source.recompute()
        document.save_document(source,self.output/'ExternalAssembly.cadprt')
        App.setActiveDocument(self.doc.Name);document.save_document(self.doc,self.output/'VisibilityHost.cadprt')
        external.import_file(self.doc,source)
        link=hierarchy.add_instance(self.owner,owner,App.Placement(App.Vector(300,0,0),App.Rotation()))
        self.dock.refresh();self.dock.activate_assembly(owner,(self.top,link));settle()
        context=editing.context_path(self.doc);host_flags={o.Name:display.state(o) for o in self.doc.Objects};source_undo=source.UndoCount
        self.assertIsNotNone(self.hit(300));self.click(self.top_item());self.assertIsNone(self.hit(300))
        # Native cross-document links can join the transaction in the host;
        # only the source definition receives authored visibility changes.
        self.assertEqual({o.Name:display.state(o) for o in self.doc.Objects},host_flags)
        self.assertEqual(source.UndoCount,source_undo+1)
        self.assertTrue(display.state(child)[1]);self.assertTrue(display.state(link)[1])
        self.assertEqual(editing.context_path(self.doc),context)
        source.undo();settle();self.assertIsNotNone(self.hit(300))
        source.redo();settle();self.assertIsNone(self.hit(300));document.save_document(source)

    def test_visibility_menu_obeys_inherited_hiding(self):
        from TestInstanceDisplay import TestInstanceDisplay
        editing.edit((self.top,self.links[2],self.children[0]));self.dock.refresh();settle()
        entries=TestInstanceDisplay.menu(self,self.top_item())
        choices=next(children for title,enabled,children in entries if title=='Visibility')
        self.assertTrue(next(enabled for title,enabled,children in choices if title=='Hidden'))
        self.click(self.top_item())
        entries=TestInstanceDisplay.menu(self,self.row(self.children[0]))
        choices=next(children for title,enabled,children in entries if title=='Visibility')
        self.assertTrue(all(not enabled for title,enabled,children in choices))


def verify_fresh_process(directory):
    out=Path(directory);expected=json.loads((out/'visibility-expected.json').read_text())
    doc=document.open_document(out/'assembly-visibility.cadprt');owner=doc.getObject(expected['owner'])
    settle();dock=panel.show_panel();dock.refresh();settle()
    dock.activate_assembly(owner,(doc.getObject(expected['top']),));settle()
    assert [(o.Name,o.ID,o.Visibility) for o in doc.Objects]==[tuple(v) for v in expected['snapshot']]
    assert [display.state(doc.getObject(n))[1] for n in expected['children']]==[True]*3+[False]*5
    assert not display.state(owner)[1]
    view=Gui.activeDocument().activeView()
    def count():return sum(view.getObjectInfoRay(App.Vector(i*20+1,1,30),App.Vector(0,0,-1)) is not None for i in range(8))
    assert count()==0
    eyes.toggle(dock,dock.trees[1].topLevelItem(0).data(0,panel._ROLE));settle();assert count()==3
    return True
