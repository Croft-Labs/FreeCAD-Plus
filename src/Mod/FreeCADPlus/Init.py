# SPDX-License-Identifier: LGPL-2.1-or-later
import FreeCAD
from freecad_plus import naming
naming.install()

FreeCAD.addImportType("FreeCAD Plus document (*.cadprt)", "freecad_plus.document_import")
FreeCAD.addImportType("FreeCAD Plus assembly bundle (*.cadassy)", "freecad_plus.document_import")
FreeCAD.__unit_test__ += ["TestFeatureCenteredModeling"]
FreeCAD.__unit_test__ += ["TestFileWorkflows"]
FreeCAD.__unit_test__ += ["TestSplitStorage"]
FreeCAD.__unit_test__ += ["TestBackupCleanup"]
FreeCAD.__unit_test__ += ["TestAssemblyConstraintTypes"]
FreeCAD.__unit_test__ += ["TestFixedToParent"]
FreeCAD.__unit_test__ += ["TestPartCopy"]
FreeCAD.__unit_test__ += ["TestAssemblyVisibility"]
FreeCAD.__unit_test__ += ["TestSketchDeferredUpdates"]
FreeCAD.__unit_test__ += ["TestPatternDeletion"]
FreeCAD.__unit_test__ += ["TestProjectionGroups"]
FreeCAD.__unit_test__ += ["TestDimensionErrors"]
FreeCAD.__unit_test__ += ["TestMeshImport"]
FreeCAD.__unit_test__ += ["TestShapeImport"]
FreeCAD.__unit_test__ += ["TestSurfaceGroups"]
FreeCAD.__unit_test__ += ["TestComponentNames"]
FreeCAD.__unit_test__ += ["TestInstanceDisplay"]
FreeCAD.__unit_test__ += ["TestInstanceQuantity"]
FreeCAD.__unit_test__ += ["TestPlacementWorkflow"]
FreeCAD.__unit_test__ += ["TestInstanceRemoval"]
FreeCAD.__unit_test__ += ["TestPartDeletion"]
FreeCAD.__unit_test__ += ["TestDerivedGeometry"]
FreeCAD.__unit_test__ += ["TestJoinedExtraction"]
FreeCAD.__unit_test__ += ["TestMeasurements"]
FreeCAD.__unit_test__ += ["TestVariables"]
FreeCAD.__unit_test__ += ["TestReferenceVariables"]
FreeCAD.__unit_test__ += ["TestDimensionFormula"]
FreeCAD.__unit_test__ += ["TestTrimSlice"]
FreeCAD.__unit_test__ += ["TestSweepWorkflow", "TestHelixWorkflow", "TestCombinedDressUp", "TestBooleanWorkflow"]

FreeCAD.__unit_test__ += ["TestPlusToolbars", "TestComponentPilot", "TestLegacyConversion", "TestLegacyBooleanConversion", "TestComponentHierarchy", "TestExternalDefinitions", "TestComponentPanel", "TestComponentRename", "TestComponentImport", "TestUnusedModels", "TestComponentWindows", "TestComponentClipboard", "TestMoveWorkflow", "TestComponentDisplay", "TestComponentVisibility", "TestComponentFading", "TestComponentBodiesOnly", "TestComponentEligibility", "TestComponentExport", "TestComponentExternalExport", "TestComponentModeling", "TestComponentReferences", "TestComponentInputEditors", "TestComponentSweepInputs", "TestComponentDressUpInputs", "TestComponentCommandInputs", "TestComponentBooleanOwnership", "TestComponentBooleanInputs", "TestPartBooleanInputs"]
