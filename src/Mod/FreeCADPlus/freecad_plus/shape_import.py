# SPDX-License-Identifier: LGPL-2.1-or-later
"""Stage native CAD readers, then commit a normalized Plus ownership graph."""
from pathlib import Path
from functools import wraps
import hashlib
import importlib
import gzip
import shutil
import tempfile
import zipfile
from contextlib import contextmanager
import FreeCAD as App
import FreeCADGui as Gui
from . import document, editing, naming

STEP_FORMATS = {'.step', '.stp', '.stpz'}
FORMATS = STEP_FORMATS | {'.iges', '.igs', '.brep', '.brp'}
READERS = {'Import', 'ImportGui', 'Part', 'stepZ'}


def is_plus(doc):
    return doc is not None and any('PlusFormat' in obj.PropertiesList for obj in doc.Objects)


def plus_mode():
    from . import ui_modes
    return App.GuiUp and ui_modes.modes()[0] == 'Plus'


def routes_step(filename, doc=None):
    return Path(filename).suffix.lower() in STEP_FORMATS and (is_plus(doc) or plus_mode())


def route_step(filename, doc=None, **options):
    """One boundary for every STEP command, dispatcher and native reader alias.

    Ordinary documents are never silently converted. In Plus mode their STEP
    intake is reviewed in a new Plus document; Cancel leaves the original alone.
    """
    if isinstance(doc, str):
        doc = App.listDocuments().get(doc)
    module = importlib.import_module('ImportGui')
    if is_plus(doc):
        reader = getattr(module.insert, '_native_reader', module.insert)
        return insert(filename, doc, reader, **options)
    return open_file(filename, module, **options)


@contextmanager
def step_payload(filename):
    """Read a compressed STEP into a unique staging directory, never extract paths."""
    if Path(filename).suffix.lower() != '.stpz':
        yield str(filename)
        return
    with tempfile.TemporaryDirectory(prefix='PlusStep-') as temporary:
        payload = Path(temporary) / (Path(filename).stem + '.step')
        if zipfile.is_zipfile(filename):
            with zipfile.ZipFile(filename) as archive:
                members = [info for info in archive.infolist() if not info.is_dir()
                           and Path(info.filename).suffix.lower() in ('.step', '.stp')]
                if len(members) != 1:
                    raise ValueError('A compressed STEP archive must contain exactly one STEP file.')
                with archive.open(members[0]) as source, payload.open('wb') as target:
                    shutil.copyfileobj(source, target)
        else:
            with gzip.open(filename, 'rb') as source, payload.open('wb') as target:
                shutil.copyfileobj(source, target)
        yield str(payload)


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


def prepare_transactions():
    """The review owns Apply transactions, not the enclosing native menu command.

    Native command guards defer commitTransaction() until the command returns.
    Opt out using the public persistent-transaction API before creating anything;
    close only this empty wrapper. Never consume an operation with pending edits.
    """
    if Gui.Control.activeDialog() or any(Gui.getDocument(d.Name).getInEdit()
                                        for d in App.listDocuments().values()):
        raise ValueError('Finish the current task before importing geometry')
    if any(d.HasPendingTransaction for d in App.listDocuments().values()):
        raise ValueError('Finish the current operation before importing geometry')
    App.setActiveTransaction('Import CAD geometry', True)
    active = App.getActiveTransaction()
    if active:
        App.closeActiveTransaction(False, active[1])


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
        if self.filename.suffix.lower() in STEP_FORMATS and reader in native_readers:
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
            with step_payload(self.filename) as payload:
                reader(payload, self.stage.Name, **options)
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

    def commit(self, geometry=False, *, solid_parts=False):
        self.check()
        root = document.validate(self.owner)
        if geometry and (not self.flat or self.target == root):
            raise ValueError('Geometry mode requires flat shapes and an active part')
        created = []
        before=set(self.owner.Objects)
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
                        from . import part_identity
                        part_identity.initialize(part)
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
                if solid_parts:
                    sources=[o for o in self.owner.Objects if o not in before and getattr(o,'ImportSource','')
                             and hasattr(o,'Shape') and o.Shape.Solids]
                    make_solid_parts(self.owner,sources)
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


