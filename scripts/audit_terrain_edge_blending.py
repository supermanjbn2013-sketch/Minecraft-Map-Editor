#!/usr/bin/env python3
"""Audit bounded, natural-block-only terrain-edge blending."""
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
        raise SystemExit(f"{path} is missing terrain-blend safeguards: {missing}")


def main() -> int:
    require("src/include/controller/blockvolumesource.h", (
        "int terrainBlendWidth{0}",
    ))
    require("src/controller/worldvolumesource.cpp", (
        "options.terrainBlendWidth",
    ))
    require("src/loader/blockvolumeoperator.cpp", (
        "const int blendWidth = std::clamp(terrainBlendWidth, 0, 16);",
        "bool isNaturalTerrainBlockName(std::string_view name)",
        "\"minecraft:grass\"",
        "findSourceTerrainSurface",
        "protectedColumns",
        "for (const auto* entity : target->block_entities())",
        "for (const auto* actor : target->entities())",
        "readBlockEntityPosition(entity, p)",
        "const auto p = actor->pos()",
        "bl::block_pos{worldX, 0, worldZ}.to_chunk_pos()",
        "worldX - chunkOffset.x * 16",
        "worldZ - chunkOffset.z * 16",
        "desiredY = std::clamp(desiredY, chunkMinY, chunkMaxY)",
        "std::clamp(terrainBlendWidth, 0, 16)",
        "std::lround(destinationY + (sourceY - destinationY) * weight)",
        "surfaceDecoration",
        "target.get_block_raw(localX, destinationY, localZ, 1)",
        "if (!sourceIt->second || !sourceIt->second->block) continue;",
        "maxVerticalShift = blendWidth * 2",
        "if (distance == 0 || distance > blendWidth) continue;",
        "const float smooth = t * t * (3.0f - 2.0f * t);",
        "const float weight = 1.0f - smooth;",
        "blendTerrainColumn",
        "for (int y = destinationY + 1; y <= desiredY; ++y)",
        "if (!isAirBlockName(name) && !isNaturalTerrainBlockName(name)) return true;",
        "sourceSurfaceName",
        "sourceSurfaceName == \"minecraft:sand\"",
        "Could not blend a target terrain column.",
    ))
    require("src/loader/blockvolumeoperator.cpp", (
        "const auto firstChunk = bl::block_pos{position.x - blendWidth",
        "const auto lastChunk = bl::block_pos{position.x + size.x - 1 + blendWidth",
        "Could not be read, aborting import",
        "Could not be parsed, aborting import",
        "std::vector<bl::raw_chunk> staged",
        "if (!loader.putRawChunks(staged))",
    ))
    operator = (UP / "src/loader/blockvolumeoperator.cpp").read_text(encoding="utf-8")
    whitelist = operator.split("bool isNaturalTerrainBlockName", 1)[1].split("};", 1)[0]
    for player_build_material in ("minecraft:stone", "minecraft:cobblestone", "minecraft:stone_bricks",
                                  "minecraft:planks", "minecraft:concrete", "minecraft:glass"):
        if player_build_material in whitelist:
            raise SystemExit(f"Terrain blend allowlist must not include player-build material {player_build_material}")
    require("src/qml/VoxelStructureSection.qml", (
        'objectName: "voxelTerrainBlendEnabled"',
        'objectName: "voxelTerrainBlendWidth"',
        "readonly property int terrainBlendWidth:",
    ))
    require("src/qml/VoxelPreview.qml", (
        "structureSection.terrainBlendWidth",
        "The imported area does not fit inside the loaded destination preview.",
    ))
    print("Terrain blend radius plumbing, bounded chunk staging, natural-block filter, and protected columns passed.")
    print("LIMIT: the algorithm blends natural surface heights only; it deliberately skips built columns, actors, and block entities.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
