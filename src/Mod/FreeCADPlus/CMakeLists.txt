# SPDX-License-Identifier: LGPL-2.1-or-later
set(FreeCADPlusTaskPanel_SRCS
    freecad_plus/task_panel/__init__.py
    freecad_plus/task_panel/lifecycle.py
    freecad_plus/task_panel/references.py
    freecad_plus/task_panel/resources.py
    freecad_plus/task_panel/preview.py
    freecad_plus/task_panel/handles.py
    freecad_plus/task_panel/handle_geometry.py
    freecad_plus/task_panel/controls.py
    freecad_plus/task_panel/placement.py
    freecad_plus/task_panel/native_preview.py
    freecad_plus/task_panel/modeling.py
    freecad_plus/task_panel/standalone.py
    freecad_plus/task_panel/session.py
    freecad_plus/task_panel/native_panel.py
    freecad_plus/task_panel/remaining.py
    freecad_plus/task_panel/scene_style.py
    freecad_plus/task_panel/joint_panel.py
    freecad_plus/task_panel/symmetry_panel.py
)
set(FreeCADPlus_SRCS
    croft_plm/__init__.py
    croft_plm/engine.py
    croft_plm/schema.py
    croft_plm/slicing.py
    croft_plm/vault.py
    croft_plm/workspace.py
    croft_plm/widget.py
    ${FreeCADPlusTaskPanel_SRCS}
    freecad_plus/backup_cleanup.py
    TestBackupCleanup.py
    TestAssemblyConstraintTypes.py
    TestFixedToParent.py
    freecad_plus/fixed_parent.py
    freecad_plus/fixed_parent_feature.py
    freecad_plus/part_delete.py
    freecad_plus/part_delete_ui.py
    TestPartDeletion.py
    freecad_plus/shape_import.py
    freecad_plus/shape_import_task.py
    freecad_plus/surface_groups.py
    freecad_plus/surface_group_task.py
    TestSurfaceGroups.py
    freecad_plus/history_recovery.py
    TestShapeImport.py
    freecad_plus/text_profile.py
    freecad_plus/text_task.py
    freecad_plus/extrude_outputs.py
    TestTextProfile.py
    TestImageTrace.py
    freecad_plus/image_trace.py
    freecad_plus/trace_geometry.py
    freecad_plus/trace_fit.py
    freecad_plus/trace_task.py
    freecad_plus/trace_ui.py
    freecad_plus/curve3d.py
    freecad_plus/curve3d_task.py
    TestCurve3D.py
    TestRemainingPanels.py
    TestTaskPanelLibrary.py
    TestExtrudePanel.py
    TestModelingPanels.py
    TestSecondaryPanels.py
    TestOperationHandles.py
    TestConstructionPanels.py
    TestSketchOperationHeader.py
    freecad_plus/construction_panels.py
    freecad_plus/sketch_reference_panels.py
    freecad_plus/sketch_pattern_panel.py
    freecad_plus/secondary_panels.py
    freecad_plus/secondary_shape_panels.py
    Init.py
    freecad_plus/diagnostics.py
    TestTaskSelection.py
    TestDiagnostics.py
    freecad_plus/assembly_activation_ui.py
    TestAssemblyActivation.py
    freecad_plus/feature_visibility.py
    TestFeatureVisibility.py
    freecad_plus/measurements.py
    freecad_plus/measurement_task.py
    freecad_plus/dimension_actions.py
    freecad_plus/dimension_formula.py
    freecad_plus/quantity_links.py
    freecad_plus/variables.py
    freecad_plus/variable_ui.py
    freecad_plus/variable_task.py
    freecad_plus/sketch_dimension.py
    freecad_plus/local_dimensions.py
    TestLocalDimensions.py
    TestVariables.py
    TestDimensionFormula.py
    freecad_plus/result_names.py
    freecad_plus/operation_task.py
    TestResultNames.py
    TestMeasurements.py
    InitGui.py
    TestShapeTransforms.py
    TestPatternAppearance.py
    TestApprovedNative.py
    TestApprovedWorkflows.py
    TestMeshSettings.py
    TestLinkedSketchPattern.py
    TestReferenceVariables.py
    TestBodyPatternUnits.py
    TestWorkflowUnits.py
    TestTrimSlice.py
    TestUnitPersistence.py
    TestActivePartBookmark.py
    freecad_plus/transforms.py
    freecad_plus/pattern_appearance.py
    freecad_plus/transform_ui.py
    freecad_plus/transform_task.py
    freecad_plus/shape_preview.py
    freecad_plus/clone_appearance.py
    freecad_plus/intersections.py
    freecad_plus/intersection_task.py
    freecad_plus/projections.py
    freecad_plus/projection_task.py
    TestProjectionGroups.py
    freecad_plus/mesh_shape.py
    freecad_plus/mesh_ui.py
    freecad_plus/mesh_task.py
    freecad_plus/trim_body.py
    freecad_plus/trim_ui.py
    freecad_plus/trim_task.py
    freecad_plus/icons/trim-slice.svg
    TestPlusToolbars.py
    TestFilletWorkflow.py
    TestSketchSymmetry.py
    TestSketchConstraintSymmetry.py
    TestSketchPattern.py
    TestSpacingUnits.py
    TestPatternCorrections.py
    TestPatternBatching.py
    TestPatternGroups.py
    TestPatternEditing.py
    TestShellWorkflow.py
    TestComponentPilot.py
    TestLegacyConversion.py
    TestLegacyBooleanConversion.py
    TestComponentHierarchy.py
    TestExternalDefinitions.py
    TestComponentPanel.py
    TestComponentRename.py
    TestComponentNames.py
    TestActiveAssembly.py
    TestComponentNavigation.py
    TestSinglePartOpen.py
    TestCameraTransitions.py
    TestAssemblyEyes.py
    TestAssemblyVisibility.py
    TestSketchDeferredUpdates.py
    TestPatternDeletion.py
    TestDimensionErrors.py
    TestClonePicking.py
    TestAppearanceEdges.py
    TestPartsFiles.py
    TestPartCopy.py
    TestAppearance.py
    TestDesignToolbarUpdate.py
    TestReferenceImage.py
    TestHistoryAppearance.py
    TestHistoryOperations.py
    TestPendingWorkflows.py
    TestInstanceDisplay.py
    TestInstanceQuantity.py
    TestInstanceRemoval.py
    TestDerivedGeometry.py
    TestCopyBodies.py
    TestJoinedExtraction.py
    TestAddComponent.py
    TestAssemblyConstraints.py
    TestPartTransfer.py
    TestSplitStorage.py
    TestSingleTabStorage.py
    TestCollectionStore.py
    TestCollectionLinks.py
    TestCollectionPanel.py
    TestCroftPLM.py
    TestPLMPurchasing.py
    TestWorkspace.py
    TestPLMAdapter.py
    TestPLMUI.py
    TestIndependentFiles.py
    TestLegacySplit.py
    TestFileWorkflows.py
    TestComponentImport.py
    TestMeshImport.py
    TestUnusedModels.py
    TestComponentWindows.py
    TestComponentFading.py
    TestComponentVisibility.py
    TestComponentBodiesOnly.py
    TestComponentEligibility.py
    TestComponentExport.py
    TestComponentExternalExport.py
    TestComponentModeling.py
    TestFeatureCenteredModeling.py
    TestComponentPlanes.py
    TestSketchPlacement.py
    TestLoftWorkflow.py
    TestLoftProfiles.py
    TestLoftGuides.py
    TestEngineering.py
    TestSweepWorkflow.py
    TestHelixWorkflow.py
    TestCombinedDressUp.py
    TestFilletContinuation.py
    TestBooleanWorkflow.py
    TestThickenWorkflow.py
    TestRevolveWorkflow.py
    TestExtrudeWorkflow.py
    TestExtrudeFaces.py
    TestTargetCoordinateWorkflow.py
    TestPlaneHistoryWorkflow.py
    TestTaskStatus.py
    TestTaskEntryWorkflows.py
    TestExtrudeVisibility.py
    TestDesignInteractions.py
    TestComponentReferences.py
    TestComponentInputEditors.py
    TestComponentSweepInputs.py
    TestComponentDressUpInputs.py
    TestComponentCommandInputs.py
    TestComponentBooleanOwnership.py
    TestComponentBooleanInputs.py
    TestPartBooleanInputs.py
    TestComponentDisplay.py
    TestDesignLayers.py
    TestComponentRotate.py
    TestComponentMove.py
    TestMoveWorkflow.py
    TestComponentClipboard.py
    freecad_plus/__init__.py
    freecad_plus/naming.py
    freecad_plus/part_identity.py
    freecad_plus/component_columns.py
    TestPartIdentity.py
    freecad_plus/ui_modes.py
    freecad_plus/toolbar_layout.py
    freecad_plus/toolbars.py
    freecad_plus/selection_toolbar.py
    freecad_plus/curve_selection.py
    freecad_plus/surface_selection.py
    freecad_plus/task_selection.py
    freecad_plus/selection_scope.py
    freecad_plus/category_selection.py
    freecad_plus/display.py
    freecad_plus/excluded.py
    freecad_plus/layers.py
    freecad_plus/layer_ui.py
    freecad_plus/geometry.py
    freecad_plus/document.py
    freecad_plus/file_contract.py
    freecad_plus/split_storage.py
    freecad_plus/single_tab.py
    freecad_plus/collection_store.py
    freecad_plus/collection_links.py
    freecad_plus/collection_panel.py
    freecad_plus/plm.py
    freecad_plus/plm_browser.py
    freecad_plus/plm_purchasing.py
    freecad_plus/plm_purchase_columns.py
    freecad_plus/plm_inventory.py
    freecad_plus/plm_controller.py
    freecad_plus/plm_dialogs.py
    freecad_plus/plm_recovery.py
    freecad_plus/plm_ui.py
    freecad_plus/plm_work.py
    freecad_plus/plm_catalog.py
    freecad_plus/plm_viewer.py
    freecad_plus/plm_thumbnail_queue.py
    freecad_plus/plm_workspace.py
    freecad_plus/independent_files.py
    freecad_plus/legacy_split.py
    freecad_plus/file_workflows.py
    freecad_plus/assembly_bundle.py
    freecad_plus/conversion.py
    freecad_plus/hierarchy.py
    freecad_plus/legacy_hierarchy.py
    freecad_plus/external.py
    freecad_plus/panel.py
    freecad_plus/component_batch.py
    freecad_plus/history_operations.py
    freecad_plus/history_groups.py
    freecad_plus/history_group_task.py
    freecad_plus/history_selection.py
    freecad_plus/relationships.py
    freecad_plus/appearance.py
    freecad_plus/appearance_command.py
    freecad_plus/reference_image.py
    freecad_plus/reference_image_ui.py
    freecad_plus/reference_image_task.py
    freecad_plus/appearance_ui.py
    freecad_plus/appearance_task.py
    freecad_plus/appearance_highlight.py
    freecad_plus/history_appearance_ui.py
    freecad_plus/assembly.py
    freecad_plus/assembly_ui.py
    freecad_plus/assembly_visibility.py
    freecad_plus/file_actions.py
    freecad_plus/part_copy.py
    freecad_plus/part_copy_ui.py
    freecad_plus/file_actions_ui.py
    freecad_plus/file_recovery.py
    freecad_plus/file_search_task.py
    freecad_plus/constraints.py
    freecad_plus/constraint_task.py
    freecad_plus/component_add.py
    freecad_plus/instance_patterns.py
    freecad_plus/instance_quantity_ui.py
    freecad_plus/instance_task.py
    freecad_plus/instance_remove.py
    freecad_plus/instance_remove_ui.py
    freecad_plus/part_transfer.py
    freecad_plus/part_transfer_ops.py
    freecad_plus/movement.py
    freecad_plus/movement_ui.py
    freecad_plus/movement_math.py
    freecad_plus/movement_handles.py
    freecad_plus/isolation.py
    freecad_plus/editing.py
    freecad_plus/feature_switch.py
    freecad_plus/modeling.py
    freecad_plus/extrusion.py
    freecad_plus/extrude_task.py
    freecad_plus/extrude_panel.py
    freecad_plus/sketch_regions.py
    freecad_plus/vertex_hover.py
    freecad_plus/viewport_edit.py
    freecad_plus/modeling_panels.py
    freecad_plus/selection_list.py
    freecad_plus/revolution.py
    freecad_plus/revolve_task.py
    freecad_plus/loft.py
    freecad_plus/section_twist.py
    freecad_plus/twist_panel.py
    freecad_plus/loft_sections.py
    freecad_plus/engineering_task.py
    freecad_plus/geometry_picker.py
    freecad_plus/material_library.py
    freecad_plus/material_texture.py
    freecad_plus/physical_material.py
    freecad_plus/procurement.py
    freecad_plus/procurement_ui.py
    freecad_plus/surface_finish.py
    freecad_plus/loft_profiles.py
    freecad_plus/loft_guides.py
    freecad_plus/loft_guide_panel.py
    freecad_plus/loft_panel.py
    freecad_plus/loft_task.py
    freecad_plus/sweep.py
    freecad_plus/sweep_task.py
    freecad_plus/helix.py
    freecad_plus/helix_task.py
    freecad_plus/dressup.py
    freecad_plus/fillet_continuation.py
    freecad_plus/dressup_task.py
    freecad_plus/boolean.py
    freecad_plus/boolean_task.py
    freecad_plus/derived_geometry.py
    freecad_plus/copy_geometry.py
    freecad_plus/copy_task.py
    freecad_plus/clone_ui.py
    freecad_plus/clone_task.py
    freecad_plus/thicken.py
    freecad_plus/thicken_task.py
    freecad_plus/shell.py
    freecad_plus/shell_task.py
    freecad_plus/planes.py
    freecad_plus/plane_task.py
    freecad_plus/sketch_task.py
    freecad_plus/sketch_pattern.py
    freecad_plus/sketch_pattern_linked.py
    freecad_plus/reference_dimensions.py
    freecad_plus/sketch_pattern_task.py
    freecad_plus/sketch_pattern_edit.py
    freecad_plus/sketch_pattern_legacy.py
    freecad_plus/sketch_visibility.py
    freecad_plus/task_visibility.py
    freecad_plus/task_status.py
    freecad_plus/sketch_placement.py
    freecad_plus/idle_tasks.py
    freecad_plus/numeric_fields.py
    freecad_plus/quantity_fields.py
    freecad_plus/viewport_defaults.py
    freecad_plus/document_import.py
)
add_custom_target(FreeCADPlusScripts ALL SOURCES ${FreeCADPlus_SRCS})
install(FILES ${FreeCADPlusTaskPanel_SRCS} DESTINATION Mod/FreeCADPlus/freecad_plus/task_panel)
install(FILES TestTaskPanelLibrary.py DESTINATION Mod/FreeCADPlus)
install(FILES TestExtrudePanel.py DESTINATION Mod/FreeCADPlus)
install(FILES TestModelingPanels.py DESTINATION Mod/FreeCADPlus)
install(FILES freecad_plus/text_profile.py freecad_plus/text_task.py freecad_plus/extrude_outputs.py DESTINATION Mod/FreeCADPlus/freecad_plus)
install(FILES TestTextProfile.py TestImageTrace.py DESTINATION Mod/FreeCADPlus)
install(FILES freecad_plus/image_trace.py freecad_plus/trace_geometry.py freecad_plus/trace_fit.py
    freecad_plus/trace_task.py freecad_plus/trace_ui.py DESTINATION Mod/FreeCADPlus/freecad_plus)
