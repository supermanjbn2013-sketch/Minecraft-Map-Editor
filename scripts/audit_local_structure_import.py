#!/usr/bin/env python3
"""Guard the real BedrockMap local mcstructure placement path against regressions.

This is a source-contract audit, not a runtime proof that a world can be edited.
"""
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
        raise SystemExit(f"{path} is missing required local-structure contract(s): {missing}")


def main() -> int:
    require("src/qml/WorldListPage.qml", (
        'property var structureEntries: App.structureLibrary ? App.structureLibrary.entries : []',
        'id: structureLibraryImportDialog',
        'App.structureLibrary.importStructure(selectedUrl, "", structureCategory.currentValue)',
        'App.openFile(modelData.url)',
        'App.structureLibrary.removeStructure(id)',
    ))
    require("src/controller/structurelibrary.cpp", (
        'entry.insert(QStringLiteral("url"), QUrl::fromLocalFile(path))',
        'io::DocumentIo::openRead(source)',
        'McstructureVolumeSource::loadStructure',
        'QFile::rename(path, stagedPath)',
        'QFile::rename(stagedPath, path)',
        'QFile::remove(stagedPath)',
        'emit entriesChanged()',
    ))
    require("src/include/controller/appcontroller.h", (
        'Q_INVOKABLE bool importStructureIntoActiveWorld(const QUrl& url);',
    ))
    require("src/controller/appcontroller.cpp", (
        'AppController::importStructureIntoActiveWorld(const QUrl& url)',
        'world->voxelView()',
        'voxel->importStructure(url)',
        'world->setWorkspaceRoute(QStringLiteral("voxel"))',
    ))
    require("src/qml/WorldListPage.qml", (
        'id: libraryPlaceButton',
        'App.importStructureIntoActiveWorld(modelData.url)',
    ))
    require("src/qml/VoxelPreview.qml", (
        'nameFilters: FileDialogSupport.mcstructureFilters',
        'root.controller.importStructure(selectedUrl)',
        'controller.commitImport(camera.selectionMinimum, camera.selectionMaximum',
    ))
    require("src/controller/mcstructurevolumesource.cpp", (
        'bl::nbt::parse_one',
        'bl::parse_mcstructure(*root)',
        'VoxelGrid::fromMcstructure(*structure)',
    ))
    require("src/loader/blockvolumeoperator.cpp", (
        'BlockVolumeOperator::importMcstructureIntoWorld',
        'const bl::block_pos delta = position - structure.origin();',
        'const int worldY = position.y + y;',
        'target->replace_block_column',
        'loader.putRawChunks',
    ))
    require("src/qml/VoxelStructureSection.qml", (
        'text: section.importing ? qsTr("Importing…") : qsTr("Import")',
        'text: section.importing ? qsTr("Importing…") : qsTr("Confirm import")',
        'section.controller.cancelImport()',
    ))
    print("Local mcstructure import/preview/XYZ placement source contracts passed.")
    print("This audit does not verify .mcworld region extraction, terrain blending, device runtime, or 1.26.x compatibility.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
