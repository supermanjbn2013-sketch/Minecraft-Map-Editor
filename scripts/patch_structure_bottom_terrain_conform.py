#!/usr/bin/env python3
"""Conform destination terrain to an imported structure's underside and blend outward."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"

def replace_once(path, old, new):
    p = UP / path
    s = p.read_text(encoding="utf-8")
    if new in s:
        return
    if old not in s:
        raise SystemExit(f"Terrain-conform patch context missing in {path}: {old!r}")
    p.write_text(s.replace(old, new, 1), encoding="utf-8")

# Carry the user's terrain-conform choice from the placement confirmation into the world mutation.
replace_once("src/include/controller/blockvolumesource.h",
"""struct StructureImportOptions {
    bool includeEntities{true};
    bool replaceNonAirBlocks{true};
};""",
"""struct StructureImportOptions {
    bool includeEntities{true};
    bool replaceNonAirBlocks{true};
    bool conformTerrain{true};
    int blendRadius{8};
};""")

replace_once("src/include/controller/blockvolumecontroller.h",
"""    Q_INVOKABLE bool commitImport(const QVector3D& minimum, const QVector3D& maximum, bool importEntities, bool replaceNonAirBlocks);""",
"""    Q_INVOKABLE bool commitImport(const QVector3D& minimum, const QVector3D& maximum, bool importEntities, bool replaceNonAirBlocks);
    Q_INVOKABLE bool commitImport(const QVector3D& minimum, const QVector3D& maximum, bool importEntities,
                                  bool replaceNonAirBlocks, bool conformTerrain, int blendRadius);""")

replace_once("src/controller/blockvolumecontroller.cpp",
"""bool BlockVolumeController::commitImport(const QVector3D& minimum, const QVector3D& maximum, bool importEntities,
                                         bool replaceNonAirBlocks) {
    return commitImport(minimum, maximum,
                        StructureImportOptions{.includeEntities = importEntities, .replaceNonAirBlocks = replaceNonAirBlocks});
}""",
"""bool BlockVolumeController::commitImport(const QVector3D& minimum, const QVector3D& maximum, bool importEntities,
                                         bool replaceNonAirBlocks) {
    return commitImport(minimum, maximum,
                        StructureImportOptions{.includeEntities = importEntities, .replaceNonAirBlocks = replaceNonAirBlocks});
}

