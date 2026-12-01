#!/usr/bin/env python3
"""Make same-world structure copy/paste explicit and selection-only in the 3D editor."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"


def replace_once(path: str, old: str, new: str) -> None:
    target = UP / path
    source = target.read_text(encoding="utf-8")
    if new in source:
        return
    if old not in source:
        raise SystemExit(f"Patch context not found in {path}: {old!r}")
    target.write_text(source.replace(old, new, 1), encoding="utf-8")


replace_once(
    "src/qml/VoxelStructureSection.qml",
    'text: section.controller && section.controller.copying ? qsTr("Copying…") : qsTr("Copy")\n'
    '                enabled: section.operationsEnabled',
    'text: section.controller && section.controller.copying ? qsTr("Copying…") : qsTr("Copy selected area")\n'
    '                enabled: section.operationsEnabled && section.selectionEnabled',
)
replace_once(
    "src/qml/VoxelStructureSection.qml",
    'text: qsTr("Paste")\n                enabled: section.operationsEnabled',
    'text: qsTr("Paste copied area")\n                enabled: section.operationsEnabled',
)
replace_once(
    "src/qml/VoxelStructureSection.qml",
    '        RowLayout {\n            objectName: "voxelOperationActions"',
    '        Text {\n'
    '            objectName: "voxelSameWorldCopyPasteHelp"\n'
    '            Layout.fillWidth: true\n'
    '            Layout.minimumWidth: 0\n'
    '            visible: section.editingEnabled && !section.importPreviewActive\n'
    '            wrapMode: Text.WordWrap\n'
    '            color: Theme.textSecondary\n'
    '            font.pixelSize: 12\n'
    '            text: qsTr("1. Enable selection and drag the box around the blocks, or set the Start and End X/Y/Z values. 2. Tap Copy selected area. 3. Tap Paste copied area. 4. Set Place at X and Z for the destination; change Y to raise or lower the structure. 5. Enable terrain blending and set its width, then tap Confirm import.")\n'
    '        }\n\n'
    '        RowLayout {\n            objectName: "voxelOperationActions"',
)
print("Same-world structure copy/paste labels and selection guard integrated.")
