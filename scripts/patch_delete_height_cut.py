#!/usr/bin/env python3
"""Make 2D Delete selected trim terrain above the chosen Max Y cut height."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"
path = UP / "src/qml/MapCanvas.qml"
source = path.read_text(encoding="utf-8")

old = """        function openArea(action) {
            const a = startBlock
            const b = endBlock
            canvas.blockAreaViewRequested(a.x, exactBlockMinY.value, a.y,
                                          b.x, exactBlockMaxY.value, b.y, canvas.controller.dimension, action)
        }"""
new = """        function openArea(action) {
            const a = startBlock
            const b = endBlock
            // For deletion, Max Y is the cut line: remove the selected X/Z
            // footprint from that height upward to the Overworld ceiling.
            // This leaves the terrain below the cut line intact.
            const minY = action === "delete" ? exactBlockMaxY.value : exactBlockMinY.value
            const maxY = action === "delete" ? 320 : exactBlockMaxY.value
            if (maxY <= minY) {
                canvas.operationText = qsTr("Set Max Y below the world ceiling to choose a valid cut height")
                return
            }
            canvas.blockAreaViewRequested(a.x, minY, a.y, b.x, maxY, b.y,
                                          canvas.controller.dimension, action)
        }"""
if new not in source:
    if old not in source:
        raise SystemExit("Could not find exact 2D openArea() implementation")
    source = source.replace(old, new, 1)

hint = '                Text { text: qsTr("Max Y"); color: Theme.text; anchors.verticalCenter: parent.verticalCenter }'
hint_new = hint + '''
                // Max Y doubles as the mountain cut-height control for Delete selected.
'''
if hint in source and hint_new not in source:
    source = source.replace(hint, hint_new, 1)
path.write_text(source, encoding="utf-8")
print("2D Delete selected now removes blocks from the chosen Max Y cut height upward, preserving blocks below.")
