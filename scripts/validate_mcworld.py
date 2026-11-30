#!/usr/bin/env python3
"""Validate the archive layout of a Minecraft Bedrock .mcworld file.

This checks ZIP integrity and expected top-level world files only. It does not
open LevelDB, decode chunks, or prove compatibility with a particular game build.
"""
from __future__ import annotations

import argparse
import stat
import sys
import zipfile
from pathlib import PurePosixPath, PureWindowsPath


def is_unsafe_archive_path(name: str) -> bool:
    """Reject archive paths the native importer cannot safely extract."""
    if not name or chr(0) in name or chr(92) in name or ":" in name:
        return True
    normalized = name.rstrip("/")
    if not normalized or normalized.startswith("/"):
        return True
    parts = normalized.split("/")
    windows_path = PureWindowsPath(name)
    return (
        ".." in parts
        or "." in parts
        or windows_path.is_absolute()
        or bool(windows_path.drive)
        or any(not part or part.endswith(".") or part.endswith(" ") for part in parts)
    )


def validate(path: str) -> int:
    problems: list[str] = []
    try:
        with zipfile.ZipFile(path, "r") as archive:
            infos = archive.infolist()
            names = [info.filename for info in infos]
            files = {name.rstrip("/") for name in names if not name.endswith("/")}

            if len(names) != len(set(names)):
                problems.append("Archive contains duplicate entry names.")

            encrypted_entries = False
            for info in infos:
                name = info.filename
                if is_unsafe_archive_path(name):
                    problems.append(f"Unsafe archive path: {name}")
                unix_mode = info.external_attr >> 16
                entry_type = stat.S_IFMT(unix_mode)
                if entry_type == stat.S_IFLNK:
                    problems.append(f"Symbolic links are not allowed in world archives: {name}")
                elif entry_type not in (0, stat.S_IFREG, stat.S_IFDIR):
                    problems.append(f"Special ZIP entries are not allowed in world archives: {name}")
                if info.flag_bits & 0x1:
                    encrypted_entries = True
                    problems.append(f"Encrypted ZIP entries are not supported: {name}")

            # testzip() attempts to decrypt entries and raises RuntimeError without a password.
            # Encrypted entries are already rejected above, so only CRC-check unencrypted archives.
            if not encrypted_entries:
                bad_member = archive.testzip()
                if bad_member:
                    problems.append(f"CRC check failed for: {bad_member}")

            if "level.dat" not in files:
                problems.append("level.dat is not at the archive root.")
            if not any(name.startswith("db/") for name in files):
                problems.append("db/ is missing or empty at the archive root.")
            if "db/CURRENT" not in files:
                problems.append("db/CURRENT is missing.")
            if not any(name.startswith("db/MANIFEST-") for name in files):
                problems.append("No db/MANIFEST-* file was found.")

            if problems:
                print("FAIL: archive layout validation failed")
                for problem in problems:
                    print(f"- {problem}")
                return 1

            print("PASS: ZIP integrity and Bedrock world archive layout")
            print(f"Entries: {len(infos)}")
            print("Found: root level.dat, db/CURRENT, db/MANIFEST-*")
            print("Limit: LevelDB records, chunks and game-version compatibility were not tested.")
            return 0
    except (OSError, zipfile.BadZipFile) as exc:
        print(f"FAIL: cannot read archive: {exc}")
        return 2


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mcworld", help="Path to the .mcworld archive")
    args = parser.parse_args()
    return validate(args.mcworld)


if __name__ == "__main__":
    sys.exit(main())
