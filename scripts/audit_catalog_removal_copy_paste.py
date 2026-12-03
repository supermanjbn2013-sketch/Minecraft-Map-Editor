#!/usr/bin/env python3
"""Ensure online catalogs stay out of the Android app while copy/paste remains enabled."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
workflow = (ROOT / ".github/workflows/android.yml").read_text(encoding="utf-8")

removed = (
    "patch_online_world_catalog.py",
    "audit_online_world_catalog.py",
    "validate_online_world_catalog.py",
    "patch_online_structure_catalog.py",
    "audit_online_structure_catalog.py",
    "validate_online_structure_catalog.py",
    "Online World Catalog",
    "Online Structure Catalog",
)
for token in removed:
    if token in workflow:
        raise SystemExit(f"Online catalog workflow integration is still enabled: {token}")

required = (
    "patch_same_world_structure_copy.py",
    "patch_exact_region_copy.py",
    "patch_placement_2d_preview.py",
    "patch_structure_placement_autosave.py",
    "audit_same_world_structure_copy.py",
    "audit_exact_region_copy.py",
    "audit_placement_2d_preview.py",
    "audit_structure_placement_autosave.py",
    "patch_source_world_import.py",
    "patch_source_region_handoff.py",
    "patch_2d_free_crop_ui.py",
    "patch_2d_free_crop_backend.py",
)
for token in required:
    if token not in workflow:
        raise SystemExit(f"Required copy/paste workflow step is missing: {token}")

print("Online catalogs are excluded; source-world/free-crop copy and XYZ paste steps remain enabled.")
