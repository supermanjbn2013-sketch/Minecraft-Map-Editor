#!/usr/bin/env python3
"""Connect painted 2D free-crop masks to the read-only source-world handoff."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"


def replace_once(path: str, old: str, new: str) -> None:
    target = UP / path
    source = target.read_text(encoding="utf-8")
    if new in source:
        return
    if old not in source:
        raise SystemExit(f"Patch context not found in {path}: {old!r}")
    target.write_text(source.replace(old, new, 1), encoding="utf-8")


replace_once(
    "src/include/controller/appcontroller.h",
    "#include <QUrl>\n",
    "#include <QUrl>\n#include <QVariantList>\n",
)
replace_once(
    "src/include/controller/appcontroller.h",
    "    Q_INVOKABLE bool sendSourceSelectionToDestination(const QVector3D& minimum, const QVector3D& maximum,\n"
    "                                                       bool includeEntities, bool includeAir,\n"
    "                                                       bool includeStructureVoid, bool useNewFormat);\n",
    "    Q_INVOKABLE bool sendSourceSelectionToDestination(const QVector3D& minimum, const QVector3D& maximum,\n"
    "                                                       bool includeEntities, bool includeAir,\n"
    "                                                       bool includeStructureVoid, bool useNewFormat);\n"
    "    Q_INVOKABLE bool sendSourceMaskToDestination(const QVariantList& selectedColumns, int minimumY, int maximumY,\n"
    "                                                 bool includeEntities, bool includeStructureVoid, bool useNewFormat);\n",
)
replace_once(
    "src/controller/appcontroller.cpp",
    "void AppController::openFile(const QUrl& url) {\n",
    "bool AppController::sendSourceMaskToDestination(const QVariantList& selectedColumns, int minimumY, int maximumY,\n"
    "                                                bool includeEntities, bool includeStructureVoid, bool useNewFormat) {\n"
    "    auto* source = source_world_session_.data();\n"
    "    auto* destination = source_world_destination_.data();\n"
    "    if (!source || !destination || !source->ready() || !destination->ready() || sessions_.activeSession() != source ||\n"
    "        selectedColumns.isEmpty() || selectedColumns.size() > 100000 || minimumY > maximumY) {\n"
    "        notifications_.warning(tr(\"Paint a valid 2D selection and keep its destination session open.\"));\n"
    "        return false;\n"
    "    }\n"
    "    auto* sourceVoxel = source->voxelView();\n"
    "    auto* destinationVoxel = destination->voxelView();\n"
    "    if (!sourceVoxel->hasVoxelModel() || !destinationVoxel->hasVoxelModel() || sourceVoxel->busy() || destinationVoxel->busy()) {\n"
    "        notifications_.warning(tr(\"Load a 3D area in both worlds and wait for current operations to finish.\"));\n"
    "        return false;\n"
    "    }\n"
    "    const QString cache = QStandardPaths::writableLocation(QStandardPaths::CacheLocation);\n"
    "    if (cache.isEmpty() || !QDir().mkpath(cache)) {\n"
    "        notifications_.error(tr(\"Could not prepare a temporary free-crop structure file.\"));\n"
    "        return false;\n"
    "    }\n"
    "    const QUrl output = QUrl::fromLocalFile(QDir(cache).filePath(\n"
    "        QStringLiteral(\"source-free-crop-%1.mcstructure\").arg(QUuid::createUuid().toString(QUuid::WithoutBraces))));\n"
    "    const auto connection = std::make_shared<QMetaObject::Connection>();\n"
    "    *connection = connect(sourceVoxel, &BlockVolumeController::exportFinished, this,\n"
    "        [this, destination = QPointer<WorldSession>(destination), output, connection](const QUrl&, const QString& error) {\n"
    "            QObject::disconnect(*connection);\n"
    "            if (!error.isEmpty()) { QFile::remove(output.toLocalFile()); notifications_.error(tr(\"Could not export the painted source blocks.\"), {}, error); return; }\n"
    "            if (!destination || !destination->ready()) { QFile::remove(output.toLocalFile()); notifications_.error(tr(\"The destination world is no longer available.\")); return; }\n"
    "            auto* target = destination->voxelView();\n"
    "            const auto previewCleanup = std::make_shared<QMetaObject::Connection>();\n"
    "            const auto failureCleanup = std::make_shared<QMetaObject::Connection>();\n"
    "            *previewCleanup = connect(target, &BlockVolumeController::importPreviewChanged, this,\n"
    "                [target, output, previewCleanup, failureCleanup] {\n"
    "                    if (!target->importPreviewActive()) return;\n"
    "                    QObject::disconnect(*previewCleanup); QObject::disconnect(*failureCleanup); QFile::remove(output.toLocalFile());\n"
    "                });\n"
    "            *failureCleanup = connect(target, &BlockVolumeController::importFailed, this,\n"
    "                [output, previewCleanup, failureCleanup](const QString&) {\n"
    "                    QObject::disconnect(*previewCleanup); QObject::disconnect(*failureCleanup); QFile::remove(output.toLocalFile());\n"
    "                });\n"
    "            if (!target->importStructure(output)) {\n"
    "                QObject::disconnect(*previewCleanup); QObject::disconnect(*failureCleanup); QFile::remove(output.toLocalFile());\n"
    "                notifications_.error(tr(\"The destination preview could not accept the free-crop structure.\")); return;\n"
    "            }\n"
    "            const int index = sessions_.sessions()->indexOf(destination);\n"
    "            if (index >= 0) sessions_.setActiveIndex(index);\n"
    "            destination->setWorkspaceRoute(QStringLiteral(\"voxel\"));\n"
    "            notifications_.info(tr(\"Copied blocks are ready to paste. Position them in the destination and tap Paste.\"));\n"
    "            emit sourceDestinationAvailableChanged();\n"
    "        });\n"
    "    if (!sourceVoxel->exportMcstructureMask(output, selectedColumns, minimumY, maximumY, includeEntities, useNewFormat, includeStructureVoid)) {\n"
    "        QObject::disconnect(*connection); QFile::remove(output.toLocalFile());\n"
    "        notifications_.warning(tr(\"Could not start free-crop export. Check the selected height and wait for current operations to finish.\"));\n"
    "        return false;\n"
    "    }\n"
    "    return true;\n"
    "}\n\n"
    "void AppController::openFile(const QUrl& url) {\n",
)


# Pass optional block replacement through the copy operation. Empty IDs mean
# no replacement; the source world is still only read.
replace_once(
    "src/include/controller/appcontroller.h",
    "                                                 bool includeEntities, bool includeStructureVoid, bool useNewFormat);",
    "                                                 bool includeEntities, bool includeStructureVoid, bool useNewFormat,\n"
    "                                                 const QString& sourceBlockName, const QString& replacementBlockName);",
)
replace_once(
    "src/controller/appcontroller.cpp",
    "                                                bool includeEntities, bool includeStructureVoid, bool useNewFormat) {",
    "                                                bool includeEntities, bool includeStructureVoid, bool useNewFormat,\n"
    "                                                const QString& sourceBlockName, const QString& replacementBlockName) {",
)
replace_once(
    "src/controller/appcontroller.cpp",
    "    if (!sourceVoxel->exportMcstructureMask(output, selectedColumns, minimumY, maximumY, includeEntities, useNewFormat, includeStructureVoid)) {",
    "    if (!sourceVoxel->exportMcstructureMask(output, selectedColumns, minimumY, maximumY, includeEntities, useNewFormat, includeStructureVoid,\n"
    "                                           sourceBlockName, replacementBlockName)) {",
)


replace_once(
    "src/controller/appcontroller.cpp",
    "bool AppController::sendSourceMaskToDestination(const QVariantList& selectedColumns, int minimumY, int maximumY,\n"
    "                                                bool includeEntities, bool includeStructureVoid, bool useNewFormat,\n"
    "                                                const QString& sourceBlockName, const QString& replacementBlockName) {\n"
    "    auto* source = source_world_session_.data();\n"
    "    auto* destination = source_world_destination_.data();\n",
    "bool AppController::sendSourceMaskToDestination(const QVariantList& selectedColumns, int minimumY, int maximumY,\n"
    "                                                bool includeEntities, bool includeStructureVoid, bool useNewFormat,\n"
    "                                                const QString& sourceBlockName, const QString& replacementBlockName) {\n"
    "    auto* source = source_world_session_.data();\n"
    "    auto* destination = source_world_destination_.data();\n"
    "    const auto normalizeBlockName = [](QString value) {\n"
    "        value = value.trimmed();\n"
    "        if (!value.isEmpty() && !value.contains(QLatin1Char(':'))) value.prepend(QStringLiteral(\"minecraft:\"));\n"
    "        return value;\n"
    "    };\n"
    "    const QString normalizedSourceBlockName = normalizeBlockName(sourceBlockName);\n"
    "    const QString normalizedReplacementBlockName = normalizeBlockName(replacementBlockName);\n",
)
replace_once(
    "src/controller/appcontroller.cpp",
    "        selectedColumns.isEmpty() || selectedColumns.size() > 100000 || minimumY > maximumY) {",
    "        selectedColumns.isEmpty() || selectedColumns.size() > 100000 || minimumY > maximumY ||\n"
    "        normalizedSourceBlockName.isEmpty() != normalizedReplacementBlockName.isEmpty()) {",
)
replace_once(
    "src/controller/appcontroller.cpp",
    "    if (!sourceVoxel->exportMcstructureMask(output, selectedColumns, minimumY, maximumY, includeEntities, useNewFormat, includeStructureVoid,\n"
    "                                           sourceBlockName, replacementBlockName)) {",
    "    if (!sourceVoxel->exportMcstructureMask(output, selectedColumns, minimumY, maximumY, includeEntities, useNewFormat, includeStructureVoid,\n"
    "                                           normalizedSourceBlockName, normalizedReplacementBlockName)) {",
)
