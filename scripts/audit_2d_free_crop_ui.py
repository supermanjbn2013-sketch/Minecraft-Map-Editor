#!/usr/bin/env python3
"""Audit the visible 2D free-crop tool and persistent painted-mask behavior."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"


def require(path: str, *needles: str) -> None:
    source = (UP / path).read_text(encoding="utf-8")
    for needle in needles:
        if needle not in source:
            raise SystemExit(f"Missing 2D free-crop UI contract in {path}: {needle}")


require(
    "src/qml/ToolsPage.qml",
    'objectName: "tools2DFreeCrop"',
    'label: qsTr("2D Free Crop")',
    "App.setFreeCropEnabled(true)",
)
require(
    "src/include/controller/appcontroller.h",
    "Q_PROPERTY(bool freeCropEnabled",
    "Q_PROPERTY(QVariantList freeCropColumns",
    "paintFreeCropColumn",
)
require(
    "src/controller/appcontroller.cpp",
    "AppController::paintFreeCropColumn",
    "free_crop_column_keys_",
    "free_crop_columns_.removeAt(i)",
)
require(
    "src/qml/MapCanvas.qml",
    "function beginFreeCropStroke",
    "function updateFreeCropStroke",
    "canvas.updateFreeCropStroke(position)",
    "App.freeCropColumns",
    'qsTr("Min Y")',
    'qsTr("Max Y")',
    'qsTr("Deselect")',
    'qsTr("Copy")',
    'qsTr("Close")',
    'id: freeCropReplaceEnabled',
    'text: qsTr("Replace matching blocks")',
    'visible: freeCropReplaceEnabled.checked',
    'id: freeCropSourceBlock',
    'text: "minecraft:dirt"',
    'id: freeCropReplacementBlock',
    'text: "minecraft:stone"',
    'freeCropReplaceEnabled.checked',
    'freeCropReplacementBlock.text',
    "App.sendSourceMaskToDestination",
)
require(
    "src/qml/MapImportPlacementOverlay.qml",
    'App.freeCropEnabled ? qsTr("Paste") : qsTr("Import")',
)
if 'qsTr("Erase")' in (UP / "src/qml/MapCanvas.qml").read_text(encoding="utf-8"):
    raise SystemExit("The free-crop selection control must not be labeled Erase.")
print("2D free-crop Copy/Paste UI audit passed.")
