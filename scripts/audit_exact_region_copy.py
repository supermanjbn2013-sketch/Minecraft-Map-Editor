#!/usr/bin/env python3
"""Audit exact block-volume copying and prohibit implicit whole-model copy fallback."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"


def require(path: str, fragments: tuple[str, ...]) -> str:
    target = UP / path
    if not target.is_file():
        raise SystemExit(f"Missing required source: {path}")
    source = target.read_text(encoding="utf-8")
    missing = [item for item in fragments if item not in source]
    if missing:
        raise SystemExit(f"{path} is missing exact-region copy requirements: {missing}")
    return source


def main() -> None:
    preview = require("src/qml/VoxelPreview.qml", (
        "function copySelection()",
        "if (!operationsEnabled || !camera.selectionEnabled)",
        "const minimum = camera.selectionMinimum",
        "const maximum = camera.selectionMaximum",
        "maximum.x <= minimum.x || maximum.y <= minimum.y || maximum.z <= minimum.z",
        "controller.copySelection(minimum, maximum",
    ))
    copy_body = preview.split("function copySelection()", 1)[1].split("function pasteStructure()", 1)[0]
    if "exportRange()" in copy_body or '"maximum": camera.modelSize' in copy_body:
        raise SystemExit("Copy must not fall back to exporting the whole loaded model.")

    require("src/qml/VoxelSelectionSection.qml", (
        'objectName: "voxelSelectionCoordinates"',
        'objectName: "voxelSelectionMin" + ["X", "Y", "Z"][axis]',
        'objectName: "voxelSelectionMax" + ["X", "Y", "Z"][axis]',
        'qsTr("Maximum (exclusive)")',
    ))
    require("src/model/voxelviewstate.cpp", (
        "bool VoxelViewState::setSelectionBoundary(",
        "voxel_selection::setFace(selection_.bounds, axis, maximum, value, modelSize",
        "bool VoxelViewState::dragSelection(",
    ))
    require("src/controller/blockvolumecontroller.cpp", (
        "bool BlockVolumeController::copySelection(const QVector3D& minimum, const QVector3D& maximum, const StructureExportOptions& options)",
        "return completion(source->exportStructure(*volume, bounds, options));",
    ))
    require("src/qml/VoxelStructureSection.qml", (
        "End coordinates are exclusive. Copy captures only blocks inside this box, not whole 16×16 chunks.",
        'qsTr("Copy selected area")',
        "enabled: section.operationsEnabled && section.selectionEnabled",
    ))
    print("Exact 3D block-box selection -> strict XYZ-only clipboard export passed.")
    print("LIMIT: source-level checks passed; Minecraft PE runtime verification remains with the user.")


if __name__ == "__main__":
    main()
