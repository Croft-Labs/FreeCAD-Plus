# SPDX-License-Identifier: LGPL-2.1-or-later
"""Selection routing after a focused action disables itself in a disposable task."""
import FreeCAD as App
import FreeCADGui as Gui
import Part
from PySide6 import QtCore, QtTest, QtWidgets

from freecad_plus import (document, modeling, plane_task, curve3d_task, measurement_task,
                          dressup_task, boolean_task, sweep_task, loft_task, mesh_task,
                          trim_task, transform_task, thicken_task, revolve_task, helix_task)


def check_picker_focus(ui, output, progress):
    wait = QtTest.QTest.qWait

    def click(button):
        container = button.parentWidget()
        while container:
            if isinstance(container, QtWidgets.QScrollArea):
                container.ensureWidgetVisible(button)
            container = container.parentWidget()
        wait(90)
        assert button.isVisible() and button.isEnabled(), button.objectName()
        ui.click(button)
        wait(280)

    def clear_focused(picker):
        fallback = next(w for w in task.form.findChildren(QtWidgets.QPushButton)
                        if w.isEnabled() and w.isVisible() and not picker.isAncestorOf(w) and w.focusPolicy() & QtCore.Qt.TabFocus)
        QtWidgets.QWidget.setTabOrder(picker.clear_button, fallback)
        QtWidgets.QApplication.setActiveWindow(picker.window())
        picker.clear_button.setFocus()
        wait(100)
        assert picker.clear_button.hasFocus(), (picker.field.isVisible(), picker.clear_button.isEnabled())
        click(picker.clear_button)
        return picker.field.hasFocus()

    trial = document.new_document('PickerFocus')
    try:
        owner = modeling._context(trial)[0]
        with document.transaction(trial, 'Disposable inputs'):
            body = owner.newObject('PartDesign::Body', 'TestBody')
            support = body.newObject('PartDesign::Feature', 'Support')
            support.Shape = Part.makeBox(20, 20, 20)
            second = owner.newObject('PartDesign::Body', 'OtherBody')
            tool = second.newObject('PartDesign::Feature', 'Tool')
            tool.Shape = Part.makeBox(10, 10, 10, App.Vector(10, 10, 10))
            sheet = owner.newObject('Part::Feature', 'Sheet')
            sheet.Shape = Part.makePlane(20, 20)
            trial.recompute()

        for name, start, role, sub in [
                ('Plane', plane_task.show, 'ref0', 'Face1'),
                ('Curve', curve3d_task.show, 'point', 'Vertex1'),
                ('Measure', measurement_task.show, 'sources', 'Edge1'),
                ('Fillet', dressup_task.show, 'profile', 'Edge1'),
                ('Chamfer', lambda: dressup_task.show(which='Chamfer'), 'profile', 'Edge1'),
                ('Mesh', mesh_task.show, 'sources', ''),
                ('Thicken', thicken_task.show, 'profile', 'Face1'),
                ('Trim', trim_task.show, 'target', ''),
                ('Pattern', transform_task.show, 'sources', ''),
                ('Mirror', lambda: transform_task.show('Mirror'), 'sources', ''),
                ('Revolve', revolve_task.show, 'axis', 'Edge1'),
                ('Helix', helix_task.show, 'axis', 'Edge1'),
                ('Boolean', boolean_task.show, 'target', ''),
                ('Sweep', sweep_task.show, 'path', 'Edge1'),
                ('Loft', loft_task.show, 'guides', 'Edge1')]:
            progress(output, 'step', action='focus-'+name)
            Gui.Selection.clearSelection()
            task = start()
            wait(350)
            try:
                if name == 'Curve':
                    picker = task.add_point('Linked vertex').source
                elif name == 'Plane':
                    picker = task.shared.pickers[role]
                elif name in ('Measure', 'Mesh'):
                    picker = task.shared_panel.pickers[role]
                else:
                    picker = task.pickers[role]
                if name in ('Revolve', 'Helix'):
                    task.axis.setCurrentText('Selected axis / line')
                    wait(250)
                container = picker.parentWidget()
                while container:
                    if isinstance(container, QtWidgets.QScrollArea):
                        container.ensureWidgetVisible(picker)
                    if hasattr(container, 'header') and isinstance(container.header, QtWidgets.QAbstractButton):
                        container.header.setChecked(True)
                    container = container.parentWidget()
                wait(220)
                click(picker.field)
                first = sheet if name == 'Thicken' else support
                task.addSelection(trial.Name, first.Name, sub)
                wait(350)
                assert picker.clear_button.isEnabled(), (name, 'first pick')
                if name in ('Fillet', 'Chamfer'):
                    task.all_edges.setChecked(True)
                    wait(250)
                    assert task.all_edges.isChecked()
                assert clear_focused(picker), (name, 'Clear lost focus')
                assert not picker.clear_button.isEnabled(), (name, 'not cleared')
                task.addSelection(trial.Name, (sheet if name == 'Thicken' else tool).Name, sub)
                wait(300)
                assert picker.clear_button.isEnabled(), (name, 'replacement pick')
                if name in ('Fillet', 'Chamfer', 'Measure', 'Mesh'):
                    picker.field.setCurrentRow(0)
                    picker.remove_button.setFocus()
                    wait(100)
                    assert picker.remove_button.hasFocus()
                    click(picker.remove_button)
                    assert picker.field.hasFocus() and not task.refs, (name, 'Remove')
            finally:
                task.reject()
                wait(350)
    finally:
        if trial in App.listDocuments().values():
            App.closeDocument(trial.Name)
