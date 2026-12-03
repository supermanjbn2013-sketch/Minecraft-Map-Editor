#!/usr/bin/env python3
"""Fail CI if the online world catalog patch is incomplete or unsafe."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"


def require(path, *needles):
    file = UP / path
    if not file.is_file():
        raise SystemExit(f"Missing generated integration file: {path}")
    data = file.read_text(encoding="utf-8")
    for needle in needles:
        if needle not in data:
            raise SystemExit(f"Missing catalog integration contract in {path}: {needle}")
    return data


header = require(
    "src/include/controller/onlineworldcatalog.h",
    "Q_PROPERTY(QVariantList worlds",
    "Q_PROPERTY(QVariantList downloadedWorlds",
    "Q_INVOKABLE void refreshCatalog()",
    "Q_INVOKABLE void downloadWorld(const QString& id)",
    "Q_INVOKABLE bool removeDownload(const QString& id)",
    "void worldReadyToOpen(const QString& localUrl);",
    "bool manifest_valid_{true};",
)
source = require(
    "src/controller/onlineworldcatalog.cpp",
    "NoLessSafeRedirectPolicy",
    "request.setTransferTimeout(30000)",
    "request.setTransferTimeout(120000)",
    "name.contains(QLatin1Char('\\\\'))",
    "#include <memory>",
    "QCryptographicHash::Sha256",
    "activeFile_->cancelWriting()",
    "maximumDownloadBytes",
    "maximumCatalogBytes",
    "catalogTooLarge",
    "incoming.size() > 5000",
    "invalidChecksum",
    "!download.userInfo().isEmpty()",
    "!download.isValid()",
    "!preview.isValid()",
    "!url.userInfo().isEmpty()",
    "maximumDownloadBytes",
    "downloadTooLarge",
    "A library file with this ID already exists",
    "emit worldReadyToOpen(QUrl::fromLocalFile(finalPath).toString())",
    "#include <archive.h>",
    "archive_read_open_filename",
    "archive_read_next_header",
    "archive_read_data(reader",
    "archive_entry_is_encrypted(entry)",
    "actualSize != expectedSize",
    "actualExpandedBytes > (2LL * 1024 * 1024 * 1024) - count",
    "seenPaths.contains(QDir::cleanPath(name))",
    'doc.object().value(QStringLiteral("schemaVersion")).toDouble() != 1.0',
    'stored.size() > 5000',
    'allowedCategories.contains(category)',
    'item.value(QStringLiteral("description")).isString()',
    "name != safeName(id) + QStringLiteral(\".mcworld\")",
    "file.size() > 4 * 1024 * 1024",
    "manifest_valid_",
    "Downloads and deletions are disabled to protect saved files",
    "level.dat",
    "db/CURRENT",
    "db/MANIFEST-",
    "100000",
    "2LL * 1024 * 1024 * 1024",
    "saveManifest(updated)",
    "Removed a missing world entry from My World Library",
    "!QFileInfo(path).isFile()",
    "https://raw.githubusercontent.com/supermanjbn2013-sketch/Minecraft-Map-Editor/main/catalog/worlds.json",
)
if "QTimer::singleShot" in source or "OnlineWorldCatalog::OnlineWorldCatalog(QObject* parent) : QObject(parent) {\n    QDir().mkpath(rootDirectory());\n    manifest_valid_ = loadManifest(library_);\n    QTimer::singleShot" in source:
    raise SystemExit("Online world catalog must not start network access during app startup.")
if "QCryptographicHash::hash(QFile(finalPath).readAll()" in source:
    raise SystemExit("The saved-library SHA-256 must read an opened file.")
if "QSet<QString> ids" not in source or "validId.match(id)" not in source:
    raise SystemExit("Catalog IDs must be validated and unique.")

app_header = require(
    "src/include/controller/appcontroller.h",
    '#include "controller/onlineworldcatalog.h"',
    "Q_PROPERTY(OnlineWorldCatalog* onlineWorldCatalog READ onlineWorldCatalog CONSTANT)",
    "OnlineWorldCatalog* onlineWorldCatalog()",
    "OnlineWorldCatalog online_world_catalog_",
)
app_cpp = require("src/controller/appcontroller.cpp", "online_world_catalog_(this)")
qml = require(
    "src/qml/WorldListPage.qml",
    "Online World Catalog",
    "My World Library",
    "App.onlineWorldCatalog.refreshCatalog()",
    "App.onlineWorldCatalog.downloadWorld(modelData.id)",
    "function onWorldReadyToOpen(localUrl) { App.openFile(localUrl) }",
    "Download & Open",
    "App.openFile(modelData.localUrl)",
    "App.onlineWorldCatalog.removeDownload(modelData.id)",
)
print("Online catalog source integration contracts passed.")
