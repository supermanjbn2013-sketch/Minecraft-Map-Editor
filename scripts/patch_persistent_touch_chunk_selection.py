#!/usr/bin/env python3
"""Keep touch chunk selections persistent and extend them across separate drags."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "upstream" / "BedrockMap" / "src/qml/MapCanvas.qml"

OLD = """                onClicked: {
                    canvas.selectionToolActive = !canvas.selectionToolActive
                    if (canvas.selectionToolActive)
                        canvas.operationText = qsTr("Drag across the map to highlight chunks")
                    else
                        canvas.operationText = ""
                }
"""
NEW = """                onClicked: {
                    canvas.selectionToolActive = !canvas.selectionToolActive
                    if (canvas.selectionToolActive) {
                        // Each new finger drag extends the existing highlighted
                        // chunk region instead of replacing the previous drag.
                        if (canvas.controller)
                            canvas.controller.setSelectionMode(1) // ChunkSelection::Add
                        canvas.operationText = qsTr("Drag to add chunks; lift and drag again to continue")
                    } else {
                        if (canvas.controller)
                            canvas.controller.setSelectionMode(0) // ChunkSelection::Replace
                        canvas.operationText = ""
                    }
                }
"""
CLEAR_OLD = """                onClicked: {
                    canvas.clearMapSelection()
                    canvas.selectionToolActive = true
                }
"""
CLEAR_NEW = """                onClicked: {
                    canvas.clearMapSelection()
                    if (canvas.controller)
                        canvas.controller.setSelectionMode(1) // Keep touch selection in additive mode
                    canvas.selectionToolActive = true
                }
"""
if not TARGET.is_file():
    raise SystemExit(f"Missing upstream file: {TARGET}")
source = TARGET.read_text(encoding="utf-8")
if NEW in source and CLEAR_NEW in source:
    print("Persistent additive touch chunk selection already present")
else:
    if OLD not in source or CLEAR_OLD not in source:
        raise SystemExit("Touch selection toolbar handlers did not match expected source")
    source = source.replace(OLD, NEW, 1).replace(CLEAR_OLD, CLEAR_NEW, 1)
    TARGET.write_text(source, encoding="utf-8")
    print("Touch chunk selections now persist and accumulate across separate finger drags")
