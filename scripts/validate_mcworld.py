#!/usr/bin/env python3
"""Validate the archive layout of a Minecraft Bedrock .mcworld file.

This checks ZIP integrity and expected top-level world files only. It does not
open LevelDB, decode chunks, or prove compatibility with a particular game build.
"""
from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import PurePosixPath


def validate(path: str) -> int:
    problems: list[str] = []
    try:
        with zipfile.ZipFile(path, "r") as archive:
            infos = archive.infolist()
            names = [info.filename for info in infos]
            files = {name.rstrip("/") for name in names if not name.endswith("/")}

            if len(names) != len(set(names)):
                problems.append("Archive contains duplicate entry names.")

            for name in names:
                normalized = name.replace("\\", "/")
                parts = PurePosixPath(normalized).parts
                if normalized.startswith("/") or ".." in parts:
                    problems.append(f"Unsafe archive path: {name}")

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
