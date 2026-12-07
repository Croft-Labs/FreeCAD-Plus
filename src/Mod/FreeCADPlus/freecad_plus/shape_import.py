# SPDX-License-Identifier: LGPL-2.1-or-later
"""Stage native CAD readers, then commit a normalized Plus ownership graph."""
from pathlib import Path
from functools import wraps
import hashlib
import importlib
import FreeCAD as App
import FreeCADGui as Gui
from . import document, editing, naming

FORMATS = {'.step', '.stp', '.iges', '.igs', '.brep', '.brp'}
READERS = {'Import', 'ImportGui', 'Part'}


def is_plus(doc):
    return doc is not None and any('PlusFormat' in obj.PropertiesList for obj in doc.Objects)


def destination(doc):
    root = document.validate(doc)
    if Gui.Control.activeDialog() or any(Gui.getDocument(d.Name).getInEdit()
                                        for d in App.listDocuments().values()):
        raise ValueError('Finish the current task before importing geometry')
    if any(d.HasPendingTransaction for d in App.listDocuments().values()):
        raise ValueError('Finish the current operation before importing geometry')
    view = Gui.getDocument(doc.Name).activeView()
    if view.getActiveObject('PlusEdit') == root:
        return root, ()
    return editing.context_path(doc)


def children(obj):
    if obj.TypeId in ('App::Part', 'App::DocumentObjectGroup'):
        return tuple(obj.Group)
    if obj.TypeId == 'App::LinkGroup':
        return tuple(obj.ElementList)
    return ()


def appearance(source, target):
    """Copy compatible native appearance properties, never change rendering defaults."""
    left, right = source.ViewObject, target.ViewObject
    for prop in ('ShapeColor', 'DiffuseColor', 'LineColor', 'PointColor',
                 'Transparency', 'LineWidth', 'PointSize', 'ShapeAppearance',
                 'ShapeMaterial', 'OverrideMaterial'):
        if prop in left.PropertiesList and prop in right.PropertiesList:
            setattr(right, prop, getattr(left, prop))
    target.Visibility = source.Visibility


