#!/usr/bin/env python3
"""Correct the spawn editor to edit the local player's LevelDB NBT record."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"


def replace_once(path: str, old: str, new: str) -> None:
    target = UP / path
    source = target.read_text(encoding="utf-8")
    if new in source:
        return
    if old not in source:
        raise SystemExit(f"Player-spawn patch context not found in {path}: {old!r}")
    target.write_text(source.replace(old, new, 1), encoding="utf-8")


header = "src/include/controller/globaldatacontroller.h"
replace_once(
    header,
    "    GlobalNbtSection* level_dat_section_{nullptr};\n",
    "    GlobalNbtSection* level_dat_section_{nullptr};\n    GlobalNbtSection* player_section_{nullptr};\n",
)

cpp = "src/controller/globaldatacontroller.cpp"
replace_once(
    cpp,
    "    level_dat_section_ = nullptr;\n",
    "    level_dat_section_ = nullptr;\n    player_section_ = nullptr;\n",
)
replace_once(
    cpp,
    "    appendGeneralSection(std::move(players), result->playerData.data());\n",
    "    player_section_ = appendGeneralSection(std::move(players), result->playerData.data());\n",
)

old_methods = '''int GlobalDataController::spawnX() const {
    const auto* root = level_dat_section_ && level_dat_section_->document()
                           ? level_dat_section_->document()->treeModel()->root()
                           : nullptr;
    const auto* tag = root ? root->get("SpawnX") : nullptr;
    const auto* value = tag ? tag->as<const bl::nbt::int_tag*>() : nullptr;
    return value ? value->value : 0;
}

int GlobalDataController::spawnY() const {
    const auto* root = level_dat_section_ && level_dat_section_->document()
                           ? level_dat_section_->document()->treeModel()->root()
                           : nullptr;
    const auto* tag = root ? root->get("SpawnY") : nullptr;
    const auto* value = tag ? tag->as<const bl::nbt::int_tag*>() : nullptr;
    return value ? value->value : 64;
}

int GlobalDataController::spawnZ() const {
    const auto* root = level_dat_section_ && level_dat_section_->document()
                           ? level_dat_section_->document()->treeModel()->root()
                           : nullptr;
    const auto* tag = root ? root->get("SpawnZ") : nullptr;
    const auto* value = tag ? tag->as<const bl::nbt::int_tag*>() : nullptr;
    return value ? value->value : 0;
}

bool GlobalDataController::setSpawnPoint(int x, int y, int z) {
    if (!level_dat_section_ || !level_dat_section_->document() ||
        level_dat_section_->document()->readOnly() ||
        !level_dat_section_->document()->treeModel()->root()) {
        return false;
    }
    auto* model = level_dat_section_->document()->treeModel();
    const bool x_ok = model->setRootChild(std::make_unique<bl::nbt::int_tag>("SpawnX", x));
    const bool y_ok = model->setRootChild(std::make_unique<bl::nbt::int_tag>("SpawnY", y));
    const bool z_ok = model->setRootChild(std::make_unique<bl::nbt::int_tag>("SpawnZ", z));
    if (!x_ok || !y_ok || !z_ok) return false;
    emit spawnPointChanged();
    return true;
}

'''
new_methods = '''namespace {
    int localPlayerRecordIndex(const GlobalNbtSection* section) {
        if (!section || !section->document()) return -1;
        return section->document()->itemLabels().indexOf(QStringLiteral("~local_player"));
    }

    const bl::nbt::compound_tag* localPlayerRoot(const GlobalNbtSection* section) {
        if (!section || !section->document()) return nullptr;
        const int index = localPlayerRecordIndex(section);
        if (index < 0) return nullptr;
        const auto root = section->document()->itemCopy(index);
        return root.release(); // Used only by the immediately following getter copy below.
    }
}

int GlobalDataController::spawnX() const {
    if (!player_section_ || !player_section_->document()) return 0;
    const int index = localPlayerRecordIndex(player_section_);
    const auto root = player_section_->document()->itemCopy(index);
    const auto* tag = root ? root->get("SpawnX") : nullptr;
    const auto* value = tag ? tag->as<const bl::nbt::int_tag*>() : nullptr;
    return value ? value->value : 0;
}

int GlobalDataController::spawnY() const {
    if (!player_section_ || !player_section_->document()) return 64;
    const int index = localPlayerRecordIndex(player_section_);
    const auto root = player_section_->document()->itemCopy(index);
    const auto* tag = root ? root->get("SpawnY") : nullptr;
    const auto* value = tag ? tag->as<const bl::nbt::int_tag*>() : nullptr;
    return value ? value->value : 64;
}

int GlobalDataController::spawnZ() const {
    if (!player_section_ || !player_section_->document()) return 0;
    const int index = localPlayerRecordIndex(player_section_);
    const auto root = player_section_->document()->itemCopy(index);
    const auto* tag = root ? root->get("SpawnZ") : nullptr;
    const auto* value = tag ? tag->as<const bl::nbt::int_tag*>() : nullptr;
    return value ? value->value : 0;
}

bool GlobalDataController::setSpawnPoint(int x, int y, int z) {
    if (!player_section_ || !player_section_->document() || player_section_->document()->readOnly()) return false;
    auto* document = player_section_->document();
    const int index = localPlayerRecordIndex(player_section_);
    if (index < 0) return false;
    const int previousIndex = document->currentIndex();
    document->selectItem(index);
    auto* model = document->treeModel();
    if (!model || !model->root()) {
        document->selectItem(previousIndex);
        return false;
    }
    const bool x_ok = model->setRootChild(std::make_unique<bl::nbt::int_tag>("SpawnX", x));
    const bool y_ok = model->setRootChild(std::make_unique<bl::nbt::int_tag>("SpawnY", y));
    const bool z_ok = model->setRootChild(std::make_unique<bl::nbt::int_tag>("SpawnZ", z));
    document->selectItem(previousIndex);
    if (!x_ok || !y_ok || !z_ok) return false;
    emit spawnPointChanged();
    return true;
}

'''
replace_once(cpp, old_methods, new_methods)

qml = "src/qml/SpawnPointPage.qml"
replace_once(
    qml,
    "Edit the world's global spawn coordinates. These values are stored as the SpawnX, SpawnY and SpawnZ integer tags in level.dat.",
    "Edit this player's respawn coordinates. The SpawnX, SpawnY and SpawnZ values are saved in the local player record.",
)
replace_once(qml, "World spawn point updated. Save the world to write the changes.", "Player respawn point updated. Save the world to write the player record.")
replace_once(qml, "Current saved spawn: %1, %2, %3", "Current player respawn: %1, %2, %3")
replace_once(qml, "After applying, use the app's Save command to write the modified level.dat. Close Minecraft before editing its world.",
             "After applying, use the app's Save command to write the modified player record. Close Minecraft before editing its world.")

print("Player spawn editor now targets the local player LevelDB record, not level.dat.")
