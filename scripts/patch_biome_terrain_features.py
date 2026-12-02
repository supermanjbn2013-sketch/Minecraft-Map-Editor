#!/usr/bin/env python3
"""Improve Replace All Terrain with deterministic terrain noise, caves, ores and biome vegetation."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "upstream/BedrockMap/src/loader/blockvolumeoperator.cpp"

text = SOURCE.read_text(encoding="utf-8")
include_anchor = '#include <cmath>\n'
if '#include <cstdint>' not in text:
    if include_anchor not in text:
        raise SystemExit("Missing standard include insertion point")
    text = text.replace(include_anchor, include_anchor + '#include <cstdint>\n', 1)
if "BIOME_TERRAIN_FEATURES_V2" in text:
    print("Biome terrain feature generator already patched.")
    raise SystemExit(0)

anchor = '    const auto air = block("minecraft:air");\n'
if anchor not in text:
    raise SystemExit("Biome generator palette anchor not found")
text = text.replace(anchor, anchor + r'''
    // Stable coordinate hash: neighbouring chunks generate the same decisions at shared world coordinates.
    const auto hash3 = [](int x, int y, int z, std::uint32_t salt) -> std::uint32_t {
        std::uint32_t h = static_cast<std::uint32_t>(x) * 0x8DA6B343u;
        h ^= static_cast<std::uint32_t>(y) * 0xD8163841u;
        h ^= static_cast<std::uint32_t>(z) * 0xCB1AB31Fu;
        h ^= salt * 0x9E3779B9u;
        h ^= h >> 16; h *= 0x7FEB352Du;
        h ^= h >> 15; h *= 0x846CA68Bu;
        h ^= h >> 16;
        return h;
    };
    const auto smoothNoise = [&hash3](int x, int z, int scale, std::uint32_t salt) -> double {
        const int gx = x / scale;
        const int gz = z / scale;
        const double fx = static_cast<double>(x - gx * scale) / scale;
        const double fz = static_cast<double>(z - gz * scale) / scale;
        const auto sample = [&hash3](int sx, int sz, std::uint32_t seed) {
            return static_cast<double>(hash3(sx, 0, sz, seed) & 0xFFFFu) / 32767.5 - 1.0;
        };
        const double sx = fx * fx * (3.0 - 2.0 * fx);
        const double sz = fz * fz * (3.0 - 2.0 * fz);
        const double a = sample(gx, gz, salt);
        const double b = sample(gx + 1, gz, salt);
        const double c = sample(gx, gz + 1, salt);
        const double d = sample(gx + 1, gz + 1, salt);
        return (a * (1.0 - sx) + b * sx) * (1.0 - sz) + (c * (1.0 - sx) + d * sx) * sz;
    };
''', 1)

start = text.find('        for (int x = 0; x < 16; ++x) {', text.find('bool BlockVolumeOperator::regenerateBiomeTerrain'))
end = text.find('\n        source->compact();', start)
if start < 0 or end < 0:
    raise SystemExit("Biome terrain column-generation loop not found")

replacement = r'''        // BIOME_TERRAIN_FEATURES_V2
        for (int x = 0; x < 16; ++x) {
            for (int z = 0; z < 16; ++z) {
                const int wx = baseX + x;
                const int wz = baseZ + z;
                const double continental = smoothNoise(wx, wz, 112, 11) * 0.58 +
                                           smoothNoise(wx, wz, 48, 17) * 0.29 +
                                           smoothNoise(wx, wz, 19, 23) * 0.13;
                const double ridge = 1.0 - std::abs(smoothNoise(wx, wz, 76, 31));
                const double detail = smoothNoise(wx, wz, 13, 41) * 0.65 +
                                      smoothNoise(wx, wz, 7, 47) * 0.35;
                int surface = 70 + static_cast<int>(continental * (mountain ? 30.0 : 9.0) +
                                                     (mountain ? ridge * 10.0 : detail * 4.0));
                if (ocean) surface = 40 + static_cast<int>(continental * 5.0 + detail * 2.0);
                if (river) surface = 56 + static_cast<int>(detail * 2.0);
                if (swamp) surface = 62 + static_cast<int>(detail * 2.0);
                if (desert) surface = 69 + static_cast<int>(continental * 5.0 + detail * 3.0);
                if (badlands) surface = 75 + static_cast<int>(continental * 15.0 + ridge * 8.0);
                if (nether) surface = 48 + static_cast<int>(continental * 9.0 + detail * 4.0);
                if (end) surface = 62 + static_cast<int>(continental * 18.0 + ridge * 8.0);
                if (iceCave || sulfurCave || lushCave || dripstoneCave || deepDark)
                    surface = 38 + static_cast<int>(continental * 7.0 + detail * 3.0);
                surface = std::clamp(surface, minY + 8, maxY - 3);

                const bool endVoid = end && (smoothNoise(wx, wz, 52, 71) < -0.28);
                if (endVoid) continue;

                const bool coastalWet = ocean || river || swamp;
                const int sea = ocean ? 62 : river ? 61 : 63;
                for (int y = minY; y <= surface; ++y) {
                    const bl::nbt::compound_tag* chosen = block(stoneName);
                    if (y == minY) {
                        chosen = block("minecraft:bedrock");
                    } else {
                        // Cave pockets and winding tunnels are carved below the surface.
                        const double caveA = std::sin(wx * 0.071 + y * 0.113) *
                                             std::cos(wz * 0.067 - y * 0.097);
                        const double caveB = std::sin((wx + wz) * 0.037 + y * 0.061);
                        const bool cave = !end && y > minY + 5 && y < surface - 5 &&
                                          (caveA * 0.72 + caveB * 0.28) > 0.79;
                        if (cave) {
                            source->set_block(x, y, z, air);
                            continue;
                        }

                        // Sparse depth-banded ore veins, deterministic per world coordinate.
                        const std::uint32_t oreRoll = hash3(wx, y, wz, 101) % 10000u;
                        if (!nether && !end && y < surface - 5 && y > minY + 4) {
                            if (y < minY + 24 && oreRoll < 5u) chosen = block("minecraft:diamond_ore");
                            else if (y < minY + 48 && oreRoll < 17u) chosen = block("minecraft:redstone_ore");
                            else if (y < minY + 64 && oreRoll < 28u) chosen = block("minecraft:gold_ore");
                            else if (oreRoll < 48u) chosen = block("minecraft:iron_ore");
                            else if (oreRoll < 76u) chosen = block("minecraft:coal_ore");
                            else if (oreRoll < 86u) chosen = block("minecraft:copper_ore");
                        } else if (nether && y > minY + 4 && y < surface - 4 && oreRoll < 35u) {
                            chosen = block(biomeId == 178 ? "minecraft:nether_gold_ore" : "minecraft:quartz_ore");
                        }

                        if (mesa && y >= surface - 9) {
                            const int band = (y + static_cast<int>(hash3(wx, 0, wz, 131) % 9u)) % 5;
                            chosen = block(band == 0 ? "minecraft:yellow_terracotta" :
                                           band == 1 ? "minecraft:red_terracotta" :
                                           band == 2 ? "minecraft:white_terracotta" :
                                           band == 3 ? "minecraft:orange_terracotta" : "minecraft:brown_terracotta");
                        } else if (desert && y >= surface - 5) {
                            chosen = block(y >= surface - 2 ? "minecraft:sand" : "minecraft:sandstone");
                        } else if ((ocean || river) && y >= surface - 4) {
                            chosen = block(y == surface ? topName : "minecraft:gravel");
                        } else if (swamp && y >= surface - 4) {
                            chosen = block(y == surface ? "minecraft:mud" : "minecraft:clay");
                        } else if (mushroom && y >= surface - 4) {
                            chosen = block(y == surface ? "minecraft:mycelium" : "minecraft:dirt");
                        } else if (frozen && y >= surface - 4) {
                            chosen = block(y == surface ? "minecraft:snow" : "minecraft:dirt");
                        } else if (nether && y >= surface - 3) {
                            chosen = block(topName);
                        } else if (end) {
                            chosen = block("minecraft:end_stone");
                        } else if (y >= surface - 4) {
                            chosen = block(y == surface ? topName : "minecraft:dirt");
                        }
                    }
                    source->set_block(x, y, z, chosen);
                }

                if (coastalWet) {
                    for (int y = surface + 1; y <= std::min(sea, maxY); ++y)
                        source->set_block(x, y, z, block(frozen ? "minecraft:ice" : "minecraft:water"));
                } else if (nether && surface < 32) {
                    for (int y = surface + 1; y <= std::min(32, maxY); ++y)
                        source->set_block(x, y, z, block("minecraft:lava"));
                }

                // Surface features. All placement is deterministic and stays inside the selected chunk.
                const bool land = !coastalWet && !nether && !end &&
                                  !iceCave && !sulfurCave && !lushCave && !dripstoneCave && !deepDark;
                if (land && surface + 6 < maxY) {
                    const std::uint32_t flora = hash3(wx, surface, wz, 211);
                    const bool forest = biomeId == 4 || biomeId == 18 || biomeId == 27 || biomeId == 28 ||
                                        biomeId == 29 || biomeId == 132 || biomeId == 155 || biomeId == 156 ||
                                        biomeId == 157 || biomeId == 158 || biomeId == 159 || biomeId == 160 ||
                                        biomeId == 185 || biomeId == 195 || biomeId == 192 || biomeId == 193;
                    const bool snowyForest = biomeId == 30 || biomeId == 31 || biomeId == 26 || biomeId == 185;
                    const bool treeSite = forest ? (flora % 37u == 0u) :
                                          (mountain ? (flora % 190u == 0u) : (flora % 260u == 0u));
                    if (treeSite && surface > minY + 4) {
                        const std::string logName = biomeId == 192 ? "minecraft:cherry_log" :
                            biomeId == 193 ? "minecraft:pale_oak_log" :
                            snowyForest ? "minecraft:spruce_log" :
                            (flora & 1u) ? "minecraft:oak_log" : "minecraft:birch_log";
                        const std::string leafName = biomeId == 192 ? "minecraft:cherry_leaves" :
                            biomeId == 193 ? "minecraft:pale_oak_leaves" :
                            snowyForest ? "minecraft:spruce_leaves" :
                            (flora & 1u) ? "minecraft:oak_leaves" : "minecraft:birch_leaves";
                        const int trunkHeight = 4 + static_cast<int>((flora >> 8) % 3u);
                        for (int h = 1; h <= trunkHeight && surface + h < maxY; ++h)
                            source->set_block(x, surface + h, z, block(logName));
                        for (int dy = -2; dy <= 2; ++dy) {
                            for (int dx = -2; dx <= 2; ++dx) {
                                for (int dz = -2; dz <= 2; ++dz) {
                                    const int manhattan = std::abs(dx) + std::abs(dz) + (std::abs(dy) > 1 ? 1 : 0);
                                    const int yy = surface + trunkHeight + dy;
                                    if (manhattan <= 3 && yy > surface && yy < maxY &&
                                        (dx != 0 || dz != 0 || dy >= 0))
                                        source->set_block(x + dx >= 0 && x + dx < 16 ? x + dx : x,
                                                          yy,
                                                          z + dz >= 0 && z + dz < 16 ? z + dz : z,
                                                          block(leafName));
                                }
                            }
                        }
                    } else if (desert && flora % 43u == 0u) {
                        for (int h = 1; h <= 2 && surface + h < maxY; ++h)
                            source->set_block(x, surface + h, z, block("minecraft:cactus"));
                    } else if (flora % 5u == 0u && !frozen) {
                        source->set_block(x, surface + 1, z, block((flora & 3u) == 0u ? "minecraft:fern" : "minecraft:short_grass"));
                    } else if (frozen && flora % 9u == 0u) {
                        source->set_block(x, surface + 1, z, block("minecraft:snow"));
                    } else if (mushroom && flora % 31u == 0u) {
                        source->set_block(x, surface + 1, z, block("minecraft:red_mushroom"));
                    } else if (swamp && flora % 47u == 0u) {
                        source->set_block(x, surface + 1, z, block("minecraft:brown_mushroom"));
                    }
                }
            }
        }
'''
text = text[:start] + replacement + text[end:]
SOURCE.write_text(text, encoding="utf-8")
print("Added deterministic multi-scale terrain, cave carving, depth-banded ores and biome surface vegetation.")
