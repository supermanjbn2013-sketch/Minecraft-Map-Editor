#!/usr/bin/env python3
"""Add conservative natural-block terrain-edge blending to structure placement."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"


def replace_once(path: str, old: str, new: str) -> None:
    target = UP / path
    source = target.read_text(encoding="utf-8")
    if new in source:
        return
    if old not in source:
        raise SystemExit(f"Patch context not found in {path}: {old!r}")
    target.write_text(source.replace(old, new, 1), encoding="utf-8")


# Carry the selected blend radius through the existing import-options path.
replace_once(
    "src/include/controller/blockvolumesource.h",
    "struct StructureImportOptions {\n    bool includeEntities{true};\n    bool replaceNonAirBlocks{true};\n};\n",
    "struct StructureImportOptions {\n"
    "    bool includeEntities{true};\n"
    "    bool replaceNonAirBlocks{true};\n"
    "    int terrainBlendWidth{0};  // 0 disables blending; supported UI range is 0..16 blocks.\n"
    "};\n",
)
replace_once(
    "src/include/loader/blockvolumeoperator.h",
    "                                                                bool replaceNonAirBlocks);\n",
    "                                                                bool replaceNonAirBlocks, int terrainBlendWidth = 0);\n",
)
replace_once(
    "src/include/controller/blockvolumecontroller.h",
    "    Q_INVOKABLE bool commitImport(const QVector3D& minimum, const QVector3D& maximum, bool importEntities, bool replaceNonAirBlocks);\n",
    "    Q_INVOKABLE bool commitImport(const QVector3D& minimum, const QVector3D& maximum, bool importEntities, bool replaceNonAirBlocks);\n"
    "    Q_INVOKABLE bool commitImport(const QVector3D& minimum, const QVector3D& maximum, bool importEntities,\n"
    "                                   bool replaceNonAirBlocks, int terrainBlendWidth);\n",
)
replace_once(
    "src/controller/blockvolumecontroller.cpp",
    "bool BlockVolumeController::commitImport(const QVector3D& minimum, const QVector3D& maximum, bool importEntities,\n"
    "                                         bool replaceNonAirBlocks) {\n"
    "    return commitImport(minimum, maximum,\n"
    "                        StructureImportOptions{.includeEntities = importEntities, .replaceNonAirBlocks = replaceNonAirBlocks});\n"
    "}\n",
    "bool BlockVolumeController::commitImport(const QVector3D& minimum, const QVector3D& maximum, bool importEntities,\n"
    "                                         bool replaceNonAirBlocks) {\n"
    "    return commitImport(minimum, maximum, importEntities, replaceNonAirBlocks, 0);\n"
    "}\n\n"
    "bool BlockVolumeController::commitImport(const QVector3D& minimum, const QVector3D& maximum, bool importEntities,\n"
    "                                         bool replaceNonAirBlocks, int terrainBlendWidth) {\n"
    "    return commitImport(minimum, maximum,\n"
    "                        StructureImportOptions{.includeEntities = importEntities, .replaceNonAirBlocks = replaceNonAirBlocks,\n"
    "                                               .terrainBlendWidth = std::clamp(terrainBlendWidth, 0, 16)});\n"
    "}\n",
)
replace_once(
    "src/controller/worldvolumesource.cpp",
    "                                                           options.includeEntities, options.replaceNonAirBlocks);\n",
    "                                                           options.includeEntities, options.replaceNonAirBlocks,\n"
    "                                                           options.terrainBlendWidth);\n",
)

# Add a conservative terrain material whitelist and a column blender. It never
# edits non-natural columns, columns containing block entities/actors, or any
# non-natural blocks that would have to be removed.
replace_once(
    "src/loader/blockvolumeoperator.cpp",
    "    std::unique_ptr<bl::nbt::compound_tag> makeAirBlock() {\n"
    "        auto air = std::make_unique<bl::nbt::compound_tag>(\"\");\n"
    "        air->put(new bl::nbt::string_tag(\"name\", \"minecraft:air\"));\n"
    "        return air;\n"
    "    }\n",
    "    std::unique_ptr<bl::nbt::compound_tag> makeAirBlock() {\n"
    "        auto air = std::make_unique<bl::nbt::compound_tag>(\"\");\n"
    "        air->put(new bl::nbt::string_tag(\"name\", \"minecraft:air\"));\n"
    "        return air;\n"
    "    }\n\n"
    "    std::unique_ptr<bl::nbt::compound_tag> makeDirtBlock() {\n"
    "        auto dirt = std::make_unique<bl::nbt::compound_tag>(\"\");\n"
    "        dirt->put(new bl::nbt::string_tag(\"name\", \"minecraft:dirt\"));\n"
    "        return dirt;\n"
    "    }\n\n"
    "    bool isNaturalTerrainBlockName(std::string_view name) {\n"
    "        static const std::set<std::string_view> names{\n"
    "            \"minecraft:grass\", \"minecraft:grass_block\", \"minecraft:dirt\", \"minecraft:coarse_dirt\", \"minecraft:podzol\", \"minecraft:mycelium\",\n"
    "            \"minecraft:sand\", \"minecraft:red_sand\", \"minecraft:gravel\",\n"
    "            \"minecraft:clay\", \"minecraft:mud\", \"minecraft:rooted_dirt\", \"minecraft:snow\", \"minecraft:snow_layer\",\n"
    "            \"minecraft:ice\", \"minecraft:packed_ice\", \"minecraft:blue_ice\",\n"
    "            \"minecraft:moss_block\"};\n"
    "        return names.contains(name);\n"
    "    }\n\n"
    "    struct SourceTerrainSurface {\n"
    "        int y{0};\n"
    "        const bl::nbt::compound_tag* block{nullptr};\n"
    "    };\n\n"
    "    std::optional<SourceTerrainSurface> findSourceTerrainSurface(const bl::mcstructure& structure, int anchorX, int anchorZ) {\n"
    "        for (int radius = 0; radius <= 4; ++radius) {\n"
    "            for (int dx = -radius; dx <= radius; ++dx) {\n"
    "                for (int dz = -radius; dz <= radius; ++dz) {\n"
    "                    if (std::max(std::abs(dx), std::abs(dz)) != radius) continue;\n"
    "                    const int x = anchorX + dx;\n"
    "                    const int z = anchorZ + dz;\n"
    "                    if (x < 0 || x >= structure.size_x() || z < 0 || z >= structure.size_z()) continue;\n"
    "                    for (int y = structure.size_y() - 1; y >= 0; --y) {\n"
    "                        const auto* entry = structure.block_at(0, x, y, z);\n"
    "                        if (!entry || !entry->tag) continue;\n"
    "                        const auto name = blockName(entry->tag);\n"
    "                        if (isAirBlockName(name)) continue;\n"
    "                        if (isNaturalTerrainBlockName(name)) return SourceTerrainSurface{y, entry->tag};\n"
    "                        break;\n"
    "                    }\n"
    "                }\n"
    "            }\n"
    "        }\n"
    "        return std::nullopt;\n"
    "    }\n\n"
    "    bool blendTerrainColumn(bl::chunk& target, int localX, int localZ, int destinationY, int desiredY,\n"
    "                            const bl::nbt::compound_tag* surfaceBlock, const bl::nbt::compound_tag* dirtBlock,\n"
    "                            const bl::nbt::compound_tag* airBlock, bool& changed) {\n"
    "        changed = false;\n"
    "        if (!surfaceBlock || desiredY == destinationY) return true;\n"
    "        const auto [minY, maxY] = target.get_y_range();\n"
    "        if (desiredY < minY || desiredY > maxY) return true;\n"
    "        const std::vector<const bl::nbt::compound_tag*> surfaceLayers{surfaceBlock};\n"
    "        const std::vector<const bl::nbt::compound_tag*> dirtLayers{dirtBlock};\n"
    "        const std::vector<const bl::nbt::compound_tag*> airLayers{airBlock};\n"
    "        if (desiredY < destinationY) {\n"
    "            for (int y = destinationY; y > desiredY; --y) {\n"
    "                const auto name = target.get_block_name(localX, y, localZ);\n"
    "                if (!isAirBlockName(name) && !isNaturalTerrainBlockName(name)) return true;\n"
    "            }\n"
    "            const auto desiredName = target.get_block_name(localX, desiredY, localZ);\n"
    "            if (!isAirBlockName(desiredName) && !isNaturalTerrainBlockName(desiredName)) return true;\n"
    "            for (int y = destinationY; y > desiredY; --y) {\n"
    "                if (!target.replace_block_column(localX, y, localZ, airLayers, airBlock)) return false;\n"
    "            }\n"
    "        } else {\n"
    "            for (int y = destinationY + 1; y <= desiredY; ++y) {\n"
    "                const auto name = target.get_block_name(localX, y, localZ);\n"
    "                if (!isAirBlockName(name) && !isNaturalTerrainBlockName(name)) return true;\n"
    "            }\n"
    "            for (int y = destinationY + 1; y < desiredY; ++y) {\n"
    "                if (!target.replace_block_column(localX, y, localZ, dirtLayers, airBlock)) return false;\n"
    "            }\n"
    "        }\n"
    "        if (!target.replace_block_column(localX, desiredY, localZ, surfaceLayers, airBlock)) return false;\n"
    "        changed = true;\n"
    "        return true;\n"
    "    }\n",
)

# Expand the loaded/staged chunk band, but keep the structure's core bounds
# unchanged for block, entity, and block-entity placement.
replace_once(
    "src/loader/blockvolumeoperator.cpp",
    "                                                                          bool replaceNonAirBlocks) {\n",
    "                                                                          bool replaceNonAirBlocks, int terrainBlendWidth) {\n",
)
replace_once(
    "src/loader/blockvolumeoperator.cpp",
    "    const auto firstChunk = bl::block_pos{position.x, 0, position.z}.to_chunk_pos();\n"
    "    const auto lastChunk = bl::block_pos{position.x + size.x - 1, 0, position.z + size.z - 1}.to_chunk_pos();\n"
    "    const auto placedBounds = bl::block_box::from_min_and_size(position, size.x, size.y, size.z);\n"
    "    result.region = regionForBounds(placedBounds);\n",
    "    const int blendWidth = std::clamp(terrainBlendWidth, 0, 16);\n"
    "    const auto firstChunk = bl::block_pos{position.x - blendWidth, 0, position.z - blendWidth}.to_chunk_pos();\n"
    "    const auto lastChunk = bl::block_pos{position.x + size.x - 1 + blendWidth, 0, position.z + size.z - 1 + blendWidth}.to_chunk_pos();\n"
    "    const auto placedBounds = bl::block_box::from_min_and_size(position, size.x, size.y, size.z);\n"
    "    const auto affectedBounds = bl::block_box::from_min_and_size({position.x - blendWidth, position.y, position.z - blendWidth},\n"
    "                                                                   size.x + blendWidth * 2, size.y, size.z + blendWidth * 2);\n"
    "    result.region = regionForBounds(affectedBounds);\n",
)
replace_once(
    "src/loader/blockvolumeoperator.cpp",
    "    std::vector<bl::chunk_pos> edited;\n"
    "    for (auto& [cp, target] : targets) {\n",
    "    std::set<std::pair<int, int>> editedChunkKeys;\n"
    "    for (auto& [cp, target] : targets) {\n",
)
replace_once(
    "src/loader/blockvolumeoperator.cpp",
    "        edited.push_back(cp);\n",
    "        editedChunkKeys.emplace(cp.x, cp.z);\n",
)

# Blend only the outside band. Protected columns and non-natural materials are
# left untouched; a failed column write aborts before any cache commit.
replace_once(
    "src/loader/blockvolumeoperator.cpp",
    "    for (const auto& [worldX, worldY, worldZ] : acceptedColumns) {\n",
    "    if (blendWidth > 0) {\n"
    "        const auto dirt = makeDirtBlock();\n"
    "        std::map<std::pair<int, int>, std::set<std::pair<int, int>>> protectedColumns;\n"
    "        for (const auto& [cp, target] : targets) {\n"
    "            auto& protectedSet = protectedColumns[{cp.x, cp.z}];\n"
    "            for (const auto* entity : target->block_entities()) {\n"
    "                bl::block_pos p;\n"
    "                if (readBlockEntityPosition(entity, p)) protectedSet.emplace(p.x - cp.x * 16, p.z - cp.z * 16);\n"
    "            }\n"
    "            for (const auto* actor : target->entities()) {\n"
    "                if (!actor) continue;\n"
    "                const auto p = actor->pos();\n"
    "                protectedSet.emplace(static_cast<int>(std::floor(p.x)) - cp.x * 16,\n"
    "                                      static_cast<int>(std::floor(p.z)) - cp.z * 16);\n"
    "            }\n"
    "        }\n"
    "        std::map<std::pair<int, int>, std::optional<SourceTerrainSurface>> sourceSurfaceCache;\n"
    "        for (int worldX = position.x - blendWidth; worldX < position.x + size.x + blendWidth; ++worldX) {\n"
    "            for (int worldZ = position.z - blendWidth; worldZ < position.z + size.z + blendWidth; ++worldZ) {\n"
    "                const int dx = worldX < position.x ? position.x - worldX\n"
    "                                : worldX >= position.x + size.x ? worldX - (position.x + size.x - 1) : 0;\n"
    "                const int dz = worldZ < position.z ? position.z - worldZ\n"
    "                                : worldZ >= position.z + size.z ? worldZ - (position.z + size.z - 1) : 0;\n"
    "                const int distance = std::max(dx, dz);\n"
    "                if (distance == 0 || distance > blendWidth) continue;\n"
    "                const auto chunkOffset = bl::block_pos{worldX, 0, worldZ}.to_chunk_pos();\n"
    "                const auto key = std::pair{chunkOffset.x, chunkOffset.z};\n"
    "                const auto targetIt = targets.find(bl::chunk_pos(chunkOffset.x, chunkOffset.z, dim));\n"
    "                if (targetIt == targets.end() || !targetIt->second) continue;\n"
    "                auto& target = *targetIt->second;\n"
    "                const int localX = worldX - chunkOffset.x * 16;\n"
    "                const int localZ = worldZ - chunkOffset.z * 16;\n"
    "                if (protectedColumns[key].contains({localX, localZ})) continue;\n"
    "                const auto [chunkMinY, chunkMaxY] = target.get_y_range();\n"
    "                if (chunkMaxY < chunkMinY) continue;\n"
    "                const int destinationY = target.get_top_y(localX, localZ, chunkMaxY).first;\n"
    "                if (destinationY < chunkMinY) continue;\n"
    "                if (!isNaturalTerrainBlockName(target.get_block_name(localX, destinationY, localZ))) continue;\n"
    "                const auto* surfaceDecoration = target.get_block_raw(localX, destinationY, localZ, 1);\n"
    "                if (surfaceDecoration && !isAirBlockName(blockName(surfaceDecoration))) continue;\n"
    "                const int sourceX = std::clamp(worldX - position.x, 0, size.x - 1);\n"
    "                const int sourceZ = std::clamp(worldZ - position.z, 0, size.z - 1);\n"
    "                const auto sourceKey = std::pair{sourceX, sourceZ};\n"
    "                auto sourceIt = sourceSurfaceCache.find(sourceKey);\n"
    "                if (sourceIt == sourceSurfaceCache.end()) {\n"
    "                    sourceIt = sourceSurfaceCache.emplace(sourceKey, findSourceTerrainSurface(structure, sourceX, sourceZ)).first;\n"
    "                }\n"
    "                if (!sourceIt->second || !sourceIt->second->block) continue;\n"
    "                const int sourceY = position.y + sourceIt->second->y;\n"
    "                const float t = static_cast<float>(distance) / static_cast<float>(blendWidth + 1);\n"
    "                const float smooth = t * t * (3.0f - 2.0f * t);\n"
    "                const float weight = 1.0f - smooth;\n"
    "                int desiredY = static_cast<int>(std::lround(destinationY + (sourceY - destinationY) * weight));\n"
    "                const int maxVerticalShift = blendWidth * 2;\n"
    "                desiredY = std::clamp(desiredY, destinationY - maxVerticalShift, destinationY + maxVerticalShift);\n"
    "                desiredY = std::clamp(desiredY, chunkMinY, chunkMaxY);\n"
    "                bool columnChanged = false;\n"
    "                if (!blendTerrainColumn(target, localX, localZ, destinationY, desiredY, sourceIt->second->block,\n"
    "                                        dirt.get(), air.get(), columnChanged)) {\n"
    "                    return fail(QCoreApplication::translate(\"BlockVolumeOperator\", \"Could not blend a target terrain column.\"));\n"
    "                }\n"
    "                if (columnChanged) editedChunkKeys.emplace(chunkOffset.x, chunkOffset.z);\n"
    "            }\n"
    "        }\n"
    "    }\n\n"
    "    std::vector<bl::chunk_pos> edited;\n"
    "    edited.reserve(editedChunkKeys.size());\n"
    "    for (const auto& [x, z] : editedChunkKeys) edited.emplace_back(x, z, dim);\n\n"
    "    for (const auto& [worldX, worldY, worldZ] : acceptedColumns) {\n",
)

# Keep loose source surface materials continuous when the blend band raises
# a target column; grass/dirt terrain still uses the natural dirt filler.
replace_once(
    "src/loader/blockvolumeoperator.cpp",
    '                if (!blendTerrainColumn(target, localX, localZ, destinationY, desiredY, sourceIt->second->block,\n'
    '                                        dirt.get(), air.get(), columnChanged)) {\n',
    '                const auto sourceSurfaceName = blockName(sourceIt->second->block);\n'
    '                const auto* filler = dirt.get();\n'
    '                if (sourceSurfaceName == "minecraft:sand" || sourceSurfaceName == "minecraft:red_sand" ||\n'
    '                    sourceSurfaceName == "minecraft:gravel" || sourceSurfaceName == "minecraft:clay" ||\n'
    '                    sourceSurfaceName == "minecraft:mud") filler = sourceIt->second->block;\n'
    '                if (!blendTerrainColumn(target, localX, localZ, destinationY, desiredY, sourceIt->second->block,\n'
    '                                        filler, air.get(), columnChanged)) {\n',
)

# Expose a simple opt-in switch and radius in the import UI. Default is six
# blocks; setting the checkbox off sends a radius of zero to the operator.
replace_once(
    "src/qml/VoxelStructureSection.qml",
    "    readonly property bool replaceNonAirBlocks: replaceNonAirBlocksBox.checked\n",
    "    readonly property bool replaceNonAirBlocks: replaceNonAirBlocksBox.checked\n"
    "    readonly property int terrainBlendWidth: terrainBlendEnabledBox.checked ? terrainBlendWidthBox.value : 0\n",
)
replace_once(
    "src/qml/VoxelStructureSection.qml",
    "            AppCheckBox {\n"
    "                id: replaceNonAirBlocksBox\n",
    "            AppCheckBox {\n"
    "                id: terrainBlendEnabledBox\n"
    "                objectName: \"voxelTerrainBlendEnabled\"\n"
    "                Layout.fillWidth: true\n"
    "                Layout.minimumWidth: 0\n"
    "                wrapText: true\n"
    "                text: qsTr(\"Blend surrounding terrain edges\")\n"
    "                checked: true\n"
    "                visible: section.editingEnabled\n"
    "            }\n\n"
    "            AppSpinBox {\n"
    "                id: terrainBlendWidthBox\n"
    "                objectName: \"voxelTerrainBlendWidth\"\n"
    "                Layout.fillWidth: true\n"
    "                Layout.minimumWidth: 0\n"
    "                from: 0\n"
    "                to: 16\n"
    "                value: 6\n"
    "                visible: section.editingEnabled && terrainBlendEnabledBox.checked\n"
    "                Accessible.name: qsTr(\"Terrain blend width in blocks\")\n"
    "            }\n\n"
    "            AppCheckBox {\n"
    "                id: replaceNonAirBlocksBox\n",
)
replace_once(
    "src/qml/VoxelPreview.qml",
    "            controller.commitImport(camera.selectionMinimum, camera.selectionMaximum, structureSection.includeEntities,\n"
    "                                    structureSection.replaceNonAirBlocks)\n",
    "            controller.commitImport(camera.selectionMinimum, camera.selectionMaximum, structureSection.includeEntities,\n"
    "                                    structureSection.replaceNonAirBlocks, structureSection.terrainBlendWidth)\n",
)
# Report placement rejection instead of silently leaving the import preview open.
replace_once(
    "src/qml/VoxelPreview.qml",
    '    function confirmImport() {\n'
    '        if (importPreviewActive && !controller.importing)\n'
    '            controller.commitImport(camera.selectionMinimum, camera.selectionMaximum, structureSection.includeEntities,\n'
    '                                    structureSection.replaceNonAirBlocks, structureSection.terrainBlendWidth)\n'
    '    }\n',
    '    function confirmImport() {\n'
    '        if (importPreviewActive && !controller.importing &&\n'
    '                !controller.commitImport(camera.selectionMinimum, camera.selectionMaximum, structureSection.includeEntities,\n'
    '                                         structureSection.replaceNonAirBlocks, structureSection.terrainBlendWidth)) {\n'
    '            App.notifications.error(qsTr("Import failed"), "",\n'
    '                                    qsTr("The imported area does not fit inside the loaded destination preview. Load a larger area and try again."))\n'
    '        }\n'
    '    }\n',
)

print("Conservative natural-block terrain-edge blending and radius controls integrated.")
