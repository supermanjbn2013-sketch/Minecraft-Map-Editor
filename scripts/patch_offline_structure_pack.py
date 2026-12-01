#!/usr/bin/env python3
"""Bundle generated offline .mcstructure assets into the Android Qt resources and library."""
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
UP=ROOT/"upstream"/"BedrockMap"

cmake=UP/"CMakeLists.txt"
s=cmake.read_text(encoding="utf-8")
anchor='''    "${PROJECT_SOURCE_DIR}/res/*.svg"
)'''
addition=anchor+'''
file(GLOB_RECURSE BEDROCKMAP_STRUCTURE_RESOURCE_FILES CONFIGURE_DEPENDS
    "${PROJECT_SOURCE_DIR}/res/structures/*.mcstructure"
    "${PROJECT_SOURCE_DIR}/res/structures/manifest.json"
)
list(APPEND BEDROCKMAP_RESOURCE_FILES ${BEDROCKMAP_STRUCTURE_RESOURCE_FILES})'''
if "BEDROCKMAP_STRUCTURE_RESOURCE_FILES" not in s:
    if anchor not in s: raise SystemExit("CMake resource glob anchor missing")
    s=s.replace(anchor,addition,1)
cmake.write_text(s,encoding="utf-8")

header=UP/"src/include/controller/structurelibrary.h"
s=header.read_text(encoding="utf-8")
if "void installBundledStructures();" not in s:
    s=s.replace("    bool loadEntries(QJsonArray& array) const;","    bool loadEntries(QJsonArray& array) const;\n    void installBundledStructures();",1)
header.write_text(s,encoding="utf-8")

source=UP/"src/controller/structurelibrary.cpp"
s=source.read_text(encoding="utf-8")
old='''const QStringList allowedCategories{QStringLiteral("house"), QStringLiteral("castle"), QStringLiteral("mansion"),
    QStringLiteral("village"), QStringLiteral("city"), QStringLiteral("tower"), QStringLiteral("modern"),
    QStringLiteral("medieval"), QStringLiteral("other")};'''
new='''const QStringList allowedCategories{
    QStringLiteral("village"), QStringLiteral("city"), QStringLiteral("mansion"),
    QStringLiteral("castle"), QStringLiteral("modern_mansion"), QStringLiteral("modern_city"),
    QStringLiteral("big_house"), QStringLiteral("terrain"), QStringLiteral("skyscraper"),
    QStringLiteral("underground_city"), QStringLiteral("tree_house"),
    QStringLiteral("medieval_village"), QStringLiteral("fortress"), QStringLiteral("house"),
    QStringLiteral("tower"), QStringLiteral("modern"), QStringLiteral("medieval"), QStringLiteral("other")};'''
if old in s:s=s.replace(old,new,1)
elif "QStringLiteral(\"underground_city\")" not in s:raise SystemExit("StructureLibrary category list anchor missing")
s=s.replace('''StructureLibrary::StructureLibrary(QObject* parent) : QObject(parent) { QDir().mkpath(rootDirectory()); }''',
'''StructureLibrary::StructureLibrary(QObject* parent) : QObject(parent) {
    QDir().mkpath(rootDirectory());
    installBundledStructures();
}''',1)
method=r'''
void StructureLibrary::installBundledStructures() {
    QFile bundledManifest(QStringLiteral(":/bedrockmap/structures/manifest.json"));
    if (!bundledManifest.open(QIODevice::ReadOnly)) return;
    QJsonParseError parseError;
    const auto bundledDoc = QJsonDocument::fromJson(bundledManifest.readAll(), &parseError);
    if (parseError.error != QJsonParseError::NoError || !bundledDoc.isObject()) {
        setError(tr("The bundled offline structure index is damaged."));
        return;
    }
    QJsonArray current;
    if (!loadEntries(current)) {
        setError(tr("The saved structure library index is damaged."));
        return;
    }
    QSet<QString> known;
    for (const auto& item : current)
        if (item.isObject()) known.insert(item.toObject().value(QStringLiteral("id")).toString());
    bool changed = false;
    const auto bundled = bundledDoc.object().value(QStringLiteral("structures")).toArray();
    for (const auto& item : bundled) {
        if (!item.isObject()) continue;
        QJsonObject entry = item.toObject();
        const QString id = entry.value(QStringLiteral("id")).toString();
        const QString fileName = entry.value(QStringLiteral("file")).toString();
        if (id.isEmpty() || known.contains(id) || QFileInfo(fileName).fileName() != fileName ||
            !fileName.endsWith(QStringLiteral(".mcstructure"), Qt::CaseInsensitive)) continue;
        const QString finalPath = QDir(rootDirectory()).filePath(fileName);
        if (!QFileInfo::exists(finalPath)) {
            QFile bundledFile(QStringLiteral(":/bedrockmap/structures/") + fileName);
            if (!bundledFile.open(QIODevice::ReadOnly)) continue;
            const QByteArray bytes = bundledFile.readAll();
            if (bytes.isEmpty()) continue;
            QSaveFile output(finalPath);
            if (!output.open(QIODevice::WriteOnly) || output.write(bytes) != bytes.size() || !output.commit()) {
                output.cancelWriting();
                continue;
            }
        }
        const QFileInfo info(finalPath);
        if (!info.isFile() || info.size() <= 0) continue;
        entry.insert(QStringLiteral("fileSizeBytes"), static_cast<double>(info.size()));
        entry.insert(QStringLiteral("importedAt"), QStringLiteral("bundled"));
        current.append(entry);
        known.insert(id);
        changed = true;
    }
    if (!changed) return;
    QSaveFile manifest(manifestPath());
    const auto bytes = QJsonDocument(QJsonObject{{QStringLiteral("schemaVersion"), 1},
        {QStringLiteral("structures"), current}}).toJson(QJsonDocument::Indented);
    if (!manifest.open(QIODevice::WriteOnly) || manifest.write(bytes) != bytes.size() || !manifest.commit()) {
        setError(tr("Could not save the bundled offline structures to your library."));
        return;
    }
    emit entriesChanged();
}

'''
if "void StructureLibrary::installBundledStructures()" not in s:
    anchor="QVariantList StructureLibrary::entries() const {"
    if anchor not in s:raise SystemExit("StructureLibrary entries insertion anchor missing")
    s=s.replace(anchor,method+anchor,1)
if '#include <QSet>' not in s:s=s.replace('#include <QSaveFile>','#include <QSaveFile>\n#include <QSet>',1)
source.write_text(s,encoding="utf-8")

print("Offline .mcstructure resources are now bundled and installed into the private library on first launch.")
