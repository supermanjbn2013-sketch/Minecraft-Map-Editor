#!/usr/bin/env python3
"""Expose the existing chunk rectangle-selection gesture as an obvious touch tool."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"
TARGET = UP / "src/qml/MapCanvas.qml"

ANCHOR = """    MapCoordinateLabels {
"""
INSERT = """    // Touch-friendly chunk selection controls. When enabled, dragging one
    // finger across the map draws a chunk selection instead of panning.
    Rectangle {
        id: chunkSelectionToolbar
        z: 30
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.margins: 12
        radius: 8
        color: Theme.surface
        border.color: Theme.outline
        opacity: 0.97
        implicitWidth: selectionControls.implicitWidth + 16
        implicitHeight: selectionControls.implicitHeight + 12

        Row {
            id: selectionControls
            anchors.centerIn: parent
            spacing: 8

            Button {
                text: canvas.selectionToolActive ? qsTr("Finish selection") : qsTr("Select chunks")
                highlighted: canvas.selectionToolActive
                onClicked: {
                    canvas.selectionToolActive = !canvas.selectionToolActive
                    if (canvas.selectionToolActive)
                        canvas.operationText = qsTr("Drag across the map to highlight chunks")
                    else
                        canvas.operationText = ""
                }
            }

            Button {
                visible: !!canvas.controller && canvas.controller.hasSelection
                text: qsTr("Clear")
                onClicked: {
                    canvas.clearMapSelection()
                    canvas.selectionToolActive = true
                }
            }
        }
    }

    MapCoordinateLabels {
"""
if not TARGET.is_file():
    raise SystemExit(f"Missing upstream file: {TARGET}")
source = TARGET.read_text(encoding="utf-8")
if "id: chunkSelectionToolbar" in source:
    print("Touch chunk-selection toolbar already present")
elif ANCHOR in source:
    TARGET.write_text(source.replace(ANCHOR, INSERT, 1), encoding="utf-8")
    print("Added visible touch chunk-selection toolbar")
else:
    raise SystemExit("MapCoordinateLabels insertion point not found in MapCanvas.qml")
