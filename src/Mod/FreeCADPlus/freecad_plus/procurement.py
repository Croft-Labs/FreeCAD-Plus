# SPDX-License-Identifier: LGPL-2.1-or-later
"""Per-design procurement and physical quantities. The revision graph remains intact."""
from collections import Counter
from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation
import json
import re

from croft_plm.workspace import Workspace
from . import plm_purchasing

TYPES = ('Unspecified', 'Purchased', 'Manufactured', 'Modified Purchased')
MODIFIED = TYPES[3]


def valid_number(text):
    if not re.fullmatch(r'[A-Za-z0-9_-]+', text):
        raise ValueError('Use letters, digits, hyphens and underscores only. PLM reserves parentheses.')
    return text


def amount(text):
    if not str(text).strip():
        return None
    try:
        value = Decimal(str(text))
        if value.is_finite() and 0<=value<=999999999 and value==value.quantize(Decimal('.01')):
            return int(value*100)
    except (ValueError,InvalidOperation):
        pass
    raise ValueError('Enter a nonnegative cost in USD with at most two decimal places.')


@dataclass(frozen=True)
class Record:
    kind: str = TYPES[0]
    source: str = ''
    occurrence: str = ''
    manufacturer: str = ''
    dimensions: str = ''
    process: str = ''
    material: int | None = None
    labor: int | None = None

    def number(self, catalog, design):
        valid_number(design)
        if self.kind != MODIFIED:
            return design
        if not self.source:
            raise ValueError('Browse for a purchased source part.')
        src = catalog.revision(self.source)
        if src['disposition']=='abandoned' or catalog.status(self.source) in ('obsolete','abandoned'):
            raise ValueError('Choose an available source revision.')
        if read(catalog).get(src['part_id'],Record()).kind not in TYPES[:2]:
            raise ValueError('Choose a purchased or unclassified source.')
        return design+'('+valid_number(src['part_number'])+')'

    def costs(self,catalog,purchases,part):
        source = catalog.revision(self.source)['part_id'] if self.source else part
        purchase = purchases.get((source,None),plm_purchasing.Purchase())
        material = Decimal(self.material)/100 if self.material is not None else purchase.each
        labor = Decimal(self.labor)/100 if self.labor is not None else None
        total = material + (labor or 0) if material is not None else None
        return purchase,material,labor,total


def read(catalog):
    db=catalog._db
    if not db.execute("SELECT 1 FROM sqlite_schema WHERE type='table' AND name='plus_procurement'").fetchone():
        return {}
    return {pid:Record(**json.loads(body)) for pid,body in db.execute('SELECT part_id,body FROM plus_procurement')}


def save(catalog,part,record,previous=Record()):
    if record.kind not in TYPES or (record.kind==MODIFIED)!=bool(record.source and record.occurrence):
        raise ValueError('Create a modified part from New Part to attach its source.')
    if record.kind!=MODIFIED and (record.source or record.occurrence):
        raise ValueError('Cannot discard a source dependency.')
    if any(k is not None and (type(k)!=int or k<0) for k in (record.material,record.labor)):
        raise ValueError('Invalid procurement cost.')
    if record==previous:return
    with Workspace(catalog).write():
        db=catalog._db
        db.execute("CREATE TABLE IF NOT EXISTS plus_procurement(part_id TEXT PRIMARY KEY,body TEXT NOT NULL)")
        records=read(catalog)
        if records.get(part,Record())!=previous:
            raise ValueError('Procurement changed. Refresh before editing.')
        if record.source:
            record.number(catalog,'Check')
            if catalog.revision(record.source)['part_id']==part:
                raise ValueError('A part cannot be its own source.')
        if record.kind not in TYPES[:2] and any(v.source and catalog.revision(v.source)['part_id']==part for v in records.values()):
            raise ValueError('Other parts require this purchased source.')
        db.execute("INSERT OR REPLACE INTO plus_procurement VALUES (?,?)",(part,json.dumps(asdict(record))))


