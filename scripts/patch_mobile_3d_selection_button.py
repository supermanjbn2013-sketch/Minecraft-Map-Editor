#!/usr/bin/env python3
"""Add a direct touch-toolbar action that opens the highlighted chunk area in 3D."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "upstream/BedrockMap/src/qml/WorldWorkspace.qml"
source = TARGET.read_text(encoding="utf-8")
anchor = """                    AppIconButton {
                        visible: Theme.touch
                        enabled: !canvas.importActive && !canvas.inputBlocked
                        iconName: "selection"
                        label: canvas.selectionToolActive ? qsTr("Exit selection mode (%1 chunks)").arg(
                                                                workspace.selectionChunkCount) : qsTr("Selection mode")
                        selected: canvas.selectionToolActive
                        onClicked: canvas.selectionToolActive = !canvas.selectionToolActive
                    }
"""
addition = anchor + """                    AppIconButton {
                        visible: Theme.touch
                        enabled: !!workspace.session && !!workspace.session.voxelView &&
                                 !canvas.importActive && !canvas.inputBlocked
                        iconName: "cube"
                        label: qsTr("Open highlighted chunks in 3D")
                        onClicked: workspace.openVoxelView()
                    }
"""
if addition not in source:
    if anchor not in source: raise SystemExit("Touch selection toolbar insertion point not found.")
    source = source.replace(anchor, addition, 1)
    TARGET.write_text(source, encoding="utf-8")
print("Added a visible touch-toolbar 3D action that loads the highlighted chunk region.")
