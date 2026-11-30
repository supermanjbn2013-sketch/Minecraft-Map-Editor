#!/usr/bin/env python3
"""Patch BedrockMap's .mcworld importer to use 64-bit, streaming ZIP extraction."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"

def replace_once(path, old, new):
    p = UP / path
    s = p.read_text(encoding="utf-8")
    if new in s:
        print(f"Already patched: {path}")
        return
    if old not in s:
        raise SystemExit(f"Patch context not found in {path}")
    p.write_text(s.replace(old, new, 1), encoding="utf-8")
    print(f"Patched: {path}")

p = UP / "src/loader/leveloperator.cpp"
source = p.read_text(encoding="utf-8")
if "archive_read_open(" not in source:
    source = source.replace(
        "#include <QtCore/private/qzipwriter_p.h>\n",
        "#include <QtCore/private/qzipwriter_p.h>\n\n#include <archive.h>\n#include <archive_entry.h>\n#include <cerrno>\n#include <cstdio>\n",
        1,
    )
    marker = "namespace {\n"
    callbacks = r"""
namespace {
    struct ArchiveInput {
        QIODevice* device{};
        QByteArray buffer;
    };

    int archiveInputOpen(struct archive*, void*) { return ARCHIVE_OK; }

    la_ssize_t archiveInputRead(struct archive* reader, void* opaque, const void** output) {
        auto* input = static_cast<ArchiveInput*>(opaque);
        input->buffer.resize(65536);
        const qint64 count = input->device->read(input->buffer.data(), input->buffer.size());
        if (count < 0) {
            archive_set_error(reader, EIO, "%s", qPrintable(input->device->errorString()));
            return -1;
        }
        *output = input->buffer.constData();
        return static_cast<la_ssize_t>(count);
    }

    la_int64_t archiveInputSeek(struct archive* reader, void* opaque, la_int64_t offset, int whence) {
        auto* input = static_cast<ArchiveInput*>(opaque);
        qint64 base = 0;
        if (whence == SEEK_CUR) base = input->device->pos();
        else if (whence == SEEK_END) base = input->device->size();
        else if (whence != SEEK_SET) {
            archive_set_error(reader, EINVAL, "Unsupported seek origin");
            return ARCHIVE_FATAL;
        }
        if (offset < -base || offset > std::numeric_limits<qint64>::max() - base) {
            archive_set_error(reader, EINVAL, "Archive seek is out of range");
            return ARCHIVE_FATAL;
        }
        const qint64 target = base + static_cast<qint64>(offset);
        if (target < 0 || !input->device->seek(target)) {
            archive_set_error(reader, EIO, "Could not seek in world archive");
            return ARCHIVE_FATAL;
        }
        return input->device->pos();
    }

