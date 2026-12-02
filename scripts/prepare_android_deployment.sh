#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BUILD_DIR="$ROOT/build/android-arm64"
DEPLOY_DIR="$ROOT/build/android-deploy"
SETTINGS="$BUILD_DIR/android-BedrockMap-deployment-settings.json"
QT_HOST="${QT_HOST_PATH:-}"
ANDROID_PLATFORM="${ANDROID_DEPLOY_PLATFORM:-android-36}"

if [[ -z "$QT_HOST" || ! -x "$QT_HOST/bin/androiddeployqt" ]]; then
  echo "Qt host androiddeployqt was not found under QT_HOST_PATH." >&2
  exit 1
fi
if [[ ! -s "$SETTINGS" ]]; then
  echo "Android deployment settings are missing. Build the native engine first." >&2
  exit 1
fi

# androiddeployqt expects the target shared library in the conventional
# CMake Android staging directory, while this project's Qt target emits it
# at the build root. Stage the already-built library without relinking it.
NATIVE_LIBRARY="$BUILD_DIR/libBedrockMap_arm64-v8a.so"
STAGED_LIBRARY="$DEPLOY_DIR/libs/arm64-v8a/libBedrockMap_arm64-v8a.so"
if [[ ! -s "$NATIVE_LIBRARY" ]]; then
  echo "Compiled BedrockMap Android library is missing: $NATIVE_LIBRARY" >&2
  exit 1
fi
rm -rf "$DEPLOY_DIR"
mkdir -p "$(dirname "$STAGED_LIBRARY")"
cp "$NATIVE_LIBRARY" "$STAGED_LIBRARY"

# Qt's TLS plugin dynamically loads OpenSSL 3. Bundle verified ARM64 libraries
# before androiddeployqt stages plugins, or HTTPS cannot initialize.
OPENSSL_REV="b71f1470962019bd89534a2919f5925f93bc5779"
OPENSSL_DIR="$DEPLOY_DIR/libs/arm64-v8a"
mkdir -p "$OPENSSL_DIR"
python3 - "$OPENSSL_DIR" "$OPENSSL_REV" <<'PY'
from pathlib import Path
import hashlib
import subprocess
import sys
out = Path(sys.argv[1])
revision = sys.argv[2]
files = {
    "libcrypto_3.so": "3de4dc69811ad9e75d45cceb165e47c1bddb67ff",
    "libssl_3.so": "80ca3428df94b73d84e803df95c4b53b42b3acb2",
}
base = f"https://raw.githubusercontent.com/KDAB/android_openssl/{revision}/ssl_3/arm64-v8a"
for name, expected_blob in files.items():
    target = out / name
    subprocess.run(
        ["curl", "--fail", "--location", "--silent", "--show-error",
         "--retry", "3", "--retry-all-errors", f"{base}/{name}", "--output", str(target)],
        check=True,
    )
    data = target.read_bytes()
    actual_blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\\0" + data).hexdigest()
    if len(data) < 100_000 or actual_blob != expected_blob:
        raise SystemExit(f"OpenSSL library integrity check failed: {name} ({actual_blob})")
    print(f"Verified Android OpenSSL library: {name} ({len(data)} bytes)")
PY

"$QT_HOST/bin/androiddeployqt" \
  --input "$SETTINGS" \
  --output "$DEPLOY_DIR" \
  --android-platform "$ANDROID_PLATFORM" \
  --aux-mode

if [[ ! -s "$DEPLOY_DIR/build.gradle" || ! -s "$DEPLOY_DIR/AndroidManifest.xml" ]]; then
  echo "Qt did not generate the expected Android Gradle project files." >&2
  find "$DEPLOY_DIR" -maxdepth 3 -type f -print 2>/dev/null | head -80
  exit 1
fi

# The upstream release Gradle file requires a private release keystore even
# for local validation. This personal build uses Android's standard debug
# signing instead; no private key or credential file is needed.
python3 - "$DEPLOY_DIR/build.gradle" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
start = text.find("// Use the same local key for every build type.")
end = text.find("\nandroid {", start)
if start < 0 or end < 0:
    raise SystemExit("Could not locate upstream keystore-only signing block.")
text = text[:start] + "// Use the standard Android debug signing config for personal test builds.\n" + text[end+1:]
import re
text, removed = re.subn(
    r"\n    signingConfigs \{\n        bedrockmap \{\n.*?\n        \}\n    \}\n    buildTypes\.configureEach \{ signingConfig = signingConfigs\.bedrockmap \}\n",
    "\n",
    text,
    count=1,
    flags=re.S,
)
if removed != 1:
    raise SystemExit("Could not remove the upstream custom signingConfigs block.")
