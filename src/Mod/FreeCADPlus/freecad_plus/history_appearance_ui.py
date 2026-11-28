# SPDX-License-Identifier: LGPL-2.1-or-later
"""History Appearance actions preserve prior picks or target an exact feature."""
import FreeCADGui as Gui
from PySide6 import QtWidgets,QtGui

def history_menu(widget,tree,point,row):
    from . import appearance,appearance_task,panel
    doc,obj=widget._checked(row);owner=widget._context(*widget._binding)[0]
    from . import measurements,measurement_task
    if measurements.is_measurement(obj):
        menu=QtWidgets.QMenu(widget)
        edit=menu.addAction('Edit measurement');hide=menu.addAction('Hide' if obj.Visibility else 'Show');remove=menu.addAction('Delete measurement')
        action=menu.exec_(tree.viewport().mapToGlobal(point))
        if action==edit:measurement_task.show(obj)
        elif action==hide:widget.toggle_history_visibility(row)
        elif action==remove:
            from . import document
            if any(o!=owner for o in obj.InList):raise ValueError('Remove dimensions referencing this measurement before deleting it.')
            with document.transaction(obj.Document,'Delete measurement'):obj.Document.removeObject(obj.Name)
            widget.refresh()
        menu.deleteLater();return
    from . import reference_image,reference_image_task
    if reference_image.is_image(obj):
        return reference_image_task.history_menu(widget,tree,point,row)
    initial=getattr(widget,'_appearance_selection',None)
    widget._appearance_selection=None
    if initial is None:initial=appearance_task.selection_snapshot()
    header=row.kind=='history_component'
    if header:owner=obj
    else:
        if owner is None or obj not in appearance.results(owner, include_history=True):return
        initial=((panel.identity(obj),''),)
    menu=QtWidgets.QMenu(widget);choices=[]
    if header:
        action=menu.addAction('Rename');action.triggered.connect(lambda:choices.append('rename'))
        menu.addSeparator()
    action=menu.addAction(QtGui.QIcon(':/icons/Std_SetAppearance.svg'),'Appearance\u2026')
    action.setEnabled(bool(appearance.results(owner, include_history=True)) if header else True)
    action.triggered.connect(lambda:choices.append('appearance'))
    binding=widget._binding
    menu.exec_(tree.viewport().mapToGlobal(point))
    try:
        if choices:
            if widget._current()!=binding:raise ValueError('The active file changed; reopen the menu')
            widget._checked(row)
            if choices[-1]=='rename':widget.rename_row(row)
            else:
                if not header:
                    Gui.Selection.clearSelection()
                    Gui.Selection.addSelection(*(row.selection or (obj.Document.Name,obj.Name,'')))
                appearance_task.open_task(owner,initial)
    except (ValueError,RuntimeError,ReferenceError) as error:widget._message(str(error))
    menu.deleteLater()
