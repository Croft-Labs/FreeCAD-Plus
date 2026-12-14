# SPDX-License-Identifier: LGPL-2.1-or-later
"""Run in both copies of the engine using disposable catalogs."""
import unittest
import sqlite3
import zipfile

import TestCroftPLM
from croft_plm import Catalog, restore_database
from croft_plm.workspace import Workspace


class TestWorkspace(unittest.TestCase):
    fixture = TestCroftPLM.TestCroftPLM
    setUp = fixture.setUp
    part = fixture.part
    assembly = fixture.assembly
    release = fixture.release
    save = fixture.save
    edit = fixture.edit
    downgrade = fixture.downgrade

    def test_shared_project(self):
        c = self.service
        wing, part = self.assembly()
        draft = c.check_in([wing, part], project="Wing")
        result = c.release(list(draft.values()), on="2025-12-01")
        root, pin = (result[draft[s.part_id]] for s in (wing, part))
        w = Workspace(c)
        project, = w.projects()
        self.assertIsNone(project['root_id'])
        w.pin("Wing", root, project)
        with Catalog(self.db, self.vault) as second:
            other = Workspace(second)
            p, = other.projects()
            self.assertEqual(2, other.structure(root)[root]['children'][pin])
            next_pin = self.release(self.save(self.edit(part, b"larger")))
            self.assertEqual('V02', other.item(pin)['latest'])
            self.assertNotIn(next_pin, other.structure(root))
            self.assertEqual([p], other.incoming(pin))
            other.record(pin, 2, 1, 1, "Second part warped", project=p)
            self.assertEqual(1, w.prints(pin)[0]['accepted'])
            self.assertFalse(w.prints(next_pin))
            with self.assertRaises(ValueError):
                w.record(next_pin, 1, 1, 1, "", project=p)
            with self.assertRaises(ValueError):
                w.record(pin, 1, 2, 1, "", project=p)
            w.pin("Wing", next_pin, p)
            with self.assertRaises(ValueError):
                other.pin("Wing", root, p)
            self.assertEqual(2, c.bom(root)[pin])
            self.assertEqual(next_pin, other.projects()[0]['root_id'])
            self.assertEqual(1, len(other.related(other.projects()[0])))
            with self.assertRaises(sqlite3.IntegrityError):
                c._db.execute("DELETE FROM project_state")

    def test_sources(self):
        w = Workspace(self.service)
        path = self.root / "wing.stl"
        path.write_bytes(b"sample")
        key = w.add_file(path, "source")
        self.assertEqual(key, w.add_file(path))
        w.pin("Imported", key)
        p, = w.projects()
        self.assertEqual([key], list(w.structure(key)))
        with self.assertRaises(ValueError):
            w.pin("imported", key)
        cad = self.save(self.part())
        w.link(p, cad)
        self.assertEqual(cad, w.related(p)[0]['id'])
        with self.assertRaises(ValueError):
            w.plate(cad)
        w.add_file(path, origin=cad, mesh=True)
        self.assertEqual(b"sample", w.plate(cad).read_bytes())
        setup = self.root / "test.3mf"
        with zipfile.ZipFile(setup, "w") as z:
            z.writestr("3D/test.model", "test")
        version = w.add_file(setup, origin=key)
        self.assertEqual(version, w.setups(key)[0]['id'])
        self.assertEqual(setup.read_bytes(), w.plate(version).read_bytes())
        with self.assertRaises(ValueError):
            w.record(cad, 0, 0, 0, "", setup=version)
        w.record(key, 0, 0, 0, "Lifted corner", setup=version, project=p)
        w.pin("Imported", key, p, archived=True)
        self.assertTrue(w.projects()[0]['archived'])
        copy = self.root / "restore.sqlite"
        restore_database(self.service.backup(), copy, self.vault)
        with Catalog(copy, self.vault) as restored:
            self.assertEqual(Workspace(restored).prints(key)[0]['outcome'], 'Failed')
        self.service.vault.blob(w.item(key)['sha256']).write_bytes(b"changed")
        with self.assertRaises(ValueError):
            w.plate(key)

    def test_v4(self):
        snap = self.part()
        key = self.service.check_in([snap], project="Existing")[snap.part_id]
        self.downgrade(4)
        with Catalog(self.db, self.vault) as upgraded:
            w = Workspace(upgraded)
            self.assertIsNone(w.projects()[0]['root_id'])
            self.assertEqual(w.item(key)['part_id'], snap.part_id)
            self.assertEqual(w.related(w.projects()[0])[0]['id'], key)
            self.assertEqual(upgraded._db.execute("PRAGMA user_version").fetchone()[0], 5)
