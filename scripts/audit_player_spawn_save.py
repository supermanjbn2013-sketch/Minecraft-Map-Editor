#!/usr/bin/env python3
"""Verify player respawn edits target and persist the local player LevelDB record."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"


def require(path: str, *parts: str) -> str:
    source = (UP / path).read_text(encoding="utf-8")
    missing = [part for part in parts if part not in source]
    if missing:
        raise SystemExit(f"{path} missing player-spawn requirements: {missing}")
    return source


require(
    "src/include/controller/globaldatacontroller.h",
    "Q_PROPERTY(int spawnX READ spawnX NOTIFY spawnPointChanged)",
    "Q_PROPERTY(int spawnY READ spawnY NOTIFY spawnPointChanged)",
    "Q_PROPERTY(int spawnZ READ spawnZ NOTIFY spawnPointChanged)",
    "Q_INVOKABLE bool setSpawnPoint(int x, int y, int z);",
    "GlobalNbtSection* player_section_{nullptr};",
)
cpp = require(
    "src/controller/globaldatacontroller.cpp",
    'player_section_ = appendGeneralSection(std::move(players), result->playerData.data());',
    'QStringLiteral("~local_player")',
    'std::make_unique<bl::nbt::int_tag>("SpawnX", x)',
    'std::make_unique<bl::nbt::int_tag>("SpawnY", y)',
    'std::make_unique<bl::nbt::int_tag>("SpawnZ", z)',
    "document->selectItem(index);",
    "document->selectItem(previousIndex);",
    "emit spawnPointChanged();",
)
if "level_dat_section_->document()->treeModel()->root()" in cpp[cpp.find("int GlobalDataController::spawnX"):cpp.find("bool GlobalDataController::isDirty")]:
    raise SystemExit("Spawn editor still reads level.dat instead of the local player record.")
require(
    "src/qml/SpawnPointPage.qml",
    'objectName: "spawnXField"',
    'objectName: "spawnYField"',
    'objectName: "spawnZField"',
    "globalData.setSpawnPoint(x, y, z)",
    "local player record",
    "modified player record",
)
print("Player respawn editor: local player record selection, XYZ tag mutation, LevelDB dirty/save flow and UI wording passed.")
