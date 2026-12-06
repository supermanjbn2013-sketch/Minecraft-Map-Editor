#!/usr/bin/env python3
"""Bound mcstructure placement memory by committing small destination-chunk batches."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"
target = UP / "src/loader/blockvolumeoperator.cpp"
source = target.read_text(encoding="utf-8")
start = source.index("BlockVolumeMutationResult BlockVolumeOperator::importMcstructureIntoWorld(")
end = source.index("\nbool BlockVolumeOperator::deleteWorldEntitiesInChunks(", start)

replacement = r'''BlockVolumeMutationResult BlockVolumeOperator::importMcstructureIntoWorld(const bl::mcstructure& structure, const bl::block_pos& position,
                                                                          AsyncLevelLoader& loader, int dim, bool importEntities,
                                                                          bool replaceNonAirBlocks, bool conformTerrain, int blendRadius) {
    BlockVolumeMutationResult result;
    result.dimension = dim;
    const auto fail = [&result](const QString& message) {
        result.success = false;
        result.error = message;
        return result;
    };
    const bl::block_pos size = structure.size();
    if (size.x <= 0 || size.y <= 0 || size.z <= 0)
        return fail(QCoreApplication::translate("BlockVolumeOperator", "The structure has an invalid size."));

    const int radius = conformTerrain ? std::clamp(blendRadius, 0, 64) : 0;
    const auto firstChunk = bl::block_pos{position.x - radius, 0, position.z - radius}.to_chunk_pos();
    const auto lastChunk = bl::block_pos{position.x + size.x - 1 + radius, 0, position.z + size.z - 1 + radius}.to_chunk_pos();
    const auto placedBounds = bl::block_box::from_min_and_size(position, size.x, size.y, size.z);
    const auto affectedBounds = radius > 0 ? bl::block_box::from_min_and_size(
        {position.x - radius, position.y, position.z - radius}, size.x + radius * 2, size.y, size.z + radius * 2) : placedBounds;
    result.region = regionForBounds(affectedBounds);
    if (result.region.isEmpty())
        return fail(QCoreApplication::translate("BlockVolumeOperator", "The import range does not cover a valid chunk region."));
    const bl::block_pos delta = position - structure.origin();
    const auto air = makeAirBlock();

    // Keep at most four modified destination chunks in the write queue.
    // The old implementation retained every destination chunk and then
    // duplicated all of them into a second staging vector.
    constexpr size_t kWriteBatchSize = 4;
    std::vector<bl::raw_chunk> writeBatch;
    writeBatch.reserve(kWriteBatchSize);
    std::vector<bl::chunk_pos> edited;
    const auto flushBatch = [&]() {
        if (writeBatch.empty()) return true;
        const bool ok = loader.putRawChunks(writeBatch);
        writeBatch.clear();
        return ok;
    };

    for (int cx = firstChunk.x; cx <= lastChunk.x; ++cx) {
        for (int cz = firstChunk.z; cz <= lastChunk.z; ++cz) {
            const bl::chunk_pos cp(cx, cz, dim);
            auto raw = loader.getRawChunk(cp);
            if (!raw.has_value()) {
                if (!loader.isChunkAbsent(cp)) {
                    LOG_F(WARNING, "BlockVolumeOperator: chunk (%d, %d) could not be read, aborting import", cx, cz);
                    return fail(QCoreApplication::translate("BlockVolumeOperator", "Target chunk (%1, %2) could not be read.").arg(cx).arg(cz));
                }
                raw = loader.makeVoidRawChunk(cp);
            }

            auto target = std::make_unique<bl::chunk>(cp);
            if (!target->load_from_raw_chunk(raw.value())) {
                LOG_F(WARNING, "BlockVolumeOperator: chunk (%d, %d) could not be parsed, aborting import", cx, cz);
                return fail(QCoreApplication::translate("BlockVolumeOperator", "Target chunk (%1, %2) could not be parsed.").arg(cx).arg(cz));
            }

            const int baseX = cp.x * 16;
            const int baseZ = cp.z * 16;
            bool changed = false;
            const int x0 = std::max(position.x, baseX);
            const int x1 = std::min(position.x + size.x, baseX + 16);
            const int z0 = std::max(position.z, baseZ);
            const int z1 = std::min(position.z + size.z, baseZ + 16);

            // Track accepted columns only for this chunk.
            std::set<std::tuple<int, int, int>> acceptedColumns;
            std::set<std::tuple<int, int, int>> importedBlockEntityPositions;
            for (int x = x0; x < x1; ++x) {
                for (int z = z0; z < z1; ++z) {
                    for (int y = 0; y < size.y; ++y) {
                        std::vector<const bl::nbt::compound_tag*> layers;
                        layers.reserve(structure.layer_count());
                        bool hasEntry = false;
                        for (int layer = 0; layer < static_cast<int>(structure.layer_count()); ++layer) {
                            const auto* entry = structure.block_at(layer, x - position.x, y, z - position.z);
                            layers.push_back(entry ? entry->tag : nullptr);
                            hasEntry = hasEntry || (entry && entry->tag);
                        }
                        if (!hasEntry) continue;
                        const int worldY = position.y + y;
                        if (!replaceNonAirBlocks && target->is_block_column_non_air(x - baseX, worldY, z - baseZ)) continue;
                        if (!target->replace_block_column(x - baseX, worldY, z - baseZ, layers, air.get()))
                            return fail(QCoreApplication::translate("BlockVolumeOperator", "Could not replace a target block column."));
                        acceptedColumns.emplace(x, worldY, z);
                        changed = true;
                    }
                }
            }

            for (size_t i = 0; i < structure.block_entity_count(); ++i) {
                const auto* entity = structure.block_entities()[i];
                if (!entity) continue;
                const auto local = structure.block_entity_local_position(i);
                const int worldX = position.x + local.x;
                const int worldY = position.y + local.y;
                const int worldZ = position.z + local.z;
                if (worldX < x0 || worldX >= x1 || worldZ < z0 || worldZ >= z1) continue;
                if (!acceptedColumns.contains({worldX, worldY, worldZ})) continue;
                target->set_block_entity(worldX - baseX, worldY, worldZ - baseZ, entity);
                importedBlockEntityPositions.emplace(worldX, worldY, worldZ);
                changed = true;
            }

            if (importEntities) {
                for (const auto* entity : structure.entities()) {
                    const auto entityPosition = bl::actor::position_from_nbt(entity);
                    if (!entityPosition) continue;
                    const bl::vec3 sourcePosition = *entityPosition;
                    const bl::vec3 world{sourcePosition.x + delta.x, sourcePosition.y + delta.y, sourcePosition.z + delta.z};
                    const bl::block_pos block{static_cast<int>(std::floor(world.x)), static_cast<int>(std::floor(world.y)),
                                              static_cast<int>(std::floor(world.z))};
                    if (!placedBounds.contains(block)) continue;
                    const auto entityChunk = block.to_chunk_pos();
                    if (entityChunk.x != cp.x || entityChunk.z != cp.z) continue;
                    if (!target->add_actor(loader.level(), entity, world)) {
                        LOG_F(WARNING, "BlockVolumeOperator: skipping a structure entity with no usable id");
                        continue;
                    }
                    changed = true;
                }
            }

            for (const auto& [worldX, worldY, worldZ] : acceptedColumns) {
                if (importedBlockEntityPositions.contains({worldX, worldY, worldZ})) continue;
                target->remove_block_entity(worldX - baseX, worldY, worldZ - baseZ);
            }

            if (!changed) continue;
            edited.push_back(cp);
            writeBatch.push_back(target->to_raw_chunk());
            if (writeBatch.size() >= kWriteBatchSize && !flushBatch())
                return fail(QCoreApplication::translate("BlockVolumeOperator", "Could not update the in-memory chunk cache."));
        }
    }

    if (edited.empty())
        return fail(QCoreApplication::translate("BlockVolumeOperator", "The structure did not change any target blocks."));
    if (!flushBatch())
        return fail(QCoreApplication::translate("BlockVolumeOperator", "Could not update the in-memory chunk cache."));

    loader.invalidateRegionTiles(edited);
    LOG_F(INFO, "BlockVolumeOperator: imported mcstructure (%d x %d x %d) at (%d, %d, %d) into %llu chunks",
          size.x, size.y, size.z, position.x, position.y, position.z, static_cast<unsigned long long>(edited.size()));
    result.success = true;
    result.error.clear();
    return result;
}
'''
terrain_anchor = """            const int baseX = cp.x * 16;
            const int baseZ = cp.z * 16;
            bool changed = false;
