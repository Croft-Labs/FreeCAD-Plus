# SPDX-License-Identifier: LGPL-2.1-or-later
"""Versioned, append-only Croft PLM catalog. No CAD runtime dependencies."""

VERSION = 4
APPLICATION_ID = 0x43504C4D  # CPLM

PROJECTS = """
CREATE TABLE project (
    id TEXT PRIMARY KEY,
    workspace_id TEXT NOT NULL REFERENCES workspace,
    name TEXT NOT NULL CHECK(length(trim(name))>0),
    name_key TEXT NOT NULL,
    UNIQUE(workspace_id,name_key)
) STRICT;
CREATE TABLE project_part (
    project_id TEXT NOT NULL REFERENCES project,
    part_id TEXT NOT NULL REFERENCES part,
    assigned_in TEXT NOT NULL REFERENCES change_set,
    PRIMARY KEY(project_id,part_id)
) STRICT;
CREATE INDEX part_projects ON project_part(part_id);
"""
for _table in ("project", "project_part"):
    for _action in ("UPDATE", "DELETE"):
        PROJECTS += f"""
CREATE TRIGGER immutable_{_table}_{_action} BEFORE {_action} ON {_table}
BEGIN SELECT RAISE(ABORT,'Immutable PLM record'); END;
"""

SCHEMA = """
CREATE TABLE workspace (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL
) STRICT;
CREATE UNIQUE INDEX one_workspace ON workspace((1));

CREATE TABLE actor (
    id TEXT PRIMARY KEY,
    display_name TEXT NOT NULL CHECK(length(trim(display_name)) > 0)
) STRICT;
CREATE TABLE membership (
    workspace_id TEXT NOT NULL REFERENCES workspace,
    actor_id TEXT NOT NULL REFERENCES actor,
    role TEXT NOT NULL CHECK(role IN ('owner','editor','reader')),
    PRIMARY KEY(workspace_id,actor_id)
) STRICT;

CREATE TABLE change_set (
    id TEXT PRIMARY KEY,
    workspace_id TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    operation TEXT NOT NULL CHECK(operation IN ('check_in','release','obsolete','abandon')),
    recorded_at TEXT NOT NULL,
    note TEXT NOT NULL,
    FOREIGN KEY(workspace_id,actor_id) REFERENCES membership
) STRICT;
CREATE INDEX changes_by_actor ON change_set(workspace_id,actor_id,recorded_at);

CREATE TABLE part (
    id TEXT PRIMARY KEY,
    auto_number TEXT NOT NULL UNIQUE CHECK(length(auto_number)>0 AND auto_number NOT GLOB '*[^0-9]*'),
    created_in TEXT NOT NULL REFERENCES change_set
) STRICT;
CREATE TABLE number_reservation (
    number_key TEXT PRIMARY KEY,
    part_id TEXT NOT NULL REFERENCES part,
    reserved_in TEXT NOT NULL REFERENCES change_set,
    UNIQUE(number_key,part_id)
) STRICT;
CREATE INDEX numbers_by_part ON number_reservation(part_id);

CREATE TABLE artifact (
    sha256 TEXT PRIMARY KEY CHECK(length(sha256)=64 AND sha256 NOT GLOB '*[^a-f0-9]*'),
    byte_count INTEGER NOT NULL CHECK(byte_count>0)
) STRICT;

CREATE TABLE revision (
    id TEXT PRIMARY KEY,
    part_id TEXT NOT NULL REFERENCES part,
    ordinal INTEGER NOT NULL CHECK(ordinal>0),
    version INTEGER NOT NULL CHECK(version>=0),
    draft INTEGER NOT NULL CHECK(draft>=0),
    base_id TEXT,
    change_id TEXT NOT NULL REFERENCES change_set,
    note TEXT NOT NULL,
    number_key TEXT NOT NULL,
    part_number TEXT NOT NULL CHECK(length(trim(part_number))>0),
    part_name TEXT NOT NULL CHECK(length(trim(part_name))>0),
    document_uid TEXT NOT NULL,
    filename TEXT NOT NULL,
    sha256 TEXT NOT NULL REFERENCES artifact,
    effective_from TEXT,
    CHECK((draft>0 AND effective_from IS NULL) OR
          (draft=0 AND version>0 AND base_id IS NOT NULL AND effective_from IS NOT NULL)),
    CHECK(base_id IS NULL OR base_id<>id),
    UNIQUE(id,part_id),
    UNIQUE(part_id,ordinal),
    UNIQUE(part_id,version,draft),
    UNIQUE(change_id,part_id),
    FOREIGN KEY(number_key,part_id) REFERENCES number_reservation(number_key,part_id),
    FOREIGN KEY(base_id,part_id) REFERENCES revision(id,part_id)
) STRICT;
CREATE INDEX revision_base ON revision(base_id);
CREATE INDEX revision_file ON revision(sha256);
CREATE UNIQUE INDEX one_promotion ON revision(base_id) WHERE draft=0;
CREATE INDEX release_start ON revision(part_id,effective_from) WHERE draft=0;

CREATE TABLE occurrence (
    parent_id TEXT NOT NULL REFERENCES revision,
    placement_id TEXT NOT NULL,
    child_id TEXT NOT NULL REFERENCES revision,
    locator TEXT NOT NULL,
    PRIMARY KEY(parent_id,placement_id),
    CHECK(parent_id<>child_id)
) STRICT;
CREATE INDEX where_used ON occurrence(child_id,parent_id);

-- A publication closes the list of placements, even for a leaf.
CREATE TABLE publication (
    revision_id TEXT PRIMARY KEY REFERENCES revision
) STRICT;
CREATE TABLE disposition (
    revision_id TEXT PRIMARY KEY REFERENCES publication,
    change_id TEXT NOT NULL REFERENCES change_set,
    kind TEXT NOT NULL CHECK(kind IN ('abandoned','obsolete')),
    effective_on TEXT NOT NULL,
    note TEXT NOT NULL
) STRICT;
CREATE INDEX disposition_change ON disposition(change_id);

CREATE TRIGGER check_occurrence BEFORE INSERT ON occurrence
WHEN EXISTS(SELECT 1 FROM publication WHERE revision_id=NEW.parent_id)
  OR NOT EXISTS(SELECT 1 FROM publication WHERE revision_id=NEW.child_id)
  OR (SELECT part_id FROM revision WHERE id=NEW.parent_id)
      = (SELECT part_id FROM revision WHERE id=NEW.child_id)
  OR ((SELECT draft FROM revision WHERE id=NEW.parent_id)=0 AND
      (SELECT draft FROM revision WHERE id=NEW.child_id)<>0)
BEGIN SELECT RAISE(ABORT,'Invalid or sealed occurrence'); END;

CREATE TRIGGER check_release BEFORE INSERT ON revision
WHEN NEW.draft=0 AND NOT EXISTS(
    SELECT 1 FROM revision r JOIN publication p ON p.revision_id=r.id
    WHERE r.id=NEW.base_id AND r.part_id=NEW.part_id AND r.draft>0
      AND r.sha256=NEW.sha256 AND r.version+1=NEW.version
      AND r.part_name=NEW.part_name AND r.part_number=NEW.part_number
      AND r.document_uid=NEW.document_uid AND r.filename=NEW.filename
      AND NOT EXISTS(SELECT 1 FROM disposition WHERE revision_id=r.id))
BEGIN SELECT RAISE(ABORT,'Release must preserve a checked-in draft'); END;

CREATE TRIGGER check_disposition BEFORE INSERT ON disposition
WHEN NOT EXISTS(SELECT 1 FROM revision r WHERE r.id=NEW.revision_id AND
    ((r.draft>0 AND NEW.kind='abandoned') OR
     (r.draft=0 AND NEW.kind='obsolete' AND NEW.effective_on>=r.effective_from)))
BEGIN SELECT RAISE(ABORT,'Invalid lifecycle transition'); END;

CREATE VIEW history AS
SELECT r.*, p.auto_number, c.actor_id, c.recorded_at, c.note AS change_note,
       d.kind AS disposition, d.effective_on AS ended_on
FROM revision r JOIN publication s ON s.revision_id=r.id
JOIN part p ON p.id=r.part_id JOIN change_set c ON c.id=r.change_id
LEFT JOIN disposition d ON d.revision_id=r.id;
"""

