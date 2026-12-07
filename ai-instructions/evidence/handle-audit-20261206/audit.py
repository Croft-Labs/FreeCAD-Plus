import os,sys,json,math,traceback
from pathlib import Path
import FreeCAD as App,FreeCADGui as Gui,Part
from PySide6 import QtCore,QtWidgets,QtGui,QtTest
from pivy import coin
rows=[];OUT=None
def vec(v):return [round(float(x),7) for x in v]
def settle():Gui.updateGui();QtTest.QTest.qWait(100)
def render(t):
    if hasattr(t,'shared'):t.render(force=True)
    else:t.render()
    settle()
def handles(t):return t.shared.handles if hasattr(t,'shared') else t.backend.handles
def capture(name,t=None):
    view=Gui.activeDocument().activeView();view.setAnimationEnabled(False);view.viewAxonometric();view.fitAll();settle()
    path=OUT/(name.replace(' ','-').replace('/','-')+'.png');view.saveImage(str(path),1100,800,'White')
    win=Gui.getMainWindow();win.grab().save(str(path.with_name(path.stem+'-window.png')))
    widget=view.graphicsView().viewport()
    if hasattr(widget,'grabFramebuffer'):widget.grabFramebuffer().save(str(path.with_name(path.stem+'-framebuffer.png')))
    if t:
        form=t.form
        form.grab().save(str(path.with_name(path.stem+'-panel.png')))
    return path.name
def sample(name,t,screenshot=False):
    render(t);row={'case':name,'valid':bool(t.valid),'handles':[],'document_objects_before':len(App.ActiveDocument.Objects)}
    for i in range(len(handles(t))):
        h=handles(t)[i]
        p=h.position();angular=hasattr(h,'radius');v=float(h.binding.read())
        entry={'type':'angular' if angular else 'linear','value':v,'scale':h.scale,'position':[vec(x) for x in p],
               'arrow_increases_dimension':h.scale>0,'editable':bool(h.binding.editable())}
        # Exercise real Coin dragger callbacks in both directions (not direct field assignment).
        entry['callback_deltas']=[]
        for delta in (.2,-.2):
            h.start()
            if angular:h.dragger.rotation=coin.SbRotation(coin.SbVec3f(0,0,1),math.radians(delta))
            else:h.dragger.translation=(delta,0,0)
            h.move();entry['callback_deltas'].append(float(h.binding.read())-v)
            h.binding.write_draft(v);h.finish();h.binding.refresh()
        entry['draft_round_trip']=abs(h.binding.read()-v)<1e-7
        if not angular:
            # Independently vary the field, rebuild the operation, and measure anchor displacement.
            h.binding.write_draft(v+.1);render(t)
            new=handles(t)
            if i<len(new):
                delta=new[i].position()[0]-p[0]
                entry['anchor_derivative']=vec(delta/.1)
                entry['anchor_tracks_drag']=((delta/.1)-p[1]*h.scale).Length<1e-4
                new[i].binding.write_draft(v)
            render(t)
        row['handles'].append(entry)
    row['document_objects_after']=len(App.ActiveDocument.Objects)
    if screenshot:row['screenshot']=capture(name,t)
    rows.append(row);flush();return row
def flush():
    (OUT/'result.json').write_text(json.dumps({'side':SIDE,'executable':App.getHomePath(),'version':App.Version(),'rows':rows},indent=2))
def case(name,fixture,action):
    f=fixture();f.setUp()
    try:action(f)
    except BaseException:rows.append({'case':name,'error':traceback.format_exc()});flush()
    finally:
        try:f.tearDown()
        except BaseException:rows.append({'case':name+' cleanup','error':traceback.format_exc()});flush()
