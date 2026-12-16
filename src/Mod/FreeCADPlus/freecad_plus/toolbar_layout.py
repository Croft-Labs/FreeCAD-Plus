# SPDX-License-Identifier: LGPL-2.1-or-later
"""Plus-owned layout. Command implementations and icons belong to FreeCAD."""

DESIGN_TABS = (
    ('Home', 'PartDesignWorkbench'),
    ('Modeling', 'PartDesignWorkbench'),
    ('Sketch', 'SketcherWorkbench'),
    ('Assembly', 'AssemblyWorkbench'),
    ('Materials', 'PartDesignWorkbench'),
    ('Mesh', 'MeshWorkbench'),
    ('View', None),
    ('Part', 'PartWorkbench'),
)
MODE_WORKBENCHES = (
    ('Draft', 'DraftWorkbench'),
    ('Drawing', 'TechDrawWorkbench'),
    ('CAM', 'CAMWorkbench'),
    ('FEM', 'FemWorkbench'),
)
COMMON = ('File', 'Edit', 'Clipboard')
VIEW = ('View', 'Individual Views')
STANDARD = COMMON + VIEW + ('Workbench', 'Macro', 'Structure', 'Help')

# Multiple commands form a split button, retaining their original native tasks.
MODELING = (
    ('Sketch', (
        ('New Sketch', 'large', ('Sketcher_NewSketch',)),
        ('Text', 'large', ('FreeCADPlus_Text',)),
        ('Edit Sketch', 'small', ('Sketcher_EditSketch',)),
        ('Attach Sketch', 'small', ('Sketcher_MapSketch',)),
        ('Coordinate System', 'small', ('PartDesign_CoordinateSystem',
            'PartDesign_Plane', 'PartDesign_Line', 'PartDesign_Point')),
    )),
    ('Modeling', (
        ('Extrude', 'large', ('PartDesign_Pad', 'PartDesign_Pocket')),
        ('Revolve', 'large', ('PartDesign_Revolution', 'PartDesign_Groove')),
        ('Loft', 'medium', ('FreeCADPlus_Loft', 'PartDesign_AdditiveLoft', 'PartDesign_SubtractiveLoft')),
        ('Sweep', 'medium', ('FreeCADPlus_Sweep', 'PartDesign_AdditivePipe', 'PartDesign_SubtractivePipe')),
        ('Helix', 'medium', ('FreeCADPlus_Helix', 'PartDesign_AdditiveHelix', 'PartDesign_SubtractiveHelix')),
    )),
    ('Dress-Up', (
        ('Fillet & Chamfer', 'large', ('FreeCADPlus_FilletChamfer', 'PartDesign_Fillet', 'PartDesign_Chamfer')),
        ('Draft', 'medium', ('PartDesign_Draft',)),
        ('Shell', 'medium', ('PartDesign_Thickness',)),
    )),
    ('Surface', (
        ('3D Curve', 'medium', ('FreeCADPlus_Curve3D',)),
        ('Thicken', 'large', ('Plus_Thicken',)),
        ('Tangent Cap', 'medium', ('FreeCADPlus_TangentCap',)),
        ('Surface Blend', 'medium', ('FreeCADPlus_SurfaceBlend',)),
        ('Filling', 'small', ('Surface_Filling',)),
        ('Fill Boundary Curves', 'small', ('Surface_GeomFillSurface',)),
        ('Sections', 'small', ('Surface_Sections',)),
        ('Extend Face', 'small', ('Surface_ExtendFace',)),
        ('Curve on Mesh', 'small', ('Surface_CurveOnMesh',)),
        ('Blend Curve', 'small', ('Surface_BlendCurve',)),
    )),
    ('Transformation', (
        ('Mirror Feature', 'medium', ('PartDesign_Mirrored',)),
        ('Linear Pattern', 'medium', ('PartDesign_LinearPattern',)),
        ('Circular Pattern', 'medium', ('PartDesign_PolarPattern',)),
        ('Multi Transform', 'medium', ('PartDesign_MultiTransform',)),
    )),
    ('Primitives', (('Primitives', 'large', ('PartDesign_CompPrimitiveAdditive',)),)),
    ('Boolean Tools', (
        ('Compound Tools', 'small', ('Part_CompCompoundTools',)),
        ('Boolean', 'small', ('FreeCADPlus_Boolean',)),
        ('Join Features', 'small', ('Part_CompJoinFeatures',)),
        ('Split Features', 'small', ('Part_CompSplitFeatures',)),
        ('Check Geometry', 'small', ('Part_CheckGeometry',)),
        ('Defeaturing', 'small', ('Part_Defeaturing',)),
    )),
    ('Other', (
        ('Surface groups', 'medium', ('FreeCADPlus_SurfaceGroups',)),
        ('Trim & Slice', 'medium', ('Plus_TrimBody',)),
        ('Delete Face / Defeaturing', 'medium', ('PartDesign_Defeaturing',)),
        ('Clone', 'medium', ('Plus_Clone',)),
        ('Copy / Extract Bodies', 'medium', ('Plus_ExtractGeometry',)),
        ('Appearance', 'large', ('Plus_Appearance',)),
    )),
)


HOME = (
    ('Tools', (('Check geometry', 'large', ('Part_CheckGeometry',)),)),
    ('Structure', (
        ('New component', 'large', ('Std_Part',)),
        ('New group', 'large', ('Std_Group',)),
        ('Variables', 'large', ('Std_VarSet',)),
    )),
)
