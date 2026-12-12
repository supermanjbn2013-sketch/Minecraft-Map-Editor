#!/usr/bin/env python3
"""Audit selected-chunk entity deletion after bounded import replacement."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
header = (ROOT / "upstream/BedrockMap/src/include/loader/blockvolumeoperator.h").read_text(encoding="utf-8")
source = (ROOT / "upstream/BedrockMap/src/loader/blockvolumeoperator.cpp").read_text(encoding="utf-8")
symbol = "deleteWorldEntitiesInChunks"
if symbol not in header or f"BlockVolumeOperator::{symbol}" not in source:
    raise SystemExit("Selected-chunk entity deletion declaration or implementation is missing.")
print("Selected-chunk entity deletion declaration and implementation passed.")
