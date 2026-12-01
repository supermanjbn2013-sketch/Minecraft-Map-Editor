#!/usr/bin/env python3
"""Integrate a persistent app-private mcstructure library into the pinned Qt app."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"

header = r"""#ifndef BEDROCKMAP_STRUCTURELIBRARY_H
#define BEDROCKMAP_STRUCTURELIBRARY_H
#include <QObject>
#include <QUrl>
#include <QVariantList>
#include <QJsonArray>

class StructureLibrary final : public QObject {
    Q_OBJECT
    Q_PROPERTY(QVariantList entries READ entries NOTIFY entriesChanged)
    Q_PROPERTY(QString lastError READ lastError NOTIFY lastErrorChanged)
public:
    explicit StructureLibrary(QObject* parent = nullptr);
    QVariantList entries() const;
    QString lastError() const { return last_error_; }
    Q_INVOKABLE QString importStructure(const QUrl& source, const QString& title = {}, const QString& category = QStringLiteral("other"));
    Q_INVOKABLE bool removeStructure(const QString& id);
    Q_INVOKABLE bool importStructureIntoActiveWorld(const QUrl& url);
signals:
    void entriesChanged();
    void lastErrorChanged();
private:
    QString rootDirectory() const;
    QString manifestPath() const;
    bool loadEntries(QJsonArray& array) const;
    void setError(const QString& error);
    QString last_error_;
};
#endif
"""

source = r"""#include "controller/structurelibrary.h"
#include <QCoreApplication>
#include <QDateTime>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QRegularExpression>
#include <QSaveFile>
#include <QStandardPaths>
#include <QUuid>
#include "controller/mcstructurevolumesource.h"
#include "io/documentio.h"

namespace {
const QStringList allowedCategories{QStringLiteral("house"), QStringLiteral("castle"), QStringLiteral("mansion"),
    QStringLiteral("village"), QStringLiteral("city"), QStringLiteral("tower"), QStringLiteral("modern"),
    QStringLiteral("medieval"), QStringLiteral("other")};
QString cleanTitle(QString value) {
    value.replace(QLatin1Char('\\\\'), QLatin1Char('_'));
    value.replace(QRegularExpression(QStringLiteral("[/:*?<>|]")), QStringLiteral("_"));
    for (QChar& ch : value) if (ch.unicode() < 32) ch = QLatin1Char('_');
    value = value.trimmed().left(80);
    return value.isEmpty() ? QStringLiteral("Structure") : value;
}}

