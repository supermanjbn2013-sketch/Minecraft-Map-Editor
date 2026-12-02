#!/usr/bin/env python3
"""Audit that 2D delete uses Max Y as a cut plane and preserves terrain below it."""
from pathlib import Path

source = (Path(__file__).resolve().parents[1] / "upstream/BedrockMap/src/qml/MapCanvas.qml").read_text(encoding="utf-8")
checks = [
    'action === "delete" ? exactBlockMaxY.value : exactBlockMinY.value',
    'action === "delete" ? 320 : exactBlockMaxY.value',
    'const minY = action === "delete" ? exactBlockMaxY.value',
    'const maxY = action === "delete" ? 320',
    'canvas.blockAreaViewRequested(a.x, minY, a.y, b.x, maxY, b.y',
]
missing = [item for item in checks if item not in source]
if missing:
    raise SystemExit("Mountain cut-height delete audit failed: " + repr(missing))
print("PASS: Delete selected passes the selected X/Z footprint and Y range [cut height, 320), preserving blocks below the cut.")
