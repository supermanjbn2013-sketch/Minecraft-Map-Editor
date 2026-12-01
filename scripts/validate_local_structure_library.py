#!/usr/bin/env python3
"""Validate the user-managed local .mcstructure library manifest."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "local-structures" / "manifest.json"
ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,79}$")
REQUIRED = {"id", "title", "category", "file", "fileSizeBytes", "importedAt"}
CATEGORIES = {"village", "city", "mansion", "castle", "modern_mansion", "modern_city", "big_house", "terrain", "skyscraper", "underground_city", "tree_house", "medieval_village", "fortress", "house", "tower", "modern", "medieval", "other"}


def validate_manifest(data: object) -> list[str]:
    if not isinstance(data, dict) or set(data) != {"schemaVersion", "structures"}:
        return ["manifest must contain exactly schemaVersion and structures"]
    errors: list[str] = []
    if data["schemaVersion"] != 1:
        errors.append("schemaVersion must be 1")
    entries = data["structures"]
    if not isinstance(entries, list):
        return errors + ["structures must be an array"]
    seen: set[str] = set()
    for index, item in enumerate(entries):
        where = f"structures[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{where} must be an object")
            continue
        missing = REQUIRED - item.keys()
        extra = item.keys() - REQUIRED
        if missing:
            errors.append(f"{where} missing: {', '.join(sorted(missing))}")
        if extra:
            errors.append(f"{where} unknown fields: {', '.join(sorted(extra))}")
        ident = item.get("id")
        if not isinstance(ident, str) or not ID_RE.fullmatch(ident):
            errors.append(f"{where}.id has invalid format")
        elif ident in seen:
            errors.append(f"{where}.id is duplicated: {ident}")
        else:
            seen.add(ident)
        for field in ("title", "importedAt"):
            value = item.get(field)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{where}.{field} must be a non-empty string")
        if item.get("category") not in CATEGORIES:
            errors.append(f"{where}.category is unsupported")
        file_path = item.get("file")
        if not isinstance(file_path, str):
            errors.append(f"{where}.file must be a relative .mcstructure path")
        else:
            path = PurePosixPath(file_path)
            if path.is_absolute() or ".." in path.parts or "\\" in file_path or not file_path.endswith(".mcstructure"):
                errors.append(f"{where}.file must be a safe relative .mcstructure path")
        size = item.get("fileSizeBytes")
        if not isinstance(size, int) or isinstance(size, bool) or size < 1:
            errors.append(f"{where}.fileSizeBytes must be a positive integer")
    return errors


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Cannot read local structure manifest {path}: {exc}", file=sys.stderr)
        return 2
    errors = validate_manifest(data)
    if errors:
        print("\\n".join(errors), file=sys.stderr)
        return 1
    print(f"Local structure manifest valid: {len(data['structures'])} saved structures")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
