#!/usr/bin/env python3
"""Audit map-cursor .mcstructure placement, adjustable XYZ, and 2D/3D switching."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"

def require(path, fragments):
    target = UP / path
    if not target.is_file():
        raise SystemExit(f"Missing source: {path}")
    source = target.read_text(encoding="utf-8")
    missing = [part for part in fragments if part not in source]
    if missing:
        raise SystemExit(f"{path} missing cursor-placement contracts: {missing}")
    return source

def main():
    state_h = require("src/include/model/voxelviewstate.h", ("bool setImportPosition(const QVector3D& minimum);",))
    state_cpp = require("src/model/voxelviewstate.cpp", (
        "bool VoxelViewState::setImportPosition(const QVector3D& minimum)",
        "selection_locked_",
        "bl::block_box::from_min_and_size(nextMinimum, sizeX, sizeY, sizeZ)",
    ))
    item_h = require("src/qml/voxelquickitem.h", ("Q_INVOKABLE void setImportPosition(const QVector3D& minimum);",))
    item_cpp = require("src/qml/voxelquickitem.cpp", (
        "void VoxelQuickItem::setImportPosition(const QVector3D& minimum)",
        "view_state_.setImportPosition(minimum)",
        "emit selectionChanged();",
    ))
    selection = require("src/qml/VoxelSelectionSection.qml", (
        'objectName: "voxelImportPlacementCoordinates"',
        'objectName: "voxelImportPosition" + ["X", "Y", "Z"][axis]',
        "section.camera.setImportPosition(Qt.vector3d(x, y, z))",
        "visible: section.importPreviewActive",
    ))
    preview = require("src/qml/VoxelPreview.qml", (
        "property var initialPlacementPosition: null",
        "signal placementApplied",
        "signal mapViewRequested",
        "root.camera.setImportPosition(Qt.vector3d(target.x - root.camera.modelOrigin.x",
        'objectName: "voxelReturnTo2D"',
        "onClicked: root.mapViewRequested()",
    ))
    overview = require("src/qml/VoxelOverviewPanel.qml", (
        "property var initialPlacementPosition: null",
        "signal placementApplied",
        'label: qsTr("Return to 2D map")',
        "initialPlacementPosition: root.initialPlacementPosition",
        "onMapViewRequested: root.closeRequested()",
    ))
    workspace = require("src/qml/WorldWorkspace.qml", (
        'objectName: "mapCursorStructureImportDialog"',
        "function requestStructureAtMapCursor(url)",
        "mapController.blockInfoAt(Qt.point(canvas.width / 2, canvas.height / 2))",
        "pendingStructurePlacementPosition = Qt.vector3d(x, Math.floor(groundY) + 1, z)",
        "canvas.clearMapSelection()",
        "function tryStartCursorStructureImport()",
        "voxel.importStructure(url)",
        "function onVoxelChanged() { workspace.tryStartCursorStructureImport() }",
        'objectName: "mapPasteStructureAtCursor"',
        "initialPlacementPosition: workspace.pendingStructurePlacementPosition",
        "onPlacementApplied: workspace.pendingStructurePlacementPosition = null",
    ))
    if "camera.setSelectionBounds" in selection:
        raise SystemExit("Import placement must use the dedicated unlocked import-position setter, not normal selection bounds.")
    print("PASS: center map cursor supplies destination X/Z and surface Y.")
    print("PASS: structure import waits for the destination 3D volume to finish loading.")
    print("PASS: import preview starts at the cursor and retains its structure dimensions.")
    print("PASS: destination X/Y/Z can be adjusted numerically.")
    print("PASS: explicit 2D map return control is available in the 3D view.")
    print("LIMIT: source audit only; test actual placement and world save in Minecraft PE.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
