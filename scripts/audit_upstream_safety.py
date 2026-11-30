#!/usr/bin/env python3
"""Fail CI if upstream world-storage and large-archive contracts regress."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / "upstream" / "BedrockMap"
FILES = {
    "session": UPSTREAM / "src/controller/worldsession.cpp",
    "storage": UPSTREAM / "src/loader/chunkstorage.cpp",
    "saf_vfs": UPSTREAM / "src/io/saftreevfs.cpp",
    "saf_java": UPSTREAM / "android/src/io/github/hhhxiao/bedrockmap/SafTreeIo.java",
    "level_operator": UPSTREAM / "src/loader/leveloperator.cpp",
}

def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"FAIL: {message}")
    print(f"PASS: {message}")

def main() -> int:
    missing = [str(path.relative_to(ROOT)) for path in FILES.values() if not path.is_file()]
    if missing:
        raise SystemExit("Missing pinned upstream source files: " + ", ".join(missing))

    session = FILES["session"].read_text(encoding="utf-8")
    storage = FILES["storage"].read_text(encoding="utf-8")
    saf_vfs = FILES["saf_vfs"].read_text(encoding="utf-8")
    saf_java = FILES["saf_java"].read_text(encoding="utf-8")
    level_operator = FILES["level_operator"].read_text(encoding="utf-8")

    require("io::DocumentIo::canonicalLocalPath(path)" in session,
            "WorldSession stores a canonical local filesystem path")
    require("loader->open(native_path, key, env)" in session,
            "WorldSession opens the native LevelDB path through AsyncLevelLoader")
    db_write = storage.find("level_.db()->Write(leveldb::WriteOptions(), &batch)")
    level_dat_write = storage.find("io::DocumentIo::writeBytes(")
    require(db_write >= 0 and level_dat_write > db_write,
            "LevelDB batch is committed before the separate level.dat file write")
    require('return QCoreApplication::translate("Vfs", "SAF directories are read-only.")' in saf_vfs,
            "SAF tree VFS refuses writeStream operations")
    require("copyDirectory(const QUrl& source" in saf_vfs and '"copyTree"' in saf_vfs,
            "SAF tree VFS uses an explicit tree-copy path rather than direct LevelDB writes")
    require("copyTree(Context context, String source, String destination)" in saf_java,
            "Android SAF copy implementation is present for source-level review")
    copy_start = level_operator.find("QString LevelOperator::copyToInternal(")
    copy_end = level_operator.find("QString LevelOperator::extractToInternal(", copy_start)
    copy_flow = level_operator[copy_start:copy_end] if copy_start >= 0 and copy_end > copy_start else ""
    require('uniquePath(parent, QStringLiteral(".import"))' in copy_flow and
            "qScopeGuard" in copy_flow and "if (!published) removeIfExists(staging_url, true)" in copy_flow,
            "World-folder copy is staged and cleaned up on failed publication")

    import_start = level_operator.find("QString LevelOperator::extractToInternal(")
    import_end = level_operator.find("QString LevelOperator::exportMcworld(", import_start)
    importer = level_operator[import_start:import_end] if import_start >= 0 and import_end > import_start else ""
    require("archive_read_support_format_zip" in level_operator and
            "archive_read_set_seek_callback" in importer and "archiveInputSeek" in level_operator,
            "ZIP importer uses seekable 64-bit libarchive callbacks")
    require("archive_read_data(reader, block, sizeof(block))" in importer and
            "io::DocumentIo::writeStream(outputUrl" in importer and
            "archive.fileData(" not in importer and "std::numeric_limits<int>::max()" not in importer,
            "ZIP extraction streams file data without a 32-bit archive or per-entry memory cap")
    require("archive_entry_symlink" in importer and "archive_entry_hardlink" in importer and
            "seenPaths.contains(path)" in importer and "isCompleteWorld(staging_path)" in importer,
            "ZIP import retains link/path/duplicate checks and validates the staged world")
    require("FetchContent_Declare(bedrockmap_libarchive" in (UPSTREAM / "CMakeLists.txt").read_text(encoding="utf-8") and
            "archive_static" in (UPSTREAM / "CMakeLists.txt").read_text(encoding="utf-8"),
            "Pinned static libarchive dependency is linked into the editor core")

    map_controller = (UPSTREAM / "src/controller/mapcontroller.cpp").read_text(encoding="utf-8")
    map_header = (UPSTREAM / "src/include/controller/mapcontroller.h").read_text(encoding="utf-8")
    workspace_qml = (UPSTREAM / "src/qml/WorldWorkspace.qml").read_text(encoding="utf-8")
    require("bool MapController::fitExploredMap()" in map_controller and
            "chunkCoords().boundingBox(map_view_state_.dim())" in map_controller and
            "map_view_state_.setScale(fit_scale" in map_controller,
            "Fit-explored-map command fits the current dimension's indexed chunk bounds")
    require("Q_INVOKABLE bool fitExploredMap();" in map_header and
            'label: qsTr("Fit explored map")' in workspace_qml and
            "workspace.mapController.fitExploredMap()" in workspace_qml,
            "Fit-explored-map action is exposed to the mobile map toolbar")

    if "MessageDigest" not in saf_java and "Checksum" not in saf_java:
        print("WARNING: SAF copy bytes are not independently checksum-verified after writing.")
    print("LIMIT: source-contract checks only; test large ZIP64 archives and Android SAF on device.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
