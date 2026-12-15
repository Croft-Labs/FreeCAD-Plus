# SPDX-License-Identifier: LGPL-2.1-or-later
"""Optional, part-level purchasing data. No CAD revision or stock changes."""
from dataclasses import dataclass, replace
from decimal import Decimal, ROUND_HALF_UP
import re
from urllib.parse import urlsplit

from croft_plm.workspace import Workspace


def product_host(url):
    """Accept web addresses only, without credentials or ambiguous host names."""
    if not url:
        return ''
    try:
        parts = urlsplit(url)
        host = parts.hostname or ''
        domain = host.encode('idna').decode('ascii')
        if (parts.scheme in ('https', 'http') and parts.username is None
                and parts.port != 0 and len(url) <= 2048
                and not re.search(r'[\s\\\x00-\x1f\x7f]', url) and '.' in domain
                and all(re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', s)
                        for s in domain.split('.'))):
            return domain.removeprefix('www.')
    except (ValueError, UnicodeError):
        pass
    raise ValueError('Enter a complete http or https product URL without sign-in information.')


def money(amount):
    if amount is None:
        return '—'
    # Retain sub-cent prices without rounding the underlying package cost.
    digits = max(4, 2 - amount.adjusted()) if amount else 2
    shown = format(amount.quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP), ',f')
    whole, fraction = shown.split('.')
    return '$' + whole + '.' + fraction.rstrip('0').ljust(2, '0')


@dataclass(frozen=True)
class Purchase:
    url: str = ''
    cents: int | None = None
    count: int | None = None

    def __post_init__(self):
        product_host(self.url)
        if self.cents is not None and (type(self.cents) is not int or not 0 <= self.cents <= 99999999999):
            raise ValueError('Enter a nonnegative pack cost in USD, up to $999,999,999.99.')
        if self.count is not None and (type(self.count) is not int or not 1 <= self.count <= 999999999):
            raise ValueError('Items per pack must be a whole number from 1 to 999,999,999.')

    @property
    def cost(self):
        return Decimal(self.cents) / 100 if self.cents is not None else None

    @property
    def each(self):
        return self.cost / self.count if self.count and self.cost is not None else None

    def cells(self):
        host = product_host(self.url)
        supplier = {'digikey.com': 'DigiKey', 'mouser.com': 'Mouser', 'amazon.com': 'Amazon',
                    'mcmaster.com': 'McMaster'}.get(host, host)
        return supplier or '—', money(self.cost), str(self.count or '—'), money(self.each)

    def edited(self, column, raw):
        text = raw.strip()
        if column == 0:
            return replace(self, url=text)
        if column == 1:
            if text and not re.fullmatch(r'\$?(?:(?:[0-9]{1,9}|[0-9]{1,3}(?:,[0-9]{3}){1,2})'
                                         r'(?:\.[0-9]{1,2})?|\.[0-9]{1,2})', text):
                raise ValueError('Enter the price of one pack in USD with up to two decimal places.')
            cents = int(Decimal(text.lstrip('$').replace(',', '')) * 100) if text else None
            return replace(self, cents=cents)
        if column == 2:
            if text and not re.fullmatch('[0-9]{1,9}', text):
                raise ValueError('Enter a positive whole number of items per pack.')
            return replace(self, count=int(text) if text else None)
        raise ValueError('Cost per item is calculated from pack cost and items per pack.')


def key(row):
    """Use immutable part identity across revisions, or a managed file's own identity."""
    return (row['part_id'], None) if row.get('part_id') else (None, row['id'])


# Created only on first explicit save. Older clients preserve optional tables
# in database backups and continue to validate the full version 6 schema.
_TABLE = """
CREATE TABLE IF NOT EXISTS plus_purchase (
    part_id TEXT UNIQUE REFERENCES part(id),
    file_id TEXT UNIQUE REFERENCES managed_file(id),
    url TEXT NOT NULL,
    cents INTEGER CHECK(cents BETWEEN 0 AND 99999999999),
    item_count INTEGER CHECK(item_count BETWEEN 1 AND 999999999),
    CHECK((part_id IS NULL) <> (file_id IS NULL))
) STRICT
"""


def purchases(catalog):
    db = catalog._db
    if not db.execute("SELECT 1 FROM sqlite_schema WHERE type='table' AND name='plus_purchase'").fetchone():
        return {}
    return {(pid, fid): Purchase(url, cents, count) for pid, fid, url, cents, count in db.execute(
        "SELECT part_id,file_id,url,cents,item_count FROM plus_purchase")}


def save(catalog, identity, previous, value):
    """A stale editor must not overwrite another change to the part."""
    if value == previous:
        return
    db = catalog._db
    with Workspace(catalog).write():
        db.execute(_TABLE)
        where = 'part_id IS ? AND file_id IS ?'
        old = db.execute('SELECT url,cents,item_count FROM plus_purchase WHERE ' + where, identity).fetchone()
        if (Purchase(*old) if old else Purchase()) != previous:
            raise ValueError('Purchasing details changed. Refresh the list and try again.')
        if old:
            db.execute('DELETE FROM plus_purchase WHERE ' + where, identity)
        if value != Purchase():
            db.execute('INSERT INTO plus_purchase(part_id,file_id,url,cents,item_count) VALUES (?,?,?,?,?)',
                       (*identity, value.url, value.cents, value.count))
