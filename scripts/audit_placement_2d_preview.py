#!/usr/bin/env python3
"""Audit the top-down 2D / perspective 3D placement preview controls."""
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
        raise SystemExit(f"{path} is missing 2D placement preview contracts: {missing}")


def main() -> int:
    require("src/include/model/voxelviewstate.h", ("void focusTopFace();",))
    require("src/model/voxelviewstate.cpp", (
        "void VoxelViewState::focusTopFace()",
        "camera_.pitch = 90.0f;",
    ))
    require("src/qml/voxelquickitem.h", ("Q_INVOKABLE void focusTopFace();",))
    require("src/qml/VoxelPreview.qml", (
        "function setPreviewMode(index)",
        "camera.focusTopFace()",
        "camera.orthoMode = true",
        'objectName: "voxelPlacementPreviewMode"',
        'options: [qsTr("3D"), qsTr("2D")]',
    ))
    print("Top-down orthographic 2D and perspective 3D placement preview contracts passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
