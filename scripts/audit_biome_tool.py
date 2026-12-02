#!/usr/bin/env python3
"""Static contract checks for the two selected-area biome operations."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"
LEVEL = UP / "bedrock-level"

def require(path, *needles):
    text = path.read_text(encoding="utf-8")
    missing = [needle for needle in needles if needle not in text]
    if missing:
        raise SystemExit(f"{path.relative_to(ROOT)} missing: {missing}")
    return text

enum = require(LEVEL / "src/include/data_3d.h",
    "jagged_peaks                     = 182",
    "frozen_peaks                     = 183",
    "sulfur_caves                     = 194",
    "dappled_forest                   = 195",
    "ice_caves                        = 196")
dialog = require(UP / "src/qml/MapBiomeDialog.qml",
    "signal biomeAccepted(int value, int mode)",
    'text: qsTr("Preserve blocks")',
    'text: qsTr("Replace terrain")')
canvas = require(UP / "src/qml/MapCanvas.qml",
    "setSelectionBiomeAsync(value, mode)")
controller = require(UP / "src/controller/mapcontroller.cpp",
    "bool MapController::setSelectionBiomeAsync(int biome, int mode)",
    "ChunkOperator::setRegionBiome",
    "ChunkOperator::regenerateRegionBiome",
    "Preview only - 26.60")
operator = require(UP / "src/loader/blockvolumeoperator.cpp",
    "BlockVolumeOperator::regenerateBiomeTerrain",
    "source->fill_blocks",
    "source->set_block",
    "source->compact()",
    "loader.putRawChunks(staged)",
    "loader.setRawChunkBiome")
require(UP / "src/include/loader/blockvolumeoperator.h", "regenerateBiomeTerrain")
require(UP / "src/include/loader/chunkoperator.h", "regenerateRegionBiome")
print("Biome registry and both selected-area application paths passed static audit.")
