#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UPSTREAM="$ROOT/upstream/BedrockMap"
CMAKE_FILE="$UPSTREAM/CMakeLists.txt"
MANIFEST="$UPSTREAM/android/AndroidManifest.xml"
ICON_SOURCE="$ROOT/assets/minecraft-map-editor-icon.png"
ICON_TARGET="$UPSTREAM/android/res/drawable-nodpi/bedrockmap.png"

if [[ ! -s "$ICON_SOURCE" ]]; then
  echo "Minecraft Map Editor app icon is missing: $ICON_SOURCE" >&2
  exit 1
fi
mkdir -p "$(dirname "$ICON_TARGET")"
cp "$ICON_SOURCE" "$ICON_TARGET"

if [[ ! -f "$CMAKE_FILE" || ! -f "$MANIFEST" ]]; then
  echo "Pinned BedrockMap source is missing. Run scripts/checkout_upstream.sh first." >&2
  exit 1
fi

python3 - "$CMAKE_FILE" "$MANIFEST" <<'PY'
from pathlib import Path
import sys

cmake_path, manifest_path = map(Path, sys.argv[1:])
cmake = cmake_path.read_text(encoding="utf-8")
manifest = manifest_path.read_text(encoding="utf-8")

pairs = [
    ('set_property(TARGET BedrockMap PROPERTY QT_ANDROID_PACKAGE_NAME "io.github.hhhxiao.bedrockmap")',
     'set_property(TARGET BedrockMap PROPERTY QT_ANDROID_PACKAGE_NAME "com.jabin.minecraftmapeditor")'),
    ('set_property(TARGET BedrockMap PROPERTY QT_ANDROID_APP_NAME "BedrockMap")',
     'set_property(TARGET BedrockMap PROPERTY QT_ANDROID_APP_NAME "Minecraft Map Editor")'),
]
for old, new in pairs:
    if new not in cmake:
        if old not in cmake:
            raise SystemExit(f"Expected upstream CMake setting not found: {old}")
        cmake = cmake.replace(old, new, 1)

old, new = 'package="io.github.hhhxiao.bedrockmap"', 'package="com.jabin.minecraftmapeditor"'
if new not in manifest:
    if old not in manifest:
        raise SystemExit("Expected upstream Android manifest package not found.")
    manifest = manifest.replace(old, new, 1)

cmake_path.write_text(cmake, encoding="utf-8")
manifest_path.write_text(manifest, encoding="utf-8")
print("Applied Minecraft Map Editor package ID and display name.")
PY