class Plan:
    def __init__(self, filename, doc, reader, **options):
        self.stage = None
        self.filename = Path(filename).resolve()
        self.doc = doc
        self.target, self.path = destination(doc)
        self.owner = self.target.Document
        self.reader = reader
        self.options = options
        # Plus preserves source structure regardless of native remembered merge,
        # array-reduction or multi-document preferences. These options are local.
        native_readers = [getattr(importlib.import_module(name).insert, '_native_reader',
                                  importlib.import_module(name).insert) for name in READERS]
        if self.filename.suffix.lower() in ('.step', '.stp') and reader in native_readers:
            module = importlib.import_module('ImportGui')
            reader = getattr(module.insert, '_native_reader', module.insert)
            local = dict(options.get('options', {}))
            local.update({k:v for k,v in options.items() if k != 'options'})
            local.update(merge=False, useLinkGroup=True, reduceObjects=False,
                         expandCompound=False, mode=0, importHidden=True)
            options = {'options':local}
            self.reader, self.options = reader, options
        self.digest = hashlib.sha256(self.filename.read_bytes()).hexdigest()
        self.target_id = self.target.ID
        self.before = tuple((o.Name, o.ID) for o in self.owner.Objects)
        previous = App.ActiveDocument
        try:
            self.stage = App.newDocument('PlusImportStaging', hidden=True, temp=True)
            self.stage.UndoMode = 0
            reader(str(self.filename), self.stage.Name, **options)
            self.stage.recompute()
            self._inspect()
        except BaseException:
            self.close()
            raise
        finally:
            if previous and previous.Name in App.listDocuments():
                App.setActiveDocument(previous.Name)

    def _inspect(self):
        objects = tuple(self.stage.Objects)
        if not objects:
            raise ValueError('The reader produced no geometry')
        origins = {child for obj in objects if obj.TypeId == 'App::Part'
                   for child in (obj.Origin, *obj.Origin.OriginFeatures)}
        content = set(objects) - origins
        referenced = set()
        self.shapes = []
        for obj in content:
            if getattr(obj.ViewObject, 'OverrideColorList', ()) or getattr(obj.ViewObject, 'OverrideMaterialList', ()):
                raise ValueError(f'{obj.Label}: per-element instance appearance requires a separate conversion case')
            if obj.TypeId == 'App::Link':
                if (obj.LinkedObject is None or obj.LinkedObject.Document != self.stage
                        or obj.ElementCount or obj.Scale != 1
                        or not obj.ScaleVector.isEqual(App.Vector(1, 1, 1), 1e-9)
                        or obj.LinkCopyOnChange != 'Disabled'):
                    raise ValueError(f'{obj.Label}: unsupported external, scaled or array link')
                referenced.add(obj.LinkedObject)
            elif obj.TypeId in ('App::Part', 'App::LinkGroup', 'App::DocumentObjectGroup'):
                referenced.update(children(obj))
            elif obj.isDerivedFrom('Part::Feature'):
                if obj.Shape.isNull() or not obj.Shape.isValid():
                    raise ValueError(f'{obj.Label}: the imported shape is empty or invalid')
                self.shapes.append(obj)
                # Native compounds own their evaluated dependency closure semantically.
                # Copy their BRep once rather than duplicating hidden child shapes.
                referenced.update(obj.OutListRecursive)
            else:
                raise ValueError(f'{obj.Label}: unsupported imported object {obj.TypeId}')
        self.roots = tuple(o for o in objects if o in content and o not in referenced)
        if not self.roots:
            raise ValueError('The imported graph has no root (possible circular references)')
        self.nodes, visited, active = [], set(), set()
        def visit(obj):
            if obj in active:
                raise ValueError(f'{obj.Label}: circular import graph')
            if obj in visited:
                return
            active.add(obj)
            if obj.TypeId == 'App::Link':
                visit(obj.LinkedObject)
            else:
                self.nodes.append(obj)
                for child in children(obj):
                    visit(child)
            active.remove(obj)
            visited.add(obj)
        for obj in self.roots:
            visit(obj)
        reachable = list(self.nodes)
        # Detect disconnected cycles, including branches without a root.
        for obj in content:
            visit(obj)
        self.nodes = reachable
        self.flat = all(o.isDerivedFrom('Part::Feature') for o in self.roots)
        linked = {o.LinkedObject for o in objects if o.TypeId == 'App::Link'}
        # XCAF's LinkGroups represent STEP assemblies. Their direct geometric
        # children are declared product definitions, not loose faces to flatten.
        products = {child for parent in self.nodes if parent.TypeId=='App::LinkGroup'
                    for child in children(parent) if child.TypeId!='App::Link'}
        self.components = [o for o in self.nodes if
                           o.TypeId in ('App::Part','App::LinkGroup','App::DocumentObjectGroup') or
                           o in self.roots or o in linked or o in products]
        reserved = naming.reserved(self.owner)
        self.names = {}
        for obj in self.components:
            base = obj.Label.strip() or self.filename.stem
            label, number = base, 2
            while naming.key(label) in reserved:
                label = f'{base} ({number})'; number += 1
            reserved.add(naming.key(label)); self.names[obj] = label

    def check(self):
        if self.stage is None:
            raise ValueError('Choose a file to import')
        target, path = destination(self.doc)
        if target != self.target or target.ID != self.target_id or tuple(path) != tuple(self.path):
            raise ValueError('The destination changed. Cancel and import again.')
        if tuple((o.Name, o.ID) for o in self.owner.Objects) != self.before:
            raise ValueError('The destination contents changed. Cancel and import again.')
        if hashlib.sha256(self.filename.read_bytes()).hexdigest() != self.digest:
            raise ValueError('The source file changed. Choose it again.')

    def _feature(self, source, parent):
        feature = self.owner.addObject('Part::Feature', 'ImportedShape')
        feature.Label = source.Label
        feature.Shape = source.Shape.copy()
        feature.Placement = App.Placement()
        parent.addObject(feature)
        appearance(source, feature)
        # The source object's visibility belongs to its occurrence. A link can
        # display a hidden source shape; the new definition's payload must remain
        # visible internally or all its occurrences would render empty.
        feature.Visibility = True
        for prop, value in [('ImportSource', self.filename.name), ('ImportDigest', self.digest),
                            ('ImportFormat', self.filename.suffix.lower().lstrip('.')),
                            ('ImportEntity', source.Name)]:
            feature.addProperty('App::PropertyString', prop, 'Import')
            setattr(feature, prop, value); feature.setEditorMode(prop, 1)
        return feature

    def commit(self, geometry=False):
        self.check()
        root = document.validate(self.owner)
        if geometry and (not self.flat or self.target == root):
            raise ValueError('Geometry mode requires flat shapes and an active part')
        created = []
        try:
            with document.transaction(self.owner, 'Import CAD geometry'):
                if geometry:
                    for source in self.roots:
                        obj = self._feature(source, self.target)
                        obj.Placement = source.Placement
                        obj.Visibility = source.Visibility
                        created.append(obj)
                else:
                    definitions = {}
                    # Containers and shared/top-level geometry carry component
                    # identity. Ordinary shape leaves remain in their source part.
                    for source in self.components:
                        part = self.owner.addObject('App::Part', 'ImportedPart')
                        part.Label = self.names[source]
                        part.Placement = getattr(source, 'Placement', App.Placement())
                        definitions[source] = part
                    root.Definitions = [*root.Definitions, *definitions.values()]
                    def occurrence(source, parent):
                        linked = source.LinkedObject if source.TypeId == 'App::Link' else source
                        link = self.owner.addObject('App::Link', 'ImportedInstance')
                        link.setLink(definitions[linked])
                        link.Label = source.Label
                        link.LinkTransform = source.LinkTransform if source.TypeId == 'App::Link' else True
                        link.LinkPlacement = source.LinkPlacement if source.TypeId == 'App::Link' else App.Placement()
                        parent.addObject(link)
                        appearance(source, link)
                        return link
                    for source, part in definitions.items():
                        if source.isDerivedFrom('Part::Feature'):
                            self._feature(source, part)
                        else:
                            for child in children(source):
                                if child.TypeId == 'App::Link' or child in definitions:
                                    occurrence(child, part)
                                else:
                                    feature = self._feature(child, part)
                                    feature.Placement = child.Placement
                                    feature.Visibility = child.Visibility
                        part.Visibility = False
                    for source in self.roots:
                        created.append(occurrence(source, self.target))
        except App.Base.AbortIOException:
            self.owner.abortTransaction(); self.owner.recompute()
            raise
        from . import diagnostics
        diagnostics.breadcrumb('Import CAD geometry', doc=self.owner)
        self.before = tuple((o.Name, o.ID) for o in self.owner.Objects)
        return created

    def close(self):
        if self.stage is not None:
            name = self.stage.Name
            self.stage = None
            if name in App.listDocuments():
                App.closeDocument(name)


