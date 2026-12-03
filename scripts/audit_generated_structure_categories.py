#!/usr/bin/env python3
"""Audit the category values in the generated WorldListPage.qml, not just the patch template."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
page = ROOT / "upstream/BedrockMap/src/qml/WorldListPage.qml"
if not page.is_file():
    raise SystemExit(f"Generated structure library page not found: {page}")
qml = page.read_text(encoding="utf-8")
start = qml.find("id: structureLibraryColumn")
end = qml.find("id: offlineStructureList", start)
if start < 0 or end < 0:
    raise SystemExit("Generated structure library UI section is missing or incomplete")
section = qml[start:end]
values = set(re.findall(r'value: "([a-z_]+)"', section))
allowed = {"all", "house", "castle", "mansion", "village", "city", "tower", "modern", "medieval", "other"}
invalid = sorted(values - allowed)
if invalid:
    raise SystemExit(f"Generated structure UI contains unsupported category values: {invalid}")
required = {"all", "village", "city", "mansion", "castle", "modern", "house", "other", "tower", "medieval"}
if not required.issubset(values):
    raise SystemExit(f"Generated structure UI is missing required mapped categories: {sorted(required-values)}")
print(f"Generated structure category audit passed: {len(values)} accepted values.")