def secondary(f):
    for kind in f.kinds:
        t=f.open(kind);sample(kind,t,True)
        if kind in ('Fillet','Chamfer'):
            row=rows[-1];p,d=handles(t)[0].position();source=f.base.Shape
            row['solid_contains_step_along_arrow']=source.isInside(p+d*.2,1e-6,False)
            row['solid_contains_opposite_step']=source.isInside(p-d*.2,1e-6,False);flush()
            if kind=='Chamfer':
                for mode in (1,2):t.chamfer.setCurrentIndex(mode);sample('Chamfer '+t.chamfer.currentText(),t,True)
                t.chamfer.setCurrentIndex(0)
            t.all_edges.setChecked(True);t.refs=[];t.refresh_fields();sample(kind+' all edges',t)
        if kind=='Thicken':
            for value in ('Opposite normal','Symmetric'):t.normal.setCurrentText(value);sample('Thicken '+value,t)
        if kind in ('Linear pattern','Polar pattern'):
            s=t.form.steps[0];s.count.setValue(4);s.value.setValue(30);s.reverse.setChecked(True)
            sample(kind+' reverse four copies',t,True)
            s.reverse.setChecked(False);s.measure.setCurrentIndex(1);sample(kind+' alternate measure',t)
        if kind=='Multi-transform':
            t.form.steps[0].offset.setValue(20);sample('Multi-transform offset mirror then linear',t)
def main(f):
    for kind in f.kinds:
        t=f.open(kind);sample(kind,t,True)
        if kind=='Revolve':
            t.reverse.setChecked(True);sample('Revolve reversed',t,True)
            t.reverse.setChecked(False);t.sides.setCurrentText('Two sides');sample('Revolve two sides',t,True)
            t.sides.setCurrentText('Symmetric');sample('Revolve symmetric',t)
        if kind=='Helix':
            for mode in range(4):
                t.definition.setCurrentIndex(mode)
                for reverse in (False,True):t.reversed.setChecked(reverse);sample('Helix mode '+str(mode)+' reverse '+str(reverse),t)
def extrude(f):
    t=f.open();sample('Extrude',t,True)
    t.reverse.setChecked(True);sample('Extrude reverse',t)
    t.reverse.setChecked(False);t.sides.setCurrentText('Two sides');sample('Extrude two sides',t)
    t.sides.setCurrentText('Symmetric');sample('Extrude symmetric',t)
    t.sides.setCurrentText('One side');t.taper.setValue(5);t.values[t.taper]=5;sample('Extrude taper five degrees',t,True)
    t.taper.setValue(0);t.values[t.taper]=0
    line=f.owner.newObject('Part::Feature','Direction');line.Shape=Part.makeLine(App.Vector(),App.Vector(10,0,10));f.doc.recompute();line.Visibility=False
    t.links['direction']=(line,'');t.direction.setCurrentIndex(1)
    for mode in (0,1):t.measure.setCurrentIndex(mode);sample('Extrude oblique measure '+str(mode),t)
def construction(f):
    from freecad_plus import plane_task,sketch_task
    for kind in ('Plane','Sketch placement'):
        t=plane_task.show() if kind=='Plane' else sketch_task.show(f.sketch)
        t.choose('XY Plane');t.offset.setValue(5);t.numeric_left();sample(kind,t,True)
        t.flip.setChecked(True);sample(kind+' flipped',t)
        t.offset.setValue(-5);t.numeric_left();sample(kind+' negative offset flipped',t)
        t.reject();settle()
def patterns(f):
    t=f.pattern_task(False);sample('Sketch Linear Pattern',t,True)
    t.d1.reverse.setChecked(True);sample('Sketch Linear Pattern reverse',t,True)
    t.d1.reverse.setChecked(False);t.d1.extent.setCurrentIndex(1);sample('Sketch Linear Pattern two dimensions',t,True)
    t.d1.extent.setCurrentIndex(2);t.d1.count.setValue(5);sample('Sketch Linear Pattern symmetric',t)
def circular(f):
    t=f.pattern_task(True);sample('Sketch Circular Pattern',t,True)
    t.angular.reverse.setChecked(True);sample('Sketch Circular Pattern reverse',t,True)
    t.angular.reverse.setChecked(False);t.angular.extent.setCurrentIndex(1);sample('Sketch Circular Pattern two dimensions',t)
