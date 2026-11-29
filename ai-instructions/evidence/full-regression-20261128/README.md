# Full FreeCAD Plus regression audit — November 28, 2026

**The suite is not clean.** All current FreeCAD Plus test modules were inventoried and attempted, including the Sweep module added during this run.

First pass: **1127 collected cases across 95 modules** — 1005 pass, 70 failure, 46 error, 1 skip, 5 timeout.

Fresh-process verifiers: **43** — 29 pass, 10 blocked, 4 failure.
Independent follow-up cases: **21** — 4 passed and 17 still failed. These include the initially skipped saved-copy check with its required fixture supplied.

See [all initial failures and traces](failures.md), [case inventory](results.json), [fresh-process results](reopen-results.json), and [isolated follow-up results](recheck-results.json).

## Scope and runtime provenance

The inventory covers every `Test*.py` under `src/Mod/FreeCADPlus`, using module-local unittest classes and their inherited tests. The two Move/Rotate compatibility aliases contain no separate tests; their canonical workflow modules are included. Upstream FreeCAD workbench suites are outside this Plus regression inventory.

Native GUI processes ran sequentially with isolated settings and output directories. Each stalled case had a 180-second inactivity limit; subsequent unstarted cases resumed in a fresh process. Test cases completed before a timeout remain in the case inventory.

The initial Python payload matched `2ba15ce3ec`. Sweep was installed concurrently (`7429cd13eb`); the analytic clone correction (`df1396f9b2`) was installed before the DerivedGeometry module. The final source inventory was `df1396f9b2`. Installed files changed during the run, so the results cover the recorded revisions rather than one immutable build.

The final supplemental run includes the new Sweep module. Follow-up cases and fresh-process checks use the final installed implementation. The two test-fixture changes below were uncommitted during the audit and are published with this report. [Initial and final installed hashes](runtime-provenance.json) record the payloads. The pattern fix separately passes all 37 focused installed checks; see [pattern delivery](../pattern-union-20261128/README.md).

## Preview-focus fixture correction

The old prefill/blur test typed into the hidden numeric backend after the one-expression-field change. It now types into the visible formula editor, asserts visibility, and retains its original commit, revision, manual-preview, edit-prefill and Cancel assertions. Application behavior is unchanged. All 34 extrusion workflow checks pass with the corrected fixture; [test output](extrude-fixture-checks.txt).
The independent installed retry of that exact test passes. The initially recorded failure remains in the first-pass report for traceability.

## Toolbar fixture timeout

The legacy dimension helper waited indefinitely for `SketcherGui__InsertDatum`, while Plus uses `PlusSketchDatumDialog`. A five-second watchdog now reports the active dialog and rejects it, allowing the remaining cases to run. The original assertions remain unchanged; these outdated dialog expectations still fail explicitly. Earlier process-level timeouts remain recorded, and an isolated retry checks the bounded failure path.

## Findings

- All 14 result-name checks and all 19 new Sweep checks pass. The isolated tree-expansion and unused-body checks pass after failing in the main run; they are inconsistent outcomes, not confirmed repeatable application defects. The corrected preview-focus check and fixture-supplied saved-copy check also pass independently.
- The three previously repaired external import checks pass: Extrude source ownership/persistence, Revolve source ownership/recompute, and Loft external-component recompute. Several other fixtures still create duplicate `Part001` component names and are rejected by current import preflight.
- Some fixtures expect removed controls or older native task editors (`instance_mode`, native `getInEdit()` objects, old numeric fields), or assert obsolete error text and file/coordinate-system behavior.
- Visibility, picking, tree expansion, preview and workflow-state assertions also fail. Their traces and isolated retry outcomes are recorded without treating every failed assertion as a confirmed application defect.
- Reopen checks whose producing tests failed before saving the required file are marked blocked by missing fixtures. Other reopen failures remain failures.

## Independent follow-up outcomes

