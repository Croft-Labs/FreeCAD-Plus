# Full FreeCAD Plus regression results

Modules: 95. Collected test cases: 1127.

error: 46, failure: 70, pass: 1005, skip: 1, timeout: 5

## Failures, errors and timeouts

### TestAssemblyEyes.TestAssemblyEyes.test_inline_eyes_toggle_without_selection_edit_or_expansion_changes

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestAssemblyEyes.py", line 39, in test_inline_eyes_toggle_without_selection_edit_or_expansion_changes
    self.assertTrue(parent.isExpanded())
AssertionError: False is not true

```

### TestComponentBodiesOnly.TestComponentBodiesOnly.test_persistence_native_visibility_and_cleanup

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentBodiesOnly.py", line 110, in test_persistence_native_visibility_and_cleanup
    self.assertIsNotNone(hit(view, 8)); self.assertIsNotNone(hit(view, 33))
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: unexpectedly None

```

### TestComponentBodiesOnly.TestComponentBodiesOnly.test_unused_self_nested_and_undo

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentBodiesOnly.py", line 119, in test_unused_self_nested_and_undo
    editing.edit_unused(self.doc, self.unused); settle()
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\editing.py", line 156, in edit_unused
    session = isolation.begin(doc, view, definition, allow_placed=detached)
              ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\isolation.py", line 58, in begin
    session = Isolation(doc, view, definition, preview, allow_placed=allow_placed)
              ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\isolation.py", line 122, in __init__
    self.window.destroyed.connect(self.close)
    ^^^^^^^^^^^^^^^^^^^^^
AttributeError: 'NoneType' object has no attribute 'destroyed'

```

### TestComponentClipboard.TestComponentClipboard.test_context_copy_paste_shared_geometry_movement_and_persistence

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentClipboard.py", line 54, in test_context_copy_paste_shared_geometry_movement_and_persistence
    self.assertEqual(len(added), 1)
AssertionError: 0 != 1

```

