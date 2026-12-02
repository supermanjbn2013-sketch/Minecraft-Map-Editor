#!/usr/bin/env python3
"""Audit 2D exact-block selection, Y bounds, and synchronized 3D selection handoff."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"


def require(path: str, fragments: tuple[str, ...]) -> str:
    source = (UP / path).read_text(encoding="utf-8")
    missing = [part for part in fragments if part not in source]
    if missing:
        raise SystemExit(f"{path} is missing 2D block-selection requirements: {missing}")
    return source


canvas = require("src/qml/MapCanvas.qml", (
    "id: exactBlockSelectionToolbar",
    'qsTr("Select blocks")',
    'qsTr("Min Y")',
    'qsTr("Max Y")',
    'qsTr("Open in 3D")',
    'qsTr("Copy selected")',
    'qsTr("Delete selected")',
    "property point anchorBlock",
    "model: 4",
    "drag.axis: index < 2 ? Drag.XAxis : Drag.YAxis",
    "function openArea(action)",
    "openArea(\"copy\")",
    "openArea(\"delete\")",
    "controller.blockCoordinatesAt(Qt.point(px, py))",
    "property point anchorBlock",
    "signal blockAreaViewRequested(int minX, int minY, int minZ, int maxX, int maxY, int maxZ, int dimension, string action)",
))
if "copySelectedChunks()" not in canvas or "deleteSelectedChunks()" not in canvas:
    raise SystemExit("Existing chunk copy/delete actions must remain independent of exact block selection.")

workspace = require("src/qml/WorldWorkspace.qml", (
    "function openVoxelViewForBlockArea(",
    "pendingExactBlockSelection = ({ minimum: [minX, minY, minZ], maximum: [maxX, maxY, maxZ] })",
    "session.voxelView.openArea(minChunkX, minChunkZ, maxChunkX, maxChunkZ, dimension)",
    "onBlockAreaViewRequested:",
    "initialBlockSelection: workspace.pendingExactBlockSelection",
    "initialBlockAction: workspace.pendingExactBlockAction",
))
require("src/qml/VoxelOverviewPanel.qml", (
    "property var initialBlockSelection: null",
    "property string initialBlockAction: \"view\"",
    "initialBlockSelection: root.initialBlockSelection",
    "initialBlockAction: root.initialBlockAction",
))
preview = require("src/qml/VoxelPreview.qml", (
    "property var initialBlockSelection: null",
    "function applyInitialBlockSelection()",
    "camera.setSelectionBoundary(axis, false, lo)",
    "camera.setSelectionBoundary(axis, true, hi)",
    "camera.selectionEnabled = true",
    'if (action === "copy")',
    'else if (action === "delete")',
))
if "const first = exactBlockSelectionOverlay.anchorBlock" not in canvas:
    raise SystemExit("2D drag must retain its original anchor while updating all four edges.")
print("2D block rectangle + independent Y bounds + exact 3D cuboid handoff passed.")
print("Chunk selection/copy/delete remain separate; native 3D copy/delete use exact cuboid bounds.")
print("LIMIT: source audit is not Android runtime verification.")