def mouse(f):
    t=f.open('Fillet');render(t);view=t.view;view.setAnimationEnabled(False);view.viewTop();view.fitAll();settle()
    h=handles(t)[0];point,direction=h.position();widget=view.graphicsView().viewport()
    def screen(p):
        v=view.getPointOnScreen(p);ratio=widget.devicePixelRatioF()
        return QtCore.QPoint(round(v[0]/ratio),widget.height()-1-round(v[1]/ratio))
    first=screen(point+direction*3.5);last=screen(point+direction*4.5);old=h.binding.read()
    row={'case':'Fillet actual viewport drag','before':old,'start_pixel':[first.x(),first.y()],'end_pixel':[last.x(),last.y()]}
    hover=QtGui.QMouseEvent(QtCore.QEvent.MouseMove,QtCore.QPointF(first),QtCore.QPointF(widget.mapToGlobal(first)),QtCore.Qt.NoButton,QtCore.Qt.NoButton,QtCore.Qt.NoModifier)
    QtWidgets.QApplication.sendEvent(widget,hover);settle();QtTest.QTest.mousePress(widget,QtCore.Qt.LeftButton,QtCore.Qt.NoModifier,first);settle()
    row['native_drag_grabbed']=h.dragging
    for step in range(1,6):
        pos=first+(last-first)*(step/5)
        event=QtGui.QMouseEvent(QtCore.QEvent.MouseMove,QtCore.QPointF(pos),QtCore.QPointF(widget.mapToGlobal(pos)),QtCore.Qt.NoButton,QtCore.Qt.LeftButton,QtCore.Qt.NoModifier)
        QtWidgets.QApplication.sendEvent(widget,event);QtTest.QTest.qWait(25)
    row['during_drag']=h.binding.read();QtTest.QTest.mouseRelease(widget,QtCore.Qt.LeftButton,QtCore.Qt.NoModifier,last);settle();render(t)
    row['after']=handles(t)[0].binding.read();row['screenshot']=capture('Fillet mouse drag',t);rows.append(row);flush()
def extras(f):
    t=f.open('Fillet');f.base.Shape=Part.makeCylinder(10,20);f.doc.recompute()
    edge=next(i+1 for i,e in enumerate(f.base.Shape.Edges) if isinstance(e.Curve,Part.Circle))
    t.refs=[(f.base,'Edge'+str(edge))];t.refresh_fields();row=sample('Fillet circular rim',t,True)
    p=handles(t)[0].position()[0];row['handle_distance_from_selected_edge_mm']=f.base.Shape.Edges[edge-1].distToShape(Part.Vertex(p))[0];flush()
def shell_check(f):
    from freecad_plus import shell_task
    t=f.open('Fillet');t.reject();settle();Gui.Selection.clearSelection();Gui.Selection.addSelection(f.base,'Face6')
    t=f.task=shell_task.show();t.render();settle()
    coin.SoBaseKit.setSearchingChildren(True);search=coin.SoSearchAction();search.setType(coin.SoDragger.getClassTypeId());search.setInterest(coin.SoSearchAction.ALL);search.setSearchingAll(True);search.apply(t.scene)
    rows.append({'case':'Shell prior Plus conversion','valid':t.valid,'native_draggers':search.getPaths().getLength(),'screenshot':capture('Shell')});flush()
def radial(f):
    t=f.pattern_task(True);t.layout_mode.setCurrentIndex(1);t.activate_pick(t.radial.reference);t.pick(0,1);t.sync()
    t.radial.value.setValue(.3);t.radial.count.setValue(3);t.radial.value2.setValue(.2);t.radial.count2.setValue(3)
    sample('Sketch Radial Pattern',t,True);t.radial.reverse.setChecked(True);sample('Sketch Radial Pattern reverse',t,True)
    t.radial.reverse.setChecked(False);t.radial.extent.setCurrentIndex(1);sample('Sketch Radial Pattern two dimensions',t)
def move_tests():
    import unittest
    names=['test_dynamic_native_translation_and_rotation_callbacks','test_actual_viewport_arrow_release_escape_and_ring','test_native_frame_pick_and_dynamic_plane_snap']
    from TestMoveWorkflow import TestMoveWorkflow
    class StableCamera(TestMoveWorkflow):
        def setUp(self):
            super().setUp();self.view.setAnimationEnabled(False);self.view.viewAxonometric();self.view.fitAll();settle()
    names=[n for n in names if hasattr(TestMoveWorkflow,n)]
    suite=unittest.TestSuite(StableCamera(n) for n in names)
    with (OUT/'move-tests.txt').open('w') as stream:r=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    rows.append({'case':'Move and Rotate native callbacks and viewport','tests':r.testsRun,'failures':len(r.failures),'errors':len(r.errors)});flush()