install(FILES TestReferenceImage.py DESTINATION Mod/FreeCADPlus)
install(FILES freecad_plus/reference_image.py freecad_plus/reference_image_ui.py
    freecad_plus/reference_image_task.py DESTINATION Mod/FreeCADPlus/freecad_plus)
install(FILES TestInstanceQuantity.py DESTINATION Mod/FreeCADPlus)
install(FILES TestInstanceRemoval.py DESTINATION Mod/FreeCADPlus)
install(FILES TestDerivedGeometry.py TestCopyBodies.py DESTINATION Mod/FreeCADPlus)
install(FILES TestJoinedExtraction.py DESTINATION Mod/FreeCADPlus)
install(FILES TestMeshImport.py DESTINATION Mod/FreeCADPlus)
install(FILES TestPartIdentity.py DESTINATION Mod/FreeCADPlus)
install(FILES freecad_plus/naming.py freecad_plus/part_identity.py freecad_plus/component_columns.py DESTINATION Mod/FreeCADPlus/freecad_plus)
fc_copy_sources(FreeCADPlusScripts "${CMAKE_BINARY_DIR}/Mod/FreeCADPlus" ${FreeCADPlus_SRCS})
install(FILES
    croft_plm/__init__.py
    croft_plm/engine.py
    croft_plm/schema.py
    croft_plm/slicing.py
    croft_plm/vault.py
    croft_plm/workspace.py
    croft_plm/widget.py
    DESTINATION Mod/FreeCADPlus/croft_plm)