bool BlockVolumeController::commitImport(const QVector3D& minimum, const QVector3D& maximum, bool importEntities,
                                         bool replaceNonAirBlocks, bool conformTerrain, int blendRadius) {
    return commitImport(minimum, maximum,
                        StructureImportOptions{.includeEntities = importEntities,
                                               .replaceNonAirBlocks = replaceNonAirBlocks,
                                               .conformTerrain = conformTerrain,
                                               .blendRadius = blendRadius});
}""")

replace_once("src/include/loader/blockvolumeoperator.h",
"""                                                                bool replaceNonAirBlocks);""",
"""                                                                bool replaceNonAirBlocks, bool conformTerrain = false,
                                                                int blendRadius = 0);""")

replace_once("src/controller/worldvolumesource.cpp",
"""                                                           options.includeEntities, options.replaceNonAirBlocks);""",
"""                                                           options.includeEntities, options.replaceNonAirBlocks,
                                                           options.conformTerrain, options.blendRadius);""")

# Expose an optional terrain conform switch and radius in the structure placement panel.
replace_once("src/qml/VoxelStructureSection.qml",
"""    readonly property bool replaceNonAirBlocks: replaceNonAirBlocksBox.checked
    readonly property bool newFormat: newFormatBox.checked""",
"""    readonly property bool replaceNonAirBlocks: replaceNonAirBlocksBox.checked
    readonly property bool conformTerrain: conformTerrainBox.checked
    readonly property int terrainBlendRadius: blendRadiusBox.value
    readonly property bool newFormat: newFormatBox.checked""")

replace_once("src/qml/VoxelStructureSection.qml",
"""            AppCheckBox {
                id: replaceNonAirBlocksBox
                objectName: "voxelReplaceNonAirBlocks"
                Layout.fillWidth: true
                Layout.minimumWidth: 0
                wrapText: true
                text: qsTr("Replace non-air blocks when importing")
                checked: true
                visible: advancedOptionsBox.checked && section.editingEnabled
            }""",
"""            AppCheckBox {
                id: replaceNonAirBlocksBox
                objectName: "voxelReplaceNonAirBlocks"
                Layout.fillWidth: true
                Layout.minimumWidth: 0
                wrapText: true
                text: qsTr("Replace non-air blocks when importing")
                checked: true
                visible: advancedOptionsBox.checked && section.editingEnabled
            }

            AppCheckBox {
                id: conformTerrainBox
                objectName: "voxelConformTerrain"
                Layout.fillWidth: true
                Layout.minimumWidth: 0
                wrapText: true
                text: qsTr("Match terrain to structure bottom and blend")
                checked: true
                visible: section.editingEnabled
            }

            Label {
                text: qsTr("Terrain blend radius: %1 blocks").arg(blendRadiusBox.value)
                visible: conformTerrainBox.checked && section.editingEnabled
                Layout.fillWidth: true
            }

            SpinBox {
                id: blendRadiusBox
                objectName: "voxelTerrainBlendRadius"
                from: 0
                to: 64
                value: 8
                editable: true
                visible: conformTerrainBox.checked && section.editingEnabled
                Layout.fillWidth: true
            }""")

replace_once("src/qml/VoxelPreview.qml",
"""            controller.commitImport(camera.selectionMinimum, camera.selectionMaximum, structureSection.includeEntities,
                                    structureSection.replaceNonAirBlocks)""",
"""            controller.commitImport(camera.selectionMinimum, camera.selectionMaximum, structureSection.includeEntities,
                                    structureSection.replaceNonAirBlocks, structureSection.conformTerrain,
                                    structureSection.terrainBlendRadius)""")

# The operator first reshapes the original terrain, then places the structure. This avoids
# mistaking the newly imported structure blocks for the pre-existing ground surface.
op = UP / "src/loader/blockvolumeoperator.cpp"
s = op.read_text(encoding="utf-8")
helper_anchor = """    std::unique_ptr<bl::nbt::compound_tag> makeAirBlock() {
        auto air = std::make_unique<bl::nbt::compound_tag>("");
        air->put(new bl::nbt::string_tag("name", "minecraft:air"));
        return air;
    }
"""
helper = helper_anchor + """
    std::unique_ptr<bl::nbt::compound_tag> makeTerrainBlock(std::string_view name) {
        auto block = std::make_unique<bl::nbt::compound_tag>("");
        block->put(new bl::nbt::string_tag("name", std::string(name)));
        return block;
    }

    bool isNaturalTerrainBlock(std::string_view name) {
        static const std::set<std::string_view> names{
            "minecraft:grass_block", "minecraft:dirt", "minecraft:coarse_dirt", "minecraft:rooted_dirt",
            "minecraft:podzol", "minecraft:mycelium", "minecraft:stone", "minecraft:granite", "minecraft:diorite",
            "minecraft:andesite", "minecraft:deepslate", "minecraft:tuff", "minecraft:calcite", "minecraft:sand",
            "minecraft:red_sand", "minecraft:gravel", "minecraft:clay", "minecraft:mud", "minecraft:sandstone",
            "minecraft:red_sandstone", "minecraft:snow_block", "minecraft:netherrack", "minecraft:end_stone",
            "minecraft:soul_sand", "minecraft:soul_soil", "minecraft:basalt", "minecraft:blackstone",
            "minecraft:terracotta", "minecraft:packed_mud"
        };
        return names.contains(name);
    }
