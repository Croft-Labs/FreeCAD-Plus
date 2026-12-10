# SPDX-License-Identifier: LGPL-2.1-or-later
"""One-click, direct-parent constraints using native Fixed joint equations."""
import FreeCAD as App
from . import constraints, document

TITLE = 'Fixed to parent (Ground)'
COMMAND = 'FreeCADPlus_FixedToParent'


def is_ground(joint):
    return getattr(joint, 'PlusConstraintType', '') == 'FixedToParent'


def parent(link):
    if link is None or link.TypeId != 'App::Link' or link.LinkedObject is None:
        raise ValueError('Select component instances to fix to their direct parents.')
    owners = [obj for obj in link.InList if obj.TypeId == 'App::Part' and link in obj.Group]
    if len(owners) != 1 or 'PlusFormat' in owners[0].PropertiesList:
        raise ValueError('Select children of a component assembly.')
    if not constraints.is_plus_document(owners[0].Document):
        raise ValueError('Select instances in a FreeCAD Plus component document.')
    return owners[0]


def selected_links():
    """Resolve the deepest selected occurrence, including viewport subelements."""
    import FreeCADGui as Gui
    links = []
    for entry in Gui.Selection.getSelectionEx('*', 0):
        for sub in entry.SubElementNames or ('',):
            route = entry.Object.getSubObjectList(sub) if sub else [entry.Object]
            candidates = [obj for obj in route if obj.TypeId == 'App::Link']
            if not candidates:
                raise ValueError('Select component instances in Assembly or the model view.')
            link = candidates[-1]
            parent(link)
            if link not in links:
                links.append(link)
    if not links:
        raise ValueError('Select one or more component instances.')
    return links


def create(links):
    """Capture all poses before mutation; a native transaction covers all owners."""
    import FreeCADGui as Gui
    if Gui.Control.activeDialog() or App.getActiveTransaction():
        raise ValueError('Finish the current operation before fixing components.')
    entries = []
    for link in dict.fromkeys(links):
        owner = parent(link)
        if owner not in document.validate(owner.Document).Definitions:
            raise ValueError('Choose a child of a component assembly.')
        constraints.validate_refs(owner, [(owner.Origin, ['', '']), (link, ['', ''])])
        entries.append((owner, link, App.Placement(link.LinkPlacement)))
    if not entries:
        raise ValueError('Select one or more component instances.')
    docs = list(dict.fromkeys(owner.Document for owner, _, _ in entries))
    if any(doc.HasPendingTransaction for doc in docs):
        raise ValueError('Finish the current operation before fixing components.')
    # Repeated clicks are idempotent; releasing is Delete/Undo, never a toggle.
    existing = {(owner, joint.Reference2[0]): joint for owner, _, _ in entries
                for joint in constraints.joints(owner) if is_ground(joint) and joint.Reference2}
    pending = [entry for entry in entries if entry[:2] not in existing]
    if not pending:
        return [existing[owner, link] for owner, link, _ in entries]
    from .fixed_parent_feature import GroundJoint, GroundView
    from .instance_remove import without_solving
    token = App.setActiveTransaction(TITLE)
    try:
        # Do not solve incomplete connectors or move any component on creation.
        with without_solving():
            for owner, link, pose in pending:
                solver = constraints.ensure_solver(owner)
                joint = constraints.group_for(solver).newObject('App::FeaturePython', 'FixedToParent')
                GroundJoint(joint, 0)
                joint.addProperty('App::PropertyString', 'PlusConstraintType', 'Assembly constraint')
                joint.PlusConstraintType = 'FixedToParent'
                joint.addProperty('App::PropertyString', 'ConstraintType', 'Assembly constraint')
                joint.ConstraintType = TITLE
                joint.Detach1 = True
                joint.Detach2 = True
                joint.Placement1 = pose
                joint.Placement2 = App.Placement()
                joint.Reference1 = (owner.Origin, ['', ''])
                joint.Reference2 = (link, ['', ''])
                joint.Label = TITLE + ' — ' + link.Label
                for name in joint.PropertiesList:
                    if name not in ('Label', 'Label2', 'Proxy', 'Suppressed', 'ConstraintType'):
                        joint.setEditorMode(name, 2)
                joint.setEditorMode('ConstraintType', 1)
                if App.GuiUp:
                    GroundView(joint.ViewObject)
                    joint.Visibility = False
                existing[owner, link] = joint
            for doc in docs:
                document.validate(doc)
                doc.recompute()
                document.validate(doc)
        App.closeActiveTransaction(False, token)
    except Exception:
        App.closeActiveTransaction(True, token)
        raise
    return [existing[owner, link] for owner, link, _ in entries]


class Command:
    def GetResources(self):
        return dict(MenuText=TITLE, Pixmap='Assembly_ToggleGrounded',
                    ToolTip='Fix each selected component at its current position and orientation relative to its direct parent assembly.')

    def IsActive(self):
        import FreeCADGui as Gui
        try:
            return (not Gui.Control.activeDialog() and not App.getActiveTransaction()
                    and bool(selected_links()))
        except (ValueError, RuntimeError, ReferenceError, AttributeError):
            return False

    def Activated(self):
        from . import panel
        try:
            result = create(selected_links())
            if panel._panel is not None:
                panel._panel.refresh()
            import FreeCADGui as Gui
            Gui.getMainWindow().statusBar().showMessage(
                'Fixed to parent: %d component(s)' % len(result), 5000)
        except (ValueError, RuntimeError, ReferenceError, AttributeError) as error:
            from .thicken_task import show_error
            show_error(TITLE, str(error))


def install():
    import FreeCADGui as Gui
    Gui.addCommand(COMMAND, Command())
