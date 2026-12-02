#!/usr/bin/env python3
"""Verify the spawn editor is wired to Bedrock level.dat and world save flow."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"


def require(path: str, *parts: str) -> str:
    source = (UP / path).read_text(encoding="utf-8")
    missing = [part for part in parts if part not in source]
    if missing:
        raise SystemExit(f"{path} missing spawn-point requirements: {missing}")
    return source


header = require(
    "src/include/controller/globaldatacontroller.h",
    "Q_PROPERTY(int spawnX READ spawnX NOTIFY spawnPointChanged)",
    "Q_PROPERTY(int spawnY READ spawnY NOTIFY spawnPointChanged)",
    "Q_PROPERTY(int spawnZ READ spawnZ NOTIFY spawnPointChanged)",
    "Q_INVOKABLE bool setSpawnPoint(int x, int y, int z);",
    "void spawnPointChanged();",
)
cpp = require(
    "src/controller/globaldatacontroller.cpp",
    'root->get("SpawnX")',
    'root->get("SpawnY")',
    'root->get("SpawnZ")',
    'std::make_unique<bl::nbt::int_tag>("SpawnX", x)',
    'std::make_unique<bl::nbt::int_tag>("SpawnY", y)',
    'std::make_unique<bl::nbt::int_tag>("SpawnZ", z)',
    "emit spawnPointChanged();",
    "treeModel()->root()",
)
qml = require(
    "src/qml/SpawnPointPage.qml",
    'objectName: "spawnXField"',
    'objectName: "spawnYField"',
    'objectName: "spawnZField"',
    "globalData.setSpawnPoint(x, y, z)",
    'qsTr("Apply spawn point")',
    'qsTr("Save the world to write the changes.")',
)
workspace = require(
    "src/qml/WorldWorkspace.qml",
    'route: "spawn-point"',
    'id: "spawn-point"',
    'kind: "spawnPoint"',
    'childPages.open("spawn-point")',
    "SpawnPointPage {",
    "globalData: workspace.session ? workspace.session.globalData : null",
)
print("World spawn editor: XYZ integer tags, level.dat-backed mutation, dedicated workspace navigation and save guidance passed.")
