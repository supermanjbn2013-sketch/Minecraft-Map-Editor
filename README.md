# Minecraft Map Editor

An Android Minecraft Bedrock world editor adapted from the existing BedrockMap open-source project. The goal is to reuse its working editor and world-format engine rather than rebuild those systems independently.

## Target compatibility

- Initial target: Minecraft Bedrock 1.26.x.
- BedrockMap upstream states support from Bedrock 1.2 onward. This is an upstream compatibility claim, not yet our own verified 1.26.x test result.
- Android target: arm64-v8a, Android 9 or newer, matching the upstream Android target.
- Compatibility is determined by actual LevelDB/chunk formats and regression tests, not by changing a displayed version number.

**Current status: the pinned Qt/C++ editor has compiled successfully for Android arm64-v8a. GitHub Actions also successfully prepared the Qt Android deployment project and passed a Gradle `help` configuration check using the Qt 6.11.1 wrapper. The generated project contains the BedrockMap launcher, Android world-file access classes, SAF/Shizuku integration, and the branded app manifest. The custom launcher icon is copied into the Android resources and the manifest references it. The workflow also removes the upstream private-keystore requirement for a future debug build. No APK has been packaged yet, and this does not prove the app launches, opens a world, edits chunks, or supports a specific MCPE 1.26.x build.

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

The older Kotlin archive/metadata screen under `app/src/main` is a prototype and is not the Android launcher used by the Qt deployment pipeline. The generated Qt project launches upstream `BedrockMapActivity`, which hosts the actual QML editor. Do not treat the Kotlin screen as the integrated editor.

## Licensing

BedrockMap and its bedrock-level backend are licensed under AGPL-3.0. Any distributed modified version must comply with AGPL-3.0, retain required notices, and provide the corresponding source code. The upstream source and its submodules are retained rather than silently relicensed.

## Android interface audit

Static source inspection of the pinned upstream QML confirms:

- The main shell switches to a top bar and bottom navigation on compact screens; safe-area insets are applied around the shell.
- The map canvas has a dedicated multi-touch gesture area, touch-aware panning and pinch zoom, with mouse input kept separate from touch gestures.
- The 3D voxel view also has a multi-touch gesture area and on-screen camera controls.
- The chunk editor uses a touch-aware category selector and a full-width save action.
- The NBT editor uses a compact toolbar layout on touch devices.

This is source-level evidence only. No Android device interaction test has been performed. One usability concern remains: the upstream theme's minimum touch target is 32 logical pixels and icon buttons are generally around 32–34 logical pixels, smaller than the commonly recommended 48dp Android touch target. This must be evaluated on the target phone before changing global sizing, because larger controls can cause crowding in the map and editor panels.

## Remaining adaptation and test work

1. Prepare and validate a debug APK packaging path without private signing credentials; the current Gradle `help` check validates configuration only and does not package the app.
2. Measure and improve touch targets after testing the map, chunk editor, NBT editor and 3D controls on a real Android phone.
3. Validate Android 15 SAF import/export, persistent folder access and the all-files-access permission flow. The upstream manifest declares `MANAGE_EXTERNAL_STORAGE`; the Java source also contains SAF support, but the complete permission and copy workflow still needs device verification.
4. Test world opening, map rendering, chunk editing, NBT editing, structure tools, save/reopen and recovery on copied Bedrock 1.26.x worlds.
5. Keep write operations disabled for unsupported or unverified formats. Do not claim compatibility with a specific 1.26.x build until tested.

## Android build pipeline

- `scripts/checkout_upstream.sh` fetches the pinned BedrockMap and bedrock-level revisions.
- `scripts/apply_branding.sh` changes the Android application ID and display name, installs `assets/minecraft-map-editor-icon.png` as the launcher icon resource, and retains upstream Java component names and license notices.
- `scripts/build_android_native.sh` configures Qt 6.11.1, explicitly selects Android NDK r30, compiles the ARM64 native editor library, and validates the generated deployment metadata.
- `scripts/prepare_android_deployment.sh` uses Qt `androiddeployqt --aux-mode` to prepare the Android Gradle project, verifies the launcher/storage integration files and debug-signing cleanup, and deliberately does not build an APK.
- `.github/workflows/android.yml` runs both stages on GitHub Actions and preserves the native build artifacts for diagnostics.
- The latest fully successful pipeline run is [46379489199](https://github.com/supermanjbn2013-sketch/Minecraft-Map-Editor/actions/runs/46379489199): archive-validator tests, ARM64 native compilation, Qt deployment preparation and Gradle `help` configuration validation all passed. It has not packaged an APK or tested installation/launch on a phone. Later documentation and source-test commits trigger fresh workflow runs.

## Safety

Always test on a duplicate world. Do not use the original Minecraft world as a test fixture. Keep automatic backups and verify the edited copy opens in Minecraft before relying on it.

## Project requirements

No Emergent, no paid APIs, no subscriptions, and no account requirement. Keep the app offline-capable and use open-source dependencies only.

## Local .mcworld archive check

A small Python validator checks that a world archive is structurally packaged correctly before it is opened by the editor:

```bash
python3 scripts/validate_mcworld.py "/path/to/world.mcworld"
```

It checks ZIP CRC integrity, rejects duplicate paths, Unix symbolic links, encrypted entries, absolute/drive-qualified paths and traversal paths (including backslash traversal), and requires root-level `level.dat`, `db/CURRENT` and `db/MANIFEST-*`. Automated tests cover valid root layout, an extra enclosing folder, a missing database manifest, path traversal, Windows drive paths, backslash traversal and symbolic-link entries.

This is only an archive-layout check. It does not parse LevelDB records, decode chunks, or prove Minecraft 1.26.x compatibility. The Android CI runs these tests before the native build.

### Save safety review

A static review of the pinned editor save path found that LevelDB changes are committed before a requested `level.dat` file update. If the second write fails, the save can be partially applied across those two stores. This is documented in `ENGINE_PORTING.md`; coordinated recovery and interrupted-save tests are required before enabling unrestricted world editing/export. This is a source-code finding, not a reproduced device failure. A crash-recovery journal design is documented in `ENGINE_PORTING.md`, including the pinned LevelDB API limitation and required failure-injection tests. That design is not implemented yet. The source audit also located the integration sequence (`SessionController::openWorld` → `WorldSession::open` → `AsyncLevelLoader::open` → `ChunkStorage`) and confirmed that the current SAF tree VFS is read-only for writes. No automatic backup, working-copy policy or recovery hook exists yet.


### SAF working-copy limitation

The pinned Android SAF folder-copy routine is not yet safe to use as the editor's working-copy mechanism. A failed or interrupted copy can leave a partial destination; an existing destination can be merged into; and copied files are not verified with checksums or a complete source manifest. The next storage step is a separate staging-copy manager that refuses existing destinations, cleans up its own incomplete staging area, verifies the copied file set and contents, and only then opens the copy. It must also detect source changes during copying and require Minecraft to be closed. This manager is not implemented yet, and no Android 15 device test has been performed.

### SAF import staging correction

The full import caller already creates a unique `.import-<UUID>` staging directory, uses a scope guard to recursively remove it on failure, validates the staged world's `level.dat` and `db` directory, and only then renames it to the final internal path. The earlier isolated audit warning that the normal SAF import leaves partial staging behind was incorrect; caller-level cleanup exists. The remaining gap is that the SAF Java copy helper does not independently verify each copied file with a read-back checksum or robustly detect every source change during copying. Android 15 runtime testing remains outstanding.