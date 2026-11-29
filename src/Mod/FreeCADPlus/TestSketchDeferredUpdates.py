# SPDX-License-Identifier: LGPL-2.1-or-later
"""Sketch edit sessions retain downstream results until the native editor exits."""
import json,os,unittest
from pathlib import Path
import FreeCAD as App,FreeCADGui as Gui,Part
from PySide6 import QtTest
from freecad_plus import document,modeling,extrusion,panel

def settle():Gui.updateGui();QtTest.QTest.qWait(120)

def rectangle(sketch,width=10):
    for i in reversed(range(sketch.GeometryCount)):sketch.delGeometry(i)
    points=[App.Vector(0,0,0),App.Vector(width,0,0),App.Vector(width,10,0),App.Vector(0,10,0)]
    sketch.addGeometry([Part.LineSegment(points[i],points[(i+1)%4]) for i in range(4)],False)

class Recomputed:
    def __init__(self):self.objects=[]
    def slotRecomputedObject(self,obj):self.objects.append((obj.Document.Name,obj.Name))

class TestSketchDeferredUpdates(unittest.TestCase):
    def setUp(self):
        if 'PLUS_TEST_DIR' not in os.environ:self.skipTest('Requires an isolated native profile')
        self.before=set(App.listDocuments());self.out=Path(os.environ['PLUS_TEST_DIR'])
        Gui.activateWorkbench('PartDesignWorkbench')
        self.doc=document.new_document('DeferredSketch');self.owner=document.validate(self.doc).Definitions[0]
        self.sketch=modeling.new_sketch(self.doc);rectangle(self.sketch);self.doc.recompute()
        self.feature=extrusion.save(self.doc,[(self.sketch,'')],{},dict(extrusion.DEFAULTS,length=5))
        self.mirror=self.owner.newObject('Part::Mirroring','DownstreamMirror');self.mirror.Source=self.feature.getParentGeoFeatureGroup()
        self.mirror.Normal=App.Vector(1,0,0);self.doc.recompute()
        self.observer=Recomputed();App.addDocumentObserver(self.observer)
        self.prefs=App.ParamGet('User parameter:BaseApp/Preferences/Mod/Sketcher')
        self.auto=self.prefs.GetBool('AutoRecompute',False);self.prefs.SetBool('AutoRecompute',True)
        panel.show_panel().refresh();settle()

    def tearDown(self):
        for name in set(App.listDocuments())-self.before:
            gui=Gui.getDocument(name)
            if gui.getInEdit():gui.resetEdit()
        App.removeDocumentObserver(self.observer);self.prefs.SetBool('AutoRecompute',self.auto)
        if App.getActiveTransaction():App.closeActiveTransaction(True)
        for name in set(App.listDocuments())-self.before:App.closeDocument(name)
        settle()

    def enter(self):
        self.assertTrue(Gui.getDocument(self.doc.Name).setEdit(self.sketch.Name));settle()
        self.observer.objects.clear()
    def leave(self):Gui.getDocument(self.doc.Name).resetEdit();settle()
    def untouched_results(self):
        for obj in (self.feature,self.mirror):
            self.assertNotIn((self.doc.Name,obj.Name),self.observer.objects)
            self.assertAlmostEqual(obj.Shape.Volume,500)
            self.assertNotIn('Invalid',obj.State)
        self.assertEqual(self.feature.ExtrudeError,'')

    def test_open_profile_auto_full_forced_and_direct_recompute_wait(self):
        self.enter();self.sketch.delGeometry(3);self.sketch.solve()
        self.doc.recompute();self.doc.recompute(None,True)
        self.feature.recompute();self.mirror.recompute();self.feature.recompute(True)
        settle();self.untouched_results();self.assertEqual(self.sketch.GeometryCount,3)
        self.assertIn('Touched',self.feature.State)
        rectangle(self.sketch,20);self.doc.recompute();self.untouched_results()
        self.leave();self.assertAlmostEqual(self.feature.Shape.Volume,1000)
        self.assertAlmostEqual(self.mirror.Shape.Volume,1000)
        self.assertNotIn('Touched',self.feature.State)

    def test_unrelated_objects_and_sketch_solver_still_update(self):
        box=self.owner.newObject('Part::Box','Unrelated');self.doc.recompute();self.enter()
        self.sketch.delGeometry(3);box.Length=23;self.doc.recompute();settle()
        self.assertAlmostEqual(box.Shape.Volume,2300);self.assertEqual(len(self.sketch.Shape.Edges),3)
        self.untouched_results();rectangle(self.sketch);self.leave()

    def test_invalid_profile_errors_only_after_exit_and_recovers(self):
        self.enter();self.sketch.delGeometry(3);self.doc.recompute();self.untouched_results()
        self.leave();self.assertTrue(self.feature.ExtrudeError);self.assertTrue(self.feature.Shape.isNull())
        self.enter();rectangle(self.sketch,20);self.doc.recompute();self.assertTrue(self.feature.Shape.isNull())
        self.leave();self.assertEqual(self.feature.ExtrudeError,'');self.assertAlmostEqual(self.feature.Shape.Volume,1000)

    def test_native_pad_and_new_dependents_are_also_deferred(self):
        sketch=modeling.new_sketch(self.doc);rectangle(sketch);self.doc.recompute()
        pad=modeling.extrude_new_solid(self.doc,sketch,5)
        self.sketch=sketch;self.enter();sketch.delGeometry(3)
        extra=self.owner.newObject('Part::Mirroring','NewDependent');extra.Source=pad.getParentGeoFeatureGroup()
        extra.Normal=App.Vector(1,0,0);initial=extra.Shape.exportBrepToString();self.observer.objects.clear();self.doc.recompute()
        self.assertAlmostEqual(pad.Shape.Volume,500);self.assertEqual(extra.Shape.exportBrepToString(),initial)
        self.assertNotIn((self.doc.Name,extra.Name),self.observer.objects)
        self.assertNotIn('Invalid',pad.State)
        rectangle(sketch,20);self.leave()
        self.assertAlmostEqual(pad.Shape.Volume,1000);self.assertAlmostEqual(extra.Shape.Volume,1000)

    def test_undo_redo_in_editor_and_after_exit(self):
        self.doc.clearUndos();self.enter()
        self.doc.openTransaction('Resize profile');rectangle(self.sketch,20);self.doc.recompute();self.doc.commitTransaction()
        self.untouched_results();self.doc.undo();self.doc.recompute();self.untouched_results()
        self.doc.redo();self.doc.recompute();self.untouched_results();self.leave()
        self.assertAlmostEqual(self.feature.Shape.Volume,1000)
        # Native Sketcher can commit a separate exit/recompute transaction.
        steps=0
        while self.sketch.Shape.BoundBox.XLength>15 and steps<2:
            self.doc.undo();self.doc.recompute();steps+=1
        self.assertAlmostEqual(self.feature.Shape.Volume,500)
        for unused in range(steps):self.doc.redo()
        self.doc.recompute();self.assertAlmostEqual(self.feature.Shape.Volume,1000)

    def test_manual_recompute_freeze_preference_is_preserved(self):
        self.doc.RecomputesFrozen=True;self.enter();rectangle(self.sketch,20)
        self.doc.recompute(None,True);self.untouched_results();self.leave()
        self.assertTrue(self.doc.RecomputesFrozen);self.assertAlmostEqual(self.feature.Shape.Volume,500)
        self.doc.RecomputesFrozen=False;self.doc.recompute();self.assertAlmostEqual(self.feature.Shape.Volume,1000)

    def test_save_reopen_does_not_persist_deferral(self):
        self.enter();rectangle(self.sketch,20);self.doc.recompute();self.untouched_results()
        document.save_document(self.doc,self.out/'Editing.cadprt');self.leave()
        document.save_document(self.doc,self.out/'Finished.cadprt')
        (self.out/'expected.json').write_text(json.dumps(dict(sketch=self.sketch.Name,feature=self.feature.Name,ids={o.Name:o.ID for o in self.doc.Objects})))

    def test_document_close_in_editor_releases_gate(self):
        self.enter();self.sketch.delGeometry(3);self.doc.recompute();self.untouched_results()
        name=self.doc.Name;App.closeDocument(name);settle()
        doc=document.new_document(name);sketch=modeling.new_sketch(doc);rectangle(sketch,20);doc.recompute()
        feature=modeling.extrude_new_solid(doc,sketch,5);self.assertAlmostEqual(feature.Shape.Volume,1000)

    def test_linked_dependents_in_another_open_file_wait(self):
        document.save_document(self.doc,self.out/'Source.cadprt')
        host=App.newDocument('DependentHost')
        host.saveAs(str(self.out/'DependentHost.FCStd'))
        link=host.addObject('App::Link','LinkedResult');link.setLink(self.feature)
        mirror=host.addObject('Part::Mirroring','ExternalMirror');mirror.Source=link;mirror.Normal=App.Vector(1,0,0)
        host.recompute();self.assertAlmostEqual(mirror.Shape.Volume,500)
        App.setActiveDocument(self.doc.Name);settle();self.enter()
        self.sketch.delGeometry(3);self.doc.recompute();host.recompute(None,True)
        self.untouched_results();self.assertAlmostEqual(mirror.Shape.Volume,500)
        self.assertNotIn((host.Name,mirror.Name),self.observer.objects)
        rectangle(self.sketch,20);self.leave();self.assertAlmostEqual(mirror.Shape.Volume,1000)

    def test_classic_document_keeps_native_live_recompute(self):
        doc=App.newDocument('ClassicSketch');sketch=doc.addObject('Sketcher::SketchObject','Sketch')
        rectangle(sketch);feature=doc.addObject('Part::Extrusion','Extrude');feature.Base=sketch
        feature.Dir=App.Vector(0,0,5);feature.Solid=True;doc.recompute()
        self.assertTrue(Gui.getDocument(doc.Name).setEdit(sketch.Name));rectangle(sketch,20)
        doc.recompute();self.assertAlmostEqual(feature.Shape.Volume,1000)
        Gui.getDocument(doc.Name).resetEdit()

def verify_fresh(directory):
    folder=Path(directory);expected=json.loads((folder/'expected.json').read_text())
    for filename in ('Editing.cadprt','Finished.cadprt'):
        doc=document.open_document(folder/filename);settle()
        sketch=doc.getObject(expected['sketch']);feature=doc.getObject(expected['feature'])
        sketch.touch();doc.recompute();assert abs(feature.Shape.Volume-1000)<1e-7
        assert {o.Name:o.ID for o in doc.Objects}==expected['ids']
        rectangle(sketch,30);doc.recompute();assert abs(feature.Shape.Volume-1500)<1e-7
        App.closeDocument(doc.Name)
    return True
