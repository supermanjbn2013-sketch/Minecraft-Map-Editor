#!/usr/bin/env python3
"""Audit persistent additive touch chunk selection across separate finger drags."""
from pathlib import Path

p = Path(__file__).resolve().parents[1] / "upstream/BedrockMap/src/qml/MapCanvas.qml"
s = p.read_text(encoding="utf-8")
checks = (
    'canvas.controller.setSelectionMode(1) // ChunkSelection::Add',
    'canvas.controller.setSelectionMode(0) // ChunkSelection::Replace',
    'Drag to add chunks; lift and drag again to continue',
    'canvas.clearMapSelection()',
    'Keep touch selection in additive mode',
    'canvas.controller.beginSelectionDragAt(position)',
    'canvas.controller.updateSelectionDragAt(position)',
    'canvas.controller.finishSelectionDrag()',
)
missing = [x for x in checks if x not in s]
if missing:
    raise SystemExit(f"Persistent touch chunk-selection checks failed: {missing}")
# Ensure the additive mode is set by the Select chunks button, not only by Clear.
button_start = s.index('id: chunkSelectionToolbar')
button_end = s.index('MapCoordinateLabels {', button_start)
toolbar = s[button_start:button_end]
if toolbar.index('canvas.controller.setSelectionMode(1) // ChunkSelection::Add') > toolbar.index('canvas.operationText = qsTr("Drag to add chunks'):
    raise SystemExit("Add mode is not enabled before the first touch drag")
print("Persistent additive touch chunk selection audit passed.")
