#!/usr/bin/env python3
"""Make world copying use only an explicitly selected block cuboid."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"


def replace_once(path: str, old: str, new: str) -> None:
    target = UP / path
    source = target.read_text(encoding="utf-8")
    if new in source:
        return
    if old not in source:
        raise SystemExit(f"Exact-region copy patch context not found in {path}")
    target.write_text(source.replace(old, new, 1), encoding="utf-8")


replace_once(
    "src/qml/VoxelPreview.qml",
    """    function copySelection() {
        if (!operationsEnabled)
            return
        const range = exportRange()
        if (!controller.copySelection(range.minimum, range.maximum, structureSection.includeEntities,
                                      structureSection.newFormat, structureSection.includeAir,
                                      structureSection.includeStructureVoid))
            App.notifications.error(qsTr("Copy failed"), "", qsTr("Could not copy the selected blocks."))
    }""",
    """    function copySelection() {
        // Copy must never fall back to the entire loaded model.
        if (!operationsEnabled || !camera.selectionEnabled)
            return
        const minimum = camera.selectionMinimum
        const maximum = camera.selectionMaximum
        if (maximum.x <= minimum.x || maximum.y <= minimum.y || maximum.z <= minimum.z)
            return
        if (!controller.copySelection(minimum, maximum, structureSection.includeEntities,
                                      structureSection.newFormat, structureSection.includeAir,
                                      structureSection.includeStructureVoid))
            App.notifications.error(qsTr("Copy failed"), "", qsTr("Could not copy the selected blocks."))
    }""",
)

replace_once(
    "src/qml/VoxelStructureSection.qml",
    """            OperationButton {
                objectName: "voxelCopy"
                text: section.controller && section.controller.copying ? qsTr("Copying…") : qsTr("Copy")
                enabled: section.operationsEnabled
                onClicked: section.copyRequested()
            }""",
    """            OperationButton {
                objectName: "voxelCopy"
                text: section.controller && section.controller.copying ? qsTr("Copying…") : qsTr("Copy")
                enabled: section.operationsEnabled && section.selectionEnabled
                onClicked: section.copyRequested()
            }""",
)

print("Copy now requires a valid explicit 3D selection and exports only its XYZ bounds.")
