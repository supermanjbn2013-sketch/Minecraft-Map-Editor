#!/usr/bin/env python3
"""Source-contract audit for protected cross-world source sessions."""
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
        raise SystemExit(f"{path} is missing source-world safeguards: {missing}")


def main() -> int:
    require("src/include/controller/blockvolumecontroller.h", (
        "NOTIFY editingEnabledChanged",
        "void setReadOnlySource(bool value);",
        "!read_only_source_",
    ))
    require("src/controller/blockvolumecontroller.cpp", (
        "void BlockVolumeController::setReadOnlySource(bool value)",
        "if (!blockVolumeEditingEnabled() || !source_ || !volume_ || !import_volume_ || busy()) return false;",
    ))
    require("src/include/controller/chunkeditorcontroller.h", (
        "Q_PROPERTY(bool readOnlySource READ readOnlySource NOTIFY readOnlySourceChanged)",
        "void setReadOnlySource(bool value);",
    ))
    require("src/controller/chunkeditorcontroller.cpp", (
        "void ChunkEditorController::setReadOnlySource(bool value)",
        "entities_document_.setReadOnly(value)",
        "block_entities_document_.setReadOnly(value)",
        "pending_ticks_document_.setReadOnly(value)",
        "if (read_only_source_) return false;",
    ))
    require("src/include/controller/globaldatacontroller.h", (
        "void setReadOnly(bool value);",
        "bool read_only_{false};",
    ))
    require("src/controller/globaldatacontroller.cpp", (
        "void GlobalDataController::setReadOnly(bool value)",
        "document->setReadOnly(true)",
        "preview->setReadOnlySource(true)",
        "structure_preview_->setReadOnlySource(document_->readOnly())",
    ))
    require("src/include/controller/worldsession.h", (
        "Q_PROPERTY(bool readOnlySource READ readOnlySource NOTIFY readOnlySourceChanged)",
        "bool readOnlySource() const { return read_only_source_; }",
        "bool canSave() const { return !read_only_source_",
        "return !read_only_source_;",
    ))
    require("src/controller/worldsession.cpp", (
        "void WorldSession::setReadOnlySource(bool value)",
        "map_controller_.setEditingBlocked(read_only_source_);",
        "if (read_only_source_) {",
        "This source world is read-only.",
    ))
    require("src/include/controller/appcontroller.h", (
        "Q_INVOKABLE void openSourceMcworldFile(const QUrl& url);",
        "bool source_world_pending_{false};",
    ))
    require("src/controller/appcontroller.cpp", (
        "void AppController::openSourceMcworldFile(const QUrl& url)",
        "source_world_pending_ = true;",
        "world->setReadOnlySource(true);",
        "source_world_pending_ = false;",
        "LevelOperator::extractToInternal(url, target)",
        "source_world_pending_ = false;\n                notifications_.error(tr(\"Import failed\"), import_name, error);",
        "source_world_pending_ = false;\n        notifications_.error(tr(\"Import failed\"), {}, tr(\"No source file was provided.\"));",
    ))
    require("src/include/model/voxelviewstate.h", (
        "bool setImportPosition(const QVector3D& minimum, const QVector3D& modelSize);",
    ))
    require("src/model/voxelviewstate.cpp", (
        "bool VoxelViewState::setImportPosition(const QVector3D& minimum, const QVector3D& modelSize)",
        "voxel_selection::clamp(requested, modelSize)",
    ))
    require("src/qml/voxelquickitem.h", (
        "Q_INVOKABLE void setImportPosition(const QVector3D& minimum);",
    ))
    require("src/qml/VoxelSelectionSection.qml", (
        "property vector3d importSize: Qt.vector3d(0, 0, 0)",
        "section.axisValue(section.importSize, axis)",
    ))
    require("src/qml/VoxelSelectionSection.qml", (
        'objectName: "voxelImportPlacementCoordinates"',
        'objectName: "voxelImportPosition" + ["X", "Y", "Z"][axis]',
        "section.camera.setImportPosition(Qt.vector3d(next[0], next[1], next[2]))",
    ))
    require("src/qml/VoxelStructureSection.qml", (
        "signal importWorldRequested",
        'objectName: "voxelImportWorldActionRow"',
        'text: qsTr("Import from another world")',
        "section.importWorldRequested()",
    ))
    require("src/qml/VoxelPreview.qml", (
        "function chooseSourceWorld()",
        "onImportWorldRequested: root.chooseSourceWorld()",
        'objectName: "voxelSourceWorldImportDialog"',
        "App.openSourceMcworldFile(selectedUrl)",
    ))
    require("src/qml/WorldListPage.qml", (
        'id: sourceWorldDialog',
        'nameFilters: FileDialogSupport.mcworldFilters',
        "App.openSourceMcworldFile(selectedUrl)",
        'label: qsTr("Import source world")',
    ))
    print("Read-only source-world entry point, save guard, and picker contracts passed.")
    print("LIMIT: source reads use an app-private extracted copy; the original .mcworld archive is not edited.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
