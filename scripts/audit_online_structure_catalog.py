#!/usr/bin/env python3
"""Source-contract audit for online .mcstructure downloads."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; UP=ROOT/"upstream"/"BedrockMap"
def require(path,*parts):
    p=UP/path
    if not p.is_file(): raise SystemExit(f"Missing generated file: {path}")
    data=p.read_text(encoding="utf-8")
    for part in parts:
        if part not in data: raise SystemExit(f"{path} missing: {part}")
require("src/include/controller/onlinestructurecatalog.h","Q_PROPERTY(QVariantList structures","Q_INVOKABLE void refreshCatalog()","Q_INVOKABLE void downloadStructure(const QString& id)")
require("src/controller/onlinestructurecatalog.cpp","catalog/structures.json","NoLessSafeRedirectPolicy","setTransferTimeout(30000)","setTransferTimeout(120000)","64*1024*1024","validUrl","structureLibrary()->importStructure","activeReply_->abort()","QSaveFile out")
require("src/include/controller/appcontroller.h","Q_PROPERTY(OnlineStructureCatalog* onlineStructureCatalog READ onlineStructureCatalog CONSTANT)","OnlineStructureCatalog* onlineStructureCatalog()","OnlineStructureCatalog online_structure_catalog_")
require("src/controller/appcontroller.cpp","online_structure_catalog_(this)")
require("src/qml/WorldListPage.qml","Online Structure Catalog","App.onlineStructureCatalog.refreshCatalog()","App.onlineStructureCatalog.downloadStructure(modelData.id)","App.onlineStructureCatalog.structures","Browse Structura — free Bedrock builds","https://structuramc.com/catalog","Browse Bloxelizer — free .mcstructure exports","https://bloxelizer.com/schematics","Browse MarkCraft — free community builds","https://markcraft.org/schematics/","Browse Olivares Studios — curated builds","https://olivaresstudios.eu/builds/","Import downloaded .mcstructure","structureLibraryImportDialog.open()","Place, adjust X/Y/Z")
source= (UP/"src/controller/onlinestructurecatalog.cpp").read_text(encoding="utf-8")
if "QTimer::singleShot" in source or "refreshCatalog();}" in source.split("OnlineStructureCatalog::OnlineStructureCatalog",1)[-1].split("\n",1)[0]:
    raise SystemExit("Online structure catalog must not start network access during app startup.")
print("Online .mcstructure catalog/downloader source contracts passed; startup network access is disabled.")
print("This audit does not prove a remote listing exists or verify Android runtime.")