# Also enable recursive_triggers on every connection so REPLACE cannot erase history.
for _table in ("workspace", "actor", "membership", "change_set", "part", "number_reservation",
               "artifact", "revision", "occurrence", "publication", "disposition"):
    for _action in ("UPDATE", "DELETE"):
        SCHEMA += f"""
CREATE TRIGGER immutable_{_table}_{_action} BEFORE {_action} ON {_table}
BEGIN SELECT RAISE(ABORT,'Immutable PLM record'); END;
"""

# Keep historical UUIDs intact and give change sets stable display numbers.
WORKFLOW = """
CREATE TABLE change_detail (
    sequence INTEGER PRIMARY KEY,
    change_id TEXT NOT NULL UNIQUE REFERENCES change_set,
    title TEXT NOT NULL,
    reason TEXT NOT NULL
) STRICT;
INSERT INTO change_detail(change_id,title,reason)
SELECT id,note,'' FROM change_set ORDER BY rowid;

CREATE TABLE checkout (
    id TEXT PRIMARY KEY,
    workspace_id TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    part_id TEXT NOT NULL REFERENCES part,
    revision_id TEXT NOT NULL,
    expected_id TEXT NOT NULL,
    working_path TEXT NOT NULL CHECK(length(working_path)>0),
    opened_at TEXT NOT NULL,
    FOREIGN KEY(workspace_id,actor_id) REFERENCES membership,
    FOREIGN KEY(revision_id,part_id) REFERENCES revision(id,part_id),
    FOREIGN KEY(expected_id,part_id) REFERENCES revision(id,part_id)
) STRICT;
CREATE INDEX checkout_part ON checkout(part_id);
CREATE TABLE checkout_end (
    checkout_id TEXT PRIMARY KEY REFERENCES checkout,
    closed_at TEXT NOT NULL,
    outcome TEXT NOT NULL CHECK(outcome IN ('checked_in','abandoned')),
    change_id TEXT REFERENCES change_set,
    CHECK((outcome='checked_in')=(change_id IS NOT NULL))
) STRICT;
CREATE VIEW active_checkout AS
SELECT w.* FROM checkout w
WHERE NOT EXISTS(SELECT 1 FROM checkout_end e WHERE e.checkout_id=w.id);
CREATE TRIGGER one_active_checkout BEFORE INSERT ON checkout
WHEN EXISTS(SELECT 1 FROM active_checkout WHERE part_id=NEW.part_id OR working_path=NEW.working_path)
BEGIN SELECT RAISE(ABORT,'Component or file already checked out'); END;
"""
for _table in ("change_detail", "checkout", "checkout_end"):
    for _action in ("UPDATE", "DELETE"):
        WORKFLOW += f"""
CREATE TRIGGER immutable_{_table}_{_action} BEFORE {_action} ON {_table}
BEGIN SELECT RAISE(ABORT,'Immutable PLM record'); END;
"""