StructureLibrary::StructureLibrary(QObject* parent) : QObject(parent) { QDir().mkpath(rootDirectory()); }
QString StructureLibrary::rootDirectory() const {
    return QDir(QStandardPaths::writableLocation(QStandardPaths::AppLocalDataLocation)).filePath(QStringLiteral("structure-library"));
}
QString StructureLibrary::manifestPath() const { return QDir(rootDirectory()).filePath(QStringLiteral("manifest.json")); }
void StructureLibrary::setError(const QString& value) {
    if (last_error_ == value) return;
    last_error_ = value;
    emit lastErrorChanged();
}
bool StructureLibrary::loadEntries(QJsonArray& array) const {
    QFile file(manifestPath());
    if (!file.exists()) { array = {}; return true; }
    if (!file.open(QIODevice::ReadOnly)) return false;
    QJsonParseError parseError;
    const auto doc = QJsonDocument::fromJson(file.readAll(), &parseError);
    if (parseError.error != QJsonParseError::NoError || !doc.isObject()) return false;
    array = doc.object().value(QStringLiteral("structures")).toArray();
    return true;
}
QVariantList StructureLibrary::entries() const {
    QJsonArray array;
    if (!loadEntries(array)) return {};
    QVariantList result;
    const QString root = QFileInfo(rootDirectory()).canonicalFilePath();
    for (const auto& item : array) {
        if (!item.isObject()) continue;
        const auto obj = item.toObject();
        const QString rel = obj.value(QStringLiteral("file")).toString();
        if (rel.isEmpty() || QDir::isAbsolutePath(rel) || rel.contains(QStringLiteral("..")) || rel.contains(QLatin1Char('\\'))) continue;
        const QString path = QFileInfo(QDir(rootDirectory()).filePath(rel)).canonicalFilePath();
        if (path.isEmpty() || !(path == root || path.startsWith(root + QLatin1Char('/'))) || !QFileInfo(path).isFile()) continue;
        result.append(obj.toVariantMap());
    }
    return result;
}
QString StructureLibrary::importStructure(const QUrl& source, const QString& title, const QString& category) {
    setError({});
    const QString sourceName = io::DocumentIo::displayName(source);
    if (source.isEmpty() || !sourceName.endsWith(QStringLiteral(".mcstructure"), Qt::CaseInsensitive)) {
        setError(tr("Choose a .mcstructure file."));
        return {};
    }
    const QString id = QUuid::createUuid().toString(QUuid::WithoutBraces);
    const QString fileName = id + QStringLiteral(".mcstructure");
    const QString finalPath = QDir(rootDirectory()).filePath(fileName);
    const QString tempPath = finalPath + QStringLiteral(".partial");
    const QString copyError = io::DocumentIo::writeStream(QUrl::fromLocalFile(tempPath), [&](QIODevice& output) {
        auto input = io::DocumentIo::openRead(source);
        if (!input.ok()) return input.error;
        char buffer[65536];
        for (;;) {
            const qint64 n = input.file->read(buffer, sizeof(buffer));
            if (n < 0) return input.file->errorString();
            if (n == 0) break;
            if (output.write(buffer, n) != n) return output.errorString();
        }
        return QString{};
    });
    if (!copyError.isEmpty()) { QFile::remove(tempPath); setError(copyError); return {}; }
    const auto validation = McstructureVolumeSource::loadStructure(QUrl::fromLocalFile(tempPath), [](int) {});
    if (!validation.valid()) {
        QFile::remove(tempPath);
        setError(validation.error.isEmpty() ? tr("The structure file is invalid.") : validation.error);
        return {};
    }
    const QFileInfo info(tempPath);
    if (info.size() <= 0 || !QFile::rename(tempPath, finalPath)) {
        QFile::remove(tempPath);
        setError(tr("Could not publish the structure into the library."));
        return {};
    }
    QJsonArray array;
    if (!loadEntries(array)) { QFile::remove(finalPath); setError(tr("The structure library index is damaged.")); return {}; }
    const QString display = cleanTitle(title.isEmpty() ? sourceName.left(sourceName.lastIndexOf('.')) : title);
    const QString selectedCategory = allowedCategories.contains(category) ? category : QStringLiteral("other");
    array.append(QJsonObject{{QStringLiteral("id"), id}, {QStringLiteral("title"), display},
        {QStringLiteral("category"), selectedCategory}, {QStringLiteral("file"), fileName},
        {QStringLiteral("fileSizeBytes"), static_cast<double>(info.size())},
        {QStringLiteral("importedAt"), QDateTime::currentDateTimeUtc().toString(Qt::ISODate)}});
    QSaveFile manifest(manifestPath());
    const auto bytes = QJsonDocument(QJsonObject{{QStringLiteral("schemaVersion"), 1},
        {QStringLiteral("structures"), array}}).toJson(QJsonDocument::Indented);
    if (!manifest.open(QIODevice::WriteOnly) || manifest.write(bytes) != bytes.size() || !manifest.commit()) {
        QFile::remove(finalPath); setError(tr("Could not save the structure library index.")); return {};
    }
    emit entriesChanged();
    return id;
}
bool StructureLibrary::removeStructure(const QString& id) {
    setError({});
    QJsonArray source;
    if (!loadEntries(source)) { setError(tr("The structure library index is damaged.")); return false; }
    QJsonArray kept;
    QString fileName;
    for (const auto& item : source) {
        const auto obj = item.toObject();
        if (obj.value(QStringLiteral("id")).toString() == id) fileName = obj.value(QStringLiteral("file")).toString();
        else kept.append(obj);
    }
    if (fileName.isEmpty() || QDir::isAbsolutePath(fileName) || fileName.contains(QStringLiteral("..")) ||
        fileName.contains(QLatin1Char('\\'))) { setError(tr("The selected structure was not found or its path is unsafe.")); return false; }
    const QString root = QFileInfo(rootDirectory()).canonicalFilePath();
    const QString path = QFileInfo(QDir(rootDirectory()).filePath(fileName)).canonicalFilePath();
    if (path.isEmpty() || !path.startsWith(root + QLatin1Char('/')) || !QFileInfo(path).isFile()) {
        setError(tr("Could not safely locate the library copy.")); return false;
    }
    const QString stagedPath = path + QStringLiteral(".deleting");
    if (QFile::exists(stagedPath) || !QFile::rename(path, stagedPath)) {
        setError(tr("Could not stage the library copy for deletion.")); return false;
    }
    QSaveFile manifest(manifestPath());
    const auto bytes = QJsonDocument(QJsonObject{{QStringLiteral("schemaVersion"), 1},
        {QStringLiteral("structures"), kept}}).toJson(QJsonDocument::Indented);
    if (!manifest.open(QIODevice::WriteOnly) || manifest.write(bytes) != bytes.size() || !manifest.commit()) {
        QFile::rename(stagedPath, path);
        setError(tr("Could not update the structure library index.")); return false;
    }
    if (!QFile::remove(stagedPath)) {
        setError(tr("The structure was removed from the library, but its private file could not be cleaned up."));
    }
    emit entriesChanged();
    return true;
}
"""

def create(path, content):
    target = UP / path
    if target.exists():
        if target.read_text(encoding="utf-8") != content:
            raise SystemExit(f"Unexpected existing file: {path}")
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

create("src/include/controller/structurelibrary.h", header)
create("src/controller/structurelibrary.cpp", source)

h = UP / "src/include/controller/appcontroller.h"
s = h.read_text(encoding="utf-8")
if '#include "controller/structurelibrary.h"' not in s:
    s = s.replace('#include "controller/sessioncontroller.h"\n', '#include "controller/sessioncontroller.h"\n#include "controller/structurelibrary.h"\n', 1)
if 'Q_INVOKABLE bool importStructureIntoActiveWorld(const QUrl& url);' not in s:
    s = s.replace('    Q_INVOKABLE void openMcstructureFile(const QUrl& url);\n',
                  '    Q_INVOKABLE bool importStructureIntoActiveWorld(const QUrl& url);\\n    Q_INVOKABLE void openMcstructureFile(const QUrl& url);\\n', 1)
if 'Q_PROPERTY(StructureLibrary* structureLibrary READ structureLibrary CONSTANT)' not in s:
    s = s.replace('Q_PROPERTY(WorldListModel* worlds READ worlds CONSTANT)\n', 'Q_PROPERTY(WorldListModel* worlds READ worlds CONSTANT)\n    Q_PROPERTY(StructureLibrary* structureLibrary READ structureLibrary CONSTANT)\n', 1)
if 'StructureLibrary* structureLibrary()' not in s:
    s = s.replace('[[nodiscard]] WorldListModel* worlds() { return &worlds_; }\n', '[[nodiscard]] WorldListModel* worlds() { return &worlds_; }\n    [[nodiscard]] StructureLibrary* structureLibrary() { return &structure_library_; }\n', 1)
if 'StructureLibrary structure_library_;' not in s:
    s = s.replace('WorldListModel worlds_;\n', 'WorldListModel worlds_;\n    StructureLibrary structure_library_;\n', 1)
# Normalize literal backslash-n sequences from earlier patch revisions.
s = s.replace(";\\n    Q_INVOKABLE", ";\n    Q_INVOKABLE")
s = s.replace(";\\n", ";\n")
h.write_text(s, encoding="utf-8")

cpp = UP / "src/controller/appcontroller.cpp"
s = cpp.read_text(encoding="utf-8")
if 'structure_library_(this)' not in s:
    s = s.replace('worlds_(this),\n      notifications_(this),', 'worlds_(this),\n      structure_library_(this),\n      notifications_(this),', 1)
method_anchor = 'void AppController::openFile(const QUrl& url) {'
method = r"""bool AppController::importStructureIntoActiveWorld(const QUrl& url) {
    auto* world = qobject_cast<WorldSession*>(sessions_.activeSession());
    if (!world || !world->ready()) {
        notifications_.warning(tr("Open a ready world before placing a library structure."));
        return false;
    }
    auto* voxel = world->voxelView();
    world->setWorkspaceRoute(QStringLiteral("voxel"));
    if (!voxel->hasVoxelModel()) {
        notifications_.warning(tr("Open the 3D view and load an area before placing a structure."));
        return false;
    }
    if (!voxel->importStructure(url)) {
        notifications_.warning(tr("The structure preview could not be started. Wait for current 3D operations to finish."));
        return false;
    }
    return true;
}

"""
if method_anchor in s and 'AppController::importStructureIntoActiveWorld' not in s:
    s = s.replace(method_anchor, method + method_anchor, 1)
elif 'AppController::importStructureIntoActiveWorld' not in s:
    raise SystemExit("AppController active-world structure import insertion point missing")
cpp.write_text(s, encoding="utf-8")
print("Persistent structure library service and active-world import bridge integrated.")
