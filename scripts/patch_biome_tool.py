#!/usr/bin/env python3
"""Add versioned biome registry entries and two explicit biome application modes."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"
LEVEL = UP / "bedrock-level"

def replace_once(path: Path, old: str, new: str):
    source = path.read_text(encoding="utf-8")
    if new in source:
        print(f"Already patched: {path.relative_to(ROOT)}")
        return
    if old not in source:
        raise SystemExit(f"Patch context missing in {path}: {old[:100]!r}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8")
    print(f"Patched: {path.relative_to(ROOT)}")

# Mojang's 1.26.50.4 biome registry IDs. Keep the 26.60 Ice Caves preview
# entry separately marked in the picker.
enum_file = LEVEL / "src/include/data_3d.h"
replace_once(enum_file,
"""        lofty_peaks                      = 182,
        snow_capped_peaks                = 183,
        snowy_slopes                     = 184,
        mountain_grove                   = 185,
        mountain_meadow                  = 186,
        lush_caves                       = 187,
        dripstone_caves                  = 188,
        stony_peaks                      = 189,
        deep_dark                        = 190,
        mangrove_swamp                   = 191,
        cherry_groves                    = 192,
// 1.21
        pale_garden                      = 193,
        none                             = 255,""",
"""        jagged_peaks                     = 182,
        frozen_peaks                     = 183,
        snowy_slopes                     = 184,
        grove                            = 185,
        meadow                           = 186,
        lush_caves                       = 187,
        dripstone_caves                  = 188,
        stony_peaks                      = 189,
        deep_dark                        = 190,
        mangrove_swamp                   = 191,
        cherry_grove                     = 192,
        pale_garden                      = 193,
        sulfur_caves                     = 194,
        dappled_forest                   = 195,
        ice_caves                        = 196, // 26.60 preview only
        none                             = 255,""")

# Extend the palette with correct registry names/IDs and useful map colours.
color_file = LEVEL / "data/biome_color.json"
colors = json.loads(color_file.read_text(encoding="utf-8"))
renames = {
    "lofty_peaks": "jagged_peaks",
    "snow_capped_peaks": "frozen_peaks",
    "mountain_grove": "grove",
    "mountain_meadow": "meadow",
    "cherry_groves": "cherry_grove",
}
for old, new in renames.items():
    if old in colors and new not in colors:
        colors[new] = colors.pop(old)
    if new in colors:
        ids = {"jagged_peaks":182,"frozen_peaks":183,"grove":185,"meadow":186,"cherry_grove":192}
        colors[new]["id"] = ids[new]
colors.update({
    "sulfur_caves": {"id":194,"rgb":"#B5A34B","grass":"#8EB971","leaves":"#71A74D"},
    "dappled_forest": {"id":195,"rgb":"#8C6846","grass":"#8E9C59","leaves":"#9A764B"},
    "ice_caves": {"id":196,"rgb":"#A8DDEB","grass":"#8EB971","leaves":"#71A74D"}
})
color_file.write_text(json.dumps(colors, indent=2) + "\n", encoding="utf-8")

# The selected chunk biome picker now exposes only the biome family for the
# active dimension, while retaining preview metadata for Ice Caves.
controller_cpp = UP / "src/controller/mapcontroller.cpp"
replace_once(controller_cpp,
"""        if constexpr (entry != bl::biome::none) {
            QVariantMap item;
            item.insert(QStringLiteral("value"), static_cast<int>(entry));
            item.insert(QStringLiteral("name"), QString::fromStdString(bl::get_biome_name(entry)));""",
"""        if constexpr (entry != bl::biome::none) {
            const int id = static_cast<int>(entry);
            const int activeDimension = dimension();
            const bool netherBiome = id == 8 || (id >= 178 && id <= 181);
            const bool endBiome = id == 9;
            if ((activeDimension == 0 && (netherBiome || endBiome)) ||
                (activeDimension == 1 && !netherBiome) ||
                (activeDimension == 2 && !endBiome))
                return;
            QVariantMap item;
            item.insert(QStringLiteral("value"), id);
            QString displayName = QString::fromStdString(bl::get_biome_name(entry));
            if (entry == bl::biome::ice_caves)
                displayName += QStringLiteral(" (Preview only - 26.60)");
            item.insert(QStringLiteral("name"), displayName);""")

# Add an explicit terrain replacement path alongside the existing metadata-only path.
block_header = UP / "src/include/loader/blockvolumeoperator.h"
replace_once(block_header, """#include "bedrock_key.h"\n""", """#include "bedrock_key.h"\n#include "data_3d.h"\n""")
replace_once(block_header,
"""    static bool deleteWorldBlocks(AsyncLevelLoader& loader, int dim, const bl::block_box& blockBounds, bool deleteEntities = false);
};""",
"""    static bool deleteWorldBlocks(AsyncLevelLoader& loader, int dim, const bl::block_box& blockBounds, bool deleteEntities = false);

    /// Replace every block in the selected chunks with newly generated biome terrain,
    /// then write the selected biome into the chunk biome data.
    static bool regenerateBiomeTerrain(AsyncLevelLoader& loader, int dim, const QRegion& chunkRegion, bl::biome biome);
};""")

block_cpp = UP / "src/loader/blockvolumeoperator.cpp"
replace_once(block_cpp,
"""bool BlockVolumeOperator::deleteWorldBlocks(AsyncLevelLoader& loader, int dim, const bl::block_box& blockBounds, bool deleteEntities) {
    if (!blockBounds.is_valid()) return false;
    return deleteBlocksInRegion(chunkRegionForBounds(blockBounds), loader, dim, blockBounds, deleteEntities);
}
""",
r'''bool BlockVolumeOperator::deleteWorldBlocks(AsyncLevelLoader& loader, int dim, const bl::block_box& blockBounds, bool deleteEntities) {
    if (!blockBounds.is_valid()) return false;
    return deleteBlocksInRegion(chunkRegionForBounds(blockBounds), loader, dim, blockBounds, deleteEntities);
}

bool BlockVolumeOperator::regenerateBiomeTerrain(AsyncLevelLoader& loader, int dim, const QRegion& chunkRegion, bl::biome biome) {
    if (chunkRegion.isEmpty() || dim < 0 || dim > 2) return false;

    const auto chunks = loadChunks(chunkRegion, loader, dim);
    size_t expected = 0;
    for (const auto& rect : chunkRegion) expected += static_cast<size_t>(rect.width()) * static_cast<size_t>(rect.height());
    if (chunks.size() != expected) {
        LOG_F(WARNING, "Biome regeneration aborted: %llu of %llu selected chunks could be loaded",
              static_cast<unsigned long long>(chunks.size()), static_cast<unsigned long long>(expected));
        return false;
    }

    std::map<std::string, std::unique_ptr<bl::nbt::compound_tag>> palette;
    auto block = [&palette](const std::string& name) -> const bl::nbt::compound_tag* {
        auto it = palette.find(name);
        if (it == palette.end()) {
            auto tag = std::make_unique<bl::nbt::compound_tag>("");
            tag->put(new bl::nbt::string_tag("name", name));
            it = palette.emplace(name, std::move(tag)).first;
        }
        return it->second.get();
    };
    const auto air = block("minecraft:air");
    const int biomeId = static_cast<int>(biome);
    const bool nether = dim == 1;
    const bool end = dim == 2;
    const bool ocean = !nether && !end &&
        (biomeId == 0 || biomeId == 10 || biomeId == 24 || biomeId == 40 || biomeId == 41 ||
         biomeId == 42 || biomeId == 43 || biomeId == 44 || biomeId == 45 || biomeId == 46 || biomeId == 47);
    const bool river = biomeId == 7 || biomeId == 11;
    const bool desert = biomeId == 2 || biomeId == 17 || biomeId == 130;
    const bool badlands = biomeId == 37 || biomeId == 38 || biomeId == 39 || biomeId == 165 || biomeId == 166 || biomeId == 167;
    const bool frozen = biomeId == 10 || biomeId == 11 || biomeId == 12 || biomeId == 13 || biomeId == 26 ||
                        biomeId == 30 || biomeId == 31 || biomeId == 44 || biomeId == 45 || biomeId == 46 ||
                        biomeId == 47 || biomeId == 140 || biomeId == 183 || biomeId == 184 || biomeId == 185 ||
                        biomeId == 196;
    const bool swamp = biomeId == 6 || biomeId == 134 || biomeId == 191;
    const bool mountain = biomeId == 3 || biomeId == 13 || biomeId == 34 || biomeId == 131 || biomeId == 162 ||
                          biomeId == 182 || biomeId == 183 || biomeId == 184 || biomeId == 185 || biomeId == 186 || biomeId == 189;
    const bool mushroom = biomeId == 14 || biomeId == 15;
    const bool mesa = badlands;
    const bool iceCave = biomeId == 196;
    const bool sulfurCave = biomeId == 194;
    const bool lushCave = biomeId == 187;
    const bool dripstoneCave = biomeId == 188;
    const bool deepDark = biomeId == 190;

    const std::string stoneName = nether ? "minecraft:netherrack" : (end ? "minecraft:end_stone" : "minecraft:stone");
    const std::string topName = nether
        ? (biomeId == 178 ? "minecraft:soul_sand" : biomeId == 179 ? "minecraft:crimson_nylium" :
           biomeId == 180 ? "minecraft:warped_nylium" : biomeId == 181 ? "minecraft:basalt" : "minecraft:netherrack")
        : end ? "minecraft:end_stone"
        : iceCave ? "minecraft:packed_ice"
        : sulfurCave ? "minecraft:sulfur"
        : lushCave ? "minecraft:moss_block"
        : dripstoneCave ? "minecraft:dripstone_block"
        : deepDark ? "minecraft:sculk"
        : ocean ? "minecraft:sand"
        : river ? "minecraft:gravel"
        : desert ? "minecraft:sand"
        : mesa ? "minecraft:red_sand"
        : swamp ? "minecraft:mud"
        : mushroom ? "minecraft:mycelium"
        : frozen ? "minecraft:snow"
        : "minecraft:grass_block";

    std::vector<bl::raw_chunk> staged;
    std::vector<bl::chunk_pos> edited;
    staged.reserve(chunks.size());
    edited.reserve(chunks.size());

    for (const auto& [key, source] : chunks) {
        if (!source) return false;
        const auto [minY, maxY] = source->get_y_range();
        if (maxY < minY || maxY - minY < 8) {
            LOG_F(WARNING, "Biome regeneration aborted: chunk (%d,%d) has no usable vertical range", key.first, key.second);
            return false;
        }

        const int baseX = key.first * 16;
        const int baseZ = key.second * 16;
        source->fill_blocks({{0, minY, 0}, {16, maxY + 1, 16}}, air);

        // Remove block entities belonging to the terrain being replaced.
        auto& blockEntities = source->block_entities();
        for (auto* entity : blockEntities) delete entity;
        blockEntities.clear();

        for (int x = 0; x < 16; ++x) {
            for (int z = 0; z < 16; ++z) {
                const int wx = baseX + x;
                const int wz = baseZ + z;
                const double broad = std::sin(wx * 0.021) * 0.58 + std::cos(wz * 0.019) * 0.52;
                const double detail = std::sin((wx + wz) * 0.083) * 0.28 + std::cos((wx - wz) * 0.071) * 0.22;
                int surface = 70 + static_cast<int>(broad * (mountain ? 24.0 : 7.0) + detail * (mountain ? 8.0 : 4.0));
                if (ocean) surface = 42 + static_cast<int>(broad * 4.0 + detail * 2.0);
                if (river) surface = 57 + static_cast<int>(detail * 2.0);
                if (swamp) surface = 62 + static_cast<int>(detail * 2.0);
                if (nether) surface = 48 + static_cast<int>(broad * 7.0 + detail * 3.0);
                if (end) surface = 62 + static_cast<int>(broad * 13.0 + detail * 6.0);
                if (iceCave || sulfurCave || lushCave || dripstoneCave || deepDark)
                    surface = 38 + static_cast<int>(broad * 5.0 + detail * 3.0);
                surface = std::clamp(surface, minY + 3, maxY - 2);

                const bool endVoid = end && (std::sin(wx * 0.031) + std::cos(wz * 0.027) < -0.45);
                if (endVoid) continue;

                for (int y = minY; y <= surface; ++y) {
                    const bl::nbt::compound_tag* chosen = block(stoneName);
                    if (y == minY) {
                        chosen = block("minecraft:bedrock");
                    } else if (mesa && y >= surface - 5) {
                        const int band = (wx * 3 + wz * 5 + y) & 3;
                        chosen = block(band == 0 ? "minecraft:orange_terracotta" :
                                       band == 1 ? "minecraft:yellow_terracotta" :
                                       band == 2 ? "minecraft:red_terracotta" : "minecraft:orange_terracotta");
                    } else if (desert && y >= surface - 4) {
                        chosen = block(y == surface ? "minecraft:sand" : "minecraft:sandstone");
                    } else if ((ocean || river) && y >= surface - 3) {
                        chosen = block(y == surface ? topName : "minecraft:gravel");
                    } else if (swamp && y >= surface - 3) {
                        chosen = block(y == surface ? "minecraft:mud" : "minecraft:clay");
                    } else if (mushroom && y >= surface - 3) {
                        chosen = block(y == surface ? "minecraft:mycelium" : "minecraft:dirt");
                    } else if (frozen && y >= surface - 3) {
                        chosen = block(y == surface ? "minecraft:snow" : "minecraft:dirt");
                    } else if (nether && y >= surface - 2) {
                        chosen = block(topName);
                    } else if (end) {
                        chosen = block("minecraft:end_stone");
                    } else if (y >= surface - 3) {
                        chosen = block(y == surface ? topName : "minecraft:dirt");
                    }
                    source->set_block(x, y, z, chosen);
                }

                if (ocean || river || swamp) {
                    const int sea = ocean ? 62 : river ? 61 : 63;
                    for (int y = surface + 1; y <= std::min(sea, maxY); ++y)
                        source->set_block(x, y, z, block(frozen ? "minecraft:ice" : "minecraft:water"));
                } else if (nether && surface < 32) {
                    for (int y = surface + 1; y <= std::min(32, maxY); ++y)
                        source->set_block(x, y, z, block("minecraft:lava"));
                }
            }
        }

        source->compact();
        staged.push_back(source->to_raw_chunk());
        edited.emplace_back(key.first, key.second, dim);
    }

    if (staged.size() != expected || !loader.putRawChunks(staged)) return false;
    for (const auto& cp : edited) {
        if (!loader.setRawChunkBiome(cp, biome)) return false;
    }
    loader.invalidateRegionTiles(edited);
    return true;
}
''')

# Chunk operator exposes the regeneration operation to the controller.
chunk_header = UP / "src/include/loader/chunkoperator.h"
replace_once(chunk_header,
"""    static bool setRegionBiome(const QRegion& chunkRegion, AsyncLevelLoader& loader, bl::biome biome, int dim,
                               bool invalidate_tiles = true);
};""",
"""    static bool setRegionBiome(const QRegion& chunkRegion, AsyncLevelLoader& loader, bl::biome biome, int dim,
                               bool invalidate_tiles = true);
    static bool regenerateRegionBiome(const QRegion& chunkRegion, AsyncLevelLoader& loader, bl::biome biome, int dim,
                                      bool invalidate_tiles = true);
};""")
chunk_cpp = UP / "src/loader/chunkoperator.cpp"
replace_once(chunk_cpp,
"""#include "loader/chunkoperator.h"
""",
"""#include "loader/chunkoperator.h"
#include "loader/blockvolumeoperator.h"
""")
replace_once(chunk_cpp,
"""bool ChunkOperator::setRegionBiome(const QRegion& chunkRegion, AsyncLevelLoader& loader, bl::biome biome, int dim, bool invalidate_tiles) {
    bool success = true;
    forEachChunkInRegion(chunkRegion, dim, [&](const bl::chunk_pos& cp) { success = loader.setRawChunkBiome(cp, biome) && success; });
    if (invalidate_tiles) loader.invalidateRegionTiles(chunkRegion, dim);
    return success;
}
""",
"""bool ChunkOperator::setRegionBiome(const QRegion& chunkRegion, AsyncLevelLoader& loader, bl::biome biome, int dim, bool invalidate_tiles) {
    bool success = true;
    forEachChunkInRegion(chunkRegion, dim, [&](const bl::chunk_pos& cp) { success = loader.setRawChunkBiome(cp, biome) && success; });
    if (invalidate_tiles) loader.invalidateRegionTiles(chunkRegion, dim);
    return success;
}

bool ChunkOperator::regenerateRegionBiome(const QRegion& chunkRegion, AsyncLevelLoader& loader, bl::biome biome, int dim,
                                          bool invalidate_tiles) {
    const bool success = BlockVolumeOperator::regenerateBiomeTerrain(loader, dim, chunkRegion, biome);
    if (success && invalidate_tiles) loader.invalidateRegionTiles(chunkRegion, dim);
    return success;
}
""")

# Add the mode parameter to the QML-facing controller.
controller_header = UP / "src/include/controller/mapcontroller.h"
replace_once(controller_header,
"""    Q_INVOKABLE bool setSelectionBiomeAsync(int biome);""",
"""    Q_INVOKABLE bool setSelectionBiomeAsync(int biome, int mode);""")
replace_once(controller_cpp,
"""bool MapController::setSelectionBiomeAsync(int biome) {
    if (!magic_enum::enum_contains<bl::biome>(biome) || biome == static_cast<int>(bl::biome::none)) return false;
    const auto selected_biome = static_cast<bl::biome>(biome);
    return startSelectionOperation([selected_biome](AsyncLevelLoader& loader, const QRegion& region, int dimension) {
        const bool success = ChunkOperator::setRegionBiome(region, loader, selected_biome, dimension, false);
        return SelectionOperationResult::refreshSelection(
            success, success ? QString() : QStringLiteral("The biome could not be applied to every selected chunk."));
    });
}""",
"""bool MapController::setSelectionBiomeAsync(int biome, int mode) {
    if (!magic_enum::enum_contains<bl::biome>(biome) || biome == static_cast<int>(bl::biome::none) || (mode != 0 && mode != 1))
        return false;
    const auto selected_biome = static_cast<bl::biome>(biome);
    return startSelectionOperation([selected_biome, mode](AsyncLevelLoader& loader, const QRegion& region, int dimension) {
        const bool success = mode == 0
            ? ChunkOperator::setRegionBiome(region, loader, selected_biome, dimension, false)
            : ChunkOperator::regenerateRegionBiome(region, loader, selected_biome, dimension, false);
        const QString error = success ? QString() : (mode == 0
            ? QStringLiteral("The biome could not be applied to every selected chunk.")
            : QStringLiteral("Terrain replacement failed. No success is reported for an incomplete selection."));
        return SelectionOperationResult::refreshSelection(success, error);
    });
}""")

# QML dialog: two clearly separate actions, both use the same selected biome.
dialog = UP / "src/qml/MapBiomeDialog.qml"
replace_once(dialog, """    preferredHeight: Theme.ui(420)""", """    preferredHeight: Theme.ui(470)""")
replace_once(dialog, """    signal biomeAccepted(int value)""", """    signal biomeAccepted(int value, int mode)""")
replace_once(dialog,
"""    function acceptSelection() {
        if (biomeList.currentIndex < 0 || biomeList.currentIndex >= options.length)
            return
        biomeAccepted(Number(options[biomeList.currentIndex].value))
        close()
    }""",
"""    function acceptSelection(mode) {
        if (biomeList.currentIndex < 0 || biomeList.currentIndex >= options.length)
            return
        biomeAccepted(Number(options[biomeList.currentIndex].value), mode)
        close()
    }""")
replace_once(dialog,
"""            AppButton {
                text: qsTr("Apply")
                primary: true
                onClicked: root.acceptSelection()
            }""",
"""            AppButton {
                text: qsTr("Preserve blocks")
                onClicked: root.acceptSelection(0)
            }

            AppButton {
                text: qsTr("Replace terrain")
                primary: true
                onClicked: root.acceptSelection(1)
            }""")
replace_once(dialog,
"""    contentItem: ColumnLayout {
        spacing: Theme.gapMedium""",
"""    contentItem: ColumnLayout {
        spacing: Theme.gapMedium""")

map_canvas = UP / "src/qml/MapCanvas.qml"
replace_once(map_canvas,
"""        onBiomeAccepted: function (value) {
            if (canvas.controller && canvas.controller.setSelectionBiomeAsync(value))
                canvas.operationText = qsTr("Applying biome…")
        }""",
"""        onBiomeAccepted: function (value, mode) {
            if (canvas.controller && canvas.controller.setSelectionBiomeAsync(value, mode))
                canvas.operationText = mode === 0 ? qsTr("Applying biome while preserving blocks…")
                                                  : qsTr("Replacing selected terrain with the chosen biome…")
        }""")

print("Biome registry, dimension-aware picker, preserve mode, and terrain replacement mode patched.")
