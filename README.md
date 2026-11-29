# Minecraft Map Editor

An Android Minecraft Bedrock world editor adapted from the existing BedrockMap open-source project. The goal is to reuse its working editor and world-format engine rather than rebuild those systems independently.

## Target compatibility

- Initial target: Minecraft Bedrock 1.26.x.
- BedrockMap upstream states support from Bedrock 1.2 onward. This is an upstream compatibility claim, not yet our own verified 1.26.x test result.
- Android target: arm64-v8a, Android 9 or newer, matching the upstream Android target.
- Compatibility is determined by actual LevelDB/chunk formats and regression tests, not by changing a displayed version number.

**Current status: the pinned Qt/C++ editor has successfully compiled for Android arm64-v8a in GitHub Actions. A follow-up validation now checks that Qt's deployment metadata selects the requested NDK, ABI, and package ID. The workflow also prepares the Qt Android Gradle project in auxiliary mode without packaging an APK. This does not yet prove the app launches, opens a world, edits chunks, or supports a specific MCPE 1.26.x build.**

## Reused editor code

The main editor source is pinned as a Git submodule:

- Project: https://github.com/bedrock-dev/BedrockMap
- Pinned revision: `bdd451016ffd68f31a4d7cf304b5ee53ff6ebb39`
- Backend revision: `bedrock-level` at `dc219869e3b515689c95c3174e675982f37e80c9` (the upstream recorded submodule SHA is no longer fetchable, so our checkout script pins a reachable revision)
- Upstream release inspected: 1.6.0, including an Android arm64-v8a APK.
- Existing features include world browsing, terrain maps, chunk inspection/editing, NBT editing, chunk copy/paste, structure tools and 3D voxel viewing.
- Android storage integration includes SAF and optional Shizuku/root-assisted access.

Initialize the complete source with:

```bash
git clone https://github.com/supermanjbn2013-sketch/Minecraft-Map-Editor.git
cd Minecraft-Map-Editor
bash scripts/checkout_upstream.sh
bash scripts/apply_branding.sh
```

The earlier Kotlin archive/metadata app remains only as a temporary foundation and is not the main editor implementation.

## Licensing

BedrockMap and its bedrock-level backend are licensed under AGPL-3.0. Any distributed modified version must comply with AGPL-3.0, retain required notices, and provide the corresponding source code. The upstream source and its submodules are retained rather than silently relicensed.

## Remaining adaptation and test work

1. Apply the reproducible Android package/display-name patch (`com.jabin.minecraftmapeditor`, `Minecraft Map Editor`) while retaining attribution and license notices.
2. Prepare and validate the Qt Android Gradle project without creating an APK.
3. Remove any requirement for a private upstream signing keystore from our debug/test build path.
4. Integrate the Qt launcher and Android storage/file-open flow into the final app package.
5. Validate import/export and world-folder access on Android 15.
6. Test world opening, map rendering, chunk editing, NBT editing, structure tools, save/reopen and recovery on copied Bedrock 1.26.x worlds.
7. Keep write operations disabled for unsupported or unverified formats. Do not claim compatibility with a specific 1.26.x build until tested.

## Android build pipeline

- `scripts/checkout_upstream.sh` fetches the pinned BedrockMap and bedrock-level revisions.
- `scripts/apply_branding.sh` changes the Android application ID and display name while retaining upstream Java component names and license notices.
- `scripts/build_android_native.sh` configures Qt 6.11.1, explicitly selects Android NDK r30, compiles the ARM64 native editor library, and validates the generated deployment metadata.
- `scripts/prepare_android_deployment.sh` uses Qt `androiddeployqt --aux-mode` to prepare the Android Gradle project without building an APK.
- `.github/workflows/android.yml` runs both stages on GitHub Actions and preserves the native build artifacts for diagnostics.
- This stage deliberately does not package an APK. Remaining work includes resolving the Qt launcher/storage integration, test builds without private signing credentials, SAF/storage verification and device tests on copied MCPE 1.26.x worlds.

## Safety

Always test on a duplicate world. Do not use the original Minecraft world as a test fixture. Keep automatic backups and verify the edited copy opens in Minecraft before relying on it.

## Project requirements

No Emergent, no paid APIs, no subscriptions, and no account requirement. Keep the app offline-capable and use open-source dependencies only.
