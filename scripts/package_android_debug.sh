#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEPLOY_DIR="$ROOT/build/android-deploy"
OUTPUT_DIR="$ROOT/build/apk"
GRADLE="$DEPLOY_DIR/gradlew"

if [[ ! -x "$GRADLE" || ! -s "$DEPLOY_DIR/build.gradle" || ! -s "$DEPLOY_DIR/settings.gradle" || ! -s "$DEPLOY_DIR/local.properties" ]]; then
  echo "Prepared Qt Android Gradle project is incomplete. Run deployment preparation and Gradle validation first." >&2
  exit 1
fi

cd "$DEPLOY_DIR"
./gradlew --no-daemon --stacktrace assembleDebug

APK="$(find "$DEPLOY_DIR" -type f -path '*/build/outputs/apk/*/*.apk' -print -quit)"
if [[ -z "$APK" || ! -s "$APK" ]]; then
  echo "Gradle completed without producing a debug APK." >&2
  find "$DEPLOY_DIR" -type f -name '*.apk' -print >&2
  exit 1
fi

mkdir -p "$OUTPUT_DIR"
cp "$APK" "$OUTPUT_DIR/MinecraftMapEditor-debug.apk"

if ! unzip -l "$OUTPUT_DIR/MinecraftMapEditor-debug.apk" | grep -q 'lib/arm64-v8a/libBedrockMap_arm64-v8a.so'; then
  echo "APK is missing the ARM64 BedrockMap native library." >&2
  exit 1
fi

if ! unzip -l "$OUTPUT_DIR/MinecraftMapEditor-debug.apk" | grep -q 'AndroidManifest.xml'; then
  echo "APK is missing AndroidManifest.xml." >&2
  exit 1
fi

for required in \
  'lib/arm64-v8a/libcrypto_3.so' \
  'lib/arm64-v8a/libssl_3.so' \
  'lib/arm64-v8a/libplugins_tls_qopensslbackend_arm64-v8a.so'; do
  if ! unzip -l "$OUTPUT_DIR/MinecraftMapEditor-debug.apk" | grep -Fq "$required"; then
    echo "APK is missing Android HTTPS dependency: $required" >&2
    exit 1
  fi
done

echo "Debug APK packaged successfully:"
ls -lh "$OUTPUT_DIR/MinecraftMapEditor-debug.apk"
