# SPDX-License-Identifier: LGPL-2.1-or-later
"""Opt-in background operations. The PLM browser never opens Personal Inventory."""
from contextlib import closing
from decimal import Decimal, InvalidOperation
import os
from pathlib import Path
import re
import sqlite3

from croft_plm.workspace import Workspace
from .plm_purchasing import Purchase, product_host, key, purchases, save


def _profile():
    import FreeCAD as App
    return Path(App.getUserAppDataDir()) / 'FreeCADPlus' / 'private'


def _identity(catalog, revision):
    row = Workspace(catalog).item(revision)
    return (catalog.workspace, 'part', row['part_id']) if row.get('part_id') else (catalog.workspace, 'file', row['id'])


def _path(catalog):
    path = (_profile() / 'inventory-refs.sqlite').resolve()
    if path.is_relative_to(catalog.vault.root.resolve()) or path == catalog.vault.database.resolve():
        raise ValueError('A private profile outside the PLM vault is required.')
    return path


def reference(catalog, revision):
    """Return this profile's stored item number, without contacting inventory."""
    identity = _identity(catalog, revision)
    path = _path(catalog)
    if not path.exists():
        return None
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as db:
        row = db.execute('SELECT item FROM reference WHERE workspace=? AND kind=? AND object_id=?',
                         identity).fetchone()
        return row[0] if row else None


def remember(catalog, revision, item):
    """Record only a private number. None removes it without changing public fields."""
    catalog.require_writer()
    identity = _identity(catalog, revision)
    if item is not None and (not isinstance(item, str) or not item.strip() or len(item) > 256):
        raise ValueError('Supply the full inventory item number.')
    path = _path(catalog)
    if item is None and not path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute('CREATE TABLE IF NOT EXISTS reference(workspace TEXT,kind TEXT,object_id TEXT,'
                   'item TEXT NOT NULL,PRIMARY KEY(workspace,kind,object_id))')
        if item is None:
            db.execute('DELETE FROM reference WHERE workspace=? AND kind=? AND object_id=?', identity)
        else:
            db.execute('INSERT OR REPLACE INTO reference VALUES(?,?,?,?)', (*identity, item.strip()))


def _pack_cost(line):
    if not line or (line['currency'] or '').upper() != 'USD':
        return None
    cents = line['unit_price_minor']
    if cents is None and line['line_amount_minor'] is not None:
        try:
            packs = Decimal(line['quantity_decimal'])
        except (TypeError, InvalidOperation):
            return None
        if not packs.is_finite() or not 1 <= packs <= 999999999 or packs != int(packs):
            return None
        cents, remainder = divmod(line['line_amount_minor'], int(packs))
        if remainder:
            return None
    return cents if isinstance(cents, int) and 0 <= cents <= 99999999999 else None


def snapshot(item, *, database=None):
    """Read only the explicitly selected item's product details and most recent purchase."""
    if database is None:
        database = Path(os.environ['LOCALAPPDATA']) / 'Personal Inventory' / 'inventory.sqlite'
    uri = Path(database).resolve().as_uri() + '?mode=ro'
    with closing(sqlite3.connect(uri, uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA query_only=ON')
        db.execute('BEGIN')
        row = db.execute("""
            SELECT i.product_id, d.pack_size, d.availability,
                   coalesce(nullif(trim(d.product_url),''),p.product_url,'') AS url
            FROM app_items i LEFT JOIN app_item_details d ON d.item_id=i.id
            LEFT JOIN products p ON p.id=i.product_id WHERE i.id=?
        """, (item,)).fetchone()
        if not row:
            raise ValueError('No exact match for the full Personal Inventory item number.')
        line = db.execute("""
            SELECT o.currency,l.quantity_decimal,l.unit_price_minor,l.line_amount_minor
            FROM order_lines l JOIN orders o ON o.id=l.order_id
            WHERE l.product_id=? AND l.status='purchased'
            ORDER BY o.ordered_at DESC,l.id LIMIT 1
        """, (row['product_id'],)).fetchone()
    url = row['url'].strip() if row['availability'] != 'Unavailable' else ''
    try:
        product_host(url)
    except ValueError:
        url = ''
    # Personal Inventory marks quantities taken from the product listing.
    label = (row['pack_size'] or '').strip().removesuffix(' (listing label)')
    size = re.fullmatch(r'(?:pack of\s+)?([0-9]{1,9})(?:[\s-]*(?:pcs?|pieces?|pack|ct|count|units?))?',
                        label, re.I)
    count = int(size[1]) if size else None
    return Purchase(url, _pack_cost(line), count or None)


def import_item(catalog, revision, item, *, database=None):
    """Explicit one-time copy. Never mix different inventory items or replace manual edits."""
    catalog.require_writer()
    identity = key(Workspace(catalog).item(revision))
    if reference(catalog, revision) not in (None, item):
        raise ValueError('This part already has a different inventory reference.')
    old = purchases(catalog).get(identity, Purchase())
    new = snapshot(item, database=database)
    if any(a not in (None, '') and b not in (None, '') and a != b for a, b in
           ((old.url, new.url), (old.cents, new.cents), (old.count, new.count))):
        raise ValueError('Check the existing purchasing fields before copying conflicting values.')
    result = Purchase(old.url or new.url, old.cents if old.cents is not None else new.cents,
                      old.count or new.count)
    remember(catalog, revision, item)
    save(catalog, identity, old, result)
    return result
