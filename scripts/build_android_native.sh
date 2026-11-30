#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UPSTREAM="$ROOT/upstream/BedrockMap"
BUILD_DIR="$ROOT/build/android-arm64"

if [[ ! -f "$UPSTREAM/CMakeLists.txt" ]]; then
  echo "BedrockMap source is missing. Run scripts/checkout_upstream.sh first." >&2
  exit 1
fi
if [[ ! -f "$UPSTREAM/bedrock-level/CMakeLists.txt" ]]; then
  echo "bedrock-level backend is missing." >&2
  exit 1
fi

QT_ANDROID_ROOT="${QT_ROOT_DIR:-}"
QT_HOST="${QT_HOST_PATH:-}"
if [[ -z "$QT_ANDROID_ROOT" || ! -x "$QT_ANDROID_ROOT/bin/qt-cmake" ]]; then
  echo "Qt Android target tools were not found. Install Qt 6.11.1 for android_arm64_v8a." >&2
  exit 1
fi
if [[ -z "$QT_HOST" || ! -d "$QT_HOST" ]]; then
  echo "Qt host tools path is missing (QT_HOST_PATH)." >&2
  exit 1
fi

ANDROID_SDK="${ANDROID_SDK_ROOT:-${ANDROID_HOME:-}}"
if [[ -z "$ANDROID_SDK" || ! -d "$ANDROID_SDK" ]]; then
  echo "Android SDK was not found." >&2
  exit 1
fi
NDK_VERSION="${ANDROID_NDK_VERSION:-30.0.14904198}"
# CI runners may predefine ANDROID_NDK_ROOT to an older preinstalled NDK.
# The explicitly requested version wins so CMake and Qt deployment metadata
# cannot silently fall back to that runner default.
ANDROID_NDK="$ANDROID_SDK/ndk/$NDK_VERSION"
if [[ ! -f "$ANDROID_NDK/build/cmake/android.toolchain.cmake" ]]; then
  echo "Android NDK $NDK_VERSION was not found at $ANDROID_NDK." >&2
  exit 1
fi

export QT_ROOT="$QT_ANDROID_ROOT"
export ANDROID_SDK_ROOT="$ANDROID_SDK"
export ANDROID_NDK_ROOT="$ANDROID_NDK"
export ANDROID_NDK_HOME="$ANDROID_NDK"
export ANDROID_NDK="$ANDROID_NDK"
export CMAKE_ANDROID_NDK="$ANDROID_NDK"
mkdir -p "$BUILD_DIR"

"$QT_ANDROID_ROOT/bin/qt-cmake" \
  -S "$UPSTREAM" \
  -B "$BUILD_DIR" \
  -G Ninja \
  "-DQT_HOST_PATH=$QT_HOST" \
  "-DANDROID_SDK_ROOT=$ANDROID_SDK" \
  "-DANDROID_NDK_ROOT=$ANDROID_NDK" \
  "-DANDROID_NDK=$ANDROID_NDK" \
  "-DCMAKE_ANDROID_NDK=$ANDROID_NDK" \
  "-DANDROID_ABI=arm64-v8a" \
  "-DANDROID_PLATFORM=android-28" \
  "-DCMAKE_BUILD_TYPE=Release" \
  "-DBEDROCKMAP_FULL_DEBUG=OFF" \
  "-DBEDROCKMAP_ANDROID_COMPILE_SDK=${ANDROID_COMPILE_SDK:-36.0}" \
  "-DBEDROCKMAP_ANDROID_COMPRESS_LIBS=ON"

# Confirm CMake itself selected the requested NDK before spending time compiling.
CACHE_FILE="$BUILD_DIR/CMakeCache.txt"
if [[ ! -s "$CACHE_FILE" ]]; then
  echo "CMake cache was not generated." >&2
  exit 1
fi
python3 - "$CACHE_FILE" "$ANDROID_NDK" <<'PY'
import os
import re
import sys

cache_path, expected = sys.argv[1:]
cache = open(cache_path, encoding="utf-8", errors="replace").read()
expected = os.path.realpath(expected)
keys = ("CMAKE_ANDROID_NDK", "ANDROID_NDK", "ANDROID_NDK_ROOT")
found = {}
for key in keys:
    match = re.search(r"^" + re.escape(key) + r"(?::[^=]+)?=(.+)$", cache, re.M)
    if match:
        found[key] = os.path.realpath(match.group(1).strip())
if not any(value == expected for value in found.values()):
    raise SystemExit(
        "CMake cache did not retain the requested Android NDK. "
        f"Expected {expected}; cache values: {found}"
    )
print(f"CMake Android NDK selection verified: {expected}")
PY

cmake --build "$BUILD_DIR" --target BedrockMap --parallel "${BUILD_JOBS:-2}"

NATIVE_LIBRARY="$BUILD_DIR/libBedrockMap_arm64-v8a.so"
if [[ ! -s "$NATIVE_LIBRARY" ]]; then
  echo "Android native editor library was not produced at $NATIVE_LIBRARY." >&2
  find "$BUILD_DIR" -name 'libBedrockMap*.so' -type f -print
  exit 1
fi

DEPLOYMENT_SETTINGS="$BUILD_DIR/android-BedrockMap-deployment-settings.json"
if [[ ! -s "$DEPLOYMENT_SETTINGS" ]]; then
  echo "Qt Android deployment settings were not generated at $DEPLOYMENT_SETTINGS." >&2
  find "$BUILD_DIR" -maxdepth 2 -name '*deployment-settings.json' -type f -print
  exit 1
fi

python3 - "$DEPLOYMENT_SETTINGS" "$ANDROID_NDK" <<'PY'
import json
import os
import sys

settings_path, expected_ndk = sys.argv[1:]
with open(settings_path, encoding="utf-8") as stream:
    settings = json.load(stream)

actual_ndk = os.path.realpath(settings.get("ndk", ""))
expected_ndk = os.path.realpath(expected_ndk)
if actual_ndk != expected_ndk:
    raise SystemExit(
        "Qt deployment metadata selected a different NDK: "
        f"expected {expected_ndk}, got {actual_ndk}"
    )
if settings.get("abi") != "arm64-v8a":
    raise SystemExit(f"Unexpected Android ABI in deployment metadata: {settings.get('abi')}")
if settings.get("android-package-name") != "com.jabin.minecraftmapeditor":
    raise SystemExit(
        "Unexpected Android package name in deployment metadata: "
        f"{settings.get('android-package-name')}"
    )
PY

echo "Android ARM64 native editor build succeeded:"
file "$NATIVE_LIBRARY"
echo "Qt Android deployment metadata passed NDK, ABI, and package checks:"
ls -lh "$DEPLOYMENT_SETTINGS"
