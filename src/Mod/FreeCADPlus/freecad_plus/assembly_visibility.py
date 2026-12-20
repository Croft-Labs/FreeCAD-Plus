# SPDX-License-Identifier: LGPL-2.1-or-later
"""Assembly eyes, retained child choices and an always-expanded active root."""
from PySide6 import QtCore, QtGui, QtWidgets
from . import assembly, display, document, hierarchy


def protection(doc, view):
    from .panel import _panel, lookup
    if _panel is None:return None, ()
    state = next((s for binding, s in _panel._states if binding == (doc, view)), {})
    try:
        owner = lookup(state['assembly']) if state.get('assembly') else None
        path = tuple(lookup(ref) for ref in state.get('assembly_path', ()))
        if path and hierarchy.resolve(doc, path)[0] != owner:return None, ()
        return owner, path
    except (ValueError, RuntimeError, ReferenceError):return None, ()


def protected(panel, row):
    from .panel import lookup
    if panel._binding is None:return False
    owner, _ = panel._assembly_context(panel._binding)
    return owner is not None and lookup(row.ref) == owner


def guard(panel, row, *, shown=None, part_type=None):
    if part_type == 'Excluded' and protected(panel, row):
        raise ValueError('The active assembly cannot be Excluded')
    if shown is not None and row.kind in ('assembly','occurrence','instance_group'):
        blocked=blocking_parent(panel,row)
        if blocked:raise ValueError('Hidden by '+blocked+'. Show the parent to change this item.')


def blocking_parent(panel, row, item=None):
    from .panel import lookup, _ROLE
    item=item or panel._maps[1].get(row.key)
    parent=item.parent() if item else None
    while parent:
        ancestor=parent.data(0,_ROLE)
        if ancestor and ancestor.kind in ('assembly','occurrence'):
            owner,child=target(panel,ancestor,check=False)
            if not display.resolved(child if child is not None else owner)[1]:return ancestor.label
            if ancestor.path and not display.state(lookup(ancestor.path[-1]))[1]:return ancestor.label
        parent=parent.parent()
    # The selected assembly may itself sit below a hidden occurrence outside
    # the displayed tree. Choosing it must not reveal that hidden branch.
    root=item
    while root and root.parent():root=root.parent()
    root_row=root.data(0,_ROLE) if root else None
    if root_row and root_row.kind=='assembly':
        for ref in root_row.path:
            link=lookup(ref)
            if not display.state(link)[1]:return link.LinkedObject.Label
    return None


def target(panel, row, *, check=True):
    """Validate the full route and use the child's actual defining parent."""
    from .panel import lookup, identity
    doc, obj = panel._checked(row) if check else (panel._binding[0], lookup(row.ref))
    if row.kind == 'assembly':return obj, None
    if row.kind != 'occurrence':return panel._display_target(row)
    active, active_path = (panel._context(doc, panel._binding[1]) if check else
                           getattr(panel, '_assembly_eye_context', (None, ())))
    if row.path == tuple(identity(o) for o in active_path) and active_path:
        return active, None  # Match the established active-component display setting.
    path = tuple(lookup(ref) for ref in row.path)
    if not path:raise ValueError('Choose an available child occurrence')
    if row.anchor:
        owner = path[-2].LinkedObject if len(path) > 1 else lookup(row.anchor)
        from . import isolation
        session = isolation.current(panel._binding[1])
        if session and session.ref == row.anchor and session.edit_path == row.path:
            return active, None
    else:
        owner = path[-2].LinkedObject if len(path) > 1 else document.validate(doc)
    return owner, path[-1]


def details(panel, row, *, check=True, item=None):
    blocked=blocking_parent(panel,row,item)
    if blocked:return False,False,'Hidden by '+blocked+'. Show the parent to change this item.'
    rows = row.children if row.kind == 'instance_group' else (row,)
    values = [display.state(child if child is not None else owner)
              for owner, child in (target(panel, member, check=check) for member in rows)]
    from .panel import aggregate_visibility
    shown = aggregate_visibility(kind != 'Excluded' and visible for kind, visible in values)
    enabled = shown is True or all(kind != 'Excluded' for kind, visible in values)
    if not enabled:tip = 'Change Part Type before showing an Excluded component'
    elif row.kind == 'instance_group':
        tip = ('Hide all instances' if shown is True else 'Show all instances')
        if shown == 'mixed':tip += ' (partially visible)'
    else:tip = ('Hide ' if shown is True else 'Show ') + row.label
    return shown, enabled, tip


