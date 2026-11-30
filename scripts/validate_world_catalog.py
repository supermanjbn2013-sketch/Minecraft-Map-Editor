#!/usr/bin/env python3
"""Validate the curated online .mcworld catalog using only the Python standard library."""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "catalog" / "worlds.json"
CATEGORIES = {"city", "town", "village", "castle", "mansion", "modern", "medieval",
              "survival", "adventure", "terrain", "other"}
ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,79}$")
SHA_RE = re.compile(r"^[a-fA-F0-9]{64}$")


def validate_catalog(data: object) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict) or set(data) != {"schemaVersion", "worlds"}:
        return ["catalog must contain exactly schemaVersion and worlds"]
    if data["schemaVersion"] != 1:
        errors.append("schemaVersion must be 1")
    worlds = data["worlds"]
    if not isinstance(worlds, list):
        return errors + ["worlds must be an array"]
    seen: set[str] = set()
    required = {"id", "title", "category", "description", "downloadUrl",
                "creator", "sourceUrl", "license", "fileFormat"}
    allowed = required | {"previewImageUrl", "fileSizeBytes", "sha256", "compatibility"}
    for index, item in enumerate(worlds):
        where = f"worlds[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{where} must be an object")
            continue
        missing = required - item.keys()
        extra = item.keys() - allowed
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
        for field in ("title", "creator", "license"):
            value = item.get(field)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{where}.{field} must be a non-empty string")
        if item.get("category") not in CATEGORIES:
            errors.append(f"{where}.category is unsupported")
        if item.get("fileFormat") != "mcworld":
            errors.append(f"{where}.fileFormat must be mcworld")
        for field in ("downloadUrl", "sourceUrl", "previewImageUrl"):
            if field not in item:
                continue
            value = item[field]
            parsed = urlparse(value) if isinstance(value, str) else None
            if not parsed or parsed.scheme != "https" or not parsed.netloc:
                errors.append(f"{where}.{field} must be an absolute HTTPS URL")
        size = item.get("fileSizeBytes")
        if size is not None and (not isinstance(size, int) or isinstance(size, bool) or size < 1):
            errors.append(f"{where}.fileSizeBytes must be a positive integer")
        digest = item.get("sha256")
        if digest is not None and (not isinstance(digest, str) or not SHA_RE.fullmatch(digest)):
            errors.append(f"{where}.sha256 must be 64 hexadecimal characters")
    return errors


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Cannot read catalog {path}: {exc}", file=sys.stderr)
        return 2
    errors = validate_catalog(data)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"Catalog valid: {len(data['worlds'])} world entries")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
