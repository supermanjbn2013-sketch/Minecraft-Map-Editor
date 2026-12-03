#!/usr/bin/env python3
"""Audit the mask-aware 2D free-crop structure export contract."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"


def require(path: str, *needles: str) -> None:
    source = (UP / path).read_text(encoding="utf-8")
    for needle in needles:
        if needle not in source:
            raise SystemExit(f"Missing free-crop mask contract in {path}: {needle}")


require(
    "src/include/loader/blockvolumeoperator.h",
    "exportWorldMcstructureMaskData",
    "selectedColumns",
    "minimumY",
    "maximumY",
)
require(
    "src/loader/blockvolumeoperator.cpp",
    "std::set<std::pair<int, int>> mask",
    "builder(size, origin, version)",
    "if (isAirBlockName(name)",
    "std::string_view sourceBlockName",
    "replacementBlock->put(new bl::nbt::string_tag(\\\"name\\\", std::string(replacementBlockName)))",
    "if (replacementBlock && name == sourceBlockName)",
    "builder.set_block_entity(position - origin, entity)",
)
require(
    "src/controller/worldvolumesource.cpp",
    "WorldVolumeSource::exportStructureMask",
    "exportWorldMcstructureMaskData",
)
require(
    "src/controller/blockvolumecontroller.cpp",
    "BlockVolumeController::exportMcstructureMask",
    ".includeAir = false",
    "columns.erase(std::unique",
)
print("2D free-crop mask export audit passed.")
