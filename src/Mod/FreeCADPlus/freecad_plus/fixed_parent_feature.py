# SPDX-License-Identifier: LGPL-2.1-or-later
"""Persist native Fixed connectors without the interactive joint presolve."""
import JointObject


class GroundJoint(JointObject.Joint):
    def setJointConnectors(self, joint, refs):
        # Native Joint.__init__ clears connectors through this hook. Its normal
        # interactive implementation also undoes a previous solve; Ground must
        # not change any existing placements while initializing a blank joint.
        if refs:
            raise ValueError('Fixed to parent has no editable connectors')
        joint.Reference1 = None
        joint.Reference2 = None


class GroundView:
    def __init__(self, view):
        view.Proxy = self

    def attach(self, view):
        pass

    def getIcon(self):
        return ':/icons/Assembly_ToggleGrounded.svg'

    def redrawJointPlacements(self, joint):
        pass  # Native solver refresh hook; Ground has no editable JCS markers.

    def doubleClicked(self, view):
        return True  # No options or task workflow; release using Delete/Undo.

    def dumps(self):
        return None

    def loads(self, state):
        pass