def make_solid_parts(doc, sources):
    """Inside the import transaction: retain source products and add child parts."""
    import Part
    from . import surface_groups
    root=document.validate(doc);reserved=naming.reserved(doc);new_parts=[]
    number=1
    for source in sources:
        owner=source.getParentGeoFeatureGroup()
        for index,solid in enumerate(source.Shape.Solids):
            while naming.key(f'Solid{number:03}') in reserved:number+=1
            label=f'Solid{number:03}';reserved.add(naming.key(label));number+=1
            part=doc.addObject('App::Part','ImportedSolidPart');part.Label=label
            from . import part_identity
            part_identity.initialize(part)
            feature=part.newObject('Part::Feature','ImportedSolid')
            feature.Label=source.Label+f' · Solid{index+1}'
            feature.Shape=solid.copy()
            appearance(source,feature)
            values=surface_groups.materials((source,f'Solid{index+1}'))
            if values:feature.ViewObject.ShapeAppearance=values
            for prop in ('ImportSource','ImportDigest','ImportFormat'):
                feature.addProperty('App::PropertyString',prop,'Import');setattr(feature,prop,getattr(source,prop,''));feature.setEditorMode(prop,1)
            feature.addProperty('App::PropertyString','ImportEntity','Import').ImportEntity=source.ImportEntity+f'.Solid{index+1}'
            feature.addProperty('App::PropertyString','ImportOriginalObject','Import').ImportOriginalObject=source.Name
            link=doc.addObject('App::Link','ImportedSolidInstance');link.setLink(part);link.Label=label;link.LinkTransform=True
            owner.addObject(link);part.Visibility=False;new_parts.append(part)
        # Keep independent loose faces/curves visible in their original source part.
        loose=[(source,s) for s in surface_groups.shape_members(source.Shape) if s.startswith('Face')]
        residue=[surface_groups.member_shape(r) for r in loose]+surface_groups.residual(source.Shape)
        if residue:
            feature=owner.newObject('Part::Feature','ImportedLooseGeometry');feature.Label=source.Label+' · loose geometry'
            feature.Shape=Part.makeCompound(residue);appearance(source,feature)
            values=[m for ref in loose for m in surface_groups.materials(ref)]
            if values:feature.ViewObject.ShapeAppearance=values
            for prop in ('ImportSource','ImportDigest','ImportFormat','ImportEntity'):
                feature.addProperty('App::PropertyString',prop,'Import');setattr(feature,prop,getattr(source,prop,''));feature.setEditorMode(prop,1)
        # The children own independent shapes and provenance. Keeping the compound
        # would duplicate every solid in History and allow it to be shown again.
        doc.removeObject(source.Name)
    root.Definitions=[*root.Definitions,*new_parts]
    return new_parts


def insert(filename, doc, reader, *, review=True, **options):
    plan = None
    try:
        prepare_transactions()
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
    """Guard both native entry names, including keyword and positional signatures."""
    for name in READERS | {'FreeCADGui'}:
        module = importlib.import_module(name)
        def wrap(reader, module_name):
            @wraps(reader)
            def guarded(*args, **kwargs):
                filename = args[0] if args else kwargs.get('name', kwargs.get('filename'))
                docname = args[1] if len(args) > 1 else kwargs.get('docName', kwargs.get('docname', kwargs.get('doc')))
                if filename is None:
                    return reader(*args, **kwargs)  # Retain native argument errors.
                doc = App.listDocuments().get(docname) if isinstance(docname, str) else docname
                if routes_step(filename, doc):
                    options = {k:v for k,v in kwargs.items() if k not in ('name','filename','docName','docname','doc')}
                    positional = (('options','importHidden','merge','useLinkGroup','mode') if module_name == 'ImportGui'
                                  else ('importHidden','merge','useLinkGroup','mode') if module_name == 'Import' else ())
                    if len(args) - 2 > len(positional):
                        raise TypeError('Too many STEP reader arguments')
                    for key, value in zip(positional, args[2:]):
                        if key in options: raise TypeError(f'Duplicate reader option: {key}')
                        options[key] = value
                    return route_step(filename, doc, **options)
                if is_plus(doc) and module_name != 'FreeCADGui':
                    if len(args) > 2:
                        raise ValueError('Use named native reader options for Plus import')
                    if Path(filename).suffix.lower() not in FORMATS:
                        raise ValueError('This format is not yet qualified for Plus. Open it in a separate Classic document.')
                    options = {k:v for k,v in kwargs.items() if k not in ('name','filename','docName','docname','doc')}
                    native_insert = getattr(importlib.import_module(module_name).insert, '_native_reader', reader)
                    return insert(filename, doc, native_insert, **options)
                return reader(*args, **kwargs)
            guarded._plus_shape_import = 2
            guarded._native_reader = reader
            return guarded
        for method in ('insert', 'open'):
            original = getattr(module, method)
            if getattr(original, '_plus_shape_import', 0) != 2:
                setattr(module, method, wrap(getattr(original, '_native_reader', original), name))


def open_file(filename, module, **options):
    """Plus Open owns its unsaved result; Cancel never leaves an empty tab."""
    if Gui.Control.activeDialog() or any(d.HasPendingTransaction for d in App.listDocuments().values()):
        raise ValueError('Finish the current operation before opening CAD geometry')
    prepare_transactions()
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
        if classic:
            # Explicit Classic is an escape hatch, not another routed open().
            if Path(filename).suffix.lower() == '.stpz':
                with step_payload(filename) as payload:
                    opened = importlib.import_module('ImportGui').open
                    native = getattr(opened, '_native_reader', opened)
                    native(payload, **options)
            else:
                getattr(module.open, '_native_reader', module.open)(filename, **options)
