#!/usr/bin/env python3
"""Audit bounded-memory mcstructure placement."""
from pathlib import Path

source = (Path(__file__).resolve().parents[1] / "upstream/BedrockMap/src/loader/blockvolumeoperator.cpp").read_text(encoding="utf-8")
start = source.index("BlockVolumeMutationResult BlockVolumeOperator::importMcstructureIntoWorld(")
end = source.index("\nbool BlockVolumeOperator::deleteWorldBlocks(", start)
body = source[start:end]
checks = {
    "four-chunk bounded write batch": "constexpr size_t kWriteBatchSize = 4;" in body,
    "single destination chunk object": "auto target = std::make_unique<bl::chunk>(cp);" in body,
    "no all-target chunk map": "std::map<bl::chunk_pos, std::unique_ptr<bl::chunk>> targets" not in body,
    "no second full-area staging vector": "std::vector<bl::raw_chunk> staged" not in body,
    "chunk-local block tracking": "std::set<std::tuple<int, int, int>> acceptedColumns;" in body,
    "bounded incremental writes": "loader.putRawChunks(writeBatch)" in body,
    "edited tile invalidation": "loader.invalidateRegionTiles(edited);" in body,
    "terrain conformance switch": "if (conformTerrain)" in body,
    "adjustable blend radius": "std::clamp(blendRadius, 0, 64)" in source,
    "structure underside profile": "bottomY" in body and "structure.block_at(layer, sx, sy, sz)" in body,
    "smooth surrounding blend": "t * t * (3.0 - 2.0 * t)" in body,
    "natural terrain protection": "isNatural" in body and "target->get_block_name" in body,
}
for label, ok in checks.items():
    print(("PASS" if ok else "FAIL") + ": " + label)
if not all(checks.values()):
    raise SystemExit(1)
