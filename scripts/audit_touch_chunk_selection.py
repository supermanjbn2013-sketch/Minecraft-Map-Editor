#!/usr/bin/env python3
"""Audit visible touch selection controls and the existing drag-to-select path."""
from pathlib import Path
p = Path(__file__).resolve().parents[1] / "upstream/BedrockMap/src/qml/MapCanvas.qml"
s = p.read_text(encoding="utf-8")
checks = (
    'id: chunkSelectionToolbar',
    'text: canvas.selectionToolActive ? qsTr("Finish selection") : qsTr("Select chunks")',
    'canvas.selectionToolActive = !canvas.selectionToolActive',
    'canvas.clearMapSelection()',
    'canvas.controller.beginSelectionDragAt(position)',
    'canvas.controller.updateSelectionDragAt(position)',
    'canvas.controller.finishSelectionDrag()',
    'onRegenerateSelectionRequested: canvas.regenerateSelectedChunks()',
)
missing = [x for x in checks if x not in s]
if missing:
    raise SystemExit(f"Touch chunk-selection UI is incomplete: {missing}")
print("Visible touch selection toolbar and drag-selection path are wired.")