install(FILES Init.py InitGui.py TestPlusToolbars.py TestComponentPilot.py TestLegacyConversion.py TestLegacyBooleanConversion.py TestComponentHierarchy.py TestExternalDefinitions.py TestComponentPanel.py TestComponentRename.py TestComponentImport.py TestUnusedModels.py TestComponentWindows.py TestComponentClipboard.py TestComponentMove.py TestComponentRotate.py TestComponentDisplay.py TestComponentVisibility.py TestComponentBodiesOnly.py TestComponentEligibility.py TestComponentExport.py TestComponentExternalExport.py TestComponentModeling.py TestComponentReferences.py TestComponentInputEditors.py TestComponentSweepInputs.py TestComponentDressUpInputs.py TestComponentCommandInputs.py TestComponentBooleanOwnership.py TestComponentBooleanInputs.py TestPartBooleanInputs.py TestComponentFading.py DESTINATION Mod/FreeCADPlus)
install(FILES
    TestAssemblyConstraints.py
    TestAddComponent.py
    TestPartTransfer.py
    TestSplitStorage.py
    TestSingleTabStorage.py
    TestCollectionStore.py
    TestCollectionLinks.py
    TestCollectionPanel.py
    TestCroftPLM.py
    TestPLMPurchasing.py
    TestWorkspace.py
    TestPLMAdapter.py
    TestPLMUI.py
    TestIndependentFiles.py
    TestLegacySplit.py
    TestDesignLayers.py
    TestFilletWorkflow.py
    TestSketchSymmetry.py
    TestSketchConstraintSymmetry.py
    TestSketchPattern.py
    TestSpacingUnits.py
    TestPatternCorrections.py
    TestPatternBatching.py
    TestPatternGroups.py
    TestPatternEditing.py
    TestShellWorkflow.py
    TestLoftWorkflow.py
    TestLoftProfiles.py
    TestLoftGuides.py
    TestEngineering.py
    TestSweepWorkflow.py
    TestHelixWorkflow.py
    TestCombinedDressUp.py
    TestFilletContinuation.py
    TestBooleanWorkflow.py
    TestPartCopy.py
    TestAssemblyVisibility.py
    TestSketchDeferredUpdates.py
    TestPatternDeletion.py
    TestDimensionErrors.py
    TestThickenWorkflow.py TestFeatureCenteredModeling.py TestComponentPlanes.py TestSketchPlacement.py TestRevolveWorkflow.py TestExtrudeWorkflow.py TestExtrudeFaces.py TestTargetCoordinateWorkflow.py TestPlaneHistoryWorkflow.py TestTaskStatus.py TestTaskEntryWorkflows.py TestExtrudeVisibility.py TestDesignInteractions.py DESTINATION Mod/FreeCADPlus)
