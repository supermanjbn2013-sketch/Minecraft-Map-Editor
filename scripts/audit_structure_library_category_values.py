#!/usr/bin/env python3
"""Audit category values emitted by the local structure library UI patch."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
source = (ROOT / "scripts/patch_local_structure_library_ui.py").read_text(encoding="utf-8")
allowed = {"all","house","castle","mansion","village","city","tower","modern","medieval","other"}
values = set()
import re
for match in re.finditer(r'value: "([a-z_]+)"', source):
    values.add(match.group(1))
invalid = sorted(values - allowed)
if invalid:
    raise SystemExit(f"Unsupported structure categories remain in UI: {invalid}")
required = {"modern","city","house","other","tower","medieval","castle"}
if not required.issubset(values):
    raise SystemExit(f"Missing mapped categories: {sorted(required-values)}")
print(f"Structure library category audit passed: {len(values)} accepted categories; no unsupported values.")
