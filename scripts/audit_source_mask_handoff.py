#!/usr/bin/env python3
"""Audit 2D painted-mask transfer into a separate destination world."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"


def require(path: str, *needles: str) -> None:
    source = (UP / path).read_text(encoding="utf-8")
    for needle in needles:
        if needle not in source:
            raise SystemExit(f"Missing source-mask handoff contract in {path}: {needle}")


require(
    "src/include/controller/appcontroller.h",
    "sendSourceMaskToDestination",
    "const QVariantList& selectedColumns",
)
require(
    "src/controller/appcontroller.cpp",
    "AppController::sendSourceMaskToDestination",
    "sourceVoxel->exportMcstructureMask",
    "destination->setWorkspaceRoute(QStringLiteral(\"voxel\"))",
    "Copied blocks are ready to paste",
    "sourceVoxel->exportMcstructureMask",
    "target->importStructure(output)",
    "normalizedSourceBlockName",
    "normalizedReplacementBlockName",
    "const QString& sourceBlockName",
    "const QString& replacementBlockName",
)
print("2D free-crop source-to-destination handoff audit passed.")
