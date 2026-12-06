#!/usr/bin/env python3
"""Audit immediate 3D selection navigation and overflow-safe chunk-area sizing."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"

qml = (UP / "src/qml/WorldWorkspace.qml").read_text(encoding="utf-8")
for token in (
    "enabled: !!voxelView,",
    "function toggleVoxelView()",
    "openVoxelView()",
):
    if token not in qml:
        raise SystemExit(f"WorldWorkspace.qml missing always-available 3D navigation contract: {token}")
if "enabled: !!voxelView && (voxelView.hasVoxelModel || workspace.selectionChunkCount > 0)" in qml:
    raise SystemExit("3D entry is still gated by selection count or voxel-model readiness.")
toggle = qml.split("function toggleVoxelView()", 1)[1].split("function clampSidePanelWidth()", 1)[0]
if "hasVoxelModel" in toggle:
    raise SystemExit("3D toggle still waits for a loaded voxel model.")

open_view = qml.split("function openVoxelView()", 1)[1].split("function toggleVoxelView()", 1)[0]
for token in (
    "if (mapController.selectionDragging)",
    "mapController.finishSelectionDrag()",
    'childPages.open("voxel")',
    "Number.isFinite(Number(area.minX))",
    "session.voxelView.openArea(Number(area.minX)",
):
    if token not in open_view:
        raise SystemExit(f"openVoxelView is missing reliable selection-to-3D navigation: {token}")
if open_view.index('childPages.open("voxel")') > open_view.index("session.voxelView.openArea"):
    raise SystemExit("3D page must open before asynchronous volume loading starts.")

cpp = (UP / "src/controller/worldvolumesource.cpp").read_text(encoding="utf-8")
for token in (
    "#include <cstdint>",
    "#include <limits>",
    "const int64_t columns64",
    "const int64_t rows64",
    "const int64_t totalChunks = columns64 * rows64;",
    "std::numeric_limits<int64_t>::max() / rows64",
    "int64_t(completed) * 30 / totalChunks",
    "int64_t(count) * 30 / totalChunks",
):
    if token not in cpp:
        raise SystemExit(f"worldvolumesource.cpp missing checked 3D area sizing contract: {token}")

if "const int totalChunks = std::max(1, columns * rows);" in cpp:
    raise SystemExit("Unsafe 32-bit total chunk multiplication remains.")

controller = (UP / "src/controller/blockvolumecontroller.cpp").read_text(encoding="utf-8")
for token in (
    "const bool hasPending = static_cast<bool>(pending_load_);",
    "if (pending_load_) std::exchange(pending_load_, {})();",
    "if (busy()) {",
    "Keep the newest requested area and start it when the active operation ends.",
):
    if token not in controller:
        raise SystemExit(f"BlockVolumeController is missing queued 3D load behavior: {token}")

preview = (UP / "src/qml/VoxelPreview.qml").read_text(encoding="utf-8")
if 'function onLoadFailed(message)' not in preview or '3D area could not be loaded' not in preview:
    raise SystemExit("VoxelPreview does not surface 3D area load failures.")
print("Immediate 3D selection navigation and checked 64-bit chunk-area arithmetic passed.")
