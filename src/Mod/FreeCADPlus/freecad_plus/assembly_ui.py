# SPDX-License-Identifier: LGPL-2.1-or-later
"""Assembly presentation controls and identity-preserving group actions."""
import FreeCAD as App, FreeCADGui as Gui
from PySide6 import QtCore, QtWidgets


def configure(panel, page, tree):
    from .assembly_visibility import install_delegate,keep_root_open
    install_delegate(tree)
    panel._assembly_empty=None
    tree.setColumnCount(2)
    tree.setTextElideMode(QtCore.Qt.ElideRight)
    tree.itemExpanded.connect(keep_group_folded)
    # Qt bulk expansion finishes updating its internal state after signals fire.
    tree.itemExpanded.connect(keep_group_folded, QtCore.Qt.QueuedConnection)
    tree.itemCollapsed.connect(keep_root_open)
    tree.itemCollapsed.connect(keep_root_open,QtCore.Qt.QueuedConnection)


def keep_group_folded(item):
    """Qt keyboard/scroll/expand-all paths must not open presentation groups."""
    from .panel import _ROLE
    try:
        row = item.data(0, _ROLE)
    except RuntimeError:
        return  # A queued expansion may outlive a group removed by refresh.
    if row is not None and row.kind == 'instance_group':
        item.setExpanded(False)


def set_all(panel, condensed):
    state(panel).clear();state(panel)[None]=condensed
    App.ParamGet('User parameter:BaseApp/Preferences/Mod/FreeCADPlus').SetBool('CondensedInstances',condensed)
    panel.refresh();panel._sync_selection(reveal=True)


def set_group(panel, key, condensed):
    state(panel)[key]=condensed;panel.refresh()


def attach(panel, tree):
    empty=panel._assembly_empty
    if empty is not None:
        index=tree.indexOfTopLevelItem(empty)
        if index>=0:tree.takeTopLevelItem(index)
        panel._assembly_empty=None
    root=tree.topLevelItem(0)
    if root is None:
        root=QtWidgets.QTreeWidgetItem(tree,['Choose active assembly',''])
        root.setFlags(QtCore.Qt.ItemIsEnabled);panel._assembly_empty=root
    from .panel import _ROLE, _PLM_STATUS
    status = root.data(0, _PLM_STATUS)
    root.setToolTip(0, root.text(0) + ('\n' + status if status else ''))
    from .assembly_visibility import keep_root_open
    keep_root_open(root)
    panel.assembly_tools.setEnabled(panel._binding is not None)
    panel.assembly_button.setText('Active assembly: '+root.text(0)+'...' if panel._maps[1] else 'Choose active assembly...')
    owner = root.data(0, _ROLE)
    direct = []
    if owner:
        for row in owner.children:
            if row.kind == 'occurrence':
                direct.append(row.group_ref)
            elif row.kind == 'instance_group':
                direct.extend(child.group_ref for child in row.children)
    parts = len(set(direct))
    count = len(direct)
    panel.assembly_summary.setText(f"{parts} part{'s' if parts != 1 else ''}  ·  "
                                   f"{count} instance{'s' if count != 1 else ''}" if owner else '')


def add_tools(panel, page, tree):
    host=QtWidgets.QWidget(page);row=QtWidgets.QHBoxLayout(host);row.setContentsMargins(0,0,0,0);row.setSpacing(1)
    panel.assembly_summary = QtWidgets.QLabel()
    row.addWidget(panel.assembly_summary, 1)
    def button(name,icon,callback):
        item=QtWidgets.QToolButton();item.setObjectName(name.replace(' ',''));item.setIcon(icon)
        item.setToolTip(name);item.setAccessibleName(name);item.setAutoRaise(True);item.setFixedSize(26,26)
        item.clicked.connect(callback);row.addWidget(item);return item
    style=tree.style()
    panel.expand_all=button('Expand all instances',style.standardIcon(QtWidgets.QStyle.SP_ArrowDown),lambda:set_all(panel,False))
    panel.condense_all=button('Condense all instances',style.standardIcon(QtWidgets.QStyle.SP_ArrowRight),lambda:set_all(panel,True))
    panel.assembly_button=button('Choose active assembly',Gui.getIcon('Assembly_ActivateAssembly'),panel.choose_assembly)
    panel.move_button=button('Move Components',Gui.getIcon('Std_TransformManip'),panel.move_selected)
    panel.assembly_tools = host
    page.layout().addWidget(host)


def group_key(item):
    from .panel import _ROLE
    row=item.data(0,_ROLE)
    if row.kind=='instance_group':return (row.key[1],row.group_ref),True
    parent=item.parent();pr=parent.data(0,_ROLE) if parent else None
    if pr and pr.kind=='instance_group':return (pr.key[1],row.group_ref),True
    siblings=parent or item.treeWidget().invisibleRootItem()
    matches=[siblings.child(i) for i in range(siblings.childCount())
             if siblings.child(i).data(0,_ROLE) and siblings.child(i).data(0,_ROLE).kind=='occurrence'
             and siblings.child(i).data(0,_ROLE).group_ref==row.group_ref]
    if len(matches)<2:return None,False
    return ((pr.key if pr else ()),row.group_ref),False


def add_group_action(panel,item,menu,actions):
    key,condensed=group_key(item)
    if key is None:return
    menu.addSeparator();action=menu.addAction('Expand instances' if condensed else 'Condense instances')
    actions[action]=lambda unused:set_group(panel,key,not condensed)



def state(panel):
    binding=panel._current()
    if binding is None:return {None:False}
    prefs=App.ParamGet('User parameter:BaseApp/Preferences/Mod/FreeCADPlus')
    return panel._state(binding).setdefault('instance_groups',{None:prefs.GetBool('CondensedInstances',False)})


def members(rows):
    result={}
    for row in rows:
        for child in row.children if row.kind=='instance_group' else (row,):
            result[child.key]=child
    return tuple(result.values())


def choose_member(panel, row, callback):
    from .panel import _ROLE
    item=panel._maps[1].get(row.key)
    if item is None or item.data(0,_ROLE).children!=row.children:
        raise ValueError('The group changed; reopen its menu')
    labels=[child.label for child in row.children]
    name,ok=QtWidgets.QInputDialog.getItem(panel,'Choose instance','Instance',labels,0,False)
    if ok:callback(row.children[labels.index(name)])


def group_display(panel, group, *, part_type=None, shown=None):
    from . import display, excluded
    from .panel import _ROLE
    panel._clipboard_guard()
    if Gui.Control.activeDialog():raise ValueError('Finish the current task first')
    item=panel._maps[1].get(group.key)
    if item is None or item.data(0,_ROLE).children!=group.children:
        raise ValueError('The group changed; reopen its menu')
    from .assembly_visibility import target, guard
    for row in group.children:
        guard(panel, row, shown=shown, part_type=part_type)
    prepared=[display.prepare_state(*(target(panel, row) if shown is not None else panel._display_target(row)),
                                    part_type=part_type,shown=shown) for row in group.children]
    docs={root.Document for root,obj,value in prepared}
    if len(docs)!=1:raise ValueError('The group no longer belongs to one parent file')
    excluded.apply(prepared, 'Change grouped instance display')
    panel.refresh()
