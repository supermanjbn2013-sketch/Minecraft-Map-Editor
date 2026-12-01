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
)'''
if "BEDROCKMAP_STRUCTURE_RESOURCE_FILES" not in s:
    if anchor not in s: raise SystemExit("CMake resource glob anchor missing")
    s=s.replace(anchor,addition,1)
resource_anchor='''qt_add_resources(BedrockMap app_assets
    PREFIX "${BEDROCKMAP_RESOURCE_PREFIX}"
    BASE "${PROJECT_SOURCE_DIR}/res"
    FILES ${BEDROCKMAP_RESOURCE_FILES}
    OPTIONS ${BEDROCKMAP_ASSET_COMPRESSION_OPTIONS}
)'''
resource_add=resource_anchor+'''

# These .mcstructure files already contain zlib-compressed Bedrock NBT. Keep
# their bytes intact in Qt resources instead of recompressing every asset.
qt_add_resources(BedrockMap offline_structure_assets
    PREFIX "${BEDROCKMAP_RESOURCE_PREFIX}"
    BASE "${PROJECT_SOURCE_DIR}/res"
    FILES ${BEDROCKMAP_STRUCTURE_RESOURCE_FILES}
)'''
if "BEDROCKMAP_STRUCTURE_RESOURCE_FILES" not in s:
    if anchor not in s: raise SystemExit("CMake resource glob anchor missing")
    s=s.replace(anchor,addition,1)
if "offline_structure_assets" not in s:
    if resource_anchor not in s: raise SystemExit("CMake app resource target anchor missing")
    s=s.replace(resource_anchor,resource_add,1)
cmake.write_text(s,encoding="utf-8")

header=UP/"src/include/controller/structurelibrary.h"
s=header.read_text(encoding="utf-8")
if "void installBundledStructures();" not in s:
    s=s.replace("    bool loadEntries(QJsonArray& array) const;","    bool loadEntries(QJsonArray& array) const;\n    void installBundledStructures();",1)
header.write_text(s,encoding="utf-8")

# Compressed Bedrock format-version-2 files are part of the offline pack. The pinned
# bedrock-level parser understands v2 block arrays but expects the structure compound
# expanded, so adapt the Qt source boundary to inflate that field before parsing.
volumeSource=UP/"src/controller/mcstructurevolumesource.cpp"
vs=volumeSource.read_text(encoding="utf-8")
if '#include <zlib.h>' not in vs: vs=vs.replace('#include <utility>','#include <utility>\n#include <limits>\n#include <zlib.h>',1)
old_parse='''        auto parsed = bl::nbt::parse_one(std::span(reinterpret_cast<const byte_t*>(raw.constData()), static_cast<size_t>(raw.size())));
        std::shared_ptr<const bl::nbt::compound_tag> root(parsed.root);
        if (!parsed || !root) {
            error = QCoreApplication::translate("BlockVolumeController", "Could not read the structure NBT: %1")
                        .arg(bl::nbt::parse_error_to_string(parsed.error_code));
            return {};
        }
        return root;'''
new_parse=r'''        auto parsed = bl::nbt::parse_one(std::span(reinterpret_cast<const byte_t*>(raw.constData()), static_cast<size_t>(raw.size())));
        std::shared_ptr<const bl::nbt::compound_tag> root(parsed.root);
        if (!parsed || !root) {
            error = QCoreApplication::translate("BlockVolumeController", "Could not read the structure NBT: %1")
                        .arg(bl::nbt::parse_error_to_string(parsed.error_code));
            return {};
        }

        const auto* compressionTag = root->get("compression");
        const auto* compression = compressionTag ? compressionTag->as<bl::nbt::int_tag*>() : nullptr;
        if (compressionTag && !compression) {
            error = QCoreApplication::translate("BlockVolumeController", "The structure compression field is invalid.");
            return {};
        }
        if (compression && compression->value == 1) {
            const auto* structureTag = root->get("structure");
            const auto* compressedTag = structureTag ? structureTag->as<bl::nbt::byte_array_tag*>() : nullptr;
            if (!compressedTag || compressedTag->value.empty() ||
                compressedTag->value.size() > static_cast<size_t>(std::numeric_limits<uInt>::max())) {
                error = QCoreApplication::translate("BlockVolumeController", "The compressed structure payload is invalid.");
                return {};
            }
            QByteArray compressed;
            compressed.resize(static_cast<qsizetype>(compressedTag->value.size()));
            for (size_t i = 0; i < compressedTag->value.size(); ++i)
                compressed[static_cast<qsizetype>(i)] = static_cast<char>(compressedTag->value[i]);

            z_stream stream{};
            stream.next_in = reinterpret_cast<Bytef*>(compressed.data());
            stream.avail_in = static_cast<uInt>(compressed.size());
            if (inflateInit(&stream) != Z_OK) {
                error = QCoreApplication::translate("BlockVolumeController", "Could not initialize structure decompression.");
                return {};
            }
            QByteArray expanded;
            char chunk[65536];
            int status = Z_OK;
            bool oversized = false;
            constexpr qsizetype maximumExpandedBytes = 128 * 1024 * 1024;
            while (status == Z_OK) {
                stream.next_out = reinterpret_cast<Bytef*>(chunk);
                stream.avail_out = sizeof(chunk);
                status = inflate(&stream, Z_NO_FLUSH);
                const qsizetype produced = sizeof(chunk) - stream.avail_out;
                if (produced > 0) {
                    if (expanded.size() > maximumExpandedBytes - produced) {
                        oversized = true;
                        break;
                    }
                    expanded.append(chunk, produced);
                }
            }
            inflateEnd(&stream);
            if (oversized || status != Z_STREAM_END || expanded.isEmpty()) {
                error = QCoreApplication::translate("BlockVolumeController", "The compressed structure is damaged or exceeds the 128 MiB limit.");
                return {};
            }
            auto innerParsed = bl::nbt::parse_one(std::span(reinterpret_cast<const byte_t*>(expanded.constData()),
                                                             static_cast<size_t>(expanded.size())));
            std::unique_ptr<bl::nbt::compound_tag> innerRoot(innerParsed.root);
            if (!innerParsed || !innerRoot) {
                error = QCoreApplication::translate("BlockVolumeController", "Could not read the decompressed structure data.");
                return {};
            }
            auto combined = std::make_shared<bl::nbt::compound_tag>("");
            for (const char* key : {"format_version", "size", "structure_world_origin"}) {
                if (const auto* tag = root->get(key)) combined->put(tag->copy());
            }
            auto* structure = new bl::nbt::compound_tag("structure");
            for (const auto& item : innerRoot->value) structure->put(item.second->copy());
            combined->put(structure);
            return combined;
        }
        if (compression && compression->value != 0) {
            error = QCoreApplication::translate("BlockVolumeController", "This structure compression method is not supported.");
            return {};
        }
        return root;'''
if old_parse not in vs:
    if "maximumExpandedBytes = 128 * 1024 * 1024" not in vs:
        raise SystemExit("McstructureVolumeSource parseRoot insertion anchor missing")
else:
    vs=vs.replace(old_parse,new_parse,1)
volumeSource.write_text(vs,encoding="utf-8")

cmake=UP/"CMakeLists.txt"
cm=cmake.read_text(encoding="utf-8")
if "target_link_libraries(BedrockMapCore PUBLIC log z)" not in cm:
    cm=cm.replace("target_link_libraries(BedrockMapCore PUBLIC log)","target_link_libraries(BedrockMapCore PUBLIC log z)",1)
cmake.write_text(cm,encoding="utf-8")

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
