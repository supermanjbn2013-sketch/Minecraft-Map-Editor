#!/usr/bin/env python3
"""Audit the mobile indexing-progress layout fix."""
from pathlib import Path

qml = (Path(__file__).resolve().parents[1] / "upstream/BedrockMap/src/qml/OpenWorldPage.qml").read_text(encoding="utf-8")
checks = {
    "responsive loading column width": "Math.max(0, Math.min(parent.width - 48, 520))",
    "responsive heading size": "Math.min(Theme.fontHuge, Math.max(Theme.fontLarge, width / 9.0))",
    "heading wraps": "wrapMode: Text.WordWrap",
    "counts use integer formatting": "Number(session.scannedKeys).toFixed(0)",
    "chunk count uses integer formatting": "Number(session.indexedChunks).toFixed(0)",
    "statistics split across lines": 'qsTr("Scanned keys: %1\\nChunks: %2")',
}
missing = [label for label, value in checks.items() if value not in qml]
if missing:
    raise SystemExit("Indexing layout audit failed: " + ", ".join(missing))
print("Indexing layout audit passed.")
