# SPDX-License-Identifier: LGPL-2.1-or-later
"""Copy only the catalog and settings needed to inspect the managed P-51."""

from pathlib import Path
import sqlite3
from xml.etree import ElementTree as ET


def seed_profile(source, profile, output, *, live=False):
    tree = ET.parse(source)
    workspace = tree.find(".//FCParamGroup[@Name='CroftPLM']")
    if workspace is None:
        raise ValueError("The selected profile has no Croft PLM configuration")
    vault = Path(workspace.findtext("FCText[@Name='Vault']", ""))
    database = Path(workspace.findtext("FCText[@Name='Database']", ""))
    if not vault.is_dir() or not database.is_file():
        raise FileNotFoundError("The configured Croft PLM vault or catalog is unavailable")
    target = database
    if not live:
        if database.with_name(database.name + "-wal").exists():
            raise RuntimeError("The live catalog has pending changes. A stable catalog copy is required.")
        target = output / "catalog.sqlite"
        with sqlite3.connect(database.as_uri() + "?mode=ro&immutable=1", uri=True) as catalog:
            with sqlite3.connect(target) as snapshot:
                catalog.backup(snapshot)
    root = ET.Element("FCParameters")
    parent = root
    for name in ("Root", "BaseApp", "Preferences", "Mod", "FreeCADPlus", "CroftPLM"):
        parent = ET.SubElement(parent, "FCParamGroup", Name=name)
    ET.SubElement(parent, "FCText", Name="Vault").text = str(vault)
    ET.SubElement(parent, "FCText", Name="Database").text = str(target)
    ET.SubElement(parent, "FCBool", Name="Enabled", Value="1")
    ET.SubElement(parent, "FCBool", Name="Startup", Value="1")
    ET.SubElement(parent, "FCBool", Name="Backup", Value="0")
    ET.ElementTree(root).write(profile / "user.cfg", encoding="utf-8", xml_declaration=True)
