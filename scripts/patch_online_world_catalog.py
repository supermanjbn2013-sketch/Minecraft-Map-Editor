#!/usr/bin/env python3
"""Integrate the online .mcworld catalog and persistent download library into Qt/QML."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"

header = r"""#ifndef BEDROCKMAP_ONLINEWORLDCATALOG_H
#define BEDROCKMAP_ONLINEWORLDCATALOG_H
#include <QObject>
#include <QVariantList>
#include <QNetworkAccessManager>
#include <QNetworkReply>
#include <QSaveFile>
#include <QJsonArray>
#include <QJsonObject>
#include <memory>

class OnlineWorldCatalog final : public QObject {
    Q_OBJECT
    Q_PROPERTY(QVariantList worlds READ worlds NOTIFY worldsChanged)
    Q_PROPERTY(QVariantList downloadedWorlds READ downloadedWorlds NOTIFY downloadedWorldsChanged)
    Q_PROPERTY(bool loading READ loading NOTIFY loadingChanged)
    Q_PROPERTY(bool downloading READ downloading NOTIFY downloadingChanged)
    Q_PROPERTY(qreal downloadProgress READ downloadProgress NOTIFY downloadProgressChanged)
    Q_PROPERTY(QString status READ status NOTIFY statusChanged)
public:
    explicit OnlineWorldCatalog(QObject* parent = nullptr);
    QVariantList worlds() const;
    QVariantList downloadedWorlds() const;
    bool loading() const { return loading_; }
    bool downloading() const { return downloading_; }
    qreal downloadProgress() const { return download_progress_; }
    QString status() const { return status_; }
    Q_INVOKABLE void refreshCatalog();
    Q_INVOKABLE void downloadWorld(const QString& id);
    Q_INVOKABLE bool removeDownload(const QString& id);
signals:
    void worldsChanged();
    void downloadedWorldsChanged();
    void loadingChanged();
    void downloadingChanged();
    void downloadProgressChanged();
    void statusChanged();
    void worldReadyToOpen(const QString& localUrl);
private:
    QString rootDirectory() const;
    QString manifestPath() const;
    bool loadManifest(QJsonArray& items) const;
    bool saveManifest(const QJsonArray& items) const;
    void setStatus(const QString& value);
    void setLoading(bool value);
    void setDownloading(bool value);
    void finishDownload(QNetworkReply* reply, const QString& id, const QJsonObject& item);
    QNetworkAccessManager network_;
    QJsonArray catalog_;
    QJsonArray library_;
    QSaveFile* activeFile_{nullptr};
    QNetworkReply* activeReply_{nullptr};
    QString activeId_;
    QString activeTempPath_;
    qreal download_progress_{0};
    bool loading_{false};
    bool downloading_{false};
    QString status_;
    bool manifest_valid_{true};
};
#endif
"""

source = r"""#include "controller/onlineworldcatalog.h"
#include <QCryptographicHash>
#include <QDateTime>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QJsonDocument>
#include <QJsonObject>
#include <QSaveFile>
#include <QStandardPaths>
#include <QUrl>
#include <QNetworkRequest>
#include <QNetworkReply>
#include <archive.h>
#include <archive_entry.h>
#include <cerrno>
#include <limits>

namespace {
const QUrl catalogUrl(QStringLiteral("https://raw.githubusercontent.com/supermanjbn2013-sketch/Minecraft-Map-Editor/main/catalog/worlds.json"));
QString safeName(QString value) {
    value.replace(QRegularExpression(QStringLiteral("[^A-Za-z0-9._-]")), QStringLiteral("_"));
    value = value.left(80);
    return value.isEmpty() ? QStringLiteral("world") : value;
}
bool unsafeArchivePath(const QString& name) {
    if (name.isEmpty() || name.startsWith(QLatin1Char('/')) ||
        name.contains(QLatin1Char('\\')) || name.contains(QLatin1Char(':'))) return true;
    QString normalized = name;
    while (normalized.endsWith(QLatin1Char('/'))) normalized.chop(1);
    if (normalized.isEmpty()) return true;
    const QString clean = QDir::cleanPath(normalized);
    if (clean == QStringLiteral(".") || clean == QStringLiteral("..") ||
        clean.startsWith(QStringLiteral("../")) || clean != normalized) return true;
    const auto parts = clean.split(QLatin1Char('/'), Qt::SkipEmptyParts);
    for (const auto& part : parts) {
        if (part == QStringLiteral(".") || part == QStringLiteral("..")) return true;
    }
    return false;
}
}

