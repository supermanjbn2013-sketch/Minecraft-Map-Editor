#!/usr/bin/env python3
"""Validate the user-managed online .mcworld catalog without requiring dependencies."""
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "catalog" / "worlds.json"
ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
SHA256 = re.compile(r"^[A-Fa-f0-9]{64}$")
CATEGORIES = {"city", "village", "castle", "terrain", "structure", "other"}


def validate(data):
    if not isinstance(data, dict) or set(data) != {"schemaVersion", "worlds"}:
        raise ValueError("Top-level keys must be exactly schemaVersion and worlds.")
    if type(data["schemaVersion"]) is not int or data["schemaVersion"] != 1 or not isinstance(data["worlds"], list):
        raise ValueError("schemaVersion must be 1 and worlds must be an array.")
    seen = set()
    for index, item in enumerate(data["worlds"]):
        label = f"worlds[{index}]"
        if not isinstance(item, dict):
            raise ValueError(f"{label} must be an object.")
        required = {"id", "title", "creator", "category", "description", "downloadUrl"}
        optional = {"sha256", "previewImageUrl"}
        if not required.issubset(item) or set(item) - required - optional:
            raise ValueError(f"{label} has missing or unsupported fields.")
        if not isinstance(item["id"], str) or not ID.fullmatch(item["id"]):
            raise ValueError(f"{label}.id must be 1-64 safe ASCII characters.")
        if item["id"] in seen:
            raise ValueError(f"Duplicate catalog id: {item['id']}")
        seen.add(item["id"])
        for field, limit in (("title", 120), ("creator", 80), ("description", 1000)):
            value = item[field]
            if not isinstance(value, str) or len(value) > limit or (field != "description" and not value.strip()):
                raise ValueError(f"{label}.{field} is invalid.")
        if not isinstance(item["category"], str) or item["category"] not in CATEGORIES:
            raise ValueError(f"{label}.category must be one of {sorted(CATEGORIES)}.")
        for field in ("downloadUrl", "previewImageUrl"):
            if field not in item:
                continue
            value = item[field]
            parsed = urlparse(value) if isinstance(value, str) else None
            if not parsed or parsed.scheme != "https" or not parsed.hostname or parsed.username is not None or parsed.password is not None:
                raise ValueError(f"{label}.{field} must be an HTTPS URL with a valid hostname.")
            try:
                parsed.port
            except ValueError as exc:
                raise ValueError(f"{label}.{field} has an invalid port.") from exc
        if "sha256" in item and (not isinstance(item["sha256"], str) or not SHA256.fullmatch(item["sha256"])):
            raise ValueError(f"{label}.sha256 must contain 64 hexadecimal characters.")


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else CATALOG
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        validate(data)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"Online world catalog validation failed: {exc}", file=sys.stderr)
        return 1
    print(f"Online world catalog valid: {len(data['worlds'])} entries.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
