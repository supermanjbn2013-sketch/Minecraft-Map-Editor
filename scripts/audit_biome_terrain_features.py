#!/usr/bin/env python3
"""Verify Replace All Terrain includes terrain, underground and surface feature generation."""
from pathlib import Path
p = Path(__file__).resolve().parents[1] / "upstream/BedrockMap/src/loader/blockvolumeoperator.cpp"
s = p.read_text(encoding="utf-8")
checks = [
    "BIOME_TERRAIN_FEATURES_V2",
    "smoothNoise(wx, wz, 112",
    "const bool cave =",
    "minecraft:diamond_ore",
    "minecraft:iron_ore",
    "minecraft:nether_gold_ore",
    "const bool treeSite",
    "minecraft:cherry_log",
    "minecraft:pale_oak_log",
    "minecraft:cactus",
    "minecraft:short_grass",
    "source->fill_blocks",
    "loader.putRawChunks(staged)",
    "bl::set_raw_chunk_biome(raw, biome)",
]
missing = [x for x in checks if x not in s]
if missing:
    raise SystemExit("Terrain replacement feature audit failed: " + ", ".join(missing))
print(f"Terrain replacement feature audit passed {len(checks)} checks.")
