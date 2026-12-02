#!/usr/bin/env python3
"""Verify biome replacement stages terrain and biome metadata before one bulk publish."""
from pathlib import Path

p = Path(__file__).resolve().parents[1] / "upstream/BedrockMap/src/loader/blockvolumeoperator.cpp"
s = p.read_text(encoding="utf-8")
start = s.find("bool BlockVolumeOperator::regenerateBiomeTerrain")
end = s.find("\n}", start)
if start < 0 or end < 0:
    raise SystemExit("Biome regeneration function not found")
fn = s[start:end]
checks = [
    "if (chunks.empty())",
    "QRegion can include gaps or ungenerated chunks",
    "auto raw = source->to_raw_chunk();",
    "bl::set_raw_chunk_biome(raw, biome)",
    "staged.push_back(std::move(raw));",
    "if (staged.empty() || !loader.putRawChunks(staged)) return false;",
    "loader.invalidateRegionTiles(edited);",
]
missing = [x for x in checks if x not in fn]
for forbidden in [
    "chunks.size() != expected",
    "for (const auto& cp : edited)",
    "loader.setRawChunkBiome(cp, biome)",
]:
    if forbidden in fn:
        missing.append("unexpected old failure-prone path: " + forbidden)
if missing:
    raise SystemExit("Biome runtime failure audit failed: " + ", ".join(missing))
print(f"Biome runtime failure audit passed {len(checks)} checks.")