def refresh_item(panel, item, row):
    from .panel import _ROLE
    value = None
    if row.kind in ('assembly','occurrence', 'instance_group'):
        try:value = details(panel, row, check=False, item=item)
        except (ValueError, RuntimeError, ReferenceError):value = (False, False, 'This instance is no longer available')
    item.setData(0, _ROLE + 4, value)


def eye_rect(tree, item):
    from .panel import _ROLE
    if item is None or item.data(0, _ROLE + 4) is None:return None
    rect = tree.visualItemRect(item)
    row=item.data(0,_ROLE)
    if row.kind=='assembly':
        return QtCore.QRect(rect.left()-tree.indentation(),rect.top(),tree.indentation(),rect.height())
    return QtCore.QRect(rect.left(), rect.top(), 26, rect.height())


def toggle(panel, row):
    from .panel import _ROLE
    item = panel._maps[1].get(row.key)
    if item is None or item.data(0, _ROLE) != row:
        raise ValueError('The assembly changed; choose the instance again')
    if row.kind not in ('assembly','occurrence', 'instance_group'):return
    shown, enabled, tip = details(panel, row)
    if not enabled:raise ValueError(tip)
    selected = panel.trees[1].selectedItems() if item.isSelected() else ()
    if len(selected) > 1:
        rows = [member.data(0, _ROLE) for member in selected]
        prepared = {}
        for member in rows:
            if member.kind not in ('assembly', 'occurrence', 'instance_group'):
                raise ValueError('Select rows with a visibility eye')
            for source in member.children if member.kind == 'instance_group' else (member,):
                guard(panel, source, shown=shown is not True)
                root, obj, value = display.prepare_state(*target(panel, source), shown=shown is not True)
                prepared[obj] = (root, value)
        documents = {root.Document for root, _ in prepared.values()}
        if len(documents) != 1:
            raise ValueError('Select visibility rows from one defining file')
        with document.visibility_transaction(documents.pop(), 'Change selected component visibility'):
            for obj, (root, value) in prepared.items():
                if value != display.state(obj):
                    display.enable(root)
                    display.write_state(obj, value, detach=False)
        panel.refresh()
    elif row.kind == 'instance_group':
        from .assembly_ui import group_display
        group_display(panel, row, shown=shown is not True)
    else:panel.set_display(row, shown=shown is not True)


def add_menu(panel, menu, actions, row):
    from .assembly_ui import group_display
    try:
        shown, enabled, tip = details(panel, row)
    except (ValueError, RuntimeError, ReferenceError):return
    menu.addSeparator();submenu = menu.addMenu('Visibility')
    for title, value in (('Shown', True), ('Hidden', False)):
        action = submenu.addAction(title);action.setCheckable(True);action.setChecked(shown is value)
        action.setEnabled(enabled)
        action.setToolTip(tip)
        if row.kind == 'instance_group':
            actions[action] = lambda unused, value=value: group_display(panel, row, shown=value)
        else:actions[action] = lambda unused, value=value: panel.set_display(row, shown=value)


