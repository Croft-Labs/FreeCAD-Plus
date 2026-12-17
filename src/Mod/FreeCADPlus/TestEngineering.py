# SPDX-License-Identifier: LGPL-2.1-or-later
"""Physical-property, surface and task round trips on disposable native documents."""
import os
from pathlib import Path
import unittest
import tempfile
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtTest
from freecad_plus import document, hierarchy, editing, appearance, boolean, display, physical_material as pm, surface_finish as sf

V=App.Vector


def ring(y,rx,rz):
    c=V(0,y,0)
    e=Part.Ellipse(c+V(0,0,rz),c+V(rx,0,0),c)
    return Part.Wire([Part.ArcOfEllipse(e,i*3.141592653589793/2,(i+1)*3.141592653589793/2).toShape() for i in range(4)])


def material(d=2700.,natural=False):
    return dict(family='Aluminum',grade='6061-T6',density=d,natural=natural)


class TestEngineering(unittest.TestCase):
    def setUp(self):
        self.before=set(App.listDocuments())
        self.doc=document.new_document('EngineeringFixture')
        self.owner=self.doc.File.Definitions[0]
        editing.edit((self.doc.File.Group[0],))
        scratch=tempfile.TemporaryDirectory(dir=os.environ.get('PLUS_TEST_DIR'))
        self.addCleanup(scratch.cleanup)
        self.file=Path(scratch.name)/(self._testMethodName+'.cadprt')
        self.task=None

    def tearDown(self):
        if self.task and not self.task.closed:self.task.reject()
        Gui.Selection.clearSelection()
        for name in set(App.listDocuments())-self.before:App.closeDocument(name)

    def block(self,x=0,owner=None):
        body=(owner or self.owner).newObject('PartDesign::Body','Body')
        o=body.newObject('PartDesign::Feature','Block')
        o.Shape=Part.makeBox(10,10,10,V(x,0,0))
        self.doc.recompute()
        return o

    def skin(self):
        s=self.owner.newObject('Part::Feature','Skin')
        s.Shape=Part.makeLoft([ring(*p) for p in [(23,33,41),(72,54,65),(132,58,71)]],False,False)
        v=self.owner.newObject('Part::Vertex','Tip')
        self.doc.recompute()
        return [(s,'Edge'+str(k)) for k in (1,5,8,11)]+[(v,'Vertex1')]

    def reopen(self):
        document.save_document(self.doc,self.file)
        App.closeDocument(self.doc.Name)
        self.doc=document.open_document(self.file)
        self.owner=self.doc.File.Definitions[0]
        self.doc.recompute()

    def test_engineering_tasks(self):
        from freecad_plus import engineering_task as ui,material_library
        for name in ('AssignMaterial','MaterialLibrary','MassProperties','TangentCap','SurfaceBlend'):
            self.assertIn('FreeCADPlus_'+name,Gui.listCommands())
        a=self.block()
        self.task=ui.show(ui.ASSIGN)
        self.task.addSelection(self.doc.Name,a.Name,'Face1')
        self.assertEqual(self.task.refs,[(a,'')])
        self.task.grade.setCurrentText('6061-T6')
        self.assertTrue(self.task.apply(),self.task.status.text())
        self.task.reject()
        self.assertAlmostEqual(pm.assignment(a)['density'],2700.)
        self.task=ui.show(ui.MASS)
        self.task.refresh()
        self.assertIn('2.700 g',self.task.summary.text())
        self.assertIsNotNone(self.task.overlay)
        self.task.reject()
        self.task=ui.show(ui.LIBRARY)
        self.task.grade.setEditText('Sample core')
        self.task.density.setValue(34.)
        self.assertTrue(self.task.apply(),self.task.status.text())
        self.task.reject()
        self.assertEqual(material_library.records()['Sample core']['density'],34.)
        refs=self.skin()
        self.task=ui.show(sf.CAP)
        for obj,sub in refs:self.task.addSelection(self.doc.Name,obj.Name,sub)
        self.task.refresh()
        self.assertIsNotNone(self.task.overlay,self.task.status.text())
        self.assertTrue(self.task.apply(),self.task.status.text())
        cap=self.task.result
        self.task.reject()
        self.task=editing.edit_feature(self.doc,cap)
        self.assertEqual(self.task.feature,cap)
        saved=cap.PatchSettings
        self.task.orders[0].setCurrentText('G0')
        self.task.reject()
        self.assertEqual(cap.PatchSettings,saved)

    def test_mass_and_occurrences(self):
        a=self.block()
        self.assertIsNone(pm.center(pm.contributions(self.owner)))
        pm.assign(self.owner,[a],material())
        self.assertAlmostEqual(pm.contributions(self.owner)[0].grams,2.7)
        self.assertAlmostEqual(pm.sample_density(2.7,[10]*3),2700.)
        child=hierarchy.create_definition(self.doc,'Servo')
        b=self.block(owner=child)
        pm.assign(child,[b],material(900.))
        pm.override(child,10.,[1,2,3])
        links=[hierarchy.add_instance(self.owner,child,App.Placement(V(x,0,0),App.Rotation())) for x in (30,60,90)]
        display.set_state(self.owner,links[2],part_type='Reference')
        rows=pm.contributions(self.owner)
        self.assertAlmostEqual(sum(r.grams for r in rows),22.7)
        self.assertAlmostEqual(pm.center(rows).x,(2.7*5+10*31+10*61)/22.7)
        self.reopen()
        self.assertAlmostEqual(sum(r.grams for r in pm.contributions(self.owner)),22.7)
        part=next(o for o in self.doc.Objects if o.Name=='Block001')
        self.assertAlmostEqual(part.ShapeMaterial.getPhysicalValue('Density').Value*1e9,900.)

    def test_union_density_regions(self):
        a,b=self.block(),self.block(5)
        pm.assign(self.owner,[a],material(1000.))
        pm.assign(self.owner,[b],material(2000.))
        union=boolean.save(self.doc,[(b,'')],{'target':(a,'')},boolean.DEFAULTS)
        rows=pm.contributions(self.owner)
        self.assertAlmostEqual(sum(r.grams for r in rows),2.)
        self.assertAlmostEqual(sum(r.area for r in rows),union.Shape.Area)
        self.assertAlmostEqual(pm.center(rows).x,8.75)

    def test_natural_finish(self):
        from freecad_plus import material_texture as texture
        a=self.block()
        pm.assign(self.owner,[a],dict(family='Carbon fiber',grade='Woven fabric Â· Twill',density=1550.,natural=True))
        root=a.ViewObject.RootNode
        textured=lambda:any(str(root.getChild(i).getName())==texture.NAME for i in range(root.getNumChildren()))
        self.assertTrue(textured())
        layer=next(root.getChild(i) for i in range(root.getNumChildren()) if str(root.getChild(i).getName())==texture.NAME)
        a.Visibility=False
        self.assertEqual(layer.whichChild.getValue(),-1)
        a.Visibility=True
        self.assertEqual(layer.whichChild.getValue(),a.ViewObject.SwitchNode.whichChild.getValue())
        appearance.apply(self.owner,[(a,None)],color=(1.,0.,0.))
        self.assertFalse(textured())
        QtTest.QTest.qWait(220)
        self.assertFalse(textured())
        pm.reveal(self.owner,[a])
        self.assertTrue(textured())
        self.assertAlmostEqual(pm.contributions(self.owner)[0].grams,1.55)
        self.reopen()
        self.assertEqual(pm.assignment(self.doc.Block)['family'],'Carbon fiber')
        self.assertAlmostEqual(self.doc.Block.ShapeMaterial.getPhysicalValue('Density').Value*1.e9,1550.)
        root=self.doc.Block.ViewObject.RootNode
        for _ in range(40):
            if textured():break
            QtTest.QTest.qWait(50)
        self.assertTrue(textured())

    def test_pattern_and_copy_inheritance(self):
        from freecad_plus import transforms,copy_geometry as copy
        a=self.block()
        pm.assign(self.owner,[a],material(1000.))
        linked,=copy.save(self.doc,[(a,'')],offsets=[(40,0,0,0,0,0)])
        frozen,=copy.save(self.doc,[(a,'')],associative=False,offsets=[(60,0,0,0,0,0)])
        pm.assign(self.owner,[a],material(2000.))
        self.assertEqual(pm.assignment(frozen)['density'],1000.)
        self.assertEqual(pm.assignment(linked)['density'],2000.)
        steps=[dict(kind='Linear pattern',count=3,value=12.)]
        pattern=transforms.save(self.doc,[(a,'')],steps,merge=False)
        self.assertEqual(len(pattern),3)
        self.assertEqual(set(pm.results(self.owner)),{linked,frozen,*pattern})
        self.assertAlmostEqual(sum(r.grams for r in pm.contributions(self.owner)),9.)

    def test_custom_engineering_properties(self):
        from freecad_plus import material_library
        a=self.block()
        data=dict(family='Custom',grade='Test stock',density=1200.,natural=False)
        pm.assign(self.owner,[a],data)
        with self.assertRaisesRegex(ValueError,'requires'):
            material_library.transfer(self.owner,[a],False)
        for key,value in (('PoissonRatio','1.2'),('YoungsModulus','100 mm'),('SpecificHeat','nan')):
            with self.assertRaises(ValueError):pm.check_property(key,value)
        data['properties']=dict(YoungsModulus='3000 MPa',PoissonRatio='0.32',
                                ThermalConductivity='2 W/m/K',SpecificHeat='800 J/kg/K')
        pm.assign(self.owner,[a],data)
        self.reopen()
        m=self.doc.Block.ShapeMaterial
        self.assertAlmostEqual(m.getPhysicalValue('YoungsModulus').Value,3000000.,delta=.1)
        self.assertAlmostEqual(m.getPhysicalValue('ThermalConductivity').Value,2000.)

    def test_material_recognition(self):
        from freecad_plus import material_library as library, engineering_task as ui
        import ObjectsFem
        from Path.Main.Gui import Job
        self.task=ui.show(ui.LIBRARY)
        self.task.grade.setEditText('Machining sample')
        self.task.advanced.setChecked(True)
        for k,v in dict(YoungsModulus='3000',PoissonRatio='0.32',ThermalExpansionCoefficient='0.000023',
                        SurfaceSpeedCarbide='280',SurfaceSpeedHSS='90',ChipThicknessExponent='0.23',
                        UnitCuttingForce='650').items():
            self.task.properties[k][0].setText(v)
        self.task.extra.setPlainText('Grain = longitudinal\nFinish = clear')
        data=self.task.data()
        library.save(data)
        self.task.reject()
        self.task=ui.show(ui.ASSIGN)
        self.task.family.setCurrentText('Custom')
        self.task.grade.setCurrentText(data['grade'])
        self.assertEqual(self.task.data(),data)
        self.task.reject()
        for bad in ('density = 2','A =','A = 1\na = 2','abc'):
            with self.assertRaises(ValueError):pm.custom_properties(bad)
        card=pm.persistent_card(data)
        for k,v in data['properties'].items():
            q=card.getPhysicalValue(k)
            self.assertAlmostEqual(float(getattr(q,'Value',q)),App.Units.Quantity(v).Value,places=5,msg=k)
        native=App.newDocument('Workshop')
        model=native.addObject('Part::Feature','StockSource')
        model.Shape=Part.makeBox(5,6,7)
        model.ShapeMaterial=card
        pm.put(model,'PlusPhysicalMaterial',data)
        native.recompute()
        analysis=ObjectsFem.makeAnalysis(native)
        QtTest.QTest.qWait(120)
        self.assertEqual(len(analysis.Group),1)
        solid=analysis.Group[0]
        self.assertIn('ThermalExpansionCoefficient',solid.Material)
        self.assertNotIn('Finish',solid.Material)
        self.assertEqual(pm.assignment(solid)['custom'],data['custom'])
        job=Job.Create([model],openTaskPanel=False)
        QtTest.QTest.qWait(120)
        self.assertEqual(job.Stock.ShapeMaterial.UUID,card.UUID)
        self.assertEqual(pm.assignment(job.Stock)['custom'],data['custom'])
        extra=ObjectsFem.makeAnalysis(native)
        original=ObjectsFem.makeMaterialSolid(native)
        extra.addObject(original)
        QtTest.QTest.qWait(120)
        self.assertEqual(extra.Group,[original])
        # Plain native cards work without Plus metadata. Do not guess between
        # two visible solids or create a duplicate on reopen.
        plain=App.newDocument('NativeStudy')
        first=plain.addObject('Part::Feature','First')
        second=plain.addObject('Part::Feature','Second')
        for item in (first,second):
            item.Shape=Part.makeBox(3,4,5)
            item.ShapeMaterial=card
        plain.recompute()
        both=ObjectsFem.makeAnalysis(plain)
        QtTest.QTest.qWait(100)
        self.assertFalse(both.Group)
        second.Visibility=False
        single=ObjectsFem.makeAnalysis(plain)
        QtTest.QTest.qWait(100)
        self.assertEqual(len(single.Group),1)
        self.assertEqual(single.Group[0].References[0][0],first)
        path=self.file.with_name('Recognition.FCStd')
        plain.saveAs(str(path))
        App.closeDocument(plain.Name)
        loaded=App.openDocument(str(path))
        QtTest.QTest.qWait(100)
        self.assertFalse(loaded.Analysis.Group)
        self.assertEqual(len(loaded.Analysis001.Group),1)

    def test_transfers(self):
        from freecad_plus import material_library
        from freecad_plus import engineering_task as ui
        a=self.block()
        pm.assign(self.owner,[a],material())
        self.task=ui.show(ui.ASSIGN)
        self.task.addSelection(self.doc.Name,a.Name,'Face1')
        self.task.action.setCurrentIndex(3)
        self.assertTrue(self.task.apply(),self.task.status.text())
        stock=self.task.result
        self.task.reject()
        self.assertNotEqual(stock.Document,self.doc)
        self.assertEqual(stock.ShapeMaterial.UUID,a.ShapeMaterial.UUID)
        self.assertEqual(stock.Document.Job.Stock,stock)
        solid=material_library.transfer(self.owner,[a],False)
        self.assertIn(solid,solid.Document.Analysis.Group)
        self.assertIn('YoungsModulus',solid.Material)
        self.assertEqual(solid.References[0][0],solid.Document.Model)
        self.assertEqual(App.ActiveDocument,self.doc)
        document.validate(self.doc)
        for result in (stock,solid):
            native=result.Document
            file=self.file.with_name(native.Name+'.FCStd')
            native.saveAs(str(file))
            App.closeDocument(native.Name)
            loaded=App.openDocument(str(file))
            self.assertAlmostEqual(loaded.Model.Shape.Volume,1000.)
            self.assertEqual(loaded.Model.ShapeMaterial.UUID,a.ShapeMaterial.UUID)
            if hasattr(loaded,'Job'):self.assertEqual(loaded.Job.Stock.ShapeMaterial.UUID,a.ShapeMaterial.UUID)
            else:self.assertIn('YoungsModulus',loaded.MaterialSolid.Material)

    def test_geometry_picker(self):
        from freecad_plus import clone_task,geometry_picker as picker
        from PySide6 import QtCore as C,QtWidgets as W
        a=self.block()
        a.Label='Rail core'
        later=a.getParentGeoFeatureGroup().newObject('PartDesign::Feature','NewStage')
        later.Shape=Part.makeBox(11,10,10)
        self.doc.recompute()
        self.task=clone_task.show(extract=True)
        errors=[]
        def check():
            dialog=W.QApplication.activeModalWidget()
            try:
                tree=dialog.findChild(W.QTreeWidget)
                boxes={b.text():b for b in dialog.findChildren(W.QCheckBox)}
                group=tree.topLevelItem(0)
                def visible():return [group.child(i) for i in range(group.childCount()) if not group.child(i).isHidden()]
                self.assertEqual(len(visible()),1)
                boxes['Include History stages'].click()
                self.assertEqual(len(visible()),2)
                search=dialog.findChild(W.QLineEdit)
                search.setText('rail CORE')
                row,=visible()
                self.assertEqual(row.text(2),'Body 01')
                row.setCheckState(0,C.Qt.Checked)
                boxes['Solid'].click()
                self.assertFalse(visible())
                boxes['Solid'].click()
                search.clear()
                boxes['Show selected only'].click()
                self.assertEqual(visible(),[row])
                dialog.findChild(W.QDialogButtonBox).button(W.QDialogButtonBox.Ok).click()
            except Exception as exc:errors.append(exc)
            finally:
                if dialog and dialog.isVisible():dialog.reject()
        C.QTimer.singleShot(120,check)
        picker.choose(self.task)
        if errors:raise errors[0]
        self.assertEqual(self.task.refs,[(a,'')])

    def test_tip_and_transition(self):
        from freecad_plus import engineering_task as ui
        refs=self.skin()
        self.task=ui.show(sf.CAP)
        self.task.fullness.setValue(120)
        self.task.tilt[0].setValue(6)
        self.task.tilt[1].setValue(-4)
        cfg=self.task.settings()
        self.task.reject()
        cap=sf.save(self.owner,refs,cfg,'Crown')
        n=sf.normal(cap.Shape.Faces[0],V())
        self.assertGreater(abs(n.x),.09)
        self.assertLess(n.z*n.x,0)
        self.assertLess(Part.Vertex(V()).distToShape(cap.Shape)[0],.01)
        a=self.owner.newObject('Part::Feature','SheetA')
        a.Shape=Part.makePlane(12,14)
        b=self.owner.newObject('Part::Feature','SheetB')
        b.Shape=Part.makePlane(12,14,V(19,0,1))
        self.doc.recompute()
        self.task=ui.show(sf.BLEND)
        self.task.extents[0].setValue(2)
        self.task.extents[1].setValue(3)
        opts=self.task.settings()
        self.task.reject()
        refs=[(a,'Edge3'),(b,'Edge1')]
        report={}
        blend=sf.evaluate(self.owner,refs,opts,report=report)
        self.assertLess(report['tangency'],1)
        self.assertGreater(report['curvature'],0)
        self.assertEqual(len(blend.Faces),3)
        self.assertAlmostEqual(min(f.BoundBox.XMax for f in blend.Faces),10,places=4)
        self.assertAlmostEqual(max(f.BoundBox.XMin for f in blend.Faces),22,places=4)
        with self.assertRaisesRegex(ValueError,'consumes'):
            sf.evaluate(self.owner,refs,dict(opts,extents=[12,0]))
        patch=sf.save(self.owner,refs,opts,'Fairing')
        self.assertTrue(patch.Shape.isValid())
        self.assertNotIn(a,pm.results(self.owner))
        self.assertFalse(b.Visibility)
        self.reopen()
        self.assertEqual(len(self.doc.SurfacePatch001.Shape.Faces),3)
        self.assertTrue(self.doc.SurfacePatch.Shape.isValid())

    def test_cap_edit_reopen(self):
        refs=self.skin()
        settings=dict(mode=sf.CAP,orders=['G1'])
        refs[1],refs[2]=refs[2],refs[1]
        cap=sf.save(self.owner,refs,settings,'Nose')
        self.assertTrue(cap.Shape.isValid())
        settings['orders']=['G0']
        self.assertEqual(sf.save(self.owner,refs,settings,'Tip surface',cap),cap)
        self.doc.undo()
        self.doc.recompute()
        self.reopen()
        self.doc.SurfacePatch.touch()
        self.doc.recompute()
        self.assertTrue(self.doc.SurfacePatch.Shape.isValid())
        self.assertIn('G1',self.doc.SurfacePatch.PatchSettings)

    def test_trim_on_curved_support_and_fold_detection(self):
        import math
        sheet=Part.makeCylinder(8,12,V(),V(0,0,1),90).Faces[0]
        i=next(i for i,e in enumerate(sheet.Edges,1) if abs(e.CenterOfMass.z-12)<1e-6)
        trimmed,n=sf.setback(sheet,i,3)
        self.assertAlmostEqual(trimmed.Area,9*4*math.pi,places=5)
        self.assertAlmostEqual(trimmed.Edges[n-1].CenterOfMass.z,9,places=5)
        surface=Part.BezierSurface()
        surface.increase(2,1)
        for i,x in enumerate([0,11,1],1):
            for j in (1,2):surface.setPole(i,j,V(x,j*10,0))
        with self.assertRaisesRegex(ValueError,'fold'):sf.quality(surface.toShape(),[])

    def test_blend_and_dimple(self):
        a=Part.makePlane(12,14)
        b=Part.makePlane(12,14,V(19,0,1))
        def edge(s,x):return next(i for i,e in enumerate(s.Edges,1) if abs(e.CenterOfMass.x-x)<1e-5)
        for level in ('G0','G1','G2'):
            report={}
            blend=sf.solve([(a,edge(a,12)),(b,edge(b,19))],sf.BLEND,[level,level],report=report)
            if level=='G2':self.assertLess(report['gap'],1e-6)
            self.assertTrue(blend.isValid())
        skin=Part.makeLoft([ring(*p) for p in [(30,33,41),(72,46,54)]],False,False)
        with self.assertRaisesRegex(ValueError,'dimple'):
            sf.solve([(skin,i) for i in (1,5,8,11)],sf.CAP,['G1'],V())