### TestComponentClipboard.TestComponentClipboard.test_external_parent_ownership_save_and_import_boundaries

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentClipboard.py", line 146, in test_external_parent_ownership_save_and_import_boundaries
    external.import_file(self.doc,source)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 163, in import_file
    root, target = prepare_import(doc, source)
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 157, in prepare_import
    naming.check_imports(doc, [target])
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 78, in check_imports
    _check([(part, part.Label, part.Document) for part in [*definitions, *incoming]], root.Document)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 55, in _check
    raise ValueError(f'Component name "{label}" conflicts with "{previous[1]}" in '
ValueError: Component name "Part001" conflicts with "Part001" in Assembly.cadprt; the other component is in Hardware.cadprt. Names must be unique within this file and all imported files (Assembly.cadprt). Rename one component in its defining file.

```

### TestComponentClipboard.TestComponentClipboard.test_keyboard_batch_deduplicates_descendants_and_undo_is_atomic

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentClipboard.py", line 89, in test_keyboard_batch_deduplicates_descendants_and_undo_is_atomic
    self.assertEqual(len(self.widget._clipboard),2)
AssertionError: 1 != 2

```

### TestComponentClipboard.TestComponentClipboard.test_native_editor_pending_transaction_and_stale_menu_guards

Status: failure

```text
ValueError: Import this component into the destination defining file first

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentClipboard.py", line 203, in test_native_editor_pending_transaction_and_stale_menu_guards
    with self.assertRaisesRegex(ValueError,'Copy'):self.widget.paste_row(self.row())
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: "Copy" does not match "Import this component into the destination defining file first"

```

### TestComponentCommandInputs.TestComponentCommandInputs.test_legacy_command_bypass

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentCommandInputs.py", line 148, in test_legacy_command_bypass
    self.assertFalse(errors, errors); accept_task()
                                      ^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentModeling.py", line 33, in accept_task
    button=next(b for b in buttons if b and b.isVisible())
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
StopIteration

```

### TestComponentCommandInputs.TestComponentCommandInputs.test_multitransform_conversion_rejects_original_occurrence

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentCommandInputs.py", line 121, in test_multitransform_conversion_rejects_original_occurrence
    self.denied('PartDesign_MultiTransform', body, 'Reference')
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentCommandInputs.py", line 48, in denied
    self.assertTrue(any(term in error for error in errors for term in reasons), (command, errors))
AssertionError: False is not true : ('PartDesign_MultiTransform', [])

```

### TestComponentCommandInputs.TestComponentCommandInputs.test_pattern_creation_undo_and_save

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentCommandInputs.py", line 109, in test_pattern_creation_undo_and_save
    def test_pattern_creation_undo_and_save(self): self.create_and_save('LinearPattern')
                                                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentCommandInputs.py", line 93, in create_and_save
    target = Gui.activeDocument().getInEdit().Object
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AttributeError: 'NoneType' object has no attribute 'Object'

```

### TestComponentCommandInputs.TestComponentCommandInputs.test_pattern_rejection_stays_in_original_picker

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentCommandInputs.py", line 125, in test_pattern_rejection_stays_in_original_picker
    TestComponentDressUpInputs.fixture(self, 'LinearPattern')
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentDressUpInputs.py", line 55, in fixture
    editing.edit_feature(doc, self.target)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\editing.py", line 334, in edit_feature
    raise ValueError("This item has no available native editor")
ValueError: This item has no available native editor

```

### TestComponentCommandInputs.TestComponentCommandInputs.test_shared_command_rejection_and_mixed_batch

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentCommandInputs.py", line 59, in test_shared_command_rejection_and_mixed_batch
    self.denied('PartDesign_' + name, body, 'Excluded' if kind == 'Excluded' else 'Reference')
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentCommandInputs.py", line 48, in denied
    self.assertTrue(any(term in error for error in errors for term in reasons), (command, errors))
AssertionError: False is not true : ('PartDesign_Mirrored', [])

```

### TestComponentDressUpInputs.TestComponentDressUpInputs.test_legacy_dressup_and_transformed_bypass

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentDressUpInputs.py", line 170, in test_legacy_dressup_and_transformed_bypass
    self.pick('buttonAddFeature', self.boss, legacy=True)
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentDressUpInputs.py", line 64, in pick
    widget = self.control(QtWidgets.QAbstractButton, button)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentReferences.py", line 22, in control
    return next(w for w in Gui.getMainWindow().findChildren(kind,name) if w.isVisible())
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
StopIteration

```

### TestComponentDressUpInputs.TestComponentDressUpInputs.test_transformed_originals_cleanup_undo_and_reopen

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentDressUpInputs.py", line 145, in test_transformed_originals_cleanup_undo_and_reopen
    self.fixture('LinearPattern')
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentDressUpInputs.py", line 55, in fixture
    editing.edit_feature(doc, self.target)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\editing.py", line 334, in edit_feature
    raise ValueError("This item has no available native editor")
ValueError: This item has no available native editor

```

### TestComponentFading.TestComponentFading.test_identity_recompute_undo_hidden_unused_and_save

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentFading.py", line 170, in test_identity_recompute_undo_hidden_unused_and_save
    self.assertIsNone(self.view.getObjectInfoRay(App.Vector(.3,.2,20),App.Vector(0,0,-1)))
AssertionError: {'PickedPoint': Vector (0.30000001192092896, 0.20000000298023224, 8.0), 'Document': 'PanelFixture', 'Object': 'OpacityFace', 'ParentObject': 'File', 'Component': 'Face1', 'SubName': 'Part001Instance.ComponentInstance.OpacityFace.Face1'} is not None

```

### TestComponentFading.TestComponentFading.test_independent_views_authored_transparency_and_cleanup

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentFading.py", line 119, in test_independent_views_authored_transparency_and_cleanup
    self.assertGreater(max(abs(a-b) for a,b in zip(sample(self.view,restored,0),sample(self.view,original,0))),20)
AssertionError: 0 not greater than 20

```

### TestComponentFading.TestComponentFading.test_unavailable_draw_path_preserves_rows_and_recovers_without_polling

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentFading.py", line 146, in test_unavailable_draw_path_preserves_rows_and_recovers_without_polling
    self.assertGreater(len(self.rows(0)),0)
AssertionError: 0 not greater than 0

```

### TestComponentModeling.TestComponentModeling.test_profile_shared_occurrence_rejection_and_native_pad

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentModeling.py", line 74, in test_profile_shared_occurrence_rejection_and_native_pad
    feature=Gui.getDocument(self.doc.Name).getInEdit().Object
            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AttributeError: 'NoneType' object has no attribute 'Object'

```

### TestComponentPanel.TestComponentPanel.test_file_origin_visibility_persistence_and_no_display_model_mutation

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentPanel.py", line 214, in test_file_origin_visibility_persistence_and_no_display_model_mutation
    self.assertEqual(self.widget.trees[1].topLevelItemCount(), 0)
AssertionError: 1 != 0

```

### TestComponentPanel.TestComponentPanel.test_mouse_selection_double_click_edit_and_model_occurrence_memory

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentPanel.py", line 112, in test_mouse_selection_double_click_edit_and_model_occurrence_memory
    self.assertEqual(self.widget.tabs.currentIndex(), 2)
AssertionError: 1 != 2

```

### TestComponentPanel.TestComponentPanel.test_nested_import_labels_and_external_edit_remain_in_assembly

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentPanel.py", line 176, in test_nested_import_labels_and_external_edit_remain_in_assembly
    external.import_file(self.doc, source)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 163, in import_file
    root, target = prepare_import(doc, source)
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 157, in prepare_import
    naming.check_imports(doc, [target])
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 78, in check_imports
    _check([(part, part.Label, part.Document) for part in [*definitions, *incoming]], root.Document)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 55, in _check
    raise ValueError(f'Component name "{label}" conflicts with "{previous[1]}" in '
ValueError: Component name "Shared child" conflicts with "Shared child" in Assembly.cadprt; the other component is in Hardware.cadprt. Names must be unique within this file and all imported files (Assembly.cadprt). Rename one component in its defining file.

```

### TestComponentPanel.TestComponentPanel.test_tab_guard_stale_rows_and_per_view_context

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentPanel.py", line 145, in test_tab_guard_stale_rows_and_per_view_context
    self.assertEqual(editing.context_path(self.doc)[1], (self.first, self.nested))
AssertionError: Tuples differ: (<App::Link object>, <App::Link object>) != (<App::Link object>, <App::Link object>)

First differing element 0:
<App::Link object>
<App::Link object>

  (<App::Link object>, <App::Link object>)

```

### TestComponentPanel.TestHistoryVisibility.test_defaults_creation_only_and_reopen_preserves_hidden_groups

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentPanel.py", line 333, in test_defaults_creation_only_and_reopen_preserves_hidden_groups
    self.assertTrue(all(o.Visibility for o in owner.Origin.OriginFeatures))
AssertionError: False is not true

```

### TestComponentPanel.TestHistoryVisibility.test_external_visibility_is_source_owned_and_persists

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentPanel.py", line 445, in test_external_visibility_is_source_owned_and_persists
    external.import_file(self.doc, source)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 163, in import_file
    root, target = prepare_import(doc, source)
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 157, in prepare_import
    naming.check_imports(doc, [target])
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 78, in check_imports
    _check([(part, part.Label, part.Document) for part in [*definitions, *incoming]], root.Document)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 55, in _check
    raise ValueError(f'Component name "{label}" conflicts with "{previous[1]}" in '
ValueError: Component name "Part001" conflicts with "Part001" in Assembly.cadprt; the other component is in Source.cadprt. Names must be unique within this file and all imported files (Assembly.cadprt). Rename one component in its defining file.

```

### TestComponentPanel.TestHistoryVisibility.test_group_and_individual_eyes_atomic_undo_and_mixed_state

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentPanel.py", line 306, in test_group_and_individual_eyes_atomic_undo_and_mixed_state
    self.assertTrue(all(not o.Visibility for o in planes))
AssertionError: False is not true

```

### TestComponentPanel.TestHistoryVisibility.test_hidden_origin_and_body_reveal_in_single_transaction

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentPanel.py", line 405, in test_hidden_origin_and_body_reveal_in_single_transaction
    self.eye(origin); self.assertFalse(origin.Visibility)
                      ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: True is not false

```

### TestComponentPanel.TestHistoryVisibility.test_origin_group_and_left_margin_survive_resize_and_collapse

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentPanel.py", line 263, in test_origin_group_and_left_margin_survive_resize_and_collapse
    self.assertEqual(self.widget.tabs.currentIndex(), 2)
AssertionError: 0 != 2

```

### TestComponentPanel.TestNativeComponentCreation.test_external_definition_owns_new_part

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentPanel.py", line 884, in test_external_definition_owns_new_part
    external.import_file(doc, source)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 163, in import_file
    root, target = prepare_import(doc, source)
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 157, in prepare_import
    naming.check_imports(doc, [target])
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 78, in check_imports
    _check([(part, part.Label, part.Document) for part in [*definitions, *incoming]], root.Document)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 55, in _check
    raise ValueError(f'Component name "{label}" conflicts with "{previous[1]}" in '
ValueError: Component name "Part001" conflicts with "Part001" in CreationAssembly.cadprt; the other component is in CreationSource.cadprt. Names must be unique within this file and all imported files (CreationAssembly.cadprt). Rename one component in its defining file.

```

### TestComponentPanel.TestUIModes.test_03_native_pad_pocket_survive_presentation_changes

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentPanel.py", line 662, in test_03_native_pad_pocket_survive_presentation_changes
    pad=Gui.getDocument(doc.Name).getInEdit().Object
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AttributeError: 'NoneType' object has no attribute 'Object'

```

### TestComponentPilot.TestComponentPilot.test_persistence_fixture

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentPilot.py", line 155, in test_persistence_fixture
    with self.assertRaises(ValueError):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: ValueError not raised

```

### TestComponentPilot.TestComponentPilot.test_structure_context_and_empty_file

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentPilot.py", line 73, in test_structure_context_and_empty_file
    self.doc.removeObject(obj.Name)
RuntimeError: The component's base coordinate system cannot be deleted.

```

### TestComponentPlanes.TestComponentPlanes.test_cancel_and_deferred_numeric_task

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentPlanes.py", line 87, in test_cancel_and_deferred_numeric_task
    self.assertEqual(task.revisions,revision+1)
AssertionError: 1 != 2

```

### TestComponentPlanes.TestComponentPlanes.test_external_source_and_occurrence_guards

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentPlanes.py", line 188, in test_external_source_and_occurrence_guards
    external.import_file(self.doc,source)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 163, in import_file
    root, target = prepare_import(doc, source)
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 157, in prepare_import
    naming.check_imports(doc, [target])
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 78, in check_imports
    _check([(part, part.Label, part.Document) for part in [*definitions, *incoming]], root.Document)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 55, in _check
    raise ValueError(f'Component name "{label}" conflicts with "{previous[1]}" in '
ValueError: Component name "Part001" conflicts with "Part001" in PlaneAssembly.cadprt; the other component is in PlaneSource.cadprt. Names must be unique within this file and all imported files (PlaneAssembly.cadprt). Rename one component in its defining file.

```

### TestComponentPlanes.TestComponentPlanes.test_origin_axis_toggle_and_delete_restore_defaults

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentPlanes.py", line 309, in test_origin_axis_toggle_and_delete_restore_defaults
    self.assertEqual(task.origin_refs,expected)
AssertionError: Lists differ: [(<Part::Feature>, 'Vertex1')] != []

First list contains 1 additional elements.
First extra element 0:
(<Part::Feature>, 'Vertex1')

- [(<Part::Feature>, 'Vertex1')]
+ []

```

### TestComponentPlanes.TestComponentPlanes.test_preselection_toggle_delete_and_highlight_cleanup

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentPlanes.py", line 284, in test_preselection_toggle_delete_and_highlight_cleanup
    self.assertEqual(len(task.refs),1)
AssertionError: 2 != 1

```

### TestComponentPlanes.TestMoveNumericCommit.test_typing_does_not_rebuild_move_preview

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentPlanes.py", line 444, in test_typing_does_not_rebuild_move_preview
    self.assertEqual(update.call_count,0)
AssertionError: 2 != 0

```

### TestComponentVisibility.TestComponentVisibility.test_filtered_view_close_preserves_other_view_and_reopen

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentVisibility.py", line 52, in test_filtered_view_close_preserves_other_view_and_reopen
    self.assertIsNone(self.hit(view,0));self.assertIsNotNone(self.hit(other,0))
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: {'PickedPoint': Vector (0.30000001192092896, 0.20000000298023224, 5.0), 'Document': 'PanelFixture', 'Object': 'Pad', 'ParentObject': 'File', 'Component': 'Face3', 'SubName': 'Part001Instance.ComponentInstance.Body.Pad.Face3'} is not None

```

### TestComponentVisibility.TestComponentVisibility.test_native_hiding_is_view_local_and_clears

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentVisibility.py", line 36, in test_native_hiding_is_view_local_and_clears
    self.assertIsNone(self.hit(view,0));self.assertIsNotNone(self.hit(view,25))
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: {'PickedPoint': Vector (0.30000001192092896, 0.20000000298023224, 5.0), 'Document': 'PanelFixture', 'Object': 'Pad', 'ParentObject': 'File', 'Component': 'Face3', 'SubName': 'Part001Instance.ComponentInstance.Body.Pad.Face3'} is not None

```

### TestComponentVisibility.TestComponentVisibility.test_native_validation_recompute_and_persistence

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentVisibility.py", line 79, in test_native_validation_recompute_and_persistence
    display.set_state(self.root,self.first,shown=False);settle();self.assertIsNone(self.hit(view,0))
                                                                 ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: {'PickedPoint': Vector (0.30000001192092896, 0.20000000298023224, 5.0), 'Document': 'PanelFixture', 'Object': 'Pad', 'ParentObject': 'File', 'Component': 'Face3', 'SubName': 'Part001Instance.ComponentInstance.Body.Pad.Face3'} is not None

```

### TestComponentWindows.TestComponentWindows.test_unused_windows_have_independent_isolation_and_close_cleanup

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestComponentWindows.py", line 128, in test_unused_windows_have_independent_isolation_and_close_cleanup
    self.assertTrue(first.closed)
AssertionError: False is not true

```

### TestDesignInteractions.TestDesignInteractions.test_external_sketch_preserves_source_and_host_render_visibility

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestDesignInteractions.py", line 248, in test_external_sketch_preserves_source_and_host_render_visibility
    document.save_document(source,folder/'Source.cadprt');external.import_file(self.doc,source)
                                                          ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 163, in import_file
    root, target = prepare_import(doc, source)
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 157, in prepare_import
    naming.check_imports(doc, [target])
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 78, in check_imports
    _check([(part, part.Label, part.Document) for part in [*definitions, *incoming]], root.Document)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 55, in _check
    raise ValueError(f'Component name "{label}" conflicts with "{previous[1]}" in '
ValueError: Component name "Part001" conflicts with "Part001" in Assembly.cadprt; the other component is in Source.cadprt. Names must be unique within this file and all imported files (Assembly.cadprt). Rename one component in its defining file.

```

### TestDesignInteractions.TestDesignInteractions.test_external_source_planes_and_datum_ownership

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestDesignInteractions.py", line 159, in test_external_source_planes_and_datum_ownership
    external.import_file(self.doc,source)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 163, in import_file
    root, target = prepare_import(doc, source)
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 157, in prepare_import
    naming.check_imports(doc, [target])
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 78, in check_imports
    _check([(part, part.Label, part.Document) for part in [*definitions, *incoming]], root.Document)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 55, in _check
    raise ValueError(f'Component name "{label}" conflicts with "{previous[1]}" in '
ValueError: Component name "Part001" conflicts with "Part001" in Assembly.cadprt; the other component is in Source.cadprt. Names must be unique within this file and all imported files (Assembly.cadprt). Rename one component in its defining file.

```

### TestDesignInteractions.TestDesignInteractions.test_extrude_and_plane_arrows_commit_while_typing_waits

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestDesignInteractions.py", line 174, in test_extrude_and_plane_arrows_commit_while_typing_waits
    arrow(field,True);self.assertTrue(field.hasFocus());self.assertEqual(task.values[field],13)
                      ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: False is not true

```

### TestDesignInteractions.TestSketchCoordinateVisibility.test_external_source_frame_and_host_context_cleanup

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestDesignInteractions.py", line 385, in test_external_source_frame_and_host_context_cleanup
    document.save_document(source,folder/'Source.cadprt');external.import_file(self.doc,source)
                                                          ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 163, in import_file
    root, target = prepare_import(doc, source)
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 157, in prepare_import
    naming.check_imports(doc, [target])
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 78, in check_imports
    _check([(part, part.Label, part.Document) for part in [*definitions, *incoming]], root.Document)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 55, in _check
    raise ValueError(f'Component name "{label}" conflicts with "{previous[1]}" in '
ValueError: Component name "Part001" conflicts with "Part001" in Host.cadprt; the other component is in Source.cadprt. Names must be unique within this file and all imported files (Host.cadprt). Rename one component in its defining file.

```

### TestDesignInteractions.TestSketchCreationAndTaskTabs.test_external_native_task_restores_host_tab

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestDesignInteractions.py", line 745, in test_external_native_task_restores_host_tab
    document.save_document(source,folder/'Source.cadprt');external.import_file(self.doc,source)
                                                          ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 163, in import_file
    root, target = prepare_import(doc, source)
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 157, in prepare_import
    naming.check_imports(doc, [target])
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 78, in check_imports
    _check([(part, part.Label, part.Document) for part in [*definitions, *incoming]], root.Document)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 55, in _check
    raise ValueError(f'Component name "{label}" conflicts with "{previous[1]}" in '
ValueError: Component name "Part001" conflicts with "Part001" in Host.cadprt; the other component is in Source.cadprt. Names must be unique within this file and all imported files (Host.cadprt). Rename one component in its defining file.

```

### TestDesignInteractions.TestSketchExitFit.test_external_source_fits_host_view

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestDesignInteractions.py", line 503, in test_external_source_fits_host_view
    document.save_document(source,folder/'Source.cadprt');external.import_file(self.doc,source)
                                                          ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 163, in import_file
    root, target = prepare_import(doc, source)
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 157, in prepare_import
    naming.check_imports(doc, [target])
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 78, in check_imports
    _check([(part, part.Label, part.Document) for part in [*definitions, *incoming]], root.Document)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 55, in _check
    raise ValueError(f'Component name "{label}" conflicts with "{previous[1]}" in '
ValueError: Component name "Part001" conflicts with "Part001" in Host.cadprt; the other component is in Source.cadprt. Names must be unique within this file and all imported files (Host.cadprt). Rename one component in its defining file.

```

### TestDesignToolbarUpdate.TestDesignToolbarUpdate.test_00_boolean_group_exactly_matches_part_and_survives_reload

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestDesignToolbarUpdate.py", line 46, in test_00_boolean_group_exactly_matches_part_and_survives_reload
    cold=self.boolean_signature();self.assertEqual(len(cold),9)
                                  ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 10 != 9

```

### TestExtrudeVisibility.TestExtrudeValidityDisplay.test_existing_feature_edit_and_external_source_cleanup

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestExtrudeVisibility.py", line 154, in test_existing_feature_edit_and_external_source_cleanup
    document.save_document(source,folder/'Source.cadprt');external.import_file(self.doc,source)
                                                          ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 163, in import_file
    root, target = prepare_import(doc, source)
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 157, in prepare_import
    naming.check_imports(doc, [target])
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 78, in check_imports
    _check([(part, part.Label, part.Document) for part in [*definitions, *incoming]], root.Document)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 55, in _check
    raise ValueError(f'Component name "{label}" conflicts with "{previous[1]}" in '
ValueError: Component name "Part001" conflicts with "Part001" in Host.cadprt; the other component is in Source.cadprt. Names must be unique within this file and all imported files (Host.cadprt). Rename one component in its defining file.

```

### TestExtrudeVisibility.TestExtrudeValidityDisplay.test_hidden_history_target_container_focus_and_eye_overrides

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestExtrudeVisibility.py", line 65, in test_hidden_history_target_container_focus_and_eye_overrides
    self.assertAlmostEqual(self.material(task.target_overlay).transparency[0],.65,places=5)
AssertionError: 0.0 != 0.65 within 5 places (0.65 difference)

```

### TestExtrudeVisibility.TestExtrudeVisibility.test_external_extrude_restores_source_and_host_and_keeps_eye_intent

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestExtrudeVisibility.py", line 362, in test_external_extrude_restores_source_and_host_and_keeps_eye_intent
    document.save_document(source,folder/'Source.cadprt');external.import_file(self.doc,source)
                                                          ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 163, in import_file
    root, target = prepare_import(doc, source)
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 157, in prepare_import
    naming.check_imports(doc, [target])
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 78, in check_imports
    _check([(part, part.Label, part.Document) for part in [*definitions, *incoming]], root.Document)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 55, in _check
    raise ValueError(f'Component name "{label}" conflicts with "{previous[1]}" in '
ValueError: Component name "Part001" conflicts with "Part001" in Host.cadprt; the other component is in Source.cadprt. Names must be unique within this file and all imported files (Host.cadprt). Rename one component in its defining file.

```

### TestExtrudeVisibility.TestExtrudeVisibility.test_external_sketch_preserves_source_and_host_render_visibility

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestDesignInteractions.py", line 248, in test_external_sketch_preserves_source_and_host_render_visibility
    document.save_document(source,folder/'Source.cadprt');external.import_file(self.doc,source)
                                                          ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 163, in import_file
    root, target = prepare_import(doc, source)
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 157, in prepare_import
    naming.check_imports(doc, [target])
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 78, in check_imports
    _check([(part, part.Label, part.Document) for part in [*definitions, *incoming]], root.Document)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 55, in _check
    raise ValueError(f'Component name "{label}" conflicts with "{previous[1]}" in '
ValueError: Component name "Part001" conflicts with "Part001" in Assembly.cadprt; the other component is in Source.cadprt. Names must be unique within this file and all imported files (Assembly.cadprt). Rename one component in its defining file.

```

### TestExtrudeVisibility.TestExtrudeVisibility.test_external_source_planes_and_datum_ownership

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestDesignInteractions.py", line 159, in test_external_source_planes_and_datum_ownership
    external.import_file(self.doc,source)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 163, in import_file
    root, target = prepare_import(doc, source)
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 157, in prepare_import
    naming.check_imports(doc, [target])
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 78, in check_imports
    _check([(part, part.Label, part.Document) for part in [*definitions, *incoming]], root.Document)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 55, in _check
    raise ValueError(f'Component name "{label}" conflicts with "{previous[1]}" in '
ValueError: Component name "Part001" conflicts with "Part001" in Assembly.cadprt; the other component is in Source.cadprt. Names must be unique within this file and all imported files (Assembly.cadprt). Rename one component in its defining file.

```

### TestExtrudeVisibility.TestExtrudeVisibility.test_extrude_and_plane_arrows_commit_while_typing_waits

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestDesignInteractions.py", line 174, in test_extrude_and_plane_arrows_commit_while_typing_waits
    arrow(field,True);self.assertTrue(field.hasFocus());self.assertEqual(task.values[field],13)
                      ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: False is not true

```

### TestExtrudeVisibility.TestExtrudeVisibility.test_eye_clicks_persist_and_remain_undoable

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestExtrudeVisibility.py", line 220, in test_eye_clicks_persist_and_remain_undoable
    self.doc.undo();settle();self.assertFalse(hidden.Visibility)
                             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: True is not false

```

### TestExtrudeVisibility.TestExtrudeVisibility.test_part_tree_visibility_joins_native_task_transaction

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestExtrudeVisibility.py", line 384, in test_part_tree_visibility_joins_native_task_transaction
    row=next(i.data(0,panel._ROLE) for i in self.panel._maps[1].values()
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
StopIteration

```

### TestExtrudeVisibility.TestExtrudeVisibility.test_save_during_preview_stores_original_material_and_visibility

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestExtrudeVisibility.py", line 349, in test_save_during_preview_stores_original_material_and_visibility
    with zipfile.ZipFile(path) as archive:
         ^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\bin\Lib\zipfile\__init__.py", line 1336, in __init__
    self.fp = io.open(file, filemode)
              ^^^^^^^^^^^^^^^^^^^^^^^
FileNotFoundError: [Errno 2] No such file or directory: '<validation>\\TestExtrudeVisibility\\1\\during-preview.FCStd'

```

### TestExtrudeVisibility.TestExtrudeVisibility.test_target_field_color_focus_and_original_material_on_accept

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestExtrudeVisibility.py", line 237, in test_target_field_color_focus_and_original_material_on_accept
    self.assertEqual(target.ViewObject.Transparency,65)
AssertionError: 0 != 65

```

### TestExtrudeWorkflow.TestExtrudeWorkflow.test_shared_task_prefill_blur_manual_and_cancel

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestExtrudeWorkflow.py", line 406, in test_shared_task_prefill_blur_manual_and_cancel
    self.assertEqual(task.values[field],12.5);self.assertEqual(task.revisions,revision+1)
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 8 != 12.5

```

### TestFeatureCenteredModeling.TestFeatureCenteredCommands.test_external_native_sketch_and_pad_cancel_accept

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestFeatureCenteredModeling.py", line 380, in test_external_native_sketch_and_pad_cancel_accept
    external.import_file(self.doc, source)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 163, in import_file
    root, target = prepare_import(doc, source)
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 157, in prepare_import
    naming.check_imports(doc, [target])
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 78, in check_imports
    _check([(part, part.Label, part.Document) for part in [*definitions, *incoming]], root.Document)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 55, in _check
    raise ValueError(f'Component name "{label}" conflicts with "{previous[1]}" in '
ValueError: Component name "Part001" conflicts with "Part001" in Assembly.cadprt; the other component is in Source.cadprt. Names must be unique within this file and all imported files (Assembly.cadprt). Rename one component in its defining file.

```

### TestFeatureCenteredModeling.TestFeatureCenteredCommands.test_native_extrude_cancel_restores_standalone_sketch

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestFeatureCenteredModeling.py", line 301, in test_native_extrude_cancel_restores_standalone_sketch
    self.start_pad()  # Native command can find the single unconsumed profile.
    ^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\TestFeatureCenteredModeling.py", line 264, in start_pad
    feature = Gui.getDocument(self.doc.Name).getInEdit().Object
              ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AttributeError: 'NoneType' object has no attribute 'Object'

```

### TestFeatureCenteredModeling.TestFeatureCenteredCommands.test_native_multiple_profile_picker_cancel_and_accept

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestFeatureCenteredModeling.py", line 358, in test_native_multiple_profile_picker_cancel_and_accept
    self.assertEqual(self.snapshot(), before)
AssertionError: Tuples differ: ({'Fi[724 chars]01': False, 'Y_Axis001': False, 'Z_Axis001': F[150 chars]}, 3) != ({'Fi[724 chars]01': True, 'Y_Axis001': True, 'Z_Axis001': Tru[146 chars]}, 3)

First differing element 2:
{'Fil[193 chars]01': False, 'Y_Axis001': False, 'Z_Axis001': F[146 chars]True}
{'Fil[193 chars]01': True, 'Y_Axis001': True, 'Z_Axis001': Tru[142 chars]True}

Diff is 1391 characters long. Set self.maxDiff to None to see it.

```

### TestFeatureCenteredModeling.TestFeatureCenteredCommands.test_native_selected_curve_and_invalid_task_cancel

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestFeatureCenteredModeling.py", line 330, in test_native_selected_curve_and_invalid_task_cancel
    feature = self.start_pad(sketch, 'Edge1')
              ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\TestFeatureCenteredModeling.py", line 264, in start_pad
    feature = Gui.getDocument(self.doc.Name).getInEdit().Object
              ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AttributeError: 'NoneType' object has no attribute 'Object'

```

### TestFeatureCenteredModeling.TestFeatureCenteredCommands.test_native_sketch_cancel_and_extrude_accept_undo

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestFeatureCenteredModeling.py", line 282, in test_native_sketch_cancel_and_extrude_accept_undo
    feature = self.start_pad(sketch)
              ^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\TestFeatureCenteredModeling.py", line 264, in start_pad
    feature = Gui.getDocument(self.doc.Name).getInEdit().Object
              ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AttributeError: 'NoneType' object has no attribute 'Object'

```

### TestFeatureCenteredModeling.TestFeatureCenteredTargets.test_external_target_operations_stay_in_defining_file

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestFeatureCenteredModeling.py", line 666, in test_external_target_operations_stay_in_defining_file
    external.import_file(self.doc, source)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 163, in import_file
    root, target = prepare_import(doc, source)
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 157, in prepare_import
    naming.check_imports(doc, [target])
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 78, in check_imports
    _check([(part, part.Label, part.Document) for part in [*definitions, *incoming]], root.Document)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 55, in _check
    raise ValueError(f'Component name "{label}" conflicts with "{previous[1]}" in '
ValueError: Component name "Part001" conflicts with "Part001" in Assembly.cadprt; the other component is in Source.cadprt. Names must be unique within this file and all imported files (Assembly.cadprt). Rename one component in its defining file.

```

### TestFeatureCenteredModeling.TestFeatureCenteredTargets.test_native_cancel_preserves_hidden_profile_and_target

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestFeatureCenteredModeling.py", line 585, in test_native_cancel_preserves_hidden_profile_and_target
    result = self.start(which, sketch, target)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\TestFeatureCenteredModeling.py", line 462, in start
    feature = Gui.getDocument(self.doc.Name).getInEdit().Object
              ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AttributeError: 'NoneType' object has no attribute 'Object'

```

### TestFeatureCenteredModeling.TestFeatureCenteredTargets.test_native_explicit_target_ignores_active_body

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestFeatureCenteredModeling.py", line 549, in test_native_explicit_target_ignores_active_body
    result = self.start('Pad', sketch, first)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\TestFeatureCenteredModeling.py", line 462, in start
    feature = Gui.getDocument(self.doc.Name).getInEdit().Object
              ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AttributeError: 'NoneType' object has no attribute 'Object'

```

### TestFeatureCenteredModeling.TestFeatureCenteredTargets.test_native_picker_rechecks_edited_component

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestFeatureCenteredModeling.py", line 649, in test_native_picker_rechecks_edited_component
    listing = next(w for w in Gui.getMainWindow().findChildren(QtWidgets.QListWidget)
              ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
StopIteration

```

### TestFeatureCenteredModeling.TestFeatureCenteredTargets.test_native_target_survives_profile_picker

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestFeatureCenteredModeling.py", line 614, in test_native_target_survives_profile_picker
    listing = next(w for w in Gui.getMainWindow().findChildren(QtWidgets.QListWidget)
              ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
StopIteration

```

### TestFeatureCenteredModeling.TestFeatureCenteredTargets.test_native_unique_target_and_ambiguous_target_rejection

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestFeatureCenteredModeling.py", line 595, in test_native_unique_target_and_ambiguous_target_rejection
    result = self.start('Pocket', sketch)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\TestFeatureCenteredModeling.py", line 462, in start
    feature = Gui.getDocument(self.doc.Name).getInEdit().Object
              ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AttributeError: 'NoneType' object has no attribute 'Object'

```

### TestInstanceRemoval.TestInstanceRemoval.test_hidden_reference_excluded_and_condensed_singletons

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestInstanceRemoval.py", line 191, in test_hidden_reference_excluded_and_condensed_singletons
    self.dock.instance_mode.setCurrentText('Condensed')
    ^^^^^^^^^^^^^^^^^^^^^^^
AttributeError: 'ComponentPanel' object has no attribute 'instance_mode'

```

### TestInstanceRemoval.TestInstanceRemoval.test_native_menu_delete_cancel_and_ineligible_delete_routing

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestInstanceRemoval.py", line 295, in test_native_menu_delete_cancel_and_ineligible_delete_routing
    self.dock.instance_mode.setCurrentText('Condensed')
    ^^^^^^^^^^^^^^^^^^^^^^^
AttributeError: 'ComponentPanel' object has no attribute 'instance_mode'

```

### TestInstanceRemoval.TestInstanceRemoval.test_stale_plan_context_root_group_pattern_and_edit_guards

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestInstanceRemoval.py", line 162, in test_stale_plan_context_root_group_pattern_and_edit_guards
    self.dock.instance_mode.setCurrentText('Condensed')
    ^^^^^^^^^^^^^^^^^^^^^^^
AttributeError: 'ComponentPanel' object has no attribute 'instance_mode'

```

### TestMeshSettings.TestMeshSettings.test_defaults_cancel_apply_and_new_task

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestMeshSettings.py", line 51, in test_defaults_cancel_apply_and_new_task
    saved=json.loads(task.result.MeshSettings);self.assertAlmostEqual(saved['parameters']['LinearDeflection'],.025)
                                               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 0.08 != 0.025 within 7 places (0.055 difference)

```

### TestMoveWorkflow.TestMoveWorkflow.test_invalid_values_readonly_expression_constraint_and_scale

Status: failure

```text
ValueError: Use compatible units for this dimension.

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestMoveWorkflow.py", line 192, in test_invalid_values_readonly_expression_constraint_and_scale
    with self.assertRaisesRegex(ValueError, 'valid'): task.apply()
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: "valid" does not match "Use compatible units for this dimension."

```

### TestPartTransfer.TestPartTransfer.test_export_external_children_domesticates_and_deduplicates_labels

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestPartTransfer.py", line 212, in test_export_external_children_domesticates_and_deduplicates_labels
    path = self.export([self.drive, self.cover])
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\TestPartTransfer.py", line 165, in export
    return part_transfer_ops.export_parts(parts or [self.drive, self.cover], self.out/name)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\part_transfer_ops.py", line 62, in export_parts
    document.save_document(destination, staged)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\document.py", line 461, in save_document
    doc.save()
OSError: Failed to open file

```

### TestPartTransfer.TestPartTransfer.test_export_native_sketch_pad_history_expression_and_display

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestPartTransfer.py", line 238, in test_export_native_sketch_pad_history_expression_and_display
    path = self.export([self.drive])
           ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\TestPartTransfer.py", line 165, in export
    return part_transfer_ops.export_parts(parts or [self.drive, self.cover], self.out/name)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\part_transfer_ops.py", line 62, in export_parts
    document.save_document(destination, staged)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\document.py", line 461, in save_document
    doc.save()
OSError: Failed to open file

```

### TestPartTransfer.TestPartTransfer.test_export_write_failure_cleans_private_files_and_document

Status: failure

```text
OSError: Failed to open file

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestPartTransfer.py", line 327, in test_export_write_failure_cleans_private_files_and_document
    with self.assertRaisesRegex(OSError, 'Injected'): self.export()
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: "Injected" does not match "Failed to open file"

```

### TestPatternCorrections.TestPatternCompletion.test_apply_reset_done_commit_empty_close_and_cancel

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestPatternCorrections.py", line 113, in test_apply_reset_done_commit_empty_close_and_cancel
    self.assertEqual(self.p.items.count(),0);self.assertFalse(self.p.d1.reference.text())
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 1 != 0

```

### TestPatternCorrections.TestPatternCompletion.test_invalid_entry_and_failed_done_preserve_pending_input

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestPatternCorrections.py", line 131, in test_invalid_entry_and_failed_done_preserve_pending_input
    self.assertIsNone(self.p._helper_node)
AssertionError: <pivy.coin.SoSeparator; proxy of <Swig Object of type 'SoSeparator *' at 0x00000245EF1660D0> > is not None

```

### TestPatternGroups.TestPatternGroupView.test_dense_inch_grid_defers_labels_and_preserves_chains

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestPatternGroups.py", line 342, in test_dense_inch_grid_defers_labels_and_preserves_chains
    self.assertAlmostEqual(self.p.options()[axis]['value'],2.54,places=10)
                           ^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\sketch_pattern_task.py", line 433, in options
    center=self.references.get(self.center), d1=self.extent_options(self.d1),
                                                ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\sketch_pattern_task.py", line 423, in extent_options
    values['units']=units({'value':extent.value,'value2':extent.value2})
                    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\quantity_fields.py", line 128, in units
    return {**{key: field._unit for key, field in fields.items()}, **export(fields)}
                                                                     ^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\quantity_links.py", line 62, in export
    if controller:controller.prepare()
                  ^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\dimension_formula.py", line 194, in prepare
    if not self.valid:raise ValueError(self.field._formula_error)
                      ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
ValueError: Failed to parse expression '0.10 minm'

```

### TestPatternGroups.TestPatternGroupView.test_group_pitch_editor_preserves_units

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestPatternGroups.py", line 450, in test_group_pitch_editor_preserves_units
    self.assertEqual(c.PresentationUnit,'in');self.assertAlmostEqual(c.Value,.123456*25.4,places=10)
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: '' != 'in'
+ in


```

### TestPendingWorkflows.TestPendingWorkflows.test_shell_face_scope_and_focus_restore

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestPendingWorkflows.py", line 174, in test_shell_face_scope_and_focus_restore
    self.assertEqual(selection_scope.current()[0],'curve')
AssertionError: 'surface' != 'curve'
- surface
+ curve


```

### TestPlaneHistoryWorkflow.TestPlaneHistoryWorkflow.test_external_history_order_is_source_owned

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestPlaneHistoryWorkflow.py", line 253, in test_external_history_order_is_source_owned
    external.import_file(self.doc,source)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 163, in import_file
    root, target = prepare_import(doc, source)
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 157, in prepare_import
    naming.check_imports(doc, [target])
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 78, in check_imports
    _check([(part, part.Label, part.Document) for part in [*definitions, *incoming]], root.Document)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 55, in _check
    raise ValueError(f'Component name "{label}" conflicts with "{previous[1]}" in '
ValueError: Component name "Part001" conflicts with "Part001" in HostOrder.cadprt; the other component is in SourceOrder.cadprt. Names must be unique within this file and all imported files (HostOrder.cadprt). Rename one component in its defining file.

```

### TestPlusToolbars.TestPlusToolbars.test_contextual_dimension_preselected_length

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 686, in check_constraint_retention
    dispatch(command, classic)
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 1788, in dispatch
    self.contextual_action(view, classic, continuous, text='22 mm')
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 1725, in contextual_action
    self.dimension_action(command, text=text, accept=accept, reference=reference, invoke=finish)
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 1304, in dimension_action
    self.assertEqual(errors, [])
AssertionError: Lists differ: ['Expected SketcherGui__InsertDatum within[48 chars]log'] != []

First list contains 1 additional elements.
First extra element 0:
'Expected SketcherGui__InsertDatum within five seconds; active dialog: PlusSketchDatumDialog'

+ []
- ['Expected SketcherGui__InsertDatum within five seconds; active dialog: '
-  'PlusSketchDatumDialog']

```

### TestPlusToolbars.TestPlusToolbars.test_contextual_dimension_reference_and_no_dialog

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 686, in check_constraint_retention
    dispatch(command, classic)
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 1840, in reference
    self.contextual_action(view, classic, reference=True)
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 1725, in contextual_action
    self.dimension_action(command, text=text, accept=accept, reference=reference, invoke=finish)
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 1304, in dimension_action
    self.assertEqual(errors, [])
AssertionError: Lists differ: ['Expected SketcherGui__InsertDatum within[48 chars]log'] != []

First list contains 1 additional elements.
First extra element 0:
'Expected SketcherGui__InsertDatum within five seconds; active dialog: PlusSketchDatumDialog'

+ []
- ['Expected SketcherGui__InsertDatum within five seconds; active dialog: '
-  'PlusSketchDatumDialog']

```

### TestPlusToolbars.TestPlusToolbars.test_design_columns_and_split_hit_areas

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 2413, in test_design_columns_and_split_hit_areas
    self.assertLessEqual(grid.cellRect(row, col).width(),
AssertionError: 54 not less than or equal to 30

```

### TestPlusToolbars.TestPlusToolbars.test_dimension_one_enter_invalid_recovery_edit_and_cancel

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 1556, in test_dimension_one_enter_invalid_recovery_edit_and_cancel
    self.dimension_enter_action(lambda:self.sketch_command('Sketcher_ConstrainDistance'), '25',
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 1527, in dimension_enter_action
    self.assertEqual(errors, []);self.assertEqual(len(seen), 1);settle()
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Lists differ: ['Dimension dialog did not appear within five seconds'] != []

First list contains 1 additional elements.
First extra element 0:
'Dimension dialog did not appear within five seconds'

- ['Dimension dialog did not appear within five seconds']
+ []

```

### TestPlusToolbars.TestPlusToolbars.test_dimension_one_enter_lengths_units_arithmetic_and_angle

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 686, in check_constraint_retention
    dispatch(command, classic)
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 1539, in dispatch
    self.dimension_enter_action(lambda: Gui.runCommand(command) if classic else self.sketch_command(command), text, key,
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 1527, in dimension_enter_action
    self.assertEqual(errors, []);self.assertEqual(len(seen), 1);settle()
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Lists differ: ['Dimension dialog did not appear within five seconds'] != []

First list contains 1 additional elements.
First extra element 0:
'Dimension dialog did not appear within five seconds'

- ['Dimension dialog did not appear within five seconds']
+ []

```

### TestPlusToolbars.TestPlusToolbars.test_dimension_one_enter_radius_and_diameter

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 686, in check_constraint_retention
    dispatch(command, classic)
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 1549, in dispatch
    self.dimension_enter_action(lambda: Gui.runCommand(command) if classic else self.sketch_command(command), text, key)
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 1527, in dimension_enter_action
    self.assertEqual(errors, []);self.assertEqual(len(seen), 1);settle()
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Lists differ: ['Dimension dialog did not appear within five seconds'] != []

First list contains 1 additional elements.
First extra element 0:
'Dimension dialog did not appear within five seconds'

- ['Dimension dialog did not appear within five seconds']
+ []

```

### TestPlusToolbars.TestPlusToolbars.test_dimension_retention_batch_radius

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 1665, in test_dimension_retention_batch_radius
    self.dimension_action('Sketcher_ConstrainRadius', text='5 mm')
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 1304, in dimension_action
    self.assertEqual(errors, [])
AssertionError: Lists differ: ['Expected SketcherGui__InsertDatum within[48 chars]log'] != []

First list contains 1 additional elements.
First extra element 0:
'Expected SketcherGui__InsertDatum within five seconds; active dialog: PlusSketchDatumDialog'

+ []
- ['Expected SketcherGui__InsertDatum within five seconds; active dialog: '
-  'PlusSketchDatumDialog']

```

### TestPlusToolbars.TestPlusToolbars.test_dimension_retention_cancel

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 1642, in test_dimension_retention_cancel
    self.dimension_action('Sketcher_ConstrainRadius', classic, text='8 mm', accept=False)
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 1304, in dimension_action
    self.assertEqual(errors, [])
AssertionError: Lists differ: ['Expected SketcherGui__InsertDatum within[48 chars]log'] != []

First list contains 1 additional elements.
First extra element 0:
'Expected SketcherGui__InsertDatum within five seconds; active dialog: PlusSketchDatumDialog'

+ []
- ['Expected SketcherGui__InsertDatum within five seconds; active dialog: '
-  'PlusSketchDatumDialog']

```

### TestPlusToolbars.TestPlusToolbars.test_dimension_retention_circular

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 686, in check_constraint_retention
    dispatch(command, classic)
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 1622, in dispatch
    self.dimension_action(command, classic, text=value)
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 1304, in dimension_action
    self.assertEqual(errors, [])
AssertionError: Lists differ: ['Expected SketcherGui__InsertDatum within[48 chars]log'] != []

First list contains 1 additional elements.
First extra element 0:
'Expected SketcherGui__InsertDatum within five seconds; active dialog: PlusSketchDatumDialog'

+ []
- ['Expected SketcherGui__InsertDatum within five seconds; active dialog: '
-  'PlusSketchDatumDialog']

```

### TestPlusToolbars.TestPlusToolbars.test_dimension_retention_continuous

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 1687, in test_dimension_retention_continuous
    self.dimension_action(None, invoke=lambda: self.sketch_click(view, point))
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 1304, in dimension_action
    self.assertEqual(errors, [])
AssertionError: Lists differ: ['Expected SketcherGui__InsertDatum within[48 chars]log'] != []

First list contains 1 additional elements.
First extra element 0:
'Expected SketcherGui__InsertDatum within five seconds; active dialog: PlusSketchDatumDialog'

+ []
- ['Expected SketcherGui__InsertDatum within five seconds; active dialog: '
-  'PlusSketchDatumDialog']

```

### TestPlusToolbars.TestPlusToolbars.test_dimension_retention_lengths_and_angle

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 686, in check_constraint_retention
    dispatch(command, classic)
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 1596, in dispatch
    self.dimension_action(command, classic, text=value)
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 1304, in dimension_action
    self.assertEqual(errors, [])
AssertionError: Lists differ: ['Expected SketcherGui__InsertDatum within[48 chars]log'] != []

First list contains 1 additional elements.
First extra element 0:
'Expected SketcherGui__InsertDatum within five seconds; active dialog: PlusSketchDatumDialog'

+ []
- ['Expected SketcherGui__InsertDatum within five seconds; active dialog: '
-  'PlusSketchDatumDialog']

```

### TestPlusToolbars.TestPlusToolbars.test_dimension_retention_reference_and_no_dialog

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 686, in check_constraint_retention
    dispatch(command, classic)
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 1653, in dispatch
    self.dimension_action(command, classic, reference=True)
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 1304, in dimension_action
    self.assertEqual(errors, [])
AssertionError: Lists differ: ['Expected SketcherGui__InsertDatum within[48 chars]log'] != []

First list contains 1 additional elements.
First extra element 0:
'Expected SketcherGui__InsertDatum within five seconds; active dialog: PlusSketchDatumDialog'

+ []
- ['Expected SketcherGui__InsertDatum within five seconds; active dialog: '
-  'PlusSketchDatumDialog']

```

### TestPlusToolbars.TestPlusToolbars.test_tabs_modes_and_idle

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 203, in test_tabs_modes_and_idle
    self.assertEqual([g.objectName() for g in r.scroll.widget().findChildren(QtWidgets.QWidget)
AssertionError: Lists differ: ['Plu[115 chars]roup_Primitives', 'PlusGroup_Boolean Tools', 'PlusGroup_Other'] != ['Plu[115 chars]roup_Primitives', 'PlusGroup_Other']

First differing element 6:
'PlusGroup_Boolean Tools'
'PlusGroup_Other'

First list contains 1 additional elements.
First extra element 7:
'PlusGroup_Other'

  ['PlusGroup_Sketch',
   'PlusGroup_Modeling',
   'PlusGroup_Dress-Up',
   'PlusGroup_Surface',
   'PlusGroup_Transformation',
   'PlusGroup_Primitives',
-  'PlusGroup_Boolean Tools',
   'PlusGroup_Other']

```

### TestPlusToolbars.TestPlusToolbars.test_workbench_mode_name_collisions

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 2644, in test_workbench_mode_name_collisions
    audit_workbench(name)
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 2941, in audit_workbench
    assert set(Gui.listWorkbenches()) <= routed, (workbench, 'Omitted workbench route')
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: ('PlusDesignCollision', 'Omitted workbench route')


Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 2644, in test_workbench_mode_name_collisions
    audit_workbench(name)
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 2941, in audit_workbench
    assert set(Gui.listWorkbenches()) <= routed, (workbench, 'Omitted workbench route')
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: ('PlusCAMCollision', 'Omitted workbench route')


Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 2644, in test_workbench_mode_name_collisions
    audit_workbench(name)
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 2941, in audit_workbench
    assert set(Gui.listWorkbenches()) <= routed, (workbench, 'Omitted workbench route')
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: ('PlusDuplicateOne', 'Omitted workbench route')


Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 2644, in test_workbench_mode_name_collisions
    audit_workbench(name)
  File "<runtime>\app\Mod\FreeCADPlus\TestPlusToolbars.py", line 2941, in audit_workbench
    assert set(Gui.listWorkbenches()) <= routed, (workbench, 'Omitted workbench route')
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: ('PlusDuplicateTwo', 'Omitted workbench route')

```

### TestRevolveWorkflow.TestRevolveWorkflow.test_task_target_colors_invalid_accept_and_numeric_commit

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestRevolveWorkflow.py", line 269, in test_task_target_colors_invalid_accept_and_numeric_commit
    task.reverse.setFocus();QtTest.QTest.qWait(50);self.assertEqual(task.values[field],90)
                                                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 360 != 90

```

### TestShellWorkflow.TestShellWorkflow.test_list_delete_remove_clear_and_parameter_focus

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestShellWorkflow.py", line 64, in test_list_delete_remove_clear_and_parameter_focus
    self.assertIsNone(task.pick)
AssertionError: 'profile' is not None

```

### TestShellWorkflow.TestShellWorkflow.test_preview_controls_and_blur_commit

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestShellWorkflow.py", line 115, in test_preview_controls_and_blur_commit
    self.assertEqual(task.value, 2); self.assertGreater(task.revisions, revisions)
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 1.0 != 2

```

### TestSketchPattern.TestPatternTask.test_preselection_grid_numeric_input_and_escape

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestSketchPattern.py", line 346, in test_preselection_grid_numeric_input_and_escape
    self.assertEqual(spin.value(), 10)
AssertionError: 12.0 != 10

```

### TestSketchPattern.TestPatternTask.test_radial_and_angular_reference_and_cancel

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestSketchPattern.py", line 326, in test_radial_and_angular_reference_and_cancel
    self.p.apply.click(); self.assertEqual(self.s.GeometryCount, 9, self.p.status.text())
                          ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 2 != 9 : Use Linked pattern or spacing constraints for linked dimensions; independent copies need a copied or entered value.

```

### TestSketchPlacement.TestSketchPlacement.test_external_placement_edit_is_source_owned

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestSketchPlacement.py", line 210, in test_external_placement_edit_is_source_owned
    external.import_file(self.doc, source)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 163, in import_file
    root, target = prepare_import(doc, source)
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\external.py", line 157, in prepare_import
    naming.check_imports(doc, [target])
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 78, in check_imports
    _check([(part, part.Label, part.Document) for part in [*definitions, *incoming]], root.Document)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\naming.py", line 55, in _check
    raise ValueError(f'Component name "{label}" conflicts with "{previous[1]}" in '
ValueError: Component name "Part001" conflicts with "Part001" in SketchAssembly.cadprt; the other component is in SketchSource.cadprt. Names must be unique within this file and all imported files (SketchAssembly.cadprt). Rename one component in its defining file.

```

### TestSketchPlacement.TestSketchPlacement.test_offset_task_defers_typing_and_edits_same_sketch

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestSketchPlacement.py", line 311, in test_offset_task_defers_typing_and_edits_same_sketch
    self.assertFalse(task.offset.isHidden())
AssertionError: True is not false

```

### TestSpacingUnits.TestChainDisplay.test_circular_chain_checkbox_and_saved_hidden_state

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestSpacingUnits.py", line 336, in test_circular_chain_checkbox_and_saved_hidden_state
    self.assertTrue(self.s.PatternSpacingTags)
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
AttributeError: 'Sketcher.SketchObject' object has no attribute 'PatternSpacingTags'

```

### TestSpacingUnits.TestFeatureQuantityUnits.test_extrude_creation_edit_cancel_and_unit_persistence

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestSpacingUnits.py", line 299, in test_extrude_creation_edit_cancel_and_unit_persistence
    self.assertAlmostEqual(task.values[field],2.54,places=10)
AssertionError: 8 != 2.54 within 10 places (5.46 difference)

```

### TestSpacingUnits.TestNativeUnits.test_bound_native_property_retains_units

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestSpacingUnits.py", line 145, in test_bound_native_property_retains_units
    self.assertEqual(obj.QuantityPresentationUnits['Length'],'in')
AssertionError: 'mm' != 'in'
- mm
+ in


```

### TestSpacingUnits.TestQuantityControls.test_existing_precision_and_compatible_expression

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestSpacingUnits.py", line 106, in test_existing_precision_and_compatible_expression
    self.field.setValue(1.2345678912345)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\quantity_fields.py", line 29, in setValue
    if controller and not getattr(self,'_setting_reference',False):controller.reload()
                                                                   ^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\dimension_formula.py", line 101, in reload
    self.variable_rows=copy.deepcopy(self.draft()[0].rows)
                                     ^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\dimension_formula.py", line 77, in draft
    doc,owner,target=context(self.field)
                     ^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\dimension_formula.py", line 33, in context
    doc,owner=active_context();return doc,owner,owner or next(iter(doc.Objects),None)
              ^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\variable_task.py", line 16, in context
    if doc is None:raise ValueError('Open a document first.')
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
ValueError: Open a document first.

```

### TestSpacingUnits.TestQuantityControls.test_six_decimals_units_and_steps

Status: error

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestSpacingUnits.py", line 98, in test_six_decimals_units_and_steps
    self.field.stepBy(1);self.assertAlmostEqual(self.field.value(),1.123456*25.4,places=10)
    ^^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\quantity_fields.py", line 97, in stepBy
    self.setValue(before + steps*self.singleStep()*App.Units.Quantity('1 '+self._unit).Value)
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\quantity_fields.py", line 29, in setValue
    if controller and not getattr(self,'_setting_reference',False):controller.reload()
                                                                   ^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\dimension_formula.py", line 101, in reload
    self.variable_rows=copy.deepcopy(self.draft()[0].rows)
                                     ^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\dimension_formula.py", line 77, in draft
    doc,owner,target=context(self.field)
                     ^^^^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\dimension_formula.py", line 33, in context
    doc,owner=active_context();return doc,owner,owner or next(iter(doc.Objects),None)
              ^^^^^^^^^^^^^^^^
  File "<runtime>\app\Mod\FreeCADPlus\freecad_plus\variable_task.py", line 16, in context
    if doc is None:raise ValueError('Open a document first.')
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
ValueError: Open a document first.

```

### TestTaskEntryWorkflows.TestTaskEntryWorkflows.test_sketch_watchers_switch_without_workbench_reactivation

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestTaskEntryWorkflows.py", line 87, in test_sketch_watchers_switch_without_workbench_reactivation
    self.assertEqual(labels[4:] if task_mode == 0 else labels[6:],
AssertionError: Lists differ: ['Loft', 'Sweep', 'Additive Helix', 'Subtractive Helix'] != ['Loft', 'Additive Pipe', 'Subtractive Pipe', 'Addi[28 chars]lix']

First differing element 1:
'Sweep'
'Additive Pipe'

Second list contains 1 additional elements.
First extra element 4:
'Subtractive Helix'

- ['Loft', 'Sweep', 'Additive Helix', 'Subtractive Helix']
+ ['Loft',
+  'Additive Pipe',
+  'Subtractive Pipe',
+  'Additive Helix',
+  'Subtractive Helix']

```

### TestThickenWorkflow.TestThickenWorkflow.test_task_create_edit_cancel_numeric_and_hidden_target

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestThickenWorkflow.py", line 117, in test_task_create_edit_cancel_numeric_and_hidden_target
    task.normal.setFocus();QtTest.QTest.qWait(100);self.assertEqual(task.values[task.amount],3)
                                                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 2.0 != 3

```

### TestUnusedModels.TestUnusedModels.test_editing_unused_keeps_assembly_root_and_restores_display

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestUnusedModels.py", line 75, in test_editing_unused_keeps_assembly_root_and_restores_display
    self.assertTrue(all(session.scene.findChild(node) >= 0 for node, _ in session.hidden))
AssertionError: False is not true

```

### TestUnusedModels.TestUnusedModels.test_external_context_is_per_view_and_rechecks_removed_import

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestUnusedModels.py", line 249, in test_external_context_is_per_view_and_rechecks_removed_import
    self.assertIsNone(first.getActiveObject('SelectionContext'))
AssertionError: <Part object> is not None

```

### TestUnusedModels.TestUnusedModels.test_external_isolation_close_source_and_panel_cleanup

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestUnusedModels.py", line 227, in test_external_isolation_close_source_and_panel_cleanup
    self.assertIsNone(view.getActiveObject('SelectionContext'))
AssertionError: <Part object> is not None

```

### TestUnusedModels.TestUnusedModels.test_isolation_is_per_view_and_panel_close_cleans_up

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestUnusedModels.py", line 262, in test_isolation_is_per_view_and_panel_close_cleans_up
    self.assertTrue(any(str(scene.getChild(i).getName()) == 'ObjectGroup' for i in range(scene.getNumChildren())))
AssertionError: False is not true

```

### TestUnusedModels.TestUnusedModels.test_unused_filters_do_not_leak_into_placed_view

Status: failure

```text
Traceback (most recent call last):
  File "<runtime>\app\Mod\FreeCADPlus\TestUnusedModels.py", line 347, in test_unused_filters_do_not_leak_into_placed_view
    self.assertIsNotNone(view.getObjectInfoRay(*ray));self.assertIsNotNone(other.getObjectInfoRay(*ray))
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: unexpectedly None

```

### TestComponentCommandInputs.TestComponentCommandInputs.test_empty_selection_context_and_cancel

Status: timeout

```text
timeout
```

### TestComponentPanel.TestNativeComponentCreation.test_empty_document_and_existing_legacy

Status: timeout

```text
timeout
```

### TestPlusToolbars.TestPlusToolbars.test_contextual_dimension_cancel_and_noop

Status: timeout

```text
timeout
```

### TestPlusToolbars.TestPlusToolbars.test_contextual_dimension_circle_and_geometric_mode

Status: timeout

```text
timeout
```

### TestPlusToolbars.TestPlusToolbars.test_contextual_dimension_native_autoscale

Status: timeout

```text
timeout
```
