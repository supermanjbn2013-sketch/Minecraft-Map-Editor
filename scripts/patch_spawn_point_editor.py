#!/usr/bin/env python3
"""Add a dedicated Bedrock world-spawn editor backed by level.dat SpawnX/Y/Z."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"


def replace_once(path: str, old: str, new: str) -> None:
    target = UP / path
    source = target.read_text(encoding="utf-8")
    if new in source:
        return
    if old not in source:
        raise SystemExit(f"Spawn-point patch context not found in {path}: {old!r}")
    target.write_text(source.replace(old, new, 1), encoding="utf-8")


header = "src/include/controller/globaldatacontroller.h"
replace_once(
    header,
    '    Q_PROPERTY(QString error READ error NOTIFY errorChanged)\\n',
    '''    Q_PROPERTY(QString error READ error NOTIFY errorChanged)
    Q_PROPERTY(int spawnX READ spawnX NOTIFY spawnPointChanged)
    Q_PROPERTY(int spawnY READ spawnY NOTIFY spawnPointChanged)
    Q_PROPERTY(int spawnZ READ spawnZ NOTIFY spawnPointChanged)
''',
)
replace_once(
    header,
    '    [[nodiscard]] QString error() const { return error_; }\\n',
    '''    [[nodiscard]] QString error() const { return error_; }
    [[nodiscard]] int spawnX() const;
    [[nodiscard]] int spawnY() const;
    [[nodiscard]] int spawnZ() const;
    Q_INVOKABLE bool setSpawnPoint(int x, int y, int z);
''',
)
replace_once(
    header,
    '    void errorChanged();\\n',
    '    void errorChanged();\\n    void spawnPointChanged();\\n',
)

cpp = "src/controller/globaldatacontroller.cpp"
replace_once(
    cpp,
    '#include "loader/asynclevelloader.h"\\n',
    '#include "loader/asynclevelloader.h"\\n#include "model/nbttreemodel.h"\\n',
)
anchor = 'bool GlobalDataController::isDirty() const {\\n'
methods = '''int GlobalDataController::spawnX() const {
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
replace_once(cpp, anchor, methods + anchor)

# QML files are collected recursively by the upstream CMake QML module.
qml_source = ROOT / "resources" / "SpawnPointPage.qml"
qml_target = UP / "src/qml/SpawnPointPage.qml"
if not qml_source.is_file():
    raise SystemExit("SpawnPointPage.qml source asset is missing")
shutil.copyfile(qml_source, qml_target)

workspace = "src/qml/WorldWorkspace.qml"
replace_once(
    workspace,
    '            {\n                route: "voxel",\n                title: qsTr("3D view")\n            }\n',
    '''            {
                route: "voxel",
                title: qsTr("3D view")
            },
            {
                route: "spawn-point",
                title: qsTr("Player spawn point")
            }
''',
)
replace_once(
    workspace,
    '    readonly property bool voxelViewOpen: childPages.currentRoute === "voxel"\n',
    '    readonly property bool voxelViewOpen: childPages.currentRoute === "voxel"\n    readonly property bool spawnPointOpen: childPages.currentRoute === "spawn-point"\n',
)
replace_once(
    workspace,
    '        const voxelView = session ? session.voxelView : null\n',
    '''        entries.push({
                         id: "spawn-point",
                         kind: "spawnPoint",
                         title: qsTr("Player spawn point"),
                         label: qsTr("Spawn point"),
                         iconName: "map-pin",
                         iconText: "",
                         dirty: !!session && !!session.globalData && session.globalData.dirty,
                         selected: workspace.spawnPointOpen,
                         enabled: !!session && !!session.globalData && session.globalData.loaded,
                         beginGroup: true
                     })
        const voxelView = session ? session.voxelView : null
''',
)
replace_once(
    workspace,
    '        if (entry.kind === "voxelView") {\n            toggleVoxelView()\n            return\n        }\n',
    '''        if (entry.kind === "voxelView") {
            toggleVoxelView()
            return
        }
        if (entry.kind === "spawnPoint") {
            childPages.open("spawn-point")
            return
        }
''',
)
replace_once(
    workspace,
    '                VoxelOverviewPanel {\n                    id: voxelOverviewPanel\n',
    '''                VoxelOverviewPanel {
                    id: voxelOverviewPanel
''',
)
replace_once(
    workspace,
    '        GlobalNbtPage {\n',
    '''        SpawnPointPage {
            anchors.fill: parent
            visible: workspace.spawnPointOpen
            globalData: workspace.session ? workspace.session.globalData : null
        }

        GlobalNbtPage {
''',
)
print("Added editable world SpawnX/SpawnY/SpawnZ controls backed by level.dat and workspace navigation.")