    int archiveInputClose(struct archive*, void*) { return ARCHIVE_OK; }
"""
    if marker not in source:
        raise SystemExit("Could not locate anonymous namespace in leveloperator.cpp")
    source = source.replace(marker, callbacks, 1)
    p.write_text(source, encoding="utf-8")
    print("Added libarchive ZIP64 callbacks")

p = UP / "src/loader/leveloperator.cpp"
source = p.read_text(encoding="utf-8")
start = source.find("QString LevelOperator::extractToInternal(")
end = source.find("\nQString LevelOperator::exportMcworld(", start)
if start < 0 or end < 0:
    raise SystemExit("Could not locate extractToInternal function boundaries")
old_function = source[start:end]
if "archive_read_next_header" not in old_function:
    new_function = r'''QString LevelOperator::extractToInternal(const QUrl& source, const QString& target) {
    auto opened = io::DocumentIo::openRead(source);
    const QString sourceLabel = io::DocumentIo::identifier(source);
    if (!opened.ok()) return sourceLabel + ": " + opened.error;

    // ZIP64 needs random access. SAF providers that expose a pipe are streamed
    // to a temporary file; seekable local/provider files are read in place.
    QUrl spool_url;
    io::OpenReadResult spooled;
    const auto remove_spool = qScopeGuard([&] { removeIfExists(spool_url); });
    QIODevice* archiveInput = opened.file.get();
    if (archiveInput->isSequential()) {
        spool_url = uniqueTemporaryFileUrl(QStringLiteral("bedrockmap-archive"));
        const QString write_error = io::DocumentIo::writeStream(spool_url, [&](QIODevice& output) {
            char block[65536];
            for (;;) {
                const qint64 count = opened.file->read(block, sizeof(block));
                if (count < 0) return opened.file->errorString();
                if (count == 0) break;
                if (output.write(block, count) != count) return output.errorString();
            }
            return QString{};
        });
        if (!write_error.isEmpty()) return sourceLabel + ": " + write_error;
        spooled = io::DocumentIo::openRead(spool_url);
        if (!spooled.ok()) return sourceLabel + ": " + spooled.error;
        archiveInput = spooled.file.get();
    }
    if (!archiveInput || archiveInput->isSequential() || archiveInput->size() <= 0)
        return QCoreApplication::translate("AppController", "The world archive is invalid or unsupported.");

    struct archive* reader = archive_read_new();
    if (!reader) return QCoreApplication::translate("AppController", "Could not initialize world archive reader.");
    const auto free_reader = qScopeGuard([&] { archive_read_free(reader); });
    archive_read_support_filter_all(reader);
    archive_read_support_format_zip(reader);

    ArchiveInput input{archiveInput, {}};
    if (archive_read_set_seek_callback(reader, archiveInputSeek) != ARCHIVE_OK)
        return QCoreApplication::translate("AppController", "The world archive cannot be read with 64-bit offsets.");
    if (archive_read_open(reader, &input, archiveInputOpen, archiveInputRead, archiveInputClose) != ARCHIVE_OK)
        return QCoreApplication::translate("AppController", "The world archive is invalid or unsupported.");

    if (const QString error = prepareImportTarget(target); !error.isEmpty()) return error;
    const QString parent = QFileInfo(target).absolutePath();
    if (const QString error = io::DocumentIo::makeDirectory(fileUrl(parent)); !error.isEmpty())
        return QCoreApplication::translate("AppController", "Cannot create the world import directory.");
    const QString staging_path = uniquePath(parent, QStringLiteral(".import"));
    const QUrl staging_url = fileUrl(staging_path);
    if (const QString error = io::DocumentIo::makeDirectory(staging_url, false); !error.isEmpty())
        return QCoreApplication::translate("AppController", "Cannot create the world import directory.");
    bool published = false;
    const auto cleanup = qScopeGuard([&] {
        if (!published) removeIfExists(staging_url, true);
    });

    QSet<QString> seenPaths;
    bool sawEntry = false;
    for (;;) {
        struct archive_entry* entry = nullptr;
        const int header_status = archive_read_next_header(reader, &entry);
        if (header_status == ARCHIVE_EOF) break;
        if (header_status != ARCHIVE_OK || !entry)
            return QCoreApplication::translate("AppController", "The world archive is damaged or unsupported.");

        const char* rawPath = archive_entry_pathname_utf8(entry);
        if (!rawPath) rawPath = archive_entry_pathname(entry);
        if (!rawPath) return QCoreApplication::translate("AppController", "The world archive contains an invalid file name.");
        const QString entryName = QString::fromUtf8(rawPath);
        const QString path = QDir::cleanPath(entryName);
        const mode_t fileType = archive_entry_filetype(entry);
        if (fileType == AE_IFDIR && path == QStringLiteral(".")) continue;
        const bool isDirectory = fileType == AE_IFDIR;
        const bool isRegularFile = fileType == AE_IFREG;
        if (archive_entry_symlink(entry) || archive_entry_hardlink(entry) ||
            (!isDirectory && !isRegularFile) || path.isEmpty() || path == QStringLiteral(".") ||
            path == QStringLiteral("..") || path.startsWith(QStringLiteral("../")) ||
            QDir::isAbsolutePath(path) || path.contains(QLatin1Char('\\')) ||
            path.contains(QLatin1Char(':')) || path.contains(QChar::Null))
            return QCoreApplication::translate("AppController", "Unsupported file in world directory: %1").arg(entryName);
        for (const auto& part : path.split(QLatin1Char('/'))) {
            if (part.isEmpty() || part == QStringLiteral(".") || part == QStringLiteral("..") ||
                part.endsWith(QLatin1Char('.')) || part.endsWith(QLatin1Char(' ')))
                return QCoreApplication::translate("AppController", "Unsupported file in world directory: %1").arg(entryName);
        }
        if (seenPaths.contains(path))
            return QCoreApplication::translate("AppController", "The world archive contains duplicate paths: %1").arg(entryName);
        seenPaths.insert(path);
        sawEntry = true;

        const QString outputPath = QDir(staging_path).filePath(path);
        const QUrl outputUrl = fileUrl(outputPath);
        if (isDirectory) {
            if (const QString error = io::DocumentIo::makeDirectory(outputUrl); !error.isEmpty())
                return QCoreApplication::translate("AppController", "Cannot create import directory: %1").arg(outputPath);
            continue;
        }

        const la_int64_t expectedSize = archive_entry_size(entry);
        if (!archive_entry_size_is_set(entry) || expectedSize < 0 ||
            archive_entry_is_encrypted(entry) != 0)
            return QCoreApplication::translate("AppController", "The world archive contains an unsupported or damaged file: %1")
                .arg(entryName);
        if (const QString error = io::DocumentIo::makeDirectory(fileUrl(QFileInfo(outputPath).absolutePath())); !error.isEmpty())
            return QCoreApplication::translate("AppController", "Cannot create import directory: %1").arg(outputPath);

        const QString write_error = io::DocumentIo::writeStream(outputUrl, [&](QIODevice& output) {
            char block[65536];
            la_int64_t written = 0;
            for (;;) {
                const la_ssize_t count = archive_read_data(reader, block, sizeof(block));
                if (count < 0)
                    return QString::fromUtf8(archive_error_string(reader) ? archive_error_string(reader) : "Archive read failed");
                if (count == 0) break;
                if (output.write(block, static_cast<qint64>(count)) != count) return output.errorString();
                if (written > std::numeric_limits<la_int64_t>::max() - count)
                    return QStringLiteral("Extracted file size overflow");
                written += count;
            }
            if (written != expectedSize)
                return QCoreApplication::translate("AppController", "The world archive contains a truncated file: %1").arg(entryName);
            return QString{};
        });
        if (!write_error.isEmpty()) return outputPath + ": " + write_error;
    }
    if (!sawEntry) return QCoreApplication::translate("AppController", "The world archive is empty or invalid.");
    removeDatabaseTransientFiles(staging_path);
    if (!isCompleteWorld(staging_path))
        return QCoreApplication::translate("AppController", "The world archive does not contain a valid level.dat file and db directory.");
    if (const QString error = prepareImportTarget(target); !error.isEmpty()) return error;
    if (const QString error = io::DocumentIo::rename(staging_url, fileUrl(target)); !error.isEmpty())
        return QCoreApplication::translate("AppController", "Cannot save the imported world.");
    published = true;
    return {};
}
'''
    source = source[:start] + new_function + source[end:]
    p.write_text(source, encoding="utf-8")
    print("Replaced importer with ZIP64 streaming extraction")
else:
    print("Importer already uses libarchive streaming")

cmake = UP / "CMakeLists.txt"
s = cmake.read_text(encoding="utf-8")
if "FetchContent_Declare(bedrockmap_libarchive" not in s:
    anchor = "# External dependencies\n"
    block = '''# External dependencies
include(FetchContent)
set(BUILD_SHARED_LIBS OFF CACHE BOOL "" FORCE)
set(ENABLE_STATIC ON CACHE BOOL "" FORCE)
set(ENABLE_SHARED OFF CACHE BOOL "" FORCE)
set(ENABLE_TEST OFF CACHE BOOL "" FORCE)
set(ENABLE_INSTALL OFF CACHE BOOL "" FORCE)
set(ENABLE_ZLIB ON CACHE BOOL "" FORCE)
set(ENABLE_BZip2 OFF CACHE BOOL "" FORCE)
set(ENABLE_LZMA OFF CACHE BOOL "" FORCE)
set(ENABLE_ZSTD OFF CACHE BOOL "" FORCE)
set(ENABLE_OPENSSL OFF CACHE BOOL "" FORCE)
set(ENABLE_LIBXML2 OFF CACHE BOOL "" FORCE)
set(ENABLE_EXPAT OFF CACHE BOOL "" FORCE)
set(ENABLE_ICONV OFF CACHE BOOL "" FORCE)
set(ENABLE_ACL OFF CACHE BOOL "" FORCE)
set(ENABLE_XATTR OFF CACHE BOOL "" FORCE)
set(ENABLE_CNG OFF CACHE BOOL "" FORCE)
set(ENABLE_CAT OFF CACHE BOOL "" FORCE)
set(ENABLE_TAR OFF CACHE BOOL "" FORCE)
set(ENABLE_CPIO OFF CACHE BOOL "" FORCE)
FetchContent_Declare(bedrockmap_libarchive
    GIT_REPOSITORY https://github.com/libarchive/libarchive.git
    GIT_TAG v3.7.7
    GIT_SHALLOW TRUE
)
FetchContent_MakeAvailable(bedrockmap_libarchive)
'''
    if anchor not in s: raise SystemExit("Could not find CMake external dependency section")
    s=s.replace(anchor,block,1)
if "target_link_libraries(BedrockMapCore PRIVATE Qt6::CorePrivate archive_static)" not in s:
    s=s.replace("target_link_libraries(BedrockMapCore PRIVATE Qt6::CorePrivate)",
                "target_link_libraries(BedrockMapCore PRIVATE Qt6::CorePrivate archive_static)",1)
cmake.write_text(s,encoding="utf-8")
print("Configured pinned libarchive static ZIP/ZIP64 dependency")
