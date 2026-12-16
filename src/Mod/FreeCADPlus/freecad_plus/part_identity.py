# SPDX-License-Identifier: LGPL-2.1-or-later
"""Portable definition identities. Instances read the target, never the link."""
import base64
from contextlib import closing
from dataclasses import dataclass, field
from pathlib import Path
import sqlite3
from uuid import UUID, uuid4, uuid5

import FreeCAD as App

from . import naming


def auto_number(part):
    """Keep old files readable without dirtying them just to populate the panel."""
    if "PlusAutoNumber" in part.PropertiesList:
        return part.PlusAutoNumber
    # A native deep copy can retain Uid. Distinguish legacy copies within a file too.
    return str(uuid5(UUID(str(part.Document.Uid)), f"{part.Name}/{part.Uid}").int)


def number(part):
    return part.Id.strip() or _default(auto_number(part))


def _default(identity):
    # Keep the display number independent of the decimal key.
    code = uuid5(UUID(int=int(identity)), "FreeCAD Plus part number")
    return "P-" + base64.b32encode(code.bytes[:5]).decode("ascii")


def name(part):
    return part.Meta.get("PlusPartName", part.Label)


def _store(part, identity):
    if "PlusAutoNumber" not in part.PropertiesList:
        part.addProperty("App::PropertyString", "PlusAutoNumber", "Component", "", 5)
    part.PlusAutoNumber = identity


@dataclass(frozen=True)
class InitialNumber:
    """A proposed number and its private identity. Creating one reserves nothing."""
    entered: str = ""
    identity: str = field(default_factory=lambda: str(uuid4().int), init=False)

    @property
    def value(self):
        return self.entered or _default(self.identity)


def initialize(part, *, independent=False, initial_number=None):
    """Called inside the defining transaction, before publishing a new part."""
    if independent:
        part.Uid = str(uuid4())
    initial = initial_number or InitialNumber()
    _store(part, initial.identity)
    part.Id = initial.value


def set_name(part, text):
    """A native label is an expression alias. Only a display name may repeat."""
    text = text.strip()
    if not text:
        raise ValueError("Enter a part name.")
    meta = dict(part.Meta)
    meta.pop("PlusPartName", None)
    try:
        naming.check_name(part.Document, text, part)
    except ValueError:
        # Leave the existing native alias intact when it is needed for uniqueness.
        pass
    else:
        part.Label = text
    if part.Label != text:
        meta["PlusPartName"] = text
    if part.Meta != meta:
        part.Meta = meta


def check(parts):
    """Check an import or save as a whole, accepting shared definition paths."""
    numbers, identities = {}, {}
    for part in parts:
        identity = auto_number(part)
        value = number(part)
        if identities.setdefault(identity, part) != part:
            raise ValueError(f"Two definitions share an identity for {value}. Use an independent copy.")
        previous = numbers.setdefault(naming.key(value), part)
        if previous != part:
            raise ValueError(f"Part number {value} is used by {name(previous)} in "
                             f"{naming.file_label(previous.Document)} and {name(part)} in "
                             f"{naming.file_label(part.Document)}. Edit one part number.")


def reserve(entries):
    """A profile-local ledger keeps a closed file's numbers from being reassigned.

    Old numbers remain associated with their original owner so Undo and reopening
    earlier saved versions cannot silently point to another part.
    """
    if not entries:
        return
    path = Path(App.getUserAppDataDir()) / "FreeCADPlusPartNumbers.sqlite"
    try:
        with closing(sqlite3.connect(path, timeout=3)) as db:
            db.execute("PRAGMA foreign_keys = ON")
            with db:
                db.execute("CREATE TABLE IF NOT EXISTS part (auto_number TEXT PRIMARY KEY NOT NULL)")
                db.execute("CREATE TABLE IF NOT EXISTS part_number ("
                           "number_key TEXT PRIMARY KEY NOT NULL, "
                           "auto_number TEXT NOT NULL REFERENCES part(auto_number))")
                for identity, value in entries:
                    key = naming.key(value)
                    db.execute("INSERT OR IGNORE INTO part VALUES (?)", (identity,))
                    db.execute("INSERT OR IGNORE INTO part_number VALUES (?, ?)", (key, identity))
                    owner, = db.execute("SELECT auto_number FROM part_number WHERE number_key=?",
                                        (key,)).fetchone()
                    if owner != identity:
                        raise ValueError(f"Part number {value} is already assigned to another part.")
    except sqlite3.Error as exc:
        raise ValueError(f"Unable to verify part numbers in {path}: {exc}") from exc


def _open_owner(value, part=None):
    key = naming.key(value)
    for doc in App.listDocuments().values():
        for root in doc.Objects:
            if getattr(root, "PlusFormat", None) != "FreeCADPlus.ComponentDocument":
                continue
            for other in root.Definitions:
                if other != part and naming.key(number(other)) == key:
                    return other


def reserved_locally(value):
    """Read without claiming the number or creating a ledger on Cancel."""
    if _open_owner(value) is not None:
        return True
    path = Path(App.getUserAppDataDir()) / "FreeCADPlusPartNumbers.sqlite"
    if not path.exists():
        return False
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
        return db.execute("SELECT 1 FROM part_number WHERE number_key=?",
                          (naming.key(value),)).fetchone() is not None


def check_number(part, value):
    value = value.strip()
    if not value or not value.isprintable():
        raise ValueError("Enter a nonempty part number without control characters.")
    other = _open_owner(value, part)
    if other is not None:
        raise ValueError(f"Part number {value} is already assigned to {name(other)} "
                         f"in {naming.file_label(other.Document)}.")
    reserve([(auto_number(part), value)])


def renumber(part, value):
    from . import document
    doc = part.Document
    if part not in document.validate(doc).Definitions:
        raise ValueError("Choose a component definition.")
    from .procurement import valid_number
    if number(part) == value:
        return False
    if any(flag in part.getPropertyStatus("Id") for flag in ("ReadOnly", "Immutable")):
        raise ValueError("This part number is read-only.")
    # Rejection is a preflight failure. Until the first write, FreeCAD has
    # only an application transaction, which doc.abortTransaction cannot see.
    if App.getActiveTransaction() or doc.HasPendingTransaction:
        raise ValueError("Finish the current operation first")
    try:
        valid_number(value)
        suffix=part.Meta.get('PlusPurchasedSource','')
        if suffix:
            value += '('+valid_number(suffix)+')'
        check_number(part, value)
    except ValueError:
        from . import diagnostics
        diagnostics.report("Part number validation failed before editing", doc=doc,
                           event="plus_part_number_rejected", operation="Edit part number")
        raise
    with document.transaction(doc, "Edit part number"):
        if "PlusAutoNumber" not in part.PropertiesList:
            _store(part, auto_number(part))
        part.Id = value
    return True
