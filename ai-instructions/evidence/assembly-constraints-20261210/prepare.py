"""Copy a native model and its relative linked documents into an isolated fixture."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import xml.etree.ElementTree as ET
import zipfile

source = Path(sys.argv[1]).resolve()
destination = Path(sys.argv[2]).resolve()
destination.mkdir(parents=True, exist_ok=True)
pending, seen = [source], {}
while pending:
    path = pending.pop()
    if path in seen:
        continue
    relative = path.relative_to(source.parent)
    seen[path] = hashlib.sha256(path.read_bytes()).hexdigest()
    copy = destination / relative
    copy.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, copy)
    with zipfile.ZipFile(path) as archive:
        root = ET.fromstring(archive.read('Document.xml'))
    for link in root.iter('XLink'):
        if link.get('file'):
            pending.append((path.parent / link.get('file')).resolve())
(destination.parent / 'private-original-hashes.json').write_text(
    json.dumps({str(path): digest for path, digest in seen.items()}, indent=2))
print(json.dumps({'copied_documents': len(seen), 'fixture': str(destination / source.name)}))
