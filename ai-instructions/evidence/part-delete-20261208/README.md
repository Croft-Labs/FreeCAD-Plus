# Parts deletion repair — December 8, 2026

## Cause and approved scope

The reported Parts > Delete key fell through to `Std_Delete`. Native group deletion
removed the selected domestic definition and its geometry but retained an incoming
`App::Link`. Recompute reported `Link broken!`; document validation then raised
`Invalid shared component occurrence`, leaving Components in inspection-only mode.
An isolated reproduction using the reported assembly confirmed this and successful
native Undo. Original file hashes were unchanged.

The owner approved the direct native-widget confirmation preview in this chat with
**“Approve and implement”** on December 8. Companion session `03350aa82aad`, baseline
fixture commit `808a14006bb87d3c55aaad6b4b87b392b2f60632`, preview fingerprint
`8d8432bc93d8feb0ba8fbd7355ed3ece91638e9affe64c7cf51cb250588628de`.
Approval was given in chat; the companion approval record was not modified.
The isolated UI fixture showed the selected part and its one same-file instance,
Cancel as default, explicit Delete part, and Undo restoration. It contained no
deletion backend. Private previews and CAD files remain local.

## Implementation

`panel.py` consumes ShortcutOverride and Delete key presses in Parts, including
invalid/multiple selections, so those events cannot invoke native deletion.
`part_delete_ui.py` presents the approved confirmation and shared TaskStatus errors.
`part_delete.py` revalidates exact object identities, references and view context at
acceptance, then removes the definition's owned objects and reviewed local incoming
instances in one native transaction. Ownership traversal never follows outgoing
links into other definitions. Native Part/Body removal owns protected origins.

Other geometry, expressions, assembly constraints and instance patterns referencing
the deletion set block deletion. Imported definitions, loaded importing documents,
pending tasks/transactions, active Edit ancestors and selected active assemblies
are protected. A changed plan must be reviewed again. Solver-driven placement
changes cause rollback; ordinary failure restores the original selection.
Cancel does not mutate the document. Other placements, authored appearance, child
definitions and saved schemas are preserved. Assembly Remove instance is unchanged.
Native Delete outside this Parts keyboard route retains its existing behavior;
this is not a global interception of native commands or direct Python removal.

## Verification

- Eight new deletion tests plus nine applicable existing instance-removal tests
  pass in the source-loaded native GUI. [Source results](source-result.json).
- The same 17 checks pass against the installed modules in a fresh GUI process.
  [Installed results](installed-result.json), [test details](installed-tests.txt),
  [synthetic runtime confirmation](confirmation.png).
- Three older instance-removal tests still access the removed `instance_mode`
  control. The identical AttributeErrors reproduce on the unchanged installed app.
  [Baseline comparison](baseline-tests.txt). They are excluded from the focused
  passing set; the full historical suite is not claimed passing.
- The reported assembly passes real Qt Delete-key entry, Cancel, confirmation,
  one Undo step, Undo/Redo and separate saved-copy reopening. The review removes
  21 owned/link objects including exactly one incoming instance. Surviving BRep
  serialization, placement, appearance, visibility and identities are unchanged.
  Restored geometry is checked by topology, volume, area, length and vertex
  positions: native recompute may serialize the same geometry differently.
  The same complete workflow also passes using only installed modules.
  [Sanitized installed real-file result](real-file-result.json).
- The runtime confirmation matches the approved screenshot. The original CAD
  archives remain unchanged. Private data and real-file screenshots are not
  committed. The public confirmation screenshot uses a synthetic fixture.

## Delivery

Five Python payloads are installed with rollback copies. 293 protected scripts,
native runtime, owner settings and launcher files have unchanged hashes. The
existing desktop shortcut still targets the same launcher and working directory.
[Installation receipt](installation.json). No native rebuild was needed.
Restart the existing FreeCAD Plus application to load the update.
Hosted CI is not run under December Actions rationing; the configured push
workflows target main/releases rather than this development branch.
