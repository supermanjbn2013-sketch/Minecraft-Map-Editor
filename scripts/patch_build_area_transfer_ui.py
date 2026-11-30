#!/usr/bin/env python3
"""Make the existing region-transfer workflow understandable as build-area transfer."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"


def replace_once(path: str, old: str, new: str) -> None:
    target = UP / path
    source = target.read_text(encoding="utf-8")
    if new in source:
        print(f"Already patched: {path}")
        return
    if old not in source:
        raise SystemExit(f"Patch context not found in {path}: {old!r}")
    target.write_text(source.replace(old, new, 1), encoding="utf-8")
    print(f"Patched: {path}")


replace_once(
    "src/qml/MapCanvas.qml",
    'title: qsTr("Import chunks")',
    'title: qsTr("Place saved build area")',
)
replace_once(
    "src/qml/MapCanvas.qml",
    'title: qsTr("Export selected chunks")',
    'title: qsTr("Save selected build area")',
)
replace_once(
    "src/qml/MapContextMenu.qml",
    'text: qsTr("Export")\n            enabled: root.operationEnabled',
    'text: qsTr("Save selected build area (.bchks)")\n            enabled: root.operationEnabled',
)
replace_once(
    "src/qml/MapContextMenu.qml",
    'text: qsTr("Import selection")',
    'text: qsTr("Place saved build area (.bchks)")',
)

replace_once(
    "src/qml/MapImportPlacementOverlay.qml",
    """            RowLayout {
                Layout.fillWidth: true
                AppButton {
                    Layout.fillWidth: true
                    text: qsTr("Cancel")""",
    """            Text {
                Layout.fillWidth: true
                text: root.regionImport ? qsTr("Destination X: %1 · Z: %2").arg(
                                              root.regionImport.targetX).arg(root.regionImport.targetZ) : ""
                color: Theme.textSecondary
                font.pixelSize: Theme.fontSmall
            }
            RowLayout {
                Layout.fillWidth: true
                AppButton {
                    Layout.fillWidth: true
                    text: qsTr("Cancel")""",
)
replace_once(
    "src/qml/MapImportPlacementOverlay.qml",
    'text: qsTr("Import")',
    'text: qsTr("Place area")',
)
