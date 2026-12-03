#!/usr/bin/env python3
"""Ensure the online structure downloader and copy/paste workflow remain enabled."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
workflow = (ROOT / ".github/workflows/android.yml").read_text(encoding="utf-8")

required_online = (
    "validate_online_structure_catalog.py",
    "test_online_structure_catalog.py",
    "patch_online_structure_catalog.py",
    "audit_online_structure_catalog.py",
)
for token in required_online:
    if token not in workflow:
        raise SystemExit(f"Online structure downloader step is missing: {token}")

required_copy_paste = (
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
for token in required_copy_paste:
    if token not in workflow:
        raise SystemExit(f"Required copy/paste workflow step is missing: {token}")

print("Online .mcstructure downloader and copy/paste workflow steps are enabled.")
