#!/usr/bin/env python3
"""Audit structure-bottom terrain conformance and protected radius blending."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"

def require(path, parts):
    p = UP / path
    if not p.is_file():
        raise SystemExit(f"Missing upstream file: {path}")
    s = p.read_text(encoding="utf-8")
    missing = [part for part in parts if part not in s]
    if missing:
        raise SystemExit(f"{path} missing terrain-conform contracts: {missing}")
    return s

def main():
    require("src/include/controller/blockvolumesource.h", (
        "bool conformTerrain{true};",
        "int blendRadius{8};",
    ))
    require("src/include/controller/blockvolumecontroller.h", (
        "bool replaceNonAirBlocks, bool conformTerrain, int blendRadius);",
    ))
    controller = require("src/controller/blockvolumecontroller.cpp", (
        "bool conformTerrain, int blendRadius) {",
        ".conformTerrain = conformTerrain",
        ".blendRadius = blendRadius",
    ))
    require("src/controller/worldvolumesource.cpp", (
        "options.conformTerrain, options.blendRadius",
    ))
    require("src/include/loader/blockvolumeoperator.h", (
        "bool conformTerrain = false",
        "int blendRadius = 0",
    ))
    qml = require("src/qml/VoxelStructureSection.qml", (
        'objectName: "voxelConformTerrain"',
        'text: qsTr("Match terrain to structure bottom and blend")',
        'objectName: "voxelTerrainBlendRadius"',
        "to: 64",
    ))
    require("src/qml/VoxelPreview.qml", (
        "structureSection.conformTerrain",
        "structureSection.terrainBlendRadius",
    ))
    operator = require("src/loader/blockvolumeoperator.cpp", (
        "bool replaceNonAirBlocks, bool conformTerrain, int blendRadius)",
        "std::vector<int> bottomProfile",
        "structure.block_at(layer, x, y, z)",
        "position.y + bottomY - 1",
        "const double smooth = t * t * (3.0 - 2.0 * t);",
        "isNaturalTerrainBlock(name)",
        "target->compact();",
        "editedKeys.emplace(cp.x, cp.z)",
        "std::clamp(blendRadius, 0, 64)",
    ))
    if operator.index("if (conformTerrain)") > operator.index("for (auto& [cp, target] : targets)"):
        raise SystemExit("Terrain conformance must run against original terrain before structure blocks are imported.")
    if "terrainBounds" in operator:
        raise SystemExit("Unexpected unused terrain bounds variable remains in the operator.")
    print("Structure underside profile, adjustable smooth blend radius, and natural-block protection contracts passed.")
    print("Device testing is still required to verify terrain appearance and LevelDB persistence.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
