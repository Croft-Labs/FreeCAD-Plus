# SPDX-License-Identifier: LGPL-2.1-or-later
"""Connect the three presentation choices to the normal application startup."""
from freecad_plus import diagnostics
if diagnostics.install() is None:
    import FreeCAD as App
    App.Console.PrintWarning('FreeCAD Plus could not start persistent diagnostics: '
                             + diagnostics.last_failure + '\n')
from freecad_plus import ui_modes
from freecad_plus import backup_cleanup
backup_cleanup.install()
from freecad_plus import single_tab
single_tab.install()
from freecad_plus import fixed_parent
fixed_parent.install()
from freecad_plus import shape_import
shape_import.install()
from freecad_plus import surface_group_task
surface_group_task.install()
from freecad_plus import numeric_fields
from freecad_plus import idle_tasks
numeric_fields.install()
from freecad_plus import dimension_actions
dimension_actions.install()
from freecad_plus import quantity_links
quantity_links.install()
idle_tasks.install()
ui_modes.install()

from freecad_plus import thicken_task
thicken_task.install()
from freecad_plus import loft_task
loft_task.install()
from freecad_plus import sweep_task
sweep_task.install()
from freecad_plus import helix_task
helix_task.install()
from freecad_plus import curve3d_task
curve3d_task.install()
from freecad_plus import text_task
text_task.install()
from freecad_plus import dressup_task
dressup_task.install()
from freecad_plus import boolean_task
boolean_task.install()
from freecad_plus import clone_task
clone_task.install()
from freecad_plus import appearance_command
appearance_command.install()
from freecad_plus import reference_image_task
reference_image_task.install()
from freecad_plus import trace_task
trace_task.install()
from freecad_plus import trim_task
trim_task.install()
from freecad_plus import plm_ui
plm_ui.install()
from freecad_plus import engineering_task
engineering_task.install()
