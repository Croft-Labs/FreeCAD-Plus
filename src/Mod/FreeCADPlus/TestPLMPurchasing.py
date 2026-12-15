# SPDX-License-Identifier: LGPL-2.1-or-later
"""Headless PLM checks. All input is synthetic and local to the test."""
from contextlib import closing
from dataclasses import replace
from decimal import Decimal
import sqlite3
import unittest
from unittest.mock import patch

from croft_plm import Catalog, restore_database
from croft_plm.workspace import Workspace
from freecad_plus import plm_inventory as private
from freecad_plus.plm_purchasing import Purchase, key, purchases, save
import TestCroftPLM as fixtures


class TestPurchasing(unittest.TestCase):
    part = fixtures.TestCroftPLM.part
    edit = fixtures.TestCroftPLM.edit
    save = fixtures.TestCroftPLM.save

    def setUp(self):
        fixtures.TestCroftPLM.setUp(self)
        self.profile = self.root / 'Profile'
        profile = patch.object(private, '_profile', return_value=self.profile)
        profile.start()
        self.addCleanup(profile.stop)
        self.pin = self.part()
        self.rid = self.save(self.pin)
        self.identity = key(self.service.revision(self.rid))
        self.item = 'PRIVATE-inventory-number-7841'
        self.source = self.root / 'inventory.sqlite'

    def inventory(self, size='100 pcs', url='https://www.digikey.com/example', availability='Available'):
        with closing(sqlite3.connect(self.source)) as db, db:
            db.executescript("""
                CREATE TABLE app_items(id TEXT,product_id TEXT);
                CREATE TABLE app_item_details(item_id TEXT,product_url TEXT,pack_size TEXT,availability TEXT);
                CREATE TABLE products(id TEXT,product_url TEXT);
                CREATE TABLE order_lines(id TEXT,product_id TEXT,order_id TEXT,status TEXT,
                    unit_price_minor INTEGER,line_amount_minor INTEGER,quantity_decimal TEXT);
                CREATE TABLE orders(id TEXT,currency TEXT,ordered_at TEXT);
                INSERT INTO orders VALUES('a','USD','2026-11-10'),('b','USD','2026-11-11');
                INSERT INTO order_lines VALUES('1','P','a','purchased',849,1698,'2'),
                                              ('2','P','b','cancelled',300,300,'1');
                INSERT INTO products VALUES('P','https://example.org/fallback');
            """)
            db.execute('INSERT INTO app_items VALUES (?,?)', (self.item, 'P'))
            db.execute('INSERT INTO app_item_details VALUES (?,?,?,?)', (self.item, url, size, availability))

    def test_exact_cost_partial_values_and_tiny_prices(self):
        p = Purchase().edited(1, '$8.49').edited(2, '100')
        self.assertEqual(p.each, Decimal('0.0849'))
        self.assertEqual(p.cells(), ('—', '$8.49', '100', '$0.0849'))
        self.assertEqual(p.edited(1, '.25').cents, 25)
        self.assertEqual(p.edited(1, '1,000.01').cells()[1], '$1,000.01')
        self.assertEqual(p.edited(1, '0').cells()[-1], '$0.00')
        self.assertEqual(p.edited(2, '').cells()[-1], '—')
        self.assertEqual(p.edited(1, '').cells()[-1], '—')
        self.assertEqual(Purchase(cents=1, count=10000).cells()[-1], '$0.000001')
        self.assertEqual(Purchase(cents=100, count=3).cells()[-1], '$0.3333')

    def test_invalid_input_cannot_change_prices(self):
        for col, bad in ((1, '-5'), (1, '1e20'), (1, '1000,0'), (1, '99.123'), (1, 'NaN'),
                         (1, '$'), (2, '0'), (2, '1.5'), (2, '-1'), (2, '1234567890'), (3, '2')):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                Purchase().edited(col, bad)
        for url in ('file:///file', 'javascript:alert(1)', 'http://', 'http://user:pwd@example.com',
                    'http://a.b:123456', 'https://example.org/a b', 'https://a.b\\x'):
            with self.subTest(url=url), self.assertRaises(ValueError):
                Purchase(url)

    def test_no_implicit_writes_stale_editor_and_clear(self):
        c = self.service
        self.assertFalse(purchases(c))
        self.assertIsNone(private.reference(c, self.rid))
        self.assertFalse(self.profile.exists())
        self.assertFalse(c._db.execute("SELECT name FROM sqlite_schema WHERE name='plus_purchase'").fetchall())
        original = Purchase(count=10)
        save(c, self.identity, Purchase(), original)
        with self.assertRaisesRegex(ValueError, 'changed'):
            save(c, self.identity, Purchase(), Purchase(count=11))
        self.assertEqual(purchases(c)[self.identity], original)
        save(c, self.identity, original, Purchase())
        self.assertFalse(purchases(c))

    def test_renumber_and_new_identity(self):
        private.remember(self.service, self.rid, self.item)
        save(self.service, self.identity, Purchase(), Purchase(count=5))
        new = self.save(replace(self.edit(self.pin, b'new'), number='NEW-01', name='New pin'))
        self.assertEqual(private.reference(self.service, new), self.item)
        self.assertEqual(purchases(self.service)[key(self.service.revision(new))].count, 5)
        other = self.save(self.part('PIN-02'))
        self.assertIsNone(private.reference(self.service, other))
        self.assertNotIn(key(self.service.revision(other)), purchases(self.service))
        private.remember(self.service, self.rid, None)
        self.assertIsNone(private.reference(self.service, new))
        self.assertEqual(purchases(self.service)[self.identity].count, 5)

    def test_managed_file_has_independent_values(self):
        f = self.root / 'model.stl'
        f.write_bytes(b'original')
        ident = Workspace(self.service).add_file(f)
        identity = key(Workspace(self.service).item(ident))
        save(self.service, identity, Purchase(), Purchase(count=20))
        private.remember(self.service, ident, self.item)
        self.assertEqual(private.reference(self.service, ident), self.item)
        self.assertIsNone(private.reference(self.service, self.rid))
        self.assertEqual(purchases(self.service), {identity: Purchase(count=20)})

    def test_backup_recovery_and_private_boundary(self):
        self.inventory()
        before = self.source.read_bytes()
        value = private.import_item(self.service, self.rid, self.item, database=self.source)
        self.assertEqual(before, self.source.read_bytes())
        self.assertEqual(value.cells(), ('DigiKey', '$8.49', '100', '$0.0849'))
        self.source.unlink()
        self.assertEqual(private.reference(self.service, self.rid), self.item)
        with patch.object(private, '_profile', return_value=self.root / 'DifferentUser'):
            self.assertIsNone(private.reference(self.service, self.rid))
        backup = self.service.backup()
        for f in (backup, self.db, self.pin.path):
            self.assertNotIn(self.item.encode(), f.read_bytes())
        restored = self.root / 'restored.sqlite'
        restore_database(backup, restored, self.vault)
        with Catalog(restored, self.vault) as other:
            other.verify()
            self.assertEqual(purchases(other)[self.identity], value)
            self.assertTrue(other.read_only)
            with self.assertRaisesRegex(ValueError, 'Read-only'):
                save(other, self.identity, value, Purchase())
            with self.assertRaisesRegex(ValueError, 'Read-only'):
                private.remember(other, self.rid, None)

    def test_snapshot_missing_malformed_and_unavailable(self):
        self.inventory('box of assorted parts', 'file:///private')
        with self.assertRaisesRegex(ValueError, 'exact match'):
            private.import_item(self.service, self.rid, self.item[:8], database=self.source)
        self.assertFalse(self.profile.exists())
        value = private.snapshot(self.item, database=self.source)
        self.assertEqual(value, Purchase(cents=849))
        with closing(sqlite3.connect(self.source)) as db, db:
            db.execute("UPDATE app_item_details SET pack_size='Pack of 20',availability='Unavailable',product_url=''")
            db.execute("UPDATE order_lines SET unit_price_minor=NULL WHERE id='1'")
        self.assertEqual(private.snapshot(self.item, database=self.source), Purchase(cents=849, count=20))
        with closing(sqlite3.connect(self.source)) as db, db:
            db.execute("UPDATE orders SET currency='EUR'")
            db.execute("UPDATE app_item_details SET availability='Available'")
        self.assertEqual(private.snapshot(self.item, database=self.source), Purchase('https://example.org/fallback', count=20))

    def test_listing_label_uses_pieces_not_quantity_purchased(self):
        self.inventory('50 pieces (listing label)')
        value = private.snapshot(self.item, database=self.source)
        self.assertEqual(value.count, 50)
        self.assertEqual(value.each, Decimal('0.1698'))
        for ambiguous in ('3 spool(s) (listing label)', '2 x 10 pieces (listing label)',
                          '50 pieces (estimate)', '0 pieces (listing label)'):
            with closing(sqlite3.connect(self.source)) as db, db:
                db.execute("UPDATE app_item_details SET pack_size=?", (ambiguous,))
            self.assertIsNone(private.snapshot(self.item, database=self.source).count)

    def test_snapshot_never_overwrites_manual_values(self):
        self.inventory()
        save(self.service, self.identity, Purchase(), Purchase(count=23))
        with self.assertRaisesRegex(ValueError, 'conflicting'):
            private.import_item(self.service, self.rid, self.item, database=self.source)
        self.assertIsNone(private.reference(self.service, self.rid))
        self.assertEqual(purchases(self.service), {self.identity: Purchase(count=23)})
        private.remember(self.service, self.rid, 'previous')
        with self.assertRaisesRegex(ValueError, 'different inventory'):
            private.import_item(self.service, self.rid, self.item, database=self.source)
        self.assertEqual(private.reference(self.service, self.rid), 'previous')