"""
if helper not in s:
    if helper_anchor not in s:
        raise SystemExit("Could not find block helper insertion point.")
    s = s.replace(helper_anchor, helper, 1)

old_sig = """                                                                          AsyncLevelLoader& loader, int dim, bool importEntities,
                                                                          bool replaceNonAirBlocks) {"""
new_sig = """                                                                          AsyncLevelLoader& loader, int dim, bool importEntities,
                                                                          bool replaceNonAirBlocks, bool conformTerrain, int blendRadius) {"""
if new_sig not in s:
    if old_sig not in s:
        raise SystemExit("Could not find import operator signature.")
    s = s.replace(old_sig, new_sig, 1)

old_chunks = """    const auto firstChunk = bl::block_pos{position.x, 0, position.z}.to_chunk_pos();
    const auto lastChunk = bl::block_pos{position.x + size.x - 1, 0, position.z + size.z - 1}.to_chunk_pos();
    const auto placedBounds = bl::block_box::from_min_and_size(position, size.x, size.y, size.z);
    result.region = regionForBounds(placedBounds);"""
new_chunks = """    const int radius = conformTerrain ? std::clamp(blendRadius, 0, 64) : 0;
    const auto firstChunk = bl::block_pos{position.x - radius, 0, position.z - radius}.to_chunk_pos();
    const auto lastChunk = bl::block_pos{position.x + size.x - 1 + radius, 0, position.z + size.z - 1 + radius}.to_chunk_pos();
    const auto placedBounds = bl::block_box::from_min_and_size(position, size.x, size.y, size.z);
    const auto terrainBounds = bl::block_box::from_min_and_size({position.x - radius, position.y - size.y, position.z - radius},
                                                                size.x + radius * 2, size.y * 3 + 1, size.z + radius * 2);
    result.region = regionForBounds(radius > 0 ? bl::block_box::from_min_and_size(
        {position.x - radius, position.y, position.z - radius}, size.x + radius * 2, size.y, size.z + radius * 2) : placedBounds);"""
if new_chunks not in s:
    if old_chunks not in s:
        raise SystemExit("Could not find import chunk bounds block.")
    s = s.replace(old_chunks, new_chunks, 1)

old_edited = """    std::set<std::tuple<int, int, int>> acceptedColumns;
    std::set<std::tuple<int, int, int>> importedBlockEntityPositions;
    std::vector<bl::chunk_pos> edited;
    for (auto& [cp, target] : targets) {"""
new_edited = """    std::set<std::tuple<int, int, int>> acceptedColumns;
    std::set<std::tuple<int, int, int>> importedBlockEntityPositions;
    std::vector<bl::chunk_pos> edited;
    std::set<std::pair<int, int>> editedKeys;

    if (conformTerrain && radius > 0) {
        std::vector<int> bottomProfile(static_cast<size_t>(size.x * size.z), -1);
        for (int x = 0; x < size.x; ++x) {
            for (int z = 0; z < size.z; ++z) {
                for (int y = 0; y < size.y; ++y) {
                    bool solid = false;
                    for (int layer = 0; layer < static_cast<int>(structure.layer_count()); ++layer) {
                        const auto* entry = structure.block_at(layer, x, y, z);
                        if (entry && entry->tag && !isAirBlockName(entry->name) &&
                            !bl::is_structure_void_block_name(entry->name)) {
                            solid = true;
                            break;
                        }
                    }
                    if (solid) {
                        bottomProfile[static_cast<size_t>(x * size.z + z)] = y;
                        break;
                    }
                }
            }
        }

        const auto dirt = makeTerrainBlock("minecraft:dirt");
        const auto air = makeAirBlock();
        for (auto& [cp, target] : targets) {
            if (!target) continue;
            const int baseX = cp.x * 16;
            const int baseZ = cp.z * 16;
            const auto [chunkMinY, chunkMaxY] = target->get_y_range();
            if (chunkMaxY < chunkMinY) continue;
            const int x0 = std::max(position.x - radius, baseX);
            const int x1 = std::min(position.x + size.x + radius, baseX + 16);
            const int z0 = std::max(position.z - radius, baseZ);
            const int z1 = std::min(position.z + size.z + radius, baseZ + 16);
            bool terrainChanged = false;

            for (int wx = x0; wx < x1; ++wx) {
                for (int wz = z0; wz < z1; ++wz) {
                    const int localX = wx - baseX;
                    const int localZ = wz - baseZ;
                    const int sx = std::clamp(wx - position.x, 0, size.x - 1);
                    const int sz = std::clamp(wz - position.z, 0, size.z - 1);
                    const int bottomY = bottomProfile[static_cast<size_t>(sx * size.z + sz)];
                    if (bottomY < 0) continue;

                    const bool inside = wx >= position.x && wx < position.x + size.x &&
                                        wz >= position.z && wz < position.z + size.z;
                    const int dx = inside ? 0 : (wx < position.x ? position.x - wx :
                                                   (wx >= position.x + size.x ? wx - (position.x + size.x - 1) : 0));
                    const int dz = inside ? 0 : (wz < position.z ? position.z - wz :
                                                   (wz >= position.z + size.z ? wz - (position.z + size.z - 1) : 0));
                    const double distance = std::sqrt(static_cast<double>(dx * dx + dz * dz));
                    if (!inside && (distance <= 0.0 || distance > radius)) continue;
                    const double t = inside ? 0.0 : std::clamp(distance / static_cast<double>(radius), 0.0, 1.0);
                    const double smooth = t * t * (3.0 - 2.0 * t);
                    const double weight = 1.0 - smooth;

                    const auto [topY, solidY] = target->get_top_y(localX, localZ, chunkMaxY);
                    if (solidY < chunkMinY) continue;
                    const int edgeSurface = position.y + bottomY - 1;
                    const int desiredY = inside ? edgeSurface :
                        static_cast<int>(std::lround(solidY + (edgeSurface - solidY) * weight));
                    if (desiredY == solidY) continue;

                    bool safe = true;
                    if (desiredY < solidY) {
                        for (int y = desiredY + 1; y <= solidY; ++y) {
                            const auto& name = target->get_block_name(localX, y, localZ);
                            if (!isAirBlockName(name) && !isNaturalTerrainBlock(name)) {
                                safe = false;
                                break;
                            }
                        }
                        if (safe) {
                            for (int y = desiredY + 1; y <= std::max(topY, solidY); ++y)
                                target->set_block(localX, y, localZ, air.get(), 0);
                        }
                    } else {
                        const auto& currentName = target->get_block_name(localX, solidY, localZ);
                        if (!isNaturalTerrainBlock(currentName)) safe = false;
                        if (safe) {
                            const auto* oldSurface = target->get_block_raw(localX, solidY, localZ, 0);
                            std::unique_ptr<bl::nbt::compound_tag> surfaceCopy(
                                oldSurface ? new bl::nbt::compound_tag(*oldSurface) : nullptr);
                            for (int y = solidY + 1; y < desiredY; ++y) target->set_block(localX, y, localZ, dirt.get(), 0);
                            target->set_block(localX, desiredY, localZ, surfaceCopy ? surfaceCopy.get() : dirt.get(), 0);
                        }
                    }
                    if (safe) terrainChanged = true;
                }
            }
            if (terrainChanged) {
                target->compact();
                edited.push_back(cp);
                editedKeys.emplace(cp.x, cp.z);
            }
        }
    }

    for (auto& [cp, target] : targets) {"""
if new_edited not in s:
    if old_edited not in s:
        raise SystemExit("Could not find edited-chunk insertion point.")
    s = s.replace(old_edited, new_edited, 1)

old_push = """        if (!changed) continue;

        edited.push_back(cp);"""
new_push = """        if (!changed) continue;

        if (editedKeys.emplace(cp.x, cp.z).second) edited.push_back(cp);"""
if new_push not in s:
    if old_push not in s:
        raise SystemExit("Could not find edited chunk append.")
    s = s.replace(old_push, new_push, 1)

op.write_text(s, encoding="utf-8")

print("Added structure-bottom terrain conformance with a smooth, radius-controlled blend and natural-block protection.")
