#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CMAKE_FILE="$ROOT/upstream/BedrockMap/CMakeLists.txt"

if [[ ! -f "$CMAKE_FILE" ]]; then
  echo "BedrockMap source is missing. Run scripts/checkout_upstream.sh first." >&2
  exit 1
fi

python3 - "$CMAKE_FILE" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
replacements = {
    'set_property(TARGET BedrockMap PROPERTY QT_ANDROID_PACKAGE_NAME "io.github.hhhxiao.bedrockmap")':
    'set_property(TARGET BedrockMap PROPERTY QT_ANDROID_PACKAGE_NAME "com.jabin.minecraftmapeditor")',
    'set_property(TARGET BedrockMap PROPERTY QT_ANDROID_APP_NAME "BedrockMap")':
    'set_property(TARGET BedrockMap PROPERTY QT_ANDROID_APP_NAME "Minecraft Map Editor")',
}
for old, new in replacements.items():
    if new in text:
        continue
    if old not in text:
        raise SystemExit(f"Expected upstream branding setting not found: {old}")
    text = text.replace(old, new, 1)
path.write_text(text, encoding="utf-8")
print("Applied Minecraft Map Editor Android package and display name.")
PY
