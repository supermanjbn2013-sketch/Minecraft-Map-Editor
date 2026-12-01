#!/usr/bin/env python3
"""Audit same-world structure clipboard, preview placement, and XYZ controls."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"


def require(path: str, fragments: tuple[str, ...]) -> str:
    target = UP / path
    if not target.is_file():
        raise SystemExit(f"Missing required source: {path}")
    source = target.read_text(encoding="utf-8")
    missing = [item for item in fragments if item not in source]
    if missing:
        raise SystemExit(f"{path} is missing same-world copy/paste contracts: {missing}")
    return source


def main() -> int:
    controller = require("src/controller/blockvolumecontroller.cpp", (
        "bool BlockVolumeController::copySelection(",
        "context_.binaryClipboard().write(BinaryClipboard::PayloadKind::Mcstructure, raw)",
        "bool BlockVolumeController::pasteStructure()",
        "context_.binaryClipboard().read(BinaryClipboard::PayloadKind::Mcstructure)",
        "return beginImport(raw);",
        "void BlockVolumeController::applyImportLoad(",
        "import_volume_ = result.volume;",
        "bool BlockVolumeController::commitImport(",
        "source->commitImport(*target, *import, bounds, options)",
    ))
    qml = require("src/qml/VoxelStructureSection.qml", (
        'objectName: "voxelSameWorldCopyPasteHelp"',
        'qsTr("Copy selected area")',
        "enabled: section.operationsEnabled && section.selectionEnabled",
        'qsTr("Paste copied area")',
        'objectName: "voxelOperationActions"',
    ))
    require("src/qml/VoxelPreview.qml", (
        "function copySelection()",
        "controller.copySelection(range.minimum, range.maximum",
        "function pasteStructure()",
        "controller.pasteStructure()",
        "root.camera.activateImportSelection(root.controller.importSize)",
        "controller.commitImport(camera.selectionMinimum, camera.selectionMaximum",
        "onCopyFinished()",
        "onImportFinished()",
    ))
    require("src/include/model/voxelviewstate.h", (
        "bool setImportPosition(const QVector3D& minimum, const QVector3D& modelSize);",
    ))
    require("src/model/voxelviewstate.cpp", (
        "bool VoxelViewState::setImportPosition(const QVector3D& minimum, const QVector3D& modelSize)",
        "voxel_selection::clamp(requested, modelSize)",
        "selection_locked_",
    ))
    require("src/qml/VoxelSelectionSection.qml", (
        'objectName: "voxelImportPlacementCoordinates"',
        'objectName: "voxelImportPosition" + ["X", "Y", "Z"][axis]',
        '["X", "Y", "Z"][axis]',
        "section.camera.setImportPosition(Qt.vector3d(next[0], next[1], next[2]))",
    ))
    if "section.selectionEnabled" not in qml.split('objectName: "voxelCopy"', 1)[1].split("}", 1)[0]:
        raise SystemExit("Copy must require an explicit selected area.")
    print("Same-world copy -> clipboard -> paste preview -> XYZ reposition -> confirm-to-active-world contracts passed.")
    print("LIMIT: this is a source-level integration audit; Minecraft PE runtime behavior still requires the user's device test.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
