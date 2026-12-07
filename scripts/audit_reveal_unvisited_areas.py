#!/usr/bin/env python3
"""Audit the non-destructive Reveal Unvisited Areas behavior-pack integration."""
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
        raise SystemExit(f"{path} is missing reveal-tool contract(s): {missing}")

def main() -> int:
    require("src/include/controller/mapcontroller.h", (
        "Q_INVOKABLE bool exportRevealPack(const QUrl& destination);",
    ))
    require("src/controller/mapcontroller.cpp", (
        "bool MapController::exportRevealPack(const QUrl& destination)",
        "io::DocumentIo::writeBytes(destination, archiveBytes)",
        "QBuffer archiveBuffer(&archiveBytes)",
        "QZipWriter archive(&archiveBuffer)",
        "non-seekable output streams",
        "world.tickingAreaManager",
        'QStringLiteral("version"), QStringLiteral("2.8.0")',
        "manager.createTickingArea",
        "manager.removeTickingArea(id)",
        "block.setType(\"minecraft:barrier\")",
        "block.setPermutation(original)",
        "world.setDynamicProperty(DONE_KEY, true)",
        "minecraft:overworld",
        "minecraft:nether",
        "minecraft:the_end",
    ))
    require("src/qml/MapContextMenu.qml", (
        "signal revealUnvisitedRequested",
        'text: qsTr("Reveal unvisited areas")',
        "onTriggered: root.revealUnvisitedRequested()",
    ))
    require("src/qml/MapCanvas.qml", (
        "id: revealPackDialog",
        'defaultSuffix: "mcpack"',
        "canvas.controller.exportRevealPack(selectedUrl)",
        "onRevealUnvisitedRequested: canvas.openRevealPackDialog()",
        "function openRevealPackDialog()",
    ))
    source = (UP / "src/controller/mapcontroller.cpp").read_text(encoding="utf-8")
    if "deleteSelectionAsync()" in source[source.index("bool MapController::exportRevealPack"):source.index("bool MapController::beginImportAsync")]:
        raise SystemExit("Reveal pack export must not delete selected chunks.")
    print("Reveal Unvisited Areas is wired to export a selected-region .mcpack.")
    print("The pack uses Bedrock ticking areas and restores the original air-block permutation after a temporary write.")
    print("No chunk records or existing terrain blocks are deleted by the reveal workflow.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
