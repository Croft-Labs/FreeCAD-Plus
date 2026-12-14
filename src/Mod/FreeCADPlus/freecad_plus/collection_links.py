# SPDX-License-Identifier: LGPL-2.1-or-later
"""Optional Parts-tab attachment metadata. Never create native links or placements."""

from dataclasses import dataclass

from . import collection_store, document, file_contract


@dataclass(frozen=True)
class Attachments:
    members: tuple[collection_store.Member, ...]
    error: str = ""


def _root(doc):
    root = document.validate(doc)
    if root.PlusSchema != file_contract.SPLIT_SCHEMA:
        raise ValueError("Collection attachments require an independent schema 11 part")
    return root


def _references(root):
    if ("PlusCollections" in root.PropertiesList
            and root.getTypeIdOfProperty("PlusCollections") != "App::PropertyString"):
        raise ValueError("Invalid PlusCollections property type")
    refs = file_contract.read_attachments(getattr(root, "PlusCollections", "[]"))
    if refs and not root.Document.FileName:
        raise ValueError("Save the owning part before resolving collection paths")
    return refs


def attached(doc):
    """Read on demand. A malformed list is distinct from a valid empty list."""
    root = _root(doc)
    try:
        refs = _references(root)
        members = collection_store.resolve_attachments(doc.FileName, refs) if refs else ()
        return Attachments(members)
    except (ValueError, OSError, RuntimeError) as error:
        return Attachments((), str(error))


def set_attachments(doc, targets):
    """Replace the ordered list in one Undo step. The caller controls native Save."""
    root = _root(doc)
    previous = _references(root)  # Never replace unreadable metadata with [].
    if not doc.FileName:
        raise ValueError("Save the owning part before attaching collections")
    text = collection_store.attachment_text(doc.FileName, previous, targets)
    if text == file_contract.encode_attachments(previous):
        return False
    with document.transaction(doc, "Organize collections"):
        if "PlusCollections" not in root.PropertiesList:
            root.addProperty("App::PropertyString", "PlusCollections", "Component identity")
            root.setEditorMode("PlusCollections", 1)
        root.setPropertyStatus("PlusCollections", "Output")
        root.PlusCollections = text
    return True