OnlineWorldCatalog::OnlineWorldCatalog(QObject* parent) : QObject(parent) {
    QDir().mkpath(rootDirectory());
    manifest_valid_ = loadManifest(library_);
    // Network access starts only when the user opens the online catalog and taps Refresh.
}
QString OnlineWorldCatalog::rootDirectory() const {
    return QDir(QStandardPaths::writableLocation(QStandardPaths::AppLocalDataLocation)).filePath(QStringLiteral("online-world-library"));
}
QString OnlineWorldCatalog::manifestPath() const { return QDir(rootDirectory()).filePath(QStringLiteral("manifest.json")); }
void OnlineWorldCatalog::setStatus(const QString& value) {
    if (status_ == value) return;
    status_ = value;
    emit statusChanged();
}
void OnlineWorldCatalog::setLoading(bool value) {
    if (loading_ == value) return;
    loading_ = value;
    emit loadingChanged();
}
void OnlineWorldCatalog::setDownloading(bool value) {
    if (downloading_ == value) return;
    downloading_ = value;
    emit downloadingChanged();
}
bool OnlineWorldCatalog::loadManifest(QJsonArray& items) const {
    QFile file(manifestPath());
    if (!file.exists()) { items = {}; return true; }
    if (file.size() > 4 * 1024 * 1024 || !file.open(QIODevice::ReadOnly)) return false;
    QJsonParseError error;
    const auto doc = QJsonDocument::fromJson(file.readAll(), &error);
    if (error.error != QJsonParseError::NoError || !doc.isObject() ||
        (!doc.object().value(QStringLiteral("schemaVersion")).isDouble() ||
         doc.object().value(QStringLiteral("schemaVersion")).toDouble() != 1.0) ||
        !doc.object().value(QStringLiteral("worlds")).isArray()) return false;
    const QJsonArray stored = doc.object().value(QStringLiteral("worlds")).toArray();
    if (stored.size() > 5000) return false;
    QSet<QString> ids;
    static const QRegularExpression validId(QStringLiteral("^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$"));
    for (const auto& value : stored) {
        if (!value.isObject()) return false;
        const QJsonObject item = value.toObject();
        const QString id = item.value(QStringLiteral("id")).toString();
        const QString name = item.value(QStringLiteral("file")).toString();
        const QString title = item.value(QStringLiteral("title")).toString();
        const QString creator = item.value(QStringLiteral("creator")).toString();
        const QString category = item.value(QStringLiteral("category")).toString();
        const QString description = item.value(QStringLiteral("description")).toString();
        static const QSet<QString> allowedCategories{QStringLiteral("city"), QStringLiteral("village"),
            QStringLiteral("castle"), QStringLiteral("terrain"), QStringLiteral("structure"), QStringLiteral("other")};
        if (!item.value(QStringLiteral("id")).isString() || !item.value(QStringLiteral("file")).isString() ||
            !item.value(QStringLiteral("title")).isString() || !item.value(QStringLiteral("creator")).isString() ||
            !item.value(QStringLiteral("category")).isString() || !item.value(QStringLiteral("description")).isString() ||
            !validId.match(id).hasMatch() || ids.contains(id) ||
            name != safeName(id) + QStringLiteral(".mcworld") ||
            title.trimmed().isEmpty() || title.size() > 120 ||
            creator.trimmed().isEmpty() || creator.size() > 80 || description.size() > 1000 ||
            !allowedCategories.contains(category)) return false;
        ids.insert(id);
    }
    items = stored;
    return true;
}
bool OnlineWorldCatalog::saveManifest(const QJsonArray& items) const {
    QSaveFile file(manifestPath());
    const auto bytes = QJsonDocument(QJsonObject{{QStringLiteral("schemaVersion"), 1},
        {QStringLiteral("worlds"), items}}).toJson(QJsonDocument::Indented);
    return file.open(QIODevice::WriteOnly) && file.write(bytes) == bytes.size() && file.commit();
}
QVariantList OnlineWorldCatalog::worlds() const {
    QVariantList result;
    for (const auto& value : catalog_) if (value.isObject()) result.append(value.toObject().toVariantMap());
    return result;
}
QVariantList OnlineWorldCatalog::downloadedWorlds() const {
    QVariantList result;
    for (const auto& value : library_) {
        if (!value.isObject()) continue;
        auto item = value.toObject();
        const QString file = item.value(QStringLiteral("file")).toString();
        if (file.isEmpty() || QDir::isAbsolutePath(file) || file.contains(QStringLiteral("..")) || file.contains(QLatin1Char('\\'))) continue;
        const QString path = QFileInfo(QDir(rootDirectory()).filePath(file)).canonicalFilePath();
        const QString root = QFileInfo(rootDirectory()).canonicalFilePath();
        if (path.isEmpty() || !path.startsWith(root + QLatin1Char('/')) || !QFileInfo(path).isFile()) continue;
        item.insert(QStringLiteral("localUrl"), QUrl::fromLocalFile(path).toString());
        result.append(item.toVariantMap());
    }
    return result;
}
void OnlineWorldCatalog::refreshCatalog() {
    if (loading_) return;
    setLoading(true);
    setStatus(tr("Loading online catalog…"));
    QNetworkRequest request(catalogUrl);
    request.setAttribute(QNetworkRequest::RedirectPolicyAttribute, QNetworkRequest::NoLessSafeRedirectPolicy);
    request.setTransferTimeout(30000);
    auto* reply = network_.get(request);
    auto catalogBytes = std::make_shared<QByteArray>();
    connect(reply, &QNetworkReply::readyRead, this, [reply, catalogBytes] {
        constexpr qsizetype maximumCatalogBytes = 1024 * 1024;
        const QByteArray chunk = reply->readAll();
        if (catalogBytes->size() > maximumCatalogBytes - chunk.size()) {
            reply->setProperty("catalogTooLarge", true);
            reply->abort();
            return;
        }
        catalogBytes->append(chunk);
    });
    connect(reply, &QNetworkReply::finished, this, [this, reply, catalogBytes] {
        const QByteArray tail = reply->readAll();
        constexpr qsizetype maximumCatalogBytes = 1024 * 1024;
        if (catalogBytes->size() > maximumCatalogBytes - tail.size())
            reply->setProperty("catalogTooLarge", true);
        else
            catalogBytes->append(tail);
        const auto data = *catalogBytes;
        const auto error = reply->error();
        const auto message = reply->errorString();
        const bool catalogTooLarge = reply->property("catalogTooLarge").toBool();
        reply->deleteLater();
        setLoading(false);
        if (catalogTooLarge) {
            setStatus(tr("Catalog rejected: manifest exceeds the 1 MiB size limit."));
            return;
        }
        if (error != QNetworkReply::NoError) {
            setStatus(tr("Catalog unavailable: %1").arg(message));
            return;
        }
        QJsonParseError parse;
        const auto doc = QJsonDocument::fromJson(data, &parse);
        if (parse.error != QJsonParseError::NoError || !doc.isObject() ||
            (!doc.object().value(QStringLiteral("schemaVersion")).isDouble() ||
             doc.object().value(QStringLiteral("schemaVersion")).toDouble() != 1.0) ||
            !doc.object().value(QStringLiteral("worlds")).isArray()) {
            setStatus(tr("The online catalog format is invalid."));
            return;
        }
        const QJsonArray incoming = doc.object().value(QStringLiteral("worlds")).toArray();
        if (incoming.size() > 5000) {
            setStatus(tr("Catalog rejected: no more than 5,000 entries are allowed."));
            return;
        }
        QSet<QString> ids;
        for (const auto& value : incoming) {
            if (!value.isObject()) {
                setStatus(tr("The online catalog contains an invalid entry."));
                return;
            }
            const QJsonObject item = value.toObject();
            const QString id = item.value(QStringLiteral("id")).toString();
            const QString title = item.value(QStringLiteral("title")).toString();
            const QString creator = item.value(QStringLiteral("creator")).toString();
            const QString description = item.value(QStringLiteral("description")).toString();
            const QString category = item.value(QStringLiteral("category")).toString();
            const QString checksum = item.value(QStringLiteral("sha256")).toString();
            const QUrl download(item.value(QStringLiteral("downloadUrl")).toString());
            const QUrl preview(item.value(QStringLiteral("previewImageUrl")).toString());
            static const QRegularExpression validId(QStringLiteral("^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$"));
            static const QRegularExpression validHash(QStringLiteral("^[A-Fa-f0-9]{64}$"));
            static const QSet<QString> categories{QStringLiteral("city"), QStringLiteral("village"),
                QStringLiteral("castle"), QStringLiteral("terrain"), QStringLiteral("structure"), QStringLiteral("other")};
            const bool invalidPreview = item.contains(QStringLiteral("previewImageUrl")) &&
                (!item.value(QStringLiteral("previewImageUrl")).isString() || !preview.isValid() ||
                 preview.scheme() != QStringLiteral("https") || preview.host().isEmpty() || !preview.userInfo().isEmpty());
            const bool invalidChecksum = item.contains(QStringLiteral("sha256")) &&
                (!item.value(QStringLiteral("sha256")).isString() || !validHash.match(checksum).hasMatch());
            if (!validId.match(id).hasMatch() || ids.contains(id) || title.trimmed().isEmpty() ||
                title.size() > 120 || creator.trimmed().isEmpty() || creator.size() > 80 ||
                description.size() > 1000 || !item.value(QStringLiteral("description")).isString() ||
                !item.value(QStringLiteral("creator")).isString() || !item.value(QStringLiteral("title")).isString() ||
                !categories.contains(category) || invalidChecksum ||
                invalidPreview || !download.isValid() || download.scheme() != QStringLiteral("https") || download.host().isEmpty() ||
                !download.userInfo().isEmpty()) {
                setStatus(tr("The online catalog contains an invalid or duplicate entry."));
                return;
            }
            ids.insert(id);
        }
        catalog_ = incoming;
        emit worldsChanged();
        if (!manifest_valid_) {
            setStatus(tr("Catalog loaded, but My World Library index is invalid or unreadable. Downloads and deletions are disabled to protect saved files."));
            return;
        }
        setStatus(catalog_.isEmpty() ? tr("Catalog is empty. Add your own entries to catalog/worlds.json.") :
                                      tr("%1 worlds available.").arg(catalog_.size()));
    });
}
void OnlineWorldCatalog::downloadWorld(const QString& id) {
    if (!manifest_valid_) { setStatus(tr("My World Library index is invalid; downloads are disabled to protect existing files.")); return; }
    if (downloading_) { setStatus(tr("A download is already running.")); return; }
    QJsonObject item;
    for (const auto& value : catalog_) {
        const auto candidate = value.toObject();
        if (candidate.value(QStringLiteral("id")).toString() == id) { item = candidate; break; }
    }
    const QUrl url(item.value(QStringLiteral("downloadUrl")).toString());
    static const QRegularExpression validId(QStringLiteral("^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$"));
    if (item.isEmpty() || !validId.match(id).hasMatch() || !url.isValid() ||
        url.scheme() != QStringLiteral("https") || url.host().isEmpty() || !url.userInfo().isEmpty()) {
        setStatus(tr("This catalog entry has no valid HTTPS download."));
        return;
    }
    for (const auto& value : library_) {
        const QJsonObject saved = value.toObject();
        if (saved.value(QStringLiteral("id")).toString() != id) continue;
        const QString existing = saved.value(QStringLiteral("file")).toString();
        if (!existing.isEmpty() && QFileInfo(QDir(rootDirectory()).filePath(existing)).isFile()) {
            setStatus(tr("%1 is already in My World Library.").arg(saved.value(QStringLiteral("title")).toString()));
            return;
        }
    }
    const QString fileName = safeName(id) + QStringLiteral(".mcworld");
    activeTempPath_ = QDir(rootDirectory()).filePath(fileName + QStringLiteral(".part"));
    activeFile_ = new QSaveFile(activeTempPath_, this);
    if (!activeFile_->open(QIODevice::WriteOnly)) {
        delete activeFile_; activeFile_ = nullptr;
        setStatus(tr("Cannot create the download file."));
        return;
    }
    activeId_ = id;
    setDownloading(true);
    download_progress_ = 0;
    emit downloadProgressChanged();
    setStatus(tr("Downloading %1…").arg(item.value(QStringLiteral("title")).toString()));
    QNetworkRequest request(url);
    request.setAttribute(QNetworkRequest::RedirectPolicyAttribute, QNetworkRequest::NoLessSafeRedirectPolicy);
    request.setTransferTimeout(120000);
    activeReply_ = network_.get(request);
    connect(activeReply_, &QNetworkReply::readyRead, this, [this] {
        if (!activeReply_ || !activeFile_) return;
        const auto bytes = activeReply_->readAll();
        constexpr qint64 maximumDownloadBytes = 1024LL * 1024 * 1024;
        if (activeFile_->size() > maximumDownloadBytes - bytes.size()) {
            activeReply_->setProperty("downloadTooLarge", true);
            activeReply_->abort();
            return;
        }
        if (activeFile_->write(bytes) != bytes.size()) {
            activeReply_->setProperty("writeFailed", true);
            activeReply_->abort();
        }
    });
    connect(activeReply_, &QNetworkReply::downloadProgress, this, [this](qint64 received, qint64 total) {
        download_progress_ = total > 0 ? qBound<qreal>(0, qreal(received) / total, 1) : 0;
        emit downloadProgressChanged();
    });
    connect(activeReply_, &QNetworkReply::finished, this, [this, id, item] {
        auto* reply = activeReply_;
        activeReply_ = nullptr;
        finishDownload(reply, id, item);
        reply->deleteLater();
    });
}
void OnlineWorldCatalog::finishDownload(QNetworkReply* reply, const QString& id, const QJsonObject& item) {
    if (activeFile_ && reply->bytesAvailable() > 0) {
        const auto bytes = reply->readAll();
        constexpr qint64 maximumDownloadBytes = 1024LL * 1024 * 1024;
        if (activeFile_->size() > maximumDownloadBytes - bytes.size()) {
            reply->setProperty("downloadTooLarge", true);
        } else if (activeFile_->write(bytes) != bytes.size()) {
            reply->setProperty("writeFailed", true);
        }
    }
    QString error;
    if (reply->error() != QNetworkReply::NoError) error = reply->errorString();
    if (reply->property("writeFailed").toBool()) error = tr("Could not write the downloaded file.");
    if (reply->property("downloadTooLarge").toBool()) error = tr("The world archive exceeds the 1 GiB download limit.");
    if (activeFile_) {
        if (error.isEmpty()) {
            if (!activeFile_->commit()) error = tr("Could not finish saving the download.");
        } else {
            activeFile_->cancelWriting();
        }
    }
    delete activeFile_; activeFile_ = nullptr;
    const QString finalName = safeName(id) + QStringLiteral(".mcworld");
    const QString finalPath = QDir(rootDirectory()).filePath(finalName);
    if (error.isEmpty()) {
        QFile file(activeTempPath_);
        if (!file.open(QIODevice::ReadOnly)) error = tr("Downloaded file cannot be reopened.");
        else {
            QCryptographicHash hash(QCryptographicHash::Sha256);
            QByteArray first;
            while (!file.atEnd()) {
                const QByteArray bytes = file.read(1024 * 1024);
                if (bytes.isEmpty() && file.error() != QFile::NoError) { error = tr("Could not verify the downloaded file."); break; }
                if (first.size() < 4) first += bytes.left(4 - first.size());
                hash.addData(bytes);
            }
            const QString expected = item.value(QStringLiteral("sha256")).toString();
            if (error.isEmpty() && !expected.isEmpty() && hash.result().toHex().compare(expected.toLatin1(), Qt::CaseInsensitive) != 0)
                error = tr("SHA-256 verification failed.");
            if (error.isEmpty() && (first.size() < 4 || first.left(2) != QByteArray("PK")))
                error = tr("The download is not a ZIP-based .mcworld archive.");
        }
    }
    if (error.isEmpty()) {
        struct archive* reader = archive_read_new();
        if (!reader) error = tr("Could not initialize world archive verification.");
        if (reader) {
            archive_read_support_filter_all(reader);
            archive_read_support_format_zip(reader);
            const QByteArray archivePath = QFile::encodeName(activeTempPath_);
            if (archive_read_open_filename(reader, archivePath.constData(), 65536) != ARCHIVE_OK)
                error = tr("The world archive is damaged or unsupported.");
            QSet<QString> seenPaths;
            bool levelDat = false, databaseCurrent = false, databaseManifest = false;
            qint64 expandedBytes = 0;
            qint64 actualExpandedBytes = 0;
            qsizetype entryCount = 0;
            while (error.isEmpty()) {
                struct archive_entry* entry = nullptr;
                const int headerStatus = archive_read_next_header(reader, &entry);
                if (headerStatus == ARCHIVE_EOF) break;
                if (headerStatus != ARCHIVE_OK || !entry) {
                    error = tr("The world archive is damaged or unsupported.");
                    break;
                }
                const char* rawPath = archive_entry_pathname_utf8(entry);
                if (!rawPath) rawPath = archive_entry_pathname(entry);
                if (!rawPath) { error = tr("The world archive contains an invalid file name."); break; }
                const QString name = QString::fromUtf8(rawPath);
                const mode_t fileType = archive_entry_filetype(entry);
                const bool isDirectory = fileType == AE_IFDIR;
                const bool isRegularFile = fileType == AE_IFREG;
                const la_int64_t expectedSize = archive_entry_size(entry);
                ++entryCount;
                if (unsafeArchivePath(name) || (!isDirectory && !isRegularFile) ||
                    archive_entry_symlink(entry) || archive_entry_hardlink(entry) ||
                    entryCount > 100000 || seenPaths.contains(QDir::cleanPath(name)) ||
                    (!isDirectory && (!archive_entry_size_is_set(entry) || expectedSize < 0 ||
                     archive_entry_is_encrypted(entry) != 0 ||
                     expandedBytes > (2LL * 1024 * 1024 * 1024) - expectedSize))) {
                    error = tr("Unsafe, oversized, or unsupported entry found in the world archive.");
                    break;
                }
                const QString cleanName = QDir::cleanPath(name);
                seenPaths.insert(cleanName);
                if (isRegularFile) {
                    expandedBytes += expectedSize;
                    if (cleanName == QStringLiteral("level.dat")) levelDat = true;
                    if (cleanName == QStringLiteral("db/CURRENT")) databaseCurrent = true;
                    if (cleanName.startsWith(QStringLiteral("db/MANIFEST-"))) databaseManifest = true;
                }
                char block[65536];
                la_int64_t actualSize = 0;
                for (;;) {
                    const la_ssize_t count = archive_read_data(reader, block, sizeof(block));
                    if (count < 0) {
                        error = tr("The world archive contains a damaged or corrupt entry: %1").arg(name);
                        break;
                    }
                    if (count == 0) break;
                    if (actualSize > std::numeric_limits<la_int64_t>::max() - count ||
                        actualExpandedBytes > (2LL * 1024 * 1024 * 1024) - count) {
                        error = tr("The world archive exceeds the 2 GiB expanded-size limit.");
                        break;
                    }
                    actualSize += count;
                    actualExpandedBytes += count;
                }
                if (error.isEmpty() && isRegularFile && actualSize != expectedSize)
                    error = tr("The world archive contains a truncated entry: %1").arg(name);
            }
            if (error.isEmpty() && (!levelDat || !databaseCurrent || !databaseManifest))
                error = tr("The archive is not a complete Bedrock world.");
            if (archive_read_free(reader) != ARCHIVE_OK && error.isEmpty())
                error = tr("The world archive could not be fully verified.");
        }
    }
    if (!error.isEmpty()) {
        QFile::remove(activeTempPath_);
        setStatus(tr("Download rejected: %1").arg(error));
        setDownloading(false);
        return;
    }
    if (QFileInfo::exists(finalPath)) {
        QFile::remove(activeTempPath_);
        setStatus(tr("A library file with this ID already exists; it was left untouched."));
        setDownloading(false);
        return;
    }
    if (!QFile::rename(activeTempPath_, finalPath)) {
        QFile::remove(activeTempPath_);
        setStatus(tr("Could not publish the verified world into your library."));
        setDownloading(false);
        return;
    }
    QJsonArray updated;
    for (const auto& value : library_) if (value.toObject().value(QStringLiteral("id")).toString() != id) updated.append(value);
    QFileInfo info(finalPath);
    QJsonObject saved = item;
    saved.insert(QStringLiteral("file"), finalName);
    saved.insert(QStringLiteral("fileSizeBytes"), static_cast<double>(info.size()));
    QFile savedFile(finalPath);
    if (!savedFile.open(QIODevice::ReadOnly)) {
        QFile::remove(finalPath);
        setStatus(tr("Could not verify the saved library file."));
        setDownloading(false);
        return;
    }
    QCryptographicHash savedHash(QCryptographicHash::Sha256);
    while (!savedFile.atEnd()) {
        const QByteArray block = savedFile.read(1024 * 1024);
        if (block.isEmpty() && savedFile.error() != QFile::NoError) {
            QFile::remove(finalPath);
            setStatus(tr("Could not verify the saved library file."));
            setDownloading(false);
            return;
        }
        savedHash.addData(block);
    }
    saved.insert(QStringLiteral("sha256"), QString::fromLatin1(savedHash.result().toHex()));
    saved.insert(QStringLiteral("downloadedAt"), QDateTime::currentDateTimeUtc().toString(Qt::ISODate));
    updated.append(saved);
    if (!saveManifest(updated)) {
        QFile::remove(finalPath);
        setStatus(tr("World downloaded, but the library index could not be saved."));
    } else {
        library_ = updated;
        emit downloadedWorldsChanged();
        setStatus(tr("%1 added to My World Library. Opening it now…").arg(item.value(QStringLiteral("title")).toString()));
        emit worldReadyToOpen(QUrl::fromLocalFile(finalPath).toString());
    }
    setDownloading(false);
}
bool OnlineWorldCatalog::removeDownload(const QString& id) {
    if (!manifest_valid_) { setStatus(tr("My World Library index is invalid; deletion is disabled to protect existing files.")); return false; }
    QJsonArray updated;
    QString fileName;
    for (const auto& value : library_) {
        const auto item = value.toObject();
        if (item.value(QStringLiteral("id")).toString() == id) fileName = item.value(QStringLiteral("file")).toString();
        else updated.append(value);
    }
    if (fileName.isEmpty() || QDir::isAbsolutePath(fileName) || fileName.contains(QStringLiteral("..")) ||
        fileName.contains(QLatin1Char('\\'))) { setStatus(tr("Downloaded world not found.")); return false; }
    const QString candidate = QDir(rootDirectory()).filePath(fileName);
    if (!QFileInfo::exists(candidate)) {
        if (!saveManifest(updated)) { setStatus(tr("Could not clean the missing library entry from the index.")); return false; }
        library_ = updated;
        emit downloadedWorldsChanged();
        setStatus(tr("Removed a missing world entry from My World Library; no world file was deleted."));
        return true;
    }
    const QString root = QFileInfo(rootDirectory()).canonicalFilePath();
    const QString path = QFileInfo(candidate).canonicalFilePath();
    if (path.isEmpty() || !path.startsWith(root + QLatin1Char('/')) || !QFileInfo(path).isFile()) { setStatus(tr("Unsafe library path rejected.")); return false; }
    const QString staged = path + QStringLiteral(".deleting");
    if (!QFile::rename(path, staged)) { setStatus(tr("Could not stage the library file for deletion.")); return false; }
    if (!saveManifest(updated)) { QFile::rename(staged, path); setStatus(tr("Could not update the library index.")); return false; }
    QFile::remove(staged);
    library_ = updated;
    emit downloadedWorldsChanged();
    setStatus(tr("Removed the app-library copy. Your Minecraft worlds are unchanged."));
    return true;
}
"""
# Include all Qt declarations used by the generated source.
source = source.replace("#include <QNetworkReply>\n", "#include <QNetworkReply>\n#include <memory>\n#include <QRegularExpression>\n#include <QSet>\n#include <QTimer>\n")

def write(path, content):
    target = UP / path
    if target.exists() and target.read_text(encoding="utf-8") != content:
        raise SystemExit(f"Unexpected existing file: {path}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")

write("src/include/controller/onlineworldcatalog.h", header)
write("src/controller/onlineworldcatalog.cpp", source)

h = UP / "src/include/controller/appcontroller.h"
s = h.read_text(encoding="utf-8")
if '#include "controller/onlineworldcatalog.h"' not in s:
    s = s.replace('#include "controller/model/worldlistmodel.h"\n', '#include "controller/model/worldlistmodel.h"\n#include "controller/onlineworldcatalog.h"\n') if '#include "controller/model/worldlistmodel.h"' in s else s.replace('#include "model/worldlistmodel.h"\n', '#include "model/worldlistmodel.h"\n#include "controller/onlineworldcatalog.h"\n', 1)
if 'Q_PROPERTY(OnlineWorldCatalog* onlineWorldCatalog READ onlineWorldCatalog CONSTANT)' not in s:
    s = s.replace('Q_PROPERTY(WorldListModel* worlds READ worlds CONSTANT)\n', 'Q_PROPERTY(WorldListModel* worlds READ worlds CONSTANT)\n    Q_PROPERTY(OnlineWorldCatalog* onlineWorldCatalog READ onlineWorldCatalog CONSTANT)\n', 1)
if 'onlineWorldCatalog()' not in s:
    s = s.replace('[[nodiscard]] WorldListModel* worlds() { return &worlds_; }\n', '[[nodiscard]] WorldListModel* worlds() { return &worlds_; }\n    [[nodiscard]] OnlineWorldCatalog* onlineWorldCatalog() { return &online_world_catalog_; }\n', 1)
if 'OnlineWorldCatalog online_world_catalog_;' not in s:
    s = s.replace('WorldListModel worlds_;\n', 'WorldListModel worlds_;\n    OnlineWorldCatalog online_world_catalog_;\n', 1)
h.write_text(s, encoding="utf-8")

cpp = UP / "src/controller/appcontroller.cpp"
s = cpp.read_text(encoding="utf-8")
if 'online_world_catalog_(this)' not in s:
    s = s.replace('worlds_(this),\n      notifications_(this),', 'worlds_(this),\n      online_world_catalog_(this),\n      notifications_(this),', 1)
cpp.write_text(s, encoding="utf-8")

page = UP / "src/qml/WorldListPage.qml"
qml = page.read_text(encoding="utf-8")
anchor = """            Text {
                text: qsTr("Getting Started")
"""
panel = r"""
            Rectangle {
                width: parent.width
                radius: Theme.radiusLarge
                color: Theme.surface
                border.width: Theme.borderWidth
                border.color: Theme.border
                implicitHeight: onlineCatalogColumn.implicitHeight + Theme.gapLarge * 2
                Column {
                    id: onlineCatalogColumn
                    Connections {
                        target: App.onlineWorldCatalog
                        function onWorldReadyToOpen(localUrl) { App.openFile(localUrl) }
                    }
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.top: parent.top
                    anchors.margins: Theme.gapLarge
                    spacing: Theme.gapMedium
                    Row {
                        width: parent.width
                        spacing: Theme.gapSmall
                        Text {
                            width: Math.max(0, parent.width - onlineRefreshButton.width - Theme.gapSmall)
                            text: qsTr("Online World Catalog")
                            color: Theme.text
                            font.pixelSize: Theme.fontLarge
                            anchors.verticalCenter: parent.verticalCenter
                        }
                        AppIconButton {
                            id: onlineRefreshButton
                            iconName: "refresh"
                            label: qsTr("Refresh online catalog")
                            buttonSize: Theme.iconButtonSmallSize
                            enabled: !App.onlineWorldCatalog.loading && !App.onlineWorldCatalog.downloading
                            onClicked: App.onlineWorldCatalog.refreshCatalog()
                        }
                    }
                    Text {
                        width: parent.width
                        text: App.onlineWorldCatalog.status
                        color: Theme.muted
                        wrapMode: Text.WordWrap
                        font.pixelSize: Theme.fontSmall
                    }
                    ProgressBar {
                        visible: App.onlineWorldCatalog.loading || App.onlineWorldCatalog.downloading
                        width: parent.width
                        indeterminate: App.onlineWorldCatalog.loading
                        value: App.onlineWorldCatalog.downloadProgress
                    }
                    Text {
                        visible: App.onlineWorldCatalog.worlds.length === 0 && !App.onlineWorldCatalog.loading
                        width: parent.width
                        text: qsTr("No catalog entries yet. The catalog is intentionally empty so you can add your own authorized .mcworld listings.")
                        color: Theme.muted
                        wrapMode: Text.WordWrap
                    }
                    Repeater {
                        model: App.onlineWorldCatalog.worlds
                        delegate: Rectangle {
                            required property var modelData
                            width: onlineCatalogColumn.width
                            implicitHeight: onlineWorldRow.implicitHeight + Theme.gapMedium * 2
                            radius: Theme.radiusMedium
                            color: Theme.surfaceAlt
                            Row {
                                id: onlineWorldRow
                                anchors.fill: parent
                                anchors.margins: Theme.gapMedium
                                spacing: Theme.gapMedium
                                Image {
                                    visible: !!modelData.previewImageUrl
                                    source: modelData.previewImageUrl || ""
                                    width: visible ? Theme.ui(84) : 0
                                    height: visible ? Theme.ui(72) : 0
                                    fillMode: Image.PreserveAspectCrop
                                    asynchronous: true
                                }
                                Column {
                                    width: Math.max(0, parent.width - 110 - onlineDownloadButton.width - Theme.gapMedium * 3)
                                    spacing: Theme.gapSmall
                                    Text {
                                        width: parent.width
                                        text: modelData.title || qsTr("World")
                                        color: Theme.text
                                        wrapMode: Text.WordWrap
                                        font.pixelSize: Theme.fontMedium
                                    }
                                    Text {
                                        width: parent.width
                                        text: (modelData.category || "other") + " · " + (modelData.creator || qsTr("Unknown creator"))
                                        color: Theme.muted
                                        wrapMode: Text.WordWrap
                                        font.pixelSize: Theme.fontSmall
                                    }
                                    Text {
                                        width: parent.width
                                        text: modelData.description || ""
                                        color: Theme.muted
                                        wrapMode: Text.WordWrap
                                        maximumLineCount: 3
                                        elide: Text.ElideRight
                                        font.pixelSize: Theme.fontSmall
                                    }
                                }
                                Button {
                                    id: onlineDownloadButton
                                    text: qsTr("Download & Open")
                                    enabled: !App.onlineWorldCatalog.downloading
                                    anchors.verticalCenter: parent.verticalCenter
                                    onClicked: App.onlineWorldCatalog.downloadWorld(modelData.id)
                                }
                            }
                        }
                    }
                    Text {
                        text: qsTr("My World Library") + " (" + App.onlineWorldCatalog.downloadedWorlds.length + ")"
                        color: Theme.text
                        font.pixelSize: Theme.fontLarge
                    }
                    Text {
                        visible: App.onlineWorldCatalog.downloadedWorlds.length === 0
                        text: qsTr("Downloaded worlds will be saved here automatically.")
                        color: Theme.muted
                        wrapMode: Text.WordWrap
                    }
                    Repeater {
                        model: App.onlineWorldCatalog.downloadedWorlds
                        delegate: Rectangle {
                            required property var modelData
                            width: onlineCatalogColumn.width
                            height: 62
                            radius: Theme.radiusMedium
                            color: Theme.surfaceAlt
                            Row {
                                anchors.fill: parent
                                anchors.margins: Theme.gapSmall
                                spacing: Theme.gapSmall
                                Column {
                                    width: Math.max(0, parent.width - libraryOpen.width - libraryRemove.width - Theme.gapSmall * 4)
                                    anchors.verticalCenter: parent.verticalCenter
                                    Text {
                                        width: parent.width
                                        text: modelData.title || qsTr("Downloaded world")
                                        color: Theme.text
                                        elide: Text.ElideRight
                                    }
                                    Text {
                                        width: parent.width
                                        text: Number(modelData.fileSizeBytes || 0).toLocaleString() + " bytes · " + qsTr("Verified archive")
                                        color: Theme.muted
                                        font.pixelSize: Theme.fontSmall
                                        elide: Text.ElideRight
                                    }
                                }
                                Button {
                                    id: libraryOpen
                                    text: qsTr("Open")
                                    anchors.verticalCenter: parent.verticalCenter
                                    onClicked: App.openFile(modelData.localUrl)
                                }
                                Button {
                                    id: libraryRemove
                                    text: qsTr("Delete")
                                    anchors.verticalCenter: parent.verticalCenter
                                    onClicked: App.onlineWorldCatalog.removeDownload(modelData.id)
                                }
                            }
                        }
                    }
                }
            }

"""
if "id: onlineCatalogColumn" not in qml:
    if anchor not in qml: raise SystemExit("Online catalog UI insertion point missing")
    qml = qml.replace(anchor, panel + anchor, 1)
page.write_text(qml, encoding="utf-8")
print("Online catalog fetch, verified .mcworld download, persistent library and Qt screen integrated.")