def insert(filename, doc, reader, *, review=True, **options):
    plan = None
    try:
        plan = Plan(filename, doc, reader, **options)
        if review:
            from .shape_import_task import Review
            dialog = Review(plan)
            try:
                dialog.exec()
                return dialog.created
            finally:
                dialog.deleteLater()
        return plan.commit()
    except Exception as error:
        from . import diagnostics
        diagnostics.report(error, event='plus_file_error', doc=doc, operation='Import CAD geometry',
                           context={'source_file': str(filename), 'reader': str(reader)})
        raise
    finally:
        if plan is not None:
            plan.close()


def install():
    """Native CAD buttons and direct Python inserts share the same Plus boundary.

    Readers still receive ordinary Classic/staging documents unchanged. Marked
    wrappers make startup idempotent without changing saved proxy/module identities.
    """
    for name in READERS:
        module = importlib.import_module(name)
        original = module.insert
        if getattr(original, '_plus_shape_import', False):
            continue
        def wrap(reader):
            @wraps(reader)
            def guarded(filename, docname, *args, **kwargs):
                doc = App.getDocument(docname)
                if is_plus(doc):
                    if args:
                        raise ValueError('Use named native reader options for Plus import')
                    if Path(filename).suffix.lower() not in FORMATS:
                        raise ValueError('This format is not yet qualified for Plus. Open it in a separate Classic document.')
                    return insert(filename, doc, reader, **kwargs)
                return reader(filename, docname, *args, **kwargs)
            guarded._plus_shape_import = True
            guarded._native_reader = reader
            return guarded
        module.insert = wrap(original)


def open_file(filename, module, **options):
    """Plus Open owns its unsaved result; Cancel never leaves an empty tab."""
    if Gui.Control.activeDialog() or any(d.HasPendingTransaction for d in App.listDocuments().values()):
        raise ValueError('Finish the current operation before opening CAD geometry')
    previous = App.ActiveDocument
    doc, plan = None, None
    accepted = False
    classic = False
    try:
        doc = App.newDocument(Path(filename).stem)
        doc.UndoMode = 1
        with document.transaction(doc, 'New imported document'):
            document.create_file_root(doc)
        editing.edit_file(doc)
        reader = getattr(module.insert, '_native_reader', module.insert)
        plan = Plan(filename, doc, reader, **options)
        from .shape_import_task import Review
        dialog = Review(plan)
        from PySide6 import QtWidgets
        button = QtWidgets.QPushButton('Open Classic')
        dialog.layout().insertWidget(dialog.layout().count() - 1, button)
        choice = []
        def choose_classic():
            if not dialog.created:
                choice.append(True); dialog.controller.cancel()
        button.clicked.connect(choose_classic)
        try:
            dialog.exec()
        finally:
            accepted, classic = bool(dialog.created), bool(choice)
            dialog.deleteLater()
        return doc if accepted else None
    finally:
        if plan: plan.close()
        if doc and not accepted and doc.Name in App.listDocuments(): App.closeDocument(doc.Name)
        if not accepted and previous and previous.Name in App.listDocuments(): App.setActiveDocument(previous.Name)
        if classic: module.open(filename, **options)