install(FILES
    freecad_plus/__init__.py
    freecad_plus/instance_remove.py
    freecad_plus/instance_remove_ui.py
    freecad_plus/instance_patterns.py
    freecad_plus/instance_quantity_ui.py
    freecad_plus/instance_task.py
    freecad_plus/ui_modes.py
    freecad_plus/toolbar_layout.py
    freecad_plus/toolbars.py
    freecad_plus/selection_toolbar.py
    freecad_plus/curve_selection.py
    freecad_plus/category_selection.py
    freecad_plus/display.py
    freecad_plus/excluded.py
    freecad_plus/layers.py
    freecad_plus/layer_ui.py
    freecad_plus/geometry.py
    freecad_plus/document.py
    freecad_plus/file_contract.py
    freecad_plus/split_storage.py
    freecad_plus/single_tab.py
    freecad_plus/collection_store.py
    freecad_plus/collection_links.py
    freecad_plus/collection_panel.py
    freecad_plus/plm.py
    freecad_plus/plm_browser.py
    freecad_plus/plm_purchasing.py
    freecad_plus/plm_purchase_columns.py
    freecad_plus/plm_inventory.py
    freecad_plus/plm_controller.py
    freecad_plus/plm_dialogs.py
    freecad_plus/plm_recovery.py
    freecad_plus/plm_ui.py
    freecad_plus/plm_work.py
    freecad_plus/plm_catalog.py
    freecad_plus/plm_viewer.py
    freecad_plus/plm_thumbnail_queue.py
    freecad_plus/plm_workspace.py
    freecad_plus/independent_files.py
    freecad_plus/legacy_split.py
    freecad_plus/file_workflows.py
    freecad_plus/assembly_bundle.py
    freecad_plus/conversion.py
    freecad_plus/hierarchy.py
    freecad_plus/legacy_hierarchy.py
    freecad_plus/external.py
    freecad_plus/panel.py
    freecad_plus/component_batch.py
    freecad_plus/history_appearance_ui.py
    freecad_plus/history_groups.py
    freecad_plus/history_group_task.py
    freecad_plus/history_selection.py
    freecad_plus/relationships.py
    freecad_plus/assembly.py
    freecad_plus/assembly_ui.py
    freecad_plus/file_actions.py
    freecad_plus/part_copy.py
    freecad_plus/part_copy_ui.py
    freecad_plus/file_actions_ui.py
    freecad_plus/file_recovery.py
    freecad_plus/file_search_task.py
    freecad_plus/component_add.py
    freecad_plus/part_transfer.py
    freecad_plus/part_transfer_ops.py
    freecad_plus/constraints.py
    freecad_plus/constraint_task.py
    freecad_plus/movement.py
    freecad_plus/isolation.py
    freecad_plus/editing.py
    freecad_plus/feature_switch.py
    freecad_plus/modeling.py
    freecad_plus/extrusion.py
    freecad_plus/extrude_task.py
    freecad_plus/extrude_panel.py
    freecad_plus/sketch_regions.py
    freecad_plus/vertex_hover.py
    freecad_plus/viewport_edit.py
    freecad_plus/modeling_panels.py
    freecad_plus/selection_list.py
    freecad_plus/revolution.py
    freecad_plus/revolve_task.py
    freecad_plus/loft.py
    freecad_plus/section_twist.py
    freecad_plus/twist_panel.py
    freecad_plus/loft_sections.py
    freecad_plus/engineering_task.py
    freecad_plus/geometry_picker.py
    freecad_plus/material_library.py
    freecad_plus/material_texture.py
    freecad_plus/physical_material.py
    freecad_plus/procurement.py
    freecad_plus/procurement_ui.py
    freecad_plus/surface_finish.py
    freecad_plus/loft_profiles.py
    freecad_plus/loft_guides.py
    freecad_plus/loft_guide_panel.py
    freecad_plus/loft_panel.py
    freecad_plus/loft_task.py
    freecad_plus/sweep.py
    freecad_plus/sweep_task.py
    freecad_plus/helix.py
    freecad_plus/helix_task.py
    freecad_plus/dressup.py
    freecad_plus/fillet_continuation.py
    freecad_plus/dressup_task.py
    freecad_plus/boolean.py
    freecad_plus/boolean_task.py
    freecad_plus/derived_geometry.py
    freecad_plus/copy_geometry.py
    freecad_plus/copy_task.py
    freecad_plus/clone_ui.py
    freecad_plus/clone_task.py
    freecad_plus/thicken.py
    freecad_plus/thicken_task.py
    freecad_plus/shell.py
    freecad_plus/shell_task.py
    freecad_plus/planes.py
    freecad_plus/plane_task.py
    freecad_plus/sketch_task.py
    freecad_plus/sketch_pattern.py
    freecad_plus/sketch_pattern_task.py
    freecad_plus/sketch_pattern_edit.py
    freecad_plus/sketch_pattern_legacy.py
    freecad_plus/sketch_visibility.py
    freecad_plus/task_visibility.py
    freecad_plus/task_status.py
    freecad_plus/sketch_placement.py
    freecad_plus/idle_tasks.py
    freecad_plus/numeric_fields.py
    freecad_plus/quantity_fields.py
    freecad_plus/viewport_defaults.py
    freecad_plus/document_import.py
    DESTINATION Mod/FreeCADPlus/freecad_plus
)

