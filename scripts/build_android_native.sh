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
ANDROID_NDK="${ANDROID_NDK_ROOT:-$ANDROID_SDK/ndk/$NDK_VERSION}"
if [[ ! -f "$ANDROID_NDK/build/cmake/android.toolchain.cmake" ]]; then
  echo "Android NDK $NDK_VERSION was not found at $ANDROID_NDK." >&2
  exit 1
fi

export QT_ROOT="$QT_ANDROID_ROOT"
export ANDROID_SDK_ROOT="$ANDROID_SDK"
export ANDROID_NDK_ROOT="$ANDROID_NDK"
mkdir -p "$BUILD_DIR"

"$QT_ANDROID_ROOT/bin/qt-cmake" \
  -S "$UPSTREAM" \
  -B "$BUILD_DIR" \
  -G Ninja \
  "-DQT_HOST_PATH=$QT_HOST" \
  "-DANDROID_SDK_ROOT=$ANDROID_SDK" \
  "-DANDROID_NDK_ROOT=$ANDROID_NDK" \
  "-DANDROID_ABI=arm64-v8a" \
  "-DANDROID_PLATFORM=android-28" \
  "-DCMAKE_BUILD_TYPE=Release" \
  "-DBEDROCKMAP_FULL_DEBUG=OFF" \
  "-DBEDROCKMAP_ANDROID_COMPILE_SDK=${ANDROID_COMPILE_SDK:-36.0}" \
  "-DBEDROCKMAP_ANDROID_COMPRESS_LIBS=ON"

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

echo "Android ARM64 native editor build succeeded:"
file "$NATIVE_LIBRARY"
echo "Qt Android deployment metadata is ready:"
ls -lh "$DEPLOYMENT_SETTINGS"
