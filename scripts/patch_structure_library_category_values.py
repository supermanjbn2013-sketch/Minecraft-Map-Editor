#!/usr/bin/env python3
"""Align structure-library category choices with the categories accepted by StructureLibrary."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
path = ROOT / "scripts/patch_local_structure_library_ui.py"
source = path.read_text(encoding="utf-8")
replacements = {
    'value: "modern_mansion"': 'value: "modern"',
    'value: "modern_city"': 'value: "city"',
    'value: "big_house"': 'value: "house"',
    'value: "terrain"': 'value: "other"',
    'value: "skyscraper"': 'value: "tower"',
    'value: "underground_city"': 'value: "city"',
    'value: "tree_house"': 'value: "house"',
    'value: "medieval_village"': 'value: "medieval"',
    'value: "fortress"': 'value: "castle"',
}
for old, new in replacements.items():
    source = source.replace(old, new)
path.write_text(source, encoding="utf-8")
print("Structure-library category values now match the import service allowlist.")
