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
        'text: qsTr("Regenerate selected chunks")',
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
    print("Selected-chunk regeneration path is wired to remove chunk records for native Bedrock seed regeneration.")
    print("Runtime verification still requires reopening the edited world in Minecraft and visiting the reset coordinates.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
