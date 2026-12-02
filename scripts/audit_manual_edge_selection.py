#!/usr/bin/env python3
"""Audit manual face-handle resizing in the 3D block selection view."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"


def require(path: str, fragments: tuple[str, ...]) -> str:
    source = (UP / path).read_text(encoding="utf-8")
    missing = [item for item in fragments if item not in source]
    if missing:
        raise SystemExit(f"{path} is missing manual edge-selection requirements: {missing}")
    return source


require("src/model/voxelselection.cpp", (
    "SELECTION_HANDLE_SCREEN_SIZE_PX = 16.0f",
    "VoxelSelectionDrag::begin(",
    "voxel_selection::setFace(result, axis, maximum, value",
))
require("src/include/model/voxelselection.h", (
    "pickRadius = 48.0f",
    "MinX, MaxX, MinY, MaxY, MinZ, MaxZ",
))
require("src/qml/VoxelView.qml", (
    "voxelItem.beginSelectionDrag(startPosition, 48)",
    "voxelItem.dragSelection(position)",
    "voxelItem.endSelectionDrag()",
))
require("src/qml/VoxelSelectionSection.qml", (
    'objectName: "voxelSelectionDragInstructions"',
    "Drag any of the six handles on the highlighted box",
    'objectName: "voxelSelectionCoordinates"',
))
print("Manual 3D face-handle resize: six axis faces, 16px handles, 48px touch target, touch drag/update/release passed.")
print("LIMIT: source and build checks do not replace the user's Minecraft PE runtime verification.")
