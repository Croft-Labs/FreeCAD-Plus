# SPDX-License-Identifier: LGPL-2.1-or-later
"""Immutable managed FFF setups, outputs and verified local export."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import tempfile
import zipfile

from .engine import _id, _now
from .vault import digest, _publish
from .workspace import Workspace


def encoded(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def fingerprint(state):
    return sha256(encoded(state)).hexdigest()


def members(state):
    for i, obj in enumerate(state['objects']):
        for j, v in enumerate(obj['volumes']):
            yield i, j, v


def compare(a, b):
    """Named settings, scope and placements. Keep absent distinct from a blank value."""
    def flatten(x, path=''):
        if isinstance(x, dict):
            for k in sorted(x):
                yield from flatten(x[k], (path + ' / ' + k).strip(' /'))
        elif isinstance(x, list) and x and isinstance(x[0], dict):
            for i, v in enumerate(x, 1):
                yield from flatten(v, path + ' ' + str(i))
        else:
            yield path, str(x)
    old, new = dict(flatten(a)), dict(flatten(b))
    return [(k, old.get(k, '—'), new.get(k, '—')) for k in sorted(old.keys() | new.keys())]


def _manifest(db, setup, run, gcode):
    plate, config = db.execute('SELECT plate,config FROM plate_setup WHERE id=?', (setup,)).fetchone()
    build, processing = db.execute('SELECT build,processing FROM slice_run WHERE id=? AND setup=?',
                                   (run, setup)).fetchone()
    files = {'Original 3MF': plate, 'Resolved settings': config, 'Final G-code': gcode}
    for i, j, geom, src, orig, raw, cad in db.execute("""
            SELECT v.object_no,v.volume_no,v.geometry,v.source,s.original,f.sha256,r.sha256
            FROM plate_volume v LEFT JOIN plate_source s ON s.id=v.source
            LEFT JOIN managed_file f ON f.id=s.file_id LEFT JOIN revision r ON r.id=f.origin_id
            WHERE v.setup=? ORDER BY v.object_no,v.volume_no""", (setup,)):
        label = f'{i+1}.{j+1} '
        files[label+'Geometry'] = geom
        for name, value in [('Source', raw), ('Original', orig), ('CAD', cad)]:
            if value:
                files[label+name] = value
    return dict(protocol=1, setup=setup, run=run, build=build, processing=processing, files=files)


def _check_setup(db, vault, setup):
    cfg, key, plate = db.execute('SELECT config,fingerprint,plate FROM plate_setup WHERE id=?',
                                 (setup,)).fetchone()
    state = json.loads(vault.verify(cfg).read_bytes())
    if not state['objects'] or fingerprint(state) != key:
        raise ValueError('Invalid setup identity')
    volumes = [(i, j, v['source'], v['geometry']) for i, j, v in members(state)]
    instances = [(i, j, fingerprint(t)) for i, o in enumerate(state['objects'])
                 for j, t in enumerate(o['instances'])]
    for table, columns, expected in [('plate_volume', 'object_no,volume_no,source,geometry', volumes),
                                     ('plate_instance', 'object_no,instance_no,placement', instances)]:
        stored = db.execute(f'SELECT {columns} FROM {table} WHERE setup=? ORDER BY 1,2', (setup,))
        if not expected or list(map(tuple, stored)) != expected:
            raise ValueError('Incomplete setup relationships')
    with zipfile.ZipFile(vault.verify(plate)) as z:
        pins = json.loads(z.read('Metadata/CroftPLM.json'))
        if pins != {'protocol': 1, 'setup': setup, 'fingerprint': key} or '3D/3dmodel.model' not in z.namelist():
            raise ValueError('Incorrect plate identity')
    return state


def verify_history(db, vault):
    if db.execute("""SELECT 1 FROM plate_setup s JOIN project_state p ON p.seq=s.project_seq
        LEFT JOIN plate_setup base ON base.id=s.parent
        WHERE s.project_id<>p.project_id OR s.project_id<>base.project_id OR base.seq>=s.seq""").fetchone():
        raise ValueError('Wrong setup project or parent')
    for (setup,) in db.execute('SELECT id FROM plate_setup'):
        _check_setup(db, vault, setup)
    for setup, run, code, manifest in db.execute('SELECT setup,run,gcode,manifest FROM plate_output'):
        if encoded(_manifest(db, setup, run, code)) != vault.verify(manifest).read_bytes():
            raise ValueError('Incorrect output manifest')


class Library(Workspace):
    def one(self, table, key):
        if table not in ('plate_source','plate_setup','plate_output','slice_run'):
            raise ValueError('Unknown record type')
        row = self.db.execute(f'SELECT * FROM {table} WHERE id=?', (key,)).fetchone()
        if not row:
            raise ValueError('Missing record in this workspace')
        return dict(row)

    def put(self, path):
        code = digest(path)
        size = self.c.vault.put(path, code)
        self.db.execute('INSERT OR IGNORE INTO artifact VALUES (?,?)', (code, size))
        return code

    def source(self, file_id, metadata=None, *, original=None, member='', parent=None):
        f = self.item(file_id)
        if f['kind'] not in ('Mesh','STL','3MF'):
            raise ValueError('Select an exact mesh or original file')
        self.c.vault.verify(f['sha256'])
        if f['kind']=='Mesh':
            cad = self.c.revision(f['origin_id'])
            # The current CAD publisher tessellates the single complete definition.
            metadata = dict(scope='Whole definition', part=cad['part_id'], document=cad['document_uid'],
                            revision=cad['id'], cad_sha256=cad['sha256'], units='mm',
                            publisher=f['source'], mesh_sha256=f['sha256'])
        with self.write():
            raw = self.put(original) if original else None
            meta = encoded(metadata or {}).decode()
            args = (file_id, parent, raw, member, meta)
            prior = self.db.execute("""SELECT id FROM plate_source WHERE file_id=? AND parent IS ?
                 AND original IS ? AND member=? AND metadata=?""", args).fetchone()
            if prior:
                return prior[0]
            sid = _id()
            self.db.execute('INSERT INTO plate_source VALUES (?,?,?,?,?,?,?,?)',
                            (sid, *args, self.c.actor, _now()))
        return sid

    def setups_for(self, project):
        return [dict(r) for r in self.db.execute(
            'SELECT * FROM plate_setup WHERE project_id=? ORDER BY seq DESC', (project['id'],))]

    def outputs(self, setup):
        return [dict(r) for r in self.db.execute(
            'SELECT * FROM plate_output WHERE setup=? ORDER BY seq', (setup,))]

    def state(self, setup):
        result = _check_setup(self.db, self.c.vault, setup)
        for _, _, v in members(result):
            self.c.vault.verify(v['geometry'])
            if v['source']:
                source = self.one('plate_source', v['source'])
                file = self.item(source['file_id'])
                self.c.vault.verify(file['sha256'])
                if file['kind']=='Mesh':
                    cad = self.c.revision(file['origin_id'])
                    self.c.vault.verify(cad['sha256'])
                    metadata = json.loads(source['metadata'])
                    if (metadata.get('revision') != cad['id'] or metadata.get('part') != cad['part_id']
                            or metadata.get('document') != cad['document_uid']
                            or metadata.get('cad_sha256') != cad['sha256']
                            or metadata.get('mesh_sha256') != file['sha256']):
                        raise ValueError('CAD mesh publication does not match the source revision')
                if source['original']:
                    self.c.vault.verify(source['original'])
        return result

    def save(self, project, directory, state, note='', parent=None):
        directory = Path(directory)
        key = fingerprint(state)
        with self.write():
            self.require(project)
            if not any(o['instances'] and any(v['model'] for v in o['volumes']) for o in state['objects']):
                raise ValueError('No printable objects')
            if parent and self.one('plate_setup', parent)['project_id'] != project['id']:
                raise ValueError('The base setup belongs to another project')
            prior = self.setups_for(project)
            for row in prior:
                if row['fingerprint'] == key:
                    self.state(row['id'])
                    return row
            if not state['objects'] or any(not o['instances'] or not o['volumes'] for o in state['objects']):
                raise ValueError('Incomplete plate')
            uid = _id()
            with tempfile.TemporaryDirectory(dir=directory) as tmp:
                path = Path(tmp)/'managed.3mf'
                shutil.copyfile(directory/'plate.3mf', path)
                with zipfile.ZipFile(path, 'a') as z:
                    if 'Metadata/CroftPLM.json' in z.namelist():
                        raise ValueError('Expected a new native snapshot')
                    z.writestr('Metadata/CroftPLM.json', encoded(dict(protocol=1, setup=uid, fingerprint=key)))
                plate = self.put(path)
                config = Path(tmp)/'config.json'
                config.write_bytes(encoded(state))
                cfg = self.put(config)
            self.db.execute('INSERT INTO plate_setup VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                (uid, project['seq'], project['id'], len(prior)+1, parent, key, plate, cfg,
                 note.strip(), self.c.actor, _now()))
            for n, (i,j,v) in enumerate(members(state)):
                if v['model'] and not v['source']:
                    raise ValueError('Resolve every printable source before saving')
                geom = self.put(directory/f'{n}.stl')
                if geom != v['geometry']:
                    raise ValueError('Geometry changed before saving')
                self.db.execute('INSERT INTO plate_volume VALUES (?,?,?,?,?)', (uid,i,j,v['source'],geom))
            for i, obj in enumerate(state['objects']):
                for j, placement in enumerate(obj['instances']):
                    self.db.execute('INSERT INTO plate_instance VALUES (?,?,?,?)',
                                    (uid,i,j,fingerprint(placement)))
            self.state(uid)
        return self.one('plate_setup', uid)

    def begin(self, setup, build, processing, note=''):
        self.state(setup)
        run = _id()
        with self.write():
            self.db.execute('INSERT INTO slice_run VALUES (?,?,?,?,?,?,?)',
                            (run,setup,build,processing,note,self.c.actor,_now()))
        return run

    def fail(self, run, reason):
        with self.write():
            self.db.execute('INSERT INTO slice_failure VALUES (?,?,?)', (run, reason, _now()))

    def finish(self, run, path, estimate=''):
        if not Path(path).stat().st_size:
            raise ValueError('Empty slice output')
        setup = self.one('slice_run', run)['setup']
        with self.write():
            existing = self.db.execute('SELECT id FROM plate_output WHERE run=?', (run,)).fetchone()
            if existing:
                return self.one('plate_output', existing[0])
            code = self.put(path)
            with tempfile.TemporaryDirectory() as tmp:
                manifest = Path(tmp)/'manifest'
                manifest.write_bytes(encoded(_manifest(self.db, setup, run, code)))
                seal = self.put(manifest)
            key = _id()
            self.db.execute('INSERT INTO plate_output VALUES (?,?,?,?,?,?,?,?)',
                (key,run,setup,len(self.outputs(setup))+1,code,seal,estimate,_now()))
            self.verify_output(key)
        return self.one('plate_output', key)

    def verify_output(self, key):
        self.c.vault.bind(self.c.workspace)
        row = self.one('plate_output', key)
        manifest = _manifest(self.db, row['setup'], row['run'], row['gcode'])
        if self.c.vault.verify(row['manifest']).read_bytes() != encoded(manifest):
            raise ValueError('Archive manifest mismatch')
        self.state(row['setup'])
        files = {'Manifest': row['manifest'], **manifest['files']}
        for name, code in files.items():
            size, = self.db.execute('SELECT byte_count FROM artifact WHERE sha256=?', (code,)).fetchone()
            if self.c.vault.verify(code).stat().st_size != size:
                raise ValueError('Incorrect length for '+name)
        return files

    def exports(self, key):
        return [dict(r) for r in self.db.execute("""SELECT e.*,s.success,s.detail
            FROM output_export e LEFT JOIN export_result s ON s.request=e.id
            WHERE e.output=? ORDER BY e.rowid DESC""", (key,))]

    def export(self, key, destination):
        dst = Path(destination)
        if not dst.is_absolute() or dst.suffix.lower() not in ('.gcode','.bgcode'):
            raise ValueError('Choose an absolute G-code destination')
        if os.name=='nt' and (':' in dst.name or dst.is_reserved()):
            raise ValueError('Invalid destination name')
        if dst.resolve().is_relative_to(self.c.vault.root) or os.path.lexists(dst):
            raise ValueError('Choose a new file outside the vault')
        setup = self.one('plate_output',key)['setup']
        settings = self.state(setup)['settings']
        if (dst.suffix.lower()=='.bgcode') != (settings.get('binary_gcode')=='1'):
            raise ValueError('Use the original archived file type')
        request = _id()
        with self.write():
            self.db.execute('INSERT INTO output_export VALUES (?,?,?,?,?)',
                            (request,key,dst.name,self.c.actor,_now()))
        try:
            code = self.verify_output(key)['Final G-code']
            with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
                stage = Path(tmp)/'copy'
                with self.c.vault.blob(code).open('rb') as src, stage.open('xb') as out:
                    shutil.copyfileobj(src,out)
                    out.flush()
                    os.fsync(out.fileno())
                if digest(stage) != code:
                    raise ValueError('Copy failed verification')
                _publish(stage,dst)
        except Exception as exc:
            with self.write():
                self.db.execute('INSERT INTO export_result VALUES (?,?,?,?)',
                                (request,0,type(exc).__name__,_now()))
            raise
        with self.write():
            self.db.execute('INSERT INTO export_result VALUES (?,?,?,?)',(request,1,code,_now()))
        return code