def event(panel, watched, event):
    from .panel import _ROLE
    tree = panel.trees[1];kind = event.type()
    if watched == tree and kind in (QtCore.QEvent.ShortcutOverride, QtCore.QEvent.KeyPress):
        current=tree.currentItem();row=current.data(0,_ROLE) if current else None
        if row and row.kind=='assembly' and event.key() in (QtCore.Qt.Key_Left,QtCore.Qt.Key_Minus):
            event.accept();return True
        if event.key() == QtCore.Qt.Key_Space:
            event.accept()
            if kind == QtCore.QEvent.KeyPress and not event.isAutoRepeat() and tree.currentItem():
                try:toggle(panel, tree.currentItem().data(0, _ROLE))
                except (ValueError, RuntimeError, ReferenceError) as error:panel._message(str(error))
            return True
    if watched != tree.viewport():return False
    if kind == QtCore.QEvent.ToolTip:
        item = tree.itemAt(event.pos());rect = eye_rect(tree, item)
        if rect is not None and rect.contains(event.pos()):
            QtWidgets.QToolTip.showText(event.globalPos(), item.data(0, _ROLE + 4)[2], tree)
            return True
    if kind not in (QtCore.QEvent.MouseButtonPress, QtCore.QEvent.MouseButtonRelease,
                    QtCore.QEvent.MouseButtonDblClick) or event.button() != QtCore.Qt.LeftButton:return False
    item = tree.itemAt(event.pos());rect = eye_rect(tree, item)
    pending = getattr(panel, '_assembly_eye_press', None)
    inside = rect is not None and rect.contains(event.pos())
    if kind == QtCore.QEvent.MouseButtonRelease and pending:
        panel._assembly_eye_press = None
        if inside and pending == (panel._current(), item.data(0, _ROLE)):
            try:toggle(panel, item.data(0, _ROLE))
            except (ValueError, RuntimeError, ReferenceError) as error:panel._message(str(error))
        return True
    if inside:
        panel._assembly_eye_press = (panel._current(), item.data(0, _ROLE)) if kind == QtCore.QEvent.MouseButtonPress else None
        return True
    return False


def install_delegate(tree):
    from .panel import _Delegate, _ROLE, _eye_icon
    class Delegate(_Delegate):
        def paint(self, painter, option, index):
            source = index.siblingAtColumn(0)
            value = source.data(_ROLE + 4) if index.column() == 1 else None
            row=source.data(_ROLE)
            if row and row.kind=='assembly':return super().paint(painter,option,index)
            if value is None:return super().paint(painter, option, index)
            shifted = QtWidgets.QStyleOptionViewItem(option);shifted.rect.adjust(26, 0, 0, 0)
            super().paint(painter, shifted, index)
            rect = QtCore.QRect(option.rect.left(), option.rect.top(), 26, option.rect.height())
            if option.state & QtWidgets.QStyle.State_Selected:painter.fillRect(rect, option.palette.highlight())
            color = option.palette.text().color()
            if not value[1]:color.setAlpha(130)
            _eye_icon(value[0], color).paint(painter, QtCore.QRect(rect.left()+5, rect.center().y()-8, 16, 16))

        def sizeHint(self, option, index):
            size = super().sizeHint(option, index)
            source = index.siblingAtColumn(0)
            row=source.data(_ROLE)
            if index.column() == 1 and source.data(_ROLE + 4) is not None and row.kind!='assembly':size.setWidth(size.width()+26)
            return size
    tree.setItemDelegate(Delegate(tree))


class AssemblyTree(QtWidgets.QTreeWidget):
    def drawBranches(self,painter,rect,index):
        from .panel import _ROLE,_eye_icon
        source = index.siblingAtColumn(0)
        row=source.data(_ROLE)
        if not row or row.kind!='assembly':return super().drawBranches(painter,rect,index)
        value=source.data(_ROLE+4)
        if value is None:return
        option=QtWidgets.QStyleOptionViewItem();option.initFrom(self);option.rect=rect
        background=index.data(QtCore.Qt.BackgroundRole)
        if background is not None:option.backgroundBrush=background
        if self.selectionModel().isSelected(index):option.state|=QtWidgets.QStyle.State_Selected
        self.style().drawPrimitive(QtWidgets.QStyle.PE_PanelItemViewItem,option,painter,self)
        color=option.palette.text().color()
        if not value[1]:color.setAlpha(130)
        eye=eye_rect(self,self.itemFromIndex(index))
        _eye_icon(value[0],color).paint(painter,QtCore.QRect(eye.center().x()-8,eye.center().y()-8,16,16))


def keep_root_open(item):
    from .panel import _ROLE
    try:row=item.data(0,_ROLE)
    except RuntimeError:return
    if row and row.kind=='assembly':item.setExpanded(True)