install(FILES
    freecad_plus/transforms.py
    freecad_plus/pattern_appearance.py
    freecad_plus/transform_ui.py
    freecad_plus/transform_task.py
    freecad_plus/shape_preview.py
    freecad_plus/clone_appearance.py
    freecad_plus/intersections.py
    freecad_plus/intersection_task.py
    freecad_plus/mesh_shape.py
    freecad_plus/mesh_ui.py
    freecad_plus/mesh_task.py
    freecad_plus/trim_body.py
    freecad_plus/trim_ui.py
    freecad_plus/trim_task.py
    DESTINATION Mod/FreeCADPlus/freecad_plus)
install(FILES TestShapeTransforms.py TestPatternAppearance.py TestSecondaryPanels.py DESTINATION Mod/FreeCADPlus)
install(FILES TestOperationHandles.py DESTINATION Mod/FreeCADPlus)
install(FILES freecad_plus/secondary_panels.py freecad_plus/secondary_shape_panels.py DESTINATION Mod/FreeCADPlus/freecad_plus)
install(FILES freecad_plus/construction_panels.py freecad_plus/sketch_reference_panels.py freecad_plus/sketch_pattern_panel.py freecad_plus/projection_task.py DESTINATION Mod/FreeCADPlus/freecad_plus)
install(FILES TestConstructionPanels.py DESTINATION Mod/FreeCADPlus)
install(FILES TestSketchOperationHeader.py DESTINATION Mod/FreeCADPlus)
install(FILES TestApprovedNative.py TestApprovedWorkflows.py DESTINATION Mod/FreeCADPlus)
install(FILES TestMeshSettings.py TestActivePartBookmark.py DESTINATION Mod/FreeCADPlus)
install(FILES freecad_plus/sketch_pattern_linked.py DESTINATION Mod/FreeCADPlus/freecad_plus)
install(FILES TestLinkedSketchPattern.py DESTINATION Mod/FreeCADPlus)
install(FILES TestReferenceVariables.py DESTINATION Mod/FreeCADPlus)
install(FILES freecad_plus/reference_dimensions.py DESTINATION Mod/FreeCADPlus/freecad_plus)
install(FILES TestBodyPatternUnits.py DESTINATION Mod/FreeCADPlus)
install(FILES TestWorkflowUnits.py DESTINATION Mod/FreeCADPlus)
install(FILES TestTrimSlice.py DESTINATION Mod/FreeCADPlus)
install(FILES TestUnitPersistence.py DESTINATION Mod/FreeCADPlus)
install(FILES TestDimensionFormula.py DESTINATION Mod/FreeCADPlus)
install(FILES freecad_plus/dimension_formula.py DESTINATION Mod/FreeCADPlus/freecad_plus)