if "BEDROCKMAP_KEYSTORE_" in text or "signingConfigs.bedrockmap" in text or "signingStorePath" in text:
    raise SystemExit("Private keystore requirement remains in generated Gradle file.")
path.write_text(text, encoding="utf-8")
PY

# Qt's generated build.gradle declares Google and Maven Central at project
# level. Its generated settings.gradle must therefore allow project repositories;
# otherwise Gradle rejects the template before it can configure any task.
if [[ -s "$DEPLOY_DIR/settings.gradle" ]]; then
  python3 - "$DEPLOY_DIR/settings.gradle" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
text = text.replace("RepositoriesMode.FAIL_ON_PROJECT_REPOS", "RepositoriesMode.PREFER_PROJECT")
text = text.replace("RepositoriesMode.PREFER_SETTINGS", "RepositoriesMode.PREFER_PROJECT")
path.write_text(text, encoding="utf-8")
if "RepositoriesMode.FAIL_ON_PROJECT_REPOS" in text or "RepositoriesMode.PREFER_SETTINGS" in text:
    raise SystemExit("Generated Gradle settings still reject project-level repositories.")
PY
fi

# Keep the generated Android project independent from the repository's
# Kotlin prototype settings.gradle.kts. Gradle otherwise walks up to the
# repository root and treats the deployment folder as an unrelated directory.
if [[ ! -s "$DEPLOY_DIR/settings.gradle" ]]; then
  cat > "$DEPLOY_DIR/settings.gradle" <<'GRADLE'
pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.PREFER_PROJECT)
    repositories {
        google()
        mavenCentral()
        maven { url = uri("https://jitpack.io") }
    }
}
rootProject.name = "MinecraftMapEditorAndroid"
GRADLE
fi

# Confirm that Qt copied the real upstream Android integration, not just the
# native libraries. These checks are intentionally limited to deployment
# preparation; they do not package or install an APK.
for required in \
  "$DEPLOY_DIR/src/io/github/hhhxiao/bedrockmap/BedrockMapActivity.java" \
  "$DEPLOY_DIR/src/io/github/hhhxiao/bedrockmap/WorldFileAccess.java" \
  "$DEPLOY_DIR/src/io/github/hhhxiao/bedrockmap/SafTreeIo.java" \
  "$DEPLOY_DIR/src/io/github/hhhxiao/bedrockmap/ShizukuPermission.java" \
  "$DEPLOY_DIR/aidl/io/github/hhhxiao/bedrockmap/IWorldFiles.aidl" \
  "$DEPLOY_DIR/res/xml/world_provider_paths.xml" \
  "$DEPLOY_DIR/libs/arm64-v8a/libBedrockMap_arm64-v8a.so"; do
  if [[ ! -s "$required" ]]; then
    echo "Required BedrockMap Android integration file is missing: $required" >&2
    exit 1
  fi
done

grep -q 'com.jabin.minecraftmapeditor' "$DEPLOY_DIR/AndroidManifest.xml"
grep -q 'io.github.hhhxiao.bedrockmap.BedrockMapActivity' "$DEPLOY_DIR/AndroidManifest.xml"
grep -q 'Minecraft Map Editor' "$DEPLOY_DIR/AndroidManifest.xml"
grep -q 'android:icon="@drawable/bedrockmap"' "$DEPLOY_DIR/AndroidManifest.xml"
if [[ ! -s "$DEPLOY_DIR/res/drawable-nodpi/bedrockmap.png" ]]; then
  echo "Branded launcher icon is missing from the generated Android resources." >&2
  exit 1
fi
grep -q 'application/x-mcworld' "$DEPLOY_DIR/AndroidManifest.xml"
grep -q 'application/x-mcstructure' "$DEPLOY_DIR/AndroidManifest.xml"
if grep -Eq 'BEDROCKMAP_KEYSTORE_|signingConfigs[.]bedrockmap' "$DEPLOY_DIR/build.gradle"; then
  echo "Generated Gradle file still requires a private upstream signing keystore." >&2
  exit 1
fi

if find "$DEPLOY_DIR" -type f -name '*.apk' -print -quit | grep -q .; then
  echo "Unexpected APK output in auxiliary deployment mode." >&2
  exit 1
fi

echo "Qt Android deployment project prepared without building an APK:"
ls -lh "$DEPLOY_DIR/build.gradle" "$DEPLOY_DIR/AndroidManifest.xml"
