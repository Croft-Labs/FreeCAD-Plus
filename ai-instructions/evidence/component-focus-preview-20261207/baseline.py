"""Disposable native UI storyboard; no production selection/fade implementation."""
PROPOSED = False

def render(out):
    import json
    import FreeCAD as App, FreeCADGui as Gui, Part
    from PySide6 import QtCore, QtGui, QtTest
    from freecad_plus import document, hierarchy, panel, editing, ui_modes
    def settle():
        Gui.updateGui(); QtTest.QTest.qWait(250)
    win=Gui.getMainWindow();win.showNormal();win.resize(1350,950)
    Gui.activateWorkbench('PartDesignWorkbench');ui_modes.apply_modes();settle()
    doc=document.new_document('ComponentFocus');root=document.validate(doc)
    machine=root.Definitions[0];machine.Label='Machine assembly'
    motor=hierarchy.create_definition(doc,'Motor module')
    shaft=hierarchy.create_definition(doc,'Shaft')
    bracket=hierarchy.create_definition(doc,'Bracket')
    def solid(owner,name,shape,color):
        obj=owner.newObject('Part::Feature',name);obj.Shape=shape
        obj.ViewObject.ShapeColor=color;owner.Origin.Visibility=False
        return obj
    base=solid(machine,'Base',Part.makeBox(72,48,5,App.Vector(-15,-16,-5)),(.3,.5,.72))
    housing=solid(motor,'Housing',Part.makeBox(26,22,16),(.8,.26,.2))
    tip=solid(shaft,'ShaftSolid',Part.makeCylinder(4,14,App.Vector(13,11,16)),(.88,.68,.16))
    plate=solid(bracket,'BracketSolid',Part.makeBox(6,24,26,App.Vector(38,-2,0)),(.3,.5,.72))
    ml=hierarchy.add_instance(machine,motor);sl=hierarchy.add_instance(motor,shaft)
    hierarchy.add_instance(machine,bracket);doc.recompute()
    widget=panel.show_panel();widget.setMinimumWidth(380);widget.refresh()
    # Detached assembly editing is one of the existing fade bypasses.
    editing.edit_in_assembly(doc,machine,(ml,));widget.refresh();widget.activate_assembly(machine)
    widget.trees[1].expandAll();settle()
    view=Gui.activeDocument().activeView();view.viewAxonometric();view.fitAll();settle()
    if PROPOSED:
        # Visual simulation on this synthetic throwaway document only.
        # Production must use a view-local override and retain authored materials.
        base.ViewObject.Transparency=75;plate.ViewObject.Transparency=75
        doc.recompute();settle()
    view.saveImage(str(out/'focus.png'),900,580,'White')
    selection=(doc.Name,machine.Name,ml.Name+'.'+sl.Name+'.'+tip.Name+'.Face1')
    Gui.Selection.clearSelection();Gui.Selection.addSelection(*selection);settle()
    before=[[i.text(0) for i in tree.selectedItems()] for tree in widget.trees[:2]]
    if PROPOSED:
        # Known fixture target, not a functional general-purpose selection mapper.
        for tree,items in zip(widget.trees[:2],widget._maps[:2]):
            blocker=QtCore.QSignalBlocker(tree)
            tree.clearSelection()
            for item in items.values():
                row=item.data(0,panel._ROLE)
                if row.ref==panel.identity(shaft) and row.kind in ('model','occurrence'):
                    item.setSelected(True)
                    parent=item.parent()
                    while parent is not None:parent.setExpanded(True);parent=parent.parent()
                    tree.scrollToItem(item)
            del blocker
    after=[[i.text(0) for i in tree.selectedItems()] for tree in widget.trees[:2]]
    images=[]
    for tab in (0,1):
        widget.tabs.setCurrentIndex(tab);settle()
        pic=widget.grab().toImage();pic.setDevicePixelRatio(1)
        pic=pic.copy(0,0,pic.width(),min(pic.height(),490));images.append(pic)
    canvas=QtGui.QImage(1540,900,QtGui.QImage.Format_RGB32);canvas.fill(QtGui.QColor('#edf0f4'))
    painter=QtGui.QPainter(canvas)
    def label(x,y,text,size=13):
        font=QtGui.QFont('Segoe UI',size);font.setBold(True);painter.setFont(font)
        painter.setPen(QtGui.QColor('#243044'));painter.drawText(x,y,text)
    label(22,35,'Proposed behavior — isolated native UI simulation' if PROPOSED else 'Current behavior — isolated native app',18)
    label(22,73,'Motor module active: red housing and its yellow child stay unchanged.')
    label(22,101,'Other parts: 75% transparent.' if PROPOSED else 'Detached assembly: surrounding parts currently remain opaque.')
    painter.drawImage(22,122,QtGui.QImage(str(out/'focus.png')).scaled(870,560,QtCore.Qt.KeepAspectRatio,QtCore.Qt.SmoothTransformation))
    label(920,104,'After selecting the shaft face in the viewport',12)
    label(920,142,'Parts tab',12);painter.drawImage(920,158,images[0].scaled(590,260,QtCore.Qt.KeepAspectRatio,QtCore.Qt.SmoothTransformation))
    label(920,452,'Assembly tab',12);painter.drawImage(920,468,images[1].scaled(590,320,QtCore.Qt.KeepAspectRatio,QtCore.Qt.SmoothTransformation))
    label(22,740,'Click selects the owning part in Parts and the exact instance in Assembly.',12)
    label(22,775,'The active part stays the same; switching tabs retains the selection.',12)
    label(22,810,'Production behavior will preserve saved appearance, hidden states and Undo.',12)
    painter.end();assert canvas.save(str(out/'preview.png'))
    (out/'result.json').write_text(json.dumps(dict(ok=True,proposed=PROPOSED,before=before,after=after,selection=selection),indent=2))
    App.closeDocument(doc.Name)
