#!/usr/bin/env python3
"""Make selected-area biome replacement tolerate sparse selections and stage biome metadata atomically."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "upstream/BedrockMap/src/loader/blockvolumeoperator.cpp"
text = SOURCE.read_text(encoding="utf-8")

old = """    size_t expected = 0;
    for (const auto& rect : chunkRegion) expected += static_cast<size_t>(rect.width()) * static_cast<size_t>(rect.height());
    if (chunks.size() != expected) {
        LOG_F(WARNING, "Biome regeneration aborted: %llu of %llu selected chunks could be loaded",
              static_cast<unsigned long long>(chunks.size()), static_cast<unsigned long long>(expected));
        return false;
    }
"""
new = """    // QRegion can include gaps or ungenerated chunks. Replace every existing
    // selected chunk; do not fail merely because an empty map cell has no chunk.
    if (chunks.empty()) {
        LOG_F(WARNING, "Biome regeneration aborted: no existing chunks in the selected area");
        return false;
    }
"""
if new not in text:
    if old not in text:
        raise SystemExit("Could not find selected-chunk completeness check")
    text = text.replace(old, new, 1)

old = """        staged.push_back(source->to_raw_chunk());
        edited.emplace_back(key.first, key.second, dim);
"""
new = """        auto raw = source->to_raw_chunk();
        // Prepare and validate the biome payload before publishing any changed
        // chunks to the loader. This prevents a late biome-write failure from
        // leaving terrain replaced while reporting the operation as failed.
        if (!bl::set_raw_chunk_biome(raw, biome)) {
            LOG_F(WARNING, "Biome regeneration aborted: could not encode biome metadata for chunk (%d,%d)",
                  key.first, key.second);
            return false;
        }
        staged.push_back(std::move(raw));
        edited.emplace_back(key.first, key.second, dim);
"""
if new not in text:
    if old not in text:
        raise SystemExit("Could not find staged raw-chunk insertion")
    text = text.replace(old, new, 1)

old = """    if (staged.size() != expected || !loader.putRawChunks(staged)) return false;
    for (const auto& cp : edited) {
        if (!loader.setRawChunkBiome(cp, biome)) return false;
    }
    loader.invalidateRegionTiles(edited);
"""
new = """    if (staged.empty() || !loader.putRawChunks(staged)) return false;
    loader.invalidateRegionTiles(edited);
"""
if new not in text:
    if old not in text:
        raise SystemExit("Could not find post-write biome update block")
    text = text.replace(old, new, 1)

SOURCE.write_text(text, encoding="utf-8")
print("Biome replacement now skips absent chunks and validates biome metadata before publishing staged terrain.")
