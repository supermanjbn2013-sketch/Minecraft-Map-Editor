#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEPLOY_DIR="$ROOT/build/android-deploy"
SETTINGS="$ROOT/build/android-arm64/android-BedrockMap-deployment-settings.json"
QT_ANDROID_ROOT="${QT_ROOT_DIR:-}"
ANDROID_SDK="${ANDROID_SDK_ROOT:-${ANDROID_HOME:-}}"

if [[ ! -s "$DEPLOY_DIR/build.gradle" || ! -s "$DEPLOY_DIR/settings.gradle" || ! -s "$SETTINGS" ]]; then
  echo "Standalone Qt deployment Gradle project or settings are missing." >&2
  exit 1
fi
if [[ -z "$QT_ANDROID_ROOT" || ! -d "$QT_ANDROID_ROOT/src/3rdparty/gradle" ]]; then
  echo "Qt Android Gradle wrapper files were not found under QT_ROOT_DIR." >&2
  exit 1
fi
if [[ -z "$ANDROID_SDK" || ! -d "$ANDROID_SDK" ]]; then
  echo "Android SDK was not found." >&2
  exit 1
fi

# Qt ships the Gradle wrapper separately from the Android application template.
# Copy the wrapper matching this Qt installation; do not substitute a random
# Gradle distribution or use the Kotlin starter app's Gradle files.
cp "$QT_ANDROID_ROOT/src/3rdparty/gradle/gradlew" "$DEPLOY_DIR/gradlew"
cp -a "$QT_ANDROID_ROOT/src/3rdparty/gradle/gradle" "$DEPLOY_DIR/gradle"
chmod +x "$DEPLOY_DIR/gradlew"

# androiddeployqt writes these values when it performs a package build.
# Recreate the same project properties from the generated deployment settings,
# but only run Gradle's help task here; no APK task is invoked.
python3 - "$SETTINGS" "$DEPLOY_DIR/gradle.properties" "$DEPLOY_DIR/local.properties" "$QT_ANDROID_ROOT" "$ANDROID_SDK" <<'PY'
import json
import pathlib
import sys

settings_path, gradle_path, local_path, qt_root, sdk_root = sys.argv[1:]
settings = json.loads(pathlib.Path(settings_path).read_text(encoding="utf-8"))
ndk_path = pathlib.Path(settings["ndk"])
qt_dir = pathlib.Path(qt_root)
compile_sdk = str(settings["android-compile-sdk-version"]).split(".")[0]
props = {
    "androidPackageName": settings["android-package-name"],
    "androidCompileSdkVersion": "android-" + compile_sdk,
    "qtMinSdkVersion": "28",
    "qtTargetSdkVersion": "36",
    "androidNdkVersion": ndk_path.name,
    "androidBuildToolsVersion": settings["sdkBuildToolsRevision"],
    "legacyPackaging": str(bool(settings.get("android-legacy-packaging", False))).lower(),
    "qtTargetAbiList": settings["abi"],
    "qtGradlePluginType": "com.android.application",
    "qtAndroidDir": str(qt_dir / "src" / "android" / "java"),
    "qt5AndroidDir": str(qt_dir / "src" / "android" / "java"),
    "buildDir": "build",
    "android.useAndroidX": "true",
}
pathlib.Path(gradle_path).write_text(
    "# Generated for non-packaging Gradle configuration validation.\n"
    + "".join(f"{key}={value}\n" for key, value in props.items()),
    encoding="utf-8",
)
pathlib.Path(local_path).write_text(
    "sdk.dir=" + str(pathlib.Path(sdk_root)) + "\n",
    encoding="utf-8",
)
PY

for required in gradlew gradle/wrapper/gradle-wrapper.jar gradle/wrapper/gradle-wrapper.properties gradle.properties local.properties; do
  if [[ ! -s "$DEPLOY_DIR/$required" ]]; then
    echo "Required Gradle project file is missing: $required" >&2
    exit 1
  fi
done

cd "$DEPLOY_DIR"
# Qt's Android template may generate its own settings file after the
# deployment preparation hook. Override only the repository mode for this
# diagnostic Gradle invocation so the template's project-level repositories
# can be evaluated; do not change the user's app or invoke packaging tasks.
cat > "$DEPLOY_DIR/validate-repositories.init.gradle" <<'GRADLE'
gradle.settingsEvaluated { settings ->
    settings.dependencyResolutionManagement.repositoriesMode.set(
        org.gradle.api.initialization.resolve.RepositoriesMode.PREFER_PROJECT
    )
}
GRADLE
# Maven Central can temporarily rate-limit shared CI runners. Retry only
# clearly transient repository/network failures; fail immediately for source,
# Gradle configuration, or dependency-version errors.
gradle_log="$DEPLOY_DIR/gradle-validation.log"
attempt=1
while true; do
  if ./gradlew --no-daemon --init-script validate-repositories.init.gradle help >"$gradle_log" 2>&1; then
    cat "$gradle_log"
    break
  else
    status=$?
  fi
  cat "$gradle_log"
  if (( attempt >= 3 )) || ! grep -Eqi 'HTTP response code (429|5[0-9][0-9])|status code (429|5[0-9][0-9])|temporarily unavailable|connection reset|timed out|Could not GET' "$gradle_log"; then
    exit "$status"
  fi
  echo "Transient dependency repository failure; retrying Gradle validation (attempt $((attempt + 1))/3)." >&2
  attempt=$((attempt + 1))
  sleep $((attempt * 15))
done
if find "$DEPLOY_DIR" -type f -name '*.apk' -print -quit | grep -q .; then
  echo "Unexpected APK output during Gradle help validation." >&2
  exit 1
fi
echo "Android Gradle project configuration validated. No APK was built."
