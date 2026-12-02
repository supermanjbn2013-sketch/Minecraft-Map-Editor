#!/usr/bin/env python3
"""Make the six 3D selection faces visibly and reliably draggable on touch screens."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"


def replace_once(path: str, old: str, new: str) -> None:
    target = UP / path
    source = target.read_text(encoding="utf-8")
    if new in source:
        return
    if old not in source:
        raise SystemExit(f"Manual edge-selection patch context not found in {path}: {old!r}")
    target.write_text(source.replace(old, new, 1), encoding="utf-8")


# The native renderer draws one grab handle at the centre of each of the six
# cuboid faces. Enlarge the rendered handles and touch hit target for phones.
replace_once(
    "src/model/voxelselection.cpp",
    "constexpr float SELECTION_HANDLE_SCREEN_SIZE_PX = 8.0f;",
    "constexpr float SELECTION_HANDLE_SCREEN_SIZE_PX = 16.0f;",
)
replace_once(
    "src/include/model/voxelselection.h",
    "const QPointF& position, bool moveMode, float pickRadius = 10.8f);",
    "const QPointF& position, bool moveMode, float pickRadius = 48.0f);",
)
replace_once(
    "src/qml/VoxelView.qml",
    "voxelItem.beginSelectionDrag(startPosition, 22)",
    "voxelItem.beginSelectionDrag(startPosition, 48)",
)
replace_once(
    "src/qml/VoxelSelectionSection.qml",
    '        GridLayout {\n            objectName: "voxelSelectionCoordinates"',
    '''        Text {
            objectName: "voxelSelectionDragInstructions"
            Layout.fillWidth: true
            text: qsTr("Drag any of the six handles on the highlighted box to move that face and resize the selected volume along that axis. Zoom in for precise block boundaries.")
            color: Theme.muted
            wrapMode: Text.WordWrap
            font.pixelSize: Theme.fontSmall
        }

        GridLayout {
            objectName: "voxelSelectionCoordinates"''',
)
print("Enabled large, touch-friendly face handles for manual 3D selection resizing.")
