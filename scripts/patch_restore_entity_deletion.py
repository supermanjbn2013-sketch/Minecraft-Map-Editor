#!/usr/bin/env python3
"""Restore selected-chunk entity deletion after bounded placement patching."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "upstream/BedrockMap/src/loader/blockvolumeoperator.cpp"
source = TARGET.read_text(encoding="utf-8")
marker = "bool BlockVolumeOperator::deleteWorldBlocks(AsyncLevelLoader& loader, int dim, const bl::block_box& blockBounds, bool deleteEntities) {"
method = """bool BlockVolumeOperator::deleteWorldEntitiesInChunks(AsyncLevelLoader& loader, int dim, const QRegion& chunkRegion) {
    if (chunkRegion.isEmpty()) return false;
    const auto chunks = loadChunks(chunkRegion, loader, dim);
    if (chunks.empty()) return false;
    std::vector<bl::chunk_pos> edited;
    edited.reserve(chunks.size());
    for (const auto& [key, source] : chunks) {
        if (!source) continue;
        auto& actors = source->entities();
        if (actors.empty()) continue;
        for (auto* actor : actors) delete actor;
        actors.clear();
        loader.putRawChunk(source->to_raw_chunk());
        edited.emplace_back(key.first, key.second, dim);
    }
    if (edited.empty()) return false;
    loader.invalidateRegionTiles(edited);
    return true;
}

"""
if "BlockVolumeOperator::deleteWorldEntitiesInChunks" not in source:
    if marker not in source: raise SystemExit("deleteWorldBlocks insertion point not found.")
    source = source.replace(marker, method + marker, 1)
    TARGET.write_text(source, encoding="utf-8")
print("Selected-chunk entity deletion implementation is present.")