def run(out,side):
    global OUT,SIDE
    OUT=out;SIDE=side;win=Gui.getMainWindow();win.showNormal();win.resize(1500,1050);win.show();settle()
    if side=='stock':return stock()
    import freecad_plus
    sys.path.insert(0,str(Path(freecad_plus.__file__).parent.parent))
    from TestSecondaryPanels import SecondaryPanelTests
    from TestModelingPanels import ModelingPanelTests
    from TestExtrudePanel import ExtrudePanelTests
    from TestConstructionPanels import TestConstructionPanels
    group=os.environ.get('HANDLE_AUDIT_GROUP')
    if group=='move':return move_tests()
    for name,fixture,action in [('Secondary',SecondaryPanelTests,secondary),('Main',ModelingPanelTests,main),('Extrude',ExtrudePanelTests,extrude),('Construction',TestConstructionPanels,construction),('Sketch linear',TestConstructionPanels,patterns),('Sketch circular',TestConstructionPanels,circular),('Mouse',SecondaryPanelTests,mouse),('Extras',SecondaryPanelTests,extras),('Radial',TestConstructionPanels,radial),('Shell',SecondaryPanelTests,shell_check)]:
        if not group or name.lower().replace(' ','-')==group:case(name,fixture,action)
    flush()
def stock():
    Gui.activateWorkbench('PartDesignWorkbench')
    App.ParamGet('User parameter:BaseApp/Preferences/Gui/Gizmos').SetBool('EnableGizmos',True)
    for kind in (os.environ.get('HANDLE_AUDIT_GROUP') or 'Fillet',):
        doc=App.newDocument('StockHandle');body=doc.addObject('PartDesign::Body','Body')
        if kind=='Extrude':
            base=body.newObject('Sketcher::SketchObject','Profile');points=[App.Vector(0,0,0),App.Vector(10,0,0),App.Vector(10,8,0),App.Vector(0,8,0)]
            for a,b in zip(points,points[1:]+points[:1]):base.addGeometry(Part.LineSegment(a,b),False)
            feature=body.newObject('PartDesign::Pad','Operation');feature.Profile=base;feature.Length=12;feature.TaperAngle=5
        else:
            base=body.newObject('PartDesign::Feature','Base');base.Shape=Part.makeBox(10,8,12)
            feature=body.newObject('PartDesign::'+kind,'Operation');feature.Base=(base,['Edge1'])
            if kind=='Fillet':feature.Radius=2
            else:feature.Size=2
        doc.recompute();base.Visibility=False;Gui.activeDocument().activeView().setActiveObject('pdbody',body);Gui.activeDocument().setEdit(feature.Name);settle();QtTest.QTest.qWait(800)
        row={'case':kind,'shape_valid':feature.Shape.isValid(),'screenshot':capture(kind),'draggers':[]}
        coin.SoBaseKit.setSearchingChildren(True)
        scene=Gui.activeDocument().activeView().getSceneGraph();search=coin.SoSearchAction();search.setType(coin.SoDragger.getClassTypeId());search.setInterest(coin.SoSearchAction.ALL);search.setSearchingAll(True);search.apply(scene)
        for path in search.getPaths():
            node=path.getTail();matrix=coin.SoGetMatrixAction(coin.SbViewportRegion(1100,800));matrix.apply(path)
            m=matrix.getMatrix();origin=m.multVecMatrix(coin.SbVec3f(0,0,0));axes=[m.multDirMatrix(coin.SbVec3f(*v)) for v in ((1,0,0),(0,1,0),(0,0,1))]
            visible=node.getField('visible')
            row['draggers'].append({'type':str(node.getTypeId().getName()),'visible':str(visible.getValue()) if visible else None,'origin':vec(origin.getValue()),'axes':[vec(v.getValue()) for v in axes]})
        rows.append(row);flush();Gui.activeDocument().resetEdit();App.closeDocument(doc.Name)
