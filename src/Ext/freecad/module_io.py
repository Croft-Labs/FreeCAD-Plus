# SPDX-License-Identifier: LGPL-2.1-or-later

from FreeCAD import Base
import importlib

def OpenInsertObject(importerName, objectPath, importMethod, docName = ""):
    try:
        importArgs = []
        importKwargs = {}

        importerModule = importlib.import_module(importerName)

        # STEP must enter the Plus review BEFORE a reader's native options dialog
        # or open/insert alias can create ordinary document-level geometry.
        import FreeCAD as App
        if App.GuiUp and importMethod in ('open', 'insert'):
            from freecad_plus import shape_import
            target = App.listDocuments().get(docName) if docName else None
            if shape_import.routes_step(objectPath, target):
                return shape_import.route_step(objectPath, target)

        if docName:
            importArgs.append(docName)
        if hasattr(importerModule, "importOptions"):
            importKwargs["options"] = importerModule.importOptions(objectPath)

        if importMethod == "open" and importerName in ("Import", "ImportGui", "Part"):
            import FreeCAD as App
            if App.GuiUp:
                from pathlib import Path
                from freecad_plus import shape_import, ui_modes
                if Path(objectPath).suffix.lower() in shape_import.FORMATS and ui_modes.modes()[0] == 'Plus':
                    return shape_import.open_file(objectPath, importerModule, **importKwargs)

        if importMethod == "insert" and docName:
            import FreeCAD as App
            from pathlib import Path
            doc = App.getDocument(docName)
            if doc and any("PlusFormat" in obj.PropertiesList for obj in doc.Objects):
                from freecad_plus import shape_import
                if importerName in shape_import.READERS and Path(objectPath).suffix.lower() in shape_import.FORMATS:
                    reader = getattr(importerModule.insert, '_native_reader', importerModule.insert)
                    return shape_import.insert(objectPath, doc, reader, **importKwargs)
                if importerName not in ('Mesh', 'freecad_plus.document_import'):
                    raise ValueError('This reader is not yet qualified for Plus import. '
                                     'Open the file in a separate Classic document instead.')

        # Native mesh readers create document-level objects. Plus owns modeling
        # content in the edited component, including meshes in its History.
        if importerName == "Mesh" and importMethod == "insert" and docName:
            import FreeCAD as App
            doc = App.getDocument(docName)
            if doc and any("PlusFormat" in obj.PropertiesList for obj in doc.Objects):
                from freecad_plus.document_import import insert_mesh
                return insert_mesh(objectPath, doc, importerModule.insert, **importKwargs)

        getattr(importerModule, importMethod)(objectPath, *importArgs, **importKwargs)
    except Base.AbortIOException:
        pass
