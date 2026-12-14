# Step 4 · PLM browser and managed files

The staged runtime and the development installation both passed
[78 checks](installed.txt) with isolated profiles and synthetic files.
Ordinary startup loaded neither the adapter nor the catalog. The
[Step 1 relocation fix](../portable-assembly-copy/README.md) preceded
this validation.

| Suite | Passed |
| --- | ---: |
| PLM browser, file operations and connected controls | 11 |
| SQLite engine | 18 |
| FreeCAD adapter | 6 |
| Part identity and sorting | 7 |
| Collections panel | 7 |
| Single-tab storage | 11 |
| Independent file operations and relocation | 18 |

The browser tests covered managed creation, automatic and manual numbering,
cancel, duplicate names with independent identities, refusal to duplicate
unsaved changes, saved-source preservation, assembly duplication after
closing the source, physical child pins, exact revision recents, project
and collection filtering, reviewed import and non-overwriting export.
They used local test folders. These checks do not verify a live Drive
connection, owner document migration or the remaining roadmap steps.

## Native captures

The [project browser](browser.png), [number search](search.png),
[Recent](recent.png), [bill of materials](bom.png) and [read-only
viewer](view.png) were captured in the staged FreeCAD process with the
same scripts as the installed app. A blank archive thumbnail falls back
to the instruction to open the geometry. The sample assembly contains
two locating pins. The project also includes a separate washer.

## Recovery

The existing development launcher and owner settings were preserved.
The four Python files have a [SHA-256 manifest](installation.json) and
private originals in `../rollback/pre-plm-browser-ec9755ddb2` relative
to the repository. With FreeCAD closed, verify installed hashes before
restoring originals. Preserve later edits and all working files, databases
and vaults. Rolling back Step 4 alone keeps the independent-file relocation
fix from `ec9755ddb27cab1c5beb97ae5b5c225d9e55f4ce`.

[Usage and storage](../../CROFT_PLM.md)
