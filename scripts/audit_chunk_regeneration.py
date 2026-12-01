#!/usr/bin/env python3
"""Verify the selected-chunk seed-regeneration UI is wired to Bedrock chunk deletion."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"


def require(path: str, fragments: tuple[str, ...]) -> None:
    target = UP / path
    if not target.is_file():
        raise SystemExit(f"Required upstream source is missing: {path}")
    source = target.read_text(encoding="utf-8")
    missing = [fragment for fragment in fragments if fragment not in source]
    if missing:
        raise SystemExit(f"{path} is missing chunk-regeneration contract(s): {missing}")


def main() -> int:
    require("src/qml/MapContextMenu.qml", (
        "signal regenerateSelectionRequested",
        'text: qsTr("Delete selected chunks")',
        "onTriggered: root.regenerateSelectionRequested()",
    ))
    require("src/qml/MapCanvas.qml", (
        "onRegenerateSelectionRequested: canvas.regenerateSelectedChunks()",
        "function regenerateSelectedChunks()",
        "id: regenerateConfirmDialog",
        "canvas.controller.deleteSelectionAsync()",
        "Minecraft will recreate terrain from this world's seed",
    ))
    require("src/controller/mapcontroller.cpp", (
        "bool MapController::deleteSelectionAsync()",
        "ChunkOperator::deleteRegion(region, loader, dimension, false)",
    ))
    require("src/loader/chunkoperator.cpp", (
        "bool ChunkOperator::deleteRegion(",
        "loader.deleteChunk(cp)",
    ))
    require("src/loader/rawchunkcache.cpp", (
        "void RawChunkCache::putMissing(",
        "it->second.shouldDelete = true",
        "if (entry.shouldDelete)",
        "raw.write(batch, true)",
    ))
    require("bedrock-level/src/raw_chunk.cpp", (
        "bool raw_chunk::write(leveldb::WriteBatch& batch, bool clear)",
        "if (clear || raw.empty())",
        "batch.Delete(key.to_raw())",
        "if (clear)",
        "batch.Delete(std::string(storage_key::actor) + uid)",
        "batch.Delete(digest_key.to_raw())",
    ))
    require("src/loader/chunkstorage.cpp", (
        "void ChunkStorage::putMissing(",
        "cache_.putMissing(pos)",
        "cache_.commit(level_, batch)",
        "level_.db()->Write(leveldb::WriteOptions(), &batch)",
    ))
    require("src/controller/worldsession.cpp", (
        "WorldSession::WorldSession(QString path",
        "io::DocumentIo::canonicalLocalPath(path)",
        "loader->commitEdits(global_modifies, level_dat)",
    ))
    require("src/loader/asynclevelloader.cpp", (
        "AsyncLevelLoader::commitEdits(",
        "edit_service_.commitEdits(globalModifies, levelDat)",
    ))
    print("Selected chunks are removed from the opened world's LevelDB through the normal save path.")
    print("Minecraft PE must still be used to reopen the world and visit deleted coordinates for regeneration.")
    print("Runtime verification still requires reopening the edited world in Minecraft and visiting the reset coordinates.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