"""
terrain_code = r"""
            if (conformTerrain) {
                const int radius = std::clamp(blendRadius, 0, 64);
                auto makeTerrainBlock = [](std::string_view name) {
                    auto block = std::make_unique<bl::nbt::compound_tag>("");
                    block->put(new bl::nbt::string_tag("name", std::string(name)));
                    return block;
                };
                const auto dirt = makeTerrainBlock("minecraft:dirt");
                const auto isNatural = [](std::string_view name) {
                    static const std::set<std::string_view> names{
                        "minecraft:grass_block", "minecraft:dirt", "minecraft:coarse_dirt",
                        "minecraft:rooted_dirt", "minecraft:coarse_dirt", "minecraft:podzol",
                        "minecraft:mycelium", "minecraft:stone", "minecraft:granite", "minecraft:diorite",
                        "minecraft:andesite", "minecraft:deepslate", "minecraft:tuff", "minecraft:calcite",
                        "minecraft:sand", "minecraft:red_sand", "minecraft:gravel", "minecraft:clay",
                        "minecraft:mud", "minecraft:sandstone", "minecraft:red_sandstone", "minecraft:snow_block",
                        "minecraft:netherrack", "minecraft:end_stone", "minecraft:soul_sand", "minecraft:soul_soil",
                        "minecraft:basalt", "minecraft:blackstone", "minecraft:terracotta", "minecraft:packed_mud"
                    };
                    return names.contains(name);
                };
                const int tx0 = std::max(position.x - radius, baseX);
                const int tx1 = std::min(position.x + size.x + radius, baseX + 16);
                const int tz0 = std::max(position.z - radius, baseZ);
                const int tz1 = std::min(position.z + size.z + radius, baseZ + 16);
                const auto [chunkMinY, chunkMaxY] = target->get_y_range();
                for (int wx = tx0; wx < tx1; ++wx) {
                    for (int wz = tz0; wz < tz1; ++wz) {
                        const int sx = std::clamp(wx - position.x, 0, size.x - 1);
                        const int sz = std::clamp(wz - position.z, 0, size.z - 1);
                        int bottomY = -1;
                        for (int sy = 0; sy < size.y && bottomY < 0; ++sy) {
                            for (int layer = 0; layer < static_cast<int>(structure.layer_count()); ++layer) {
                                const auto* entry = structure.block_at(layer, sx, sy, sz);
                                if (entry && entry->tag && !isAirBlockName(entry->name) &&
                                    !bl::is_structure_void_block_name(entry->name)) {
                                    bottomY = sy;
                                    break;
                                }
                            }
                        }
                        if (bottomY < 0) continue;
                        const bool inside = wx >= position.x && wx < position.x + size.x &&
                                            wz >= position.z && wz < position.z + size.z;
                        const int dx = wx < position.x ? position.x - wx :
                                       (wx >= position.x + size.x ? wx - (position.x + size.x - 1) : 0);
                        const int dz = wz < position.z ? position.z - wz :
                                       (wz >= position.z + size.z ? wz - (position.z + size.z - 1) : 0);
                        const double distance = std::sqrt(static_cast<double>(dx * dx + dz * dz));
                        if (!inside && (radius == 0 || distance > radius)) continue;
                        const int lx = wx - baseX;
                        const int lz = wz - baseZ;
                        const auto [topY, solidY] = target->get_top_y(lx, lz, chunkMaxY);
                        if (solidY < chunkMinY) continue;
                        const int desiredEdgeY = position.y + bottomY - 1;
                        const double t = inside ? 0.0 : std::clamp(distance / static_cast<double>(radius), 0.0, 1.0);
                        const double smooth = t * t * (3.0 - 2.0 * t);
                        const int desiredY = inside ? desiredEdgeY :
                            static_cast<int>(std::lround(solidY + (desiredEdgeY - solidY) * (1.0 - smooth)));
                        if (desiredY == solidY) continue;
                        bool safe = true;
                        if (desiredY < solidY) {
                            for (int y = desiredY + 1; y <= std::max(topY, solidY); ++y) {
                                const auto& name = target->get_block_name(lx, y, lz);
                                if (!isAirBlockName(name) && !isNatural(name)) { safe = false; break; }
                            }
                            if (safe) {
                                for (int y = desiredY + 1; y <= std::max(topY, solidY); ++y)
                                    target->set_block(lx, y, lz, air.get(), 0);
                            }
                        } else {
                            for (int y = solidY; y <= topY; ++y) {
                                const auto& name = target->get_block_name(lx, y, lz);
                                if (!isAirBlockName(name) && !isNatural(name)) { safe = false; break; }
                            }
                            if (safe) {
                                const auto* oldSurface = target->get_block_raw(lx, solidY, lz, 0);
                                std::unique_ptr<bl::nbt::compound_tag> surfaceCopy(
                                    oldSurface ? new bl::nbt::compound_tag(*oldSurface) : nullptr);
                                for (int y = solidY + 1; y < desiredY; ++y)
                                    target->set_block(lx, y, lz, dirt.get(), 0);
                                target->set_block(lx, desiredY, lz, surfaceCopy ? surfaceCopy.get() : dirt.get(), 0);
                            }
                        }
                        if (safe) changed = true;
                    }
                }
            }
"""
if terrain_anchor not in replacement:
    raise SystemExit("bounded placement insertion anchor missing")
replacement = replacement.replace(terrain_anchor, terrain_anchor + terrain_code, 1)

target.write_text(source[:start] + replacement + source[end:], encoding="utf-8")
print("mcstructure import now processes destination chunks individually and writes batches of four.")