def physical_description(catalog,row):
    # Read the saved snapshot by its immutable artifact hash. Never infer
    # historical weights from an open draft or the current material library.
    from xml.etree import ElementTree as ET
    from zipfile import ZipFile, BadZipFile
    try:
        with ZipFile(catalog.vault.blob(row['sha256'])) as archive:
            if archive.getinfo('Document.xml').file_size>64000000:return ''
            tree=ET.fromstring(archive.read('Document.xml'))
        for obj in tree.findall('./ObjectData/Object'):
            def field(key):
                value=obj.find(f"./Properties/Property[@name='{key}']/String")
                return value.get('value') if value is not None else ''
            if field('PlusPartId')!=row['part_id'] or not field('PlusPhysicalSummary'):continue
            values=json.loads(field('PlusPhysicalSummary'))
            lines=[', '.join(values['materials']),f"{values['volume']:,.2f} mm³"]
            if values['grams'] is not None:
                lines.append(f"{values['grams']:,.3f} g"+(' measured' if values['measured'] else ''))
            if values['cg'] is not None:lines.append('CG (mm) '+', '.join(f'{v:.3f}' for v in values['cg']))
            return ' · '.join(s for s in lines if s)
    except (BadZipFile,KeyError,TypeError,ValueError,OSError,ET.ParseError):
        return 'Physical properties unavailable'
    return ''


def component_type(catalog,key,records):
    rec=records.get(catalog.revision(key)['part_id'],Record())
    return 'Assembly' if any(occ!=rec.occurrence for occ in catalog.placements(key)) else 'Part'


def physical(catalog,root,records):
    """Exclude only the designated occurrence. Count other uses of that same revision."""
    graph=catalog.dependency_graph(root)
    qty=Counter({root:1})
    direct=Counter()
    via={}
    for key in reversed(graph):
        if not qty[key]:continue
        rec=records.get(catalog.revision(key)['part_id'],Record())
        for occ,(_,child) in catalog.placements(key).items():
            if rec.source and occ==rec.occurrence:continue
            qty[child]+=qty[key]
            if key==root:direct[child]+=1
            else:via.setdefault(child,Counter())[key]+=qty[key]
    del qty[root]
    return {rid:dict(revision=catalog.revision(rid),quantity=q,direct=direct[rid],via=via.get(rid,{})) for rid,q in qty.items()}


def project_bom(catalog, root, records):
    """Roll up pinned revisions by sourcing boundary and immediate parent."""
    quantities = Counter({root: 1})
    parents = {}
    for key in reversed(catalog.dependency_graph(root)):
        count = quantities[key]
        if not count:
            continue
        record = records.get(catalog.revision(key)["part_id"], Record())
        if record.kind == "Purchased":
            continue
        for occurrence, (_, child) in catalog.placements(key).items():
            if record.source and occurrence == record.occurrence:
                continue
            quantities[child] += count
            parents.setdefault(child, Counter())[key] += count
    if records.get(catalog.revision(root)["part_id"], Record()).kind != "Purchased":
        del quantities[root]
    return {key: (count, parents.get(key, {})) for key, count in quantities.items() if count}


def source_pin(catalog,rec,revision):
    # Releasing a draft creates a new ID for the same immutable artifact.
    if revision==rec.source:return True
    row=catalog.revision(revision)
    return (row['base_id']==rec.source and row['draft']==0 and
            row['sha256']==catalog.revision(rec.source)['sha256'])


def work_lists(catalog,root,records):
    result={name:Counter() for name in ('Shopping','Manufacturing','Modification','Unspecified')}
    counts={root:1}
    # Buying a complete assembly does not require its internal components again.
    for rid in reversed(catalog.dependency_graph(root)):
        q=counts.get(rid,0)
        if not q:continue
        row=catalog.revision(rid)
        rec=records.get(row['part_id'],Record())
        if rec.kind==TYPES[1]:
            result['Shopping'][rid]+=q
            continue
        if rec.kind==MODIFIED:
            pin=catalog.placements(rid).get(rec.occurrence,('',rec.source))[1]
            result['Shopping'][pin]+=q
            result['Modification'][rid]+=q
        else:
            result['Manufacturing' if rec.kind==TYPES[2] else 'Unspecified'][rid]+=q
        for occ,(_,child) in catalog.placements(rid).items():
            if occ!=rec.occurrence:
                counts[child]=counts.get(child,0)+q
    return result