| Test | Result |
| --- | --- |
| `TestAssemblyEyes.TestAssemblyEyes.test_inline_eyes_toggle_without_selection_edit_or_expansion_changes` | Pass |
| `TestComponentBodiesOnly.TestComponentBodiesOnly.test_persistence_native_visibility_and_cleanup` | Fail |
| `TestComponentBodiesOnly.TestComponentBodiesOnly.test_unused_self_nested_and_undo` | Pass |
| `TestComponentClipboard.TestComponentClipboard.test_context_copy_paste_shared_geometry_movement_and_persistence` | Fail |
| `TestComponentClipboard.TestComponentClipboard.test_external_parent_ownership_save_and_import_boundaries` | Fail |
| `TestComponentFading.TestComponentFading.test_identity_recompute_undo_hidden_unused_and_save` | Fail |
| `TestComponentFading.TestComponentFading.test_independent_views_authored_transparency_and_cleanup` | Fail |
| `TestComponentPlanes.TestComponentPlanes.test_cancel_and_deferred_numeric_task` | Fail |
| `TestComponentVisibility.TestComponentVisibility.test_filtered_view_close_preserves_other_view_and_reopen` | Fail |
| `TestComponentWindows.TestComponentWindows.test_unused_windows_have_independent_isolation_and_close_cleanup` | Fail |
| `TestDesignInteractions.TestDesignInteractions.test_external_sketch_preserves_source_and_host_render_visibility` | Fail |
| `TestExtrudeWorkflow.TestExtrudeWorkflow.test_shared_task_prefill_blur_manual_and_cancel` | Pass |
| `TestMeshSettings.TestMeshSettings.test_defaults_cancel_apply_and_new_task` | Fail |
| `TestMoveWorkflow.TestMoveWorkflow.test_invalid_values_readonly_expression_constraint_and_scale` | Fail |
| `TestPlusToolbars.TestPlusToolbars.test_contextual_dimension_preselected_length` | Fail |
| `TestPlusToolbars.TestPlusToolbars.test_contextual_dimension_reference_and_no_dialog` | Fail |
| `TestRevolveWorkflow.TestRevolveWorkflow.test_task_target_colors_invalid_accept_and_numeric_commit` | Fail |
| `TestShellWorkflow.TestShellWorkflow.test_list_delete_remove_clear_and_parameter_focus` | Fail |
| `TestTaskEntryWorkflows.TestTaskEntryWorkflows.test_sketch_watchers_switch_without_workbench_reactivation` | Fail |
| `TestPartsFiles.TestPartsFilesFresh.test_fresh_saved_copy` | Pass |
| `TestPlusToolbars.TestPlusToolbars.test_contextual_dimension_cancel_and_noop` | Fail |

## Fresh-process outcomes

| Verifier | Result |
| --- | --- |
| `TestComponentBodiesOnly.verify_fresh_process` | Pass |
| `TestComponentBooleanOwnership.verify_fresh_process` | Pass |
| `TestComponentClipboard.verify_fresh_process` | Blocked |
| `TestComponentCommandInputs.verify_fresh_process` | Blocked |
| `TestComponentDisplay.verify_fresh_process` | Pass |
| `TestComponentDressUpInputs.verify_fresh_process` | Blocked |
| `TestComponentEligibility.verify_fresh_process` | Pass |
| `TestComponentExport.verify_fresh_process` | Pass |
| `TestComponentExternalExport.verify_fresh_process` | Pass |
| `TestComponentFading.verify_fresh_process` | Blocked |
| `TestComponentHierarchy.verify_fresh_process` | Pass |
| `TestComponentImport.verify_fresh_process` | Pass |
| `TestComponentInputEditors.verify_fresh_process` | Pass |
| `TestComponentModeling.verify_fresh_process` | Blocked |
| `TestComponentPanel.verify_history_fresh_process` | Blocked |
| `TestComponentPanel.verify_ui_modes_reopen` | Blocked |
| `TestComponentPanel.verify_native_creation_reopen` | Failure |
| `TestComponentPilot.verify_fresh_process` | Pass |
| `TestComponentReferences.verify_fresh_process` | Pass |
| `TestComponentRename.verify_fresh_process` | Pass |
| `TestComponentSweepInputs.verify_fresh_process` | Pass |
| `TestComponentVisibility.verify_fresh_process` | Blocked |
| `TestComponentWindows.verify_fresh_process` | Failure |
| `TestExternalDefinitions.verify_fresh_process` | Pass |
| `TestExtrudeVisibility.verify_face_reopen` | Pass |
| `TestExtrudeWorkflow.verify_fresh_process` | Pass |
| `TestFeatureCenteredModeling.verify_fresh_process` | Pass |
| `TestFeatureCenteredModeling.verify_commands_fresh_process` | Blocked |
| `TestFeatureCenteredModeling.verify_targets_fresh_process` | Blocked |
| `TestLegacyBooleanConversion.verify_fresh_process` | Pass |
| `TestLegacyConversion.verify_fresh_process` | Pass |
| `TestPartBooleanInputs.verify_fresh_process` | Pass |
| `TestPartBooleanInputs.verify_section_fresh_process` | Pass |
| `TestPartBooleanInputs.verify_compound_fresh_process` | Pass |
| `TestPartBooleanInputs.verify_compound_links_fresh_process` | Pass |
| `TestPartBooleanInputs.verify_split_join_fresh_process` | Pass |
| `TestPartBooleanInputs.verify_split_property_fresh_process` | Pass |
| `TestPartTransfer.verify_fresh_process` | Pass |
| `TestPlusToolbars.verify_fresh_process` | Pass |
| `TestTrimSlice.verify_fresh_process` | Pass |
| `TestUnusedModels.verify_fresh_process` | Failure |
| `TestUnusedModels.verify_external_fresh_process` | Failure |
| `TestUnusedModels.verify_display_fresh_process` | Pass |

## Preservation and artifacts

The pattern installer verified unchanged profile/shortcut hashes around its own two-file update. The full-run baseline also observed an owner-test profile change during concurrent workspace work; whole-run profile equality is therefore not claimed. All regression launches explicitly used isolated `-u`/`-s` profiles.
The supplied user model and its corrected copy/screenshots remain local and are excluded from Git. The original model hash is unchanged. Generated fixtures are removed after the durable report is archived; rollback payloads are retained.