# A release may be retired before an already recorded end date. Preserve
# the original disposition and every shortening, including its author.
EFFECTIVITY = """
CREATE TABLE earlier_end (
    revision_id TEXT NOT NULL REFERENCES disposition(revision_id),
    change_id TEXT NOT NULL REFERENCES change_set,
    effective_on TEXT NOT NULL CHECK(date(effective_on) IS NOT NULL AND date(effective_on)=effective_on),
    note TEXT NOT NULL,
    PRIMARY KEY(revision_id,change_id)
) STRICT;
CREATE INDEX earlier_end_date ON earlier_end(revision_id,effective_on);
CREATE INDEX earlier_end_change ON earlier_end(change_id);
CREATE TRIGGER validate_earlier_end BEFORE INSERT ON earlier_end
WHEN NOT EXISTS(
    SELECT 1 FROM revision r JOIN disposition d ON d.revision_id=r.id
    JOIN change_set c ON c.id=NEW.change_id
    WHERE r.id=NEW.revision_id AND r.draft=0 AND d.kind='obsolete'
        AND c.operation IN ('release','obsolete')
        AND NEW.effective_on>=r.effective_from AND NEW.effective_on<d.effective_on)
    OR EXISTS(SELECT 1 FROM earlier_end e WHERE e.revision_id=NEW.revision_id
              AND e.effective_on<=NEW.effective_on)
BEGIN SELECT RAISE(ABORT,'Invalid earlier release end'); END;
CREATE TRIGGER immutable_earlier_end_update BEFORE UPDATE ON earlier_end
BEGIN SELECT RAISE(ABORT,'Immutable PLM record'); END;
CREATE TRIGGER immutable_earlier_end_delete BEFORE DELETE ON earlier_end
BEGIN SELECT RAISE(ABORT,'Immutable PLM record'); END;

DROP VIEW history;
CREATE VIEW history AS
SELECT r.*, p.auto_number, c.actor_id, c.recorded_at, c.note AS change_note,
       d.kind AS disposition, d.effective_on AS original_end,
       COALESCE((SELECT min(e.effective_on) FROM earlier_end e WHERE e.revision_id=r.id),
                d.effective_on) AS ended_on
FROM revision r JOIN publication s ON s.revision_id=r.id
JOIN part p ON p.id=r.part_id JOIN change_set c ON c.id=r.change_id
LEFT JOIN disposition d ON d.revision_id=r.id;
"""