install(FILES freecad_plus/icons/trim-slice.svg DESTINATION Mod/FreeCADPlus/freecad_plus/icons)

install(FILES freecad_plus/assembly_activation_ui.py DESTINATION Mod/FreeCADPlus/freecad_plus)
install(FILES TestAssemblyActivation.py DESTINATION Mod/FreeCADPlus)

install(FILES freecad_plus/diagnostics.py DESTINATION Mod/FreeCADPlus/freecad_plus)
install(FILES TestTaskSelection.py DESTINATION Mod/FreeCADPlus)
install(FILES TestDiagnostics.py DESTINATION Mod/FreeCADPlus)

# The Windows LibPack has a separate Netgen OCC surface API. Only build the
# isolated worker when the package provides both the header and import library.
if(WIN32 AND FREECAD_LIBPACK_USE AND BUILD_FEM_NETGEN)
    find_path(PLUS_NGLIB_HEADERS nglib_occ.h HINTS "${FREECAD_LIBPACK_DIR}/include")
    find_library(PLUS_NGLIB_LIBRARY NAMES nglib HINTS "${FREECAD_LIBPACK_DIR}/lib")
    if(PLUS_NGLIB_HEADERS AND PLUS_NGLIB_LIBRARY)
        add_executable(PlusNetgen PlusNetgen.cpp)
        target_include_directories(PlusNetgen PRIVATE ${PLUS_NGLIB_HEADERS})
        target_link_libraries(PlusNetgen PRIVATE ${PLUS_NGLIB_LIBRARY})
        set_target_properties(PlusNetgen PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin")
        install(TARGETS PlusNetgen RUNTIME DESTINATION bin)
    endif()
endif()
