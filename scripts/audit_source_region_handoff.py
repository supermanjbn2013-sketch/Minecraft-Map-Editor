#!/usr/bin/env python3
"""Audit direct source-region handoff into the currently opened destination."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"


def require(path: str, fragments: tuple[str, ...]) -> None:
    target = UP / path
    if not target.is_file():
        raise SystemExit(f"Missing required source: {path}")
    source = target.read_text(encoding="utf-8")
    missing = [item for item in fragments if item not in source]
    if missing:
        raise SystemExit(f"{path} is missing source-region handoff contracts: {missing}")


def main() -> int:
    require("src/include/controller/appcontroller.h", (
        "Q_PROPERTY(bool sourceDestinationAvailable READ sourceDestinationAvailable NOTIFY sourceDestinationAvailableChanged)",
        "sendSourceSelectionToDestination(const QVector3D& minimum, const QVector3D& maximum",
        "QPointer<WorldSession> source_world_session_",
        "QPointer<WorldSession> source_world_destination_",
    ))
    require("src/controller/appcontroller.cpp", (
        "source_world_session_ = nullptr;",
        "source_world_destination_ = qobject_cast<WorldSession*>(sessions_.activeSession())",
        "Open and load the destination world before choosing a source world.",
        "source_world_destination_->readOnlySource()",
        "source_world_session_ = world",
        "if (source_world_destination_ == world)",
        "The selected source world is already the destination world.",
        "bool AppController::sendSourceSelectionToDestination(",
        "sourceVoxel->exportMcstructure(output, minimum, maximum, options)",
        "destinationVoxel->importStructure(output)",
        "&BlockVolumeController::importPreviewChanged",
        "&BlockVolumeController::importFailed",
        "QFile::remove(output.toLocalFile())",
        "sessions_.setActiveIndex(index)",
    ))
    require("src/qml/VoxelStructureSection.qml", (
        "signal sendSelectionRequested",
        'objectName: "voxelSendSelectionActionRow"',
        'text: qsTr("Send selected area to destination")',
        "section.sendSelectionRequested()",
    ))
    require("src/qml/VoxelPreview.qml", (
        "onSendSelectionRequested: App.sendSourceSelectionToDestination(",
        "importSize: root.controller ? root.controller.importSize : Qt.vector3d(0, 0, 0)",
        "Component.onCompleted:",
        "root.camera.activateImportSelection(root.controller.importSize)",
    ))
    print("Direct source-region export, destination-session handoff, and import-preview contracts passed.")
    print("LIMIT: the user still confirms placement and saves the edited destination world; Minecraft PE runtime appearance is verified by the user after the final app build.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
