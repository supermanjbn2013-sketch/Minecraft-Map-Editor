#!/usr/bin/env python3
"""Fail CI if the pinned upstream world-storage safety assumptions change."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / "upstream" / "BedrockMap"
FILES = {
    "session": UPSTREAM / "src/controller/worldsession.cpp",
    "storage": UPSTREAM / "src/loader/chunkstorage.cpp",
    "saf_vfs": UPSTREAM / "src/io/saftreevfs.cpp",
    "saf_java": UPSTREAM / "android/src/io/github/hhhxiao/bedrockmap/SafTreeIo.java",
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
    if "deleteRecursively" not in saf_java and "removePartialCopy" not in saf_java:
        print("WARNING: SAF copyTree has no partial-destination rollback; failed copies may leave incomplete data.")
    if "MessageDigest" not in saf_java and "Checksum" not in saf_java:
        print("WARNING: SAF copyTree does not verify copied file contents with checksums.")

    print("LIMIT: static source-contract checks only; no Android runtime or crash-recovery test.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
