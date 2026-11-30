# Minecraft Map Editor

An Android Minecraft Bedrock world editor adapted from the existing BedrockMap open-source project. The goal is to reuse its working editor and world-format engine rather than rebuild those systems independently.

## Target compatibility

- Initial target: Minecraft Bedrock 1.26.x.
- BedrockMap upstream states support from Bedrock 1.2 onward. This is an upstream compatibility claim, not yet our own verified 1.26.x test result.
- Android target: arm64-v8a, Android 9 or newer, matching the upstream Android target.
- Compatibility is determined by actual LevelDB/chunk formats and regression tests, not by changing a displayed version number.

**Current status (2026-11-30):** GitHub Actions successfully compiled the pinned Qt/C++ editor for Android arm64-v8a, prepared and validated the Qt Android deployment project, packaged a debug APK, and uploaded it. The successful run is [46422858388](https://github.com/supermanjbn2013-sketch/Minecraft-Map-Editor/actions/runs/46422858388), commit `6b2d7e378147a4fd29bf98a6983b4a56187ab663`. The build applies the Fit Explored Map UI patch and the libarchive ZIP64 streaming importer patch. The APK build passing proves compilation and packaging only; it does not prove installation, launch, actual large-world import, editing, save/reopen, or Minecraft 1.26.x compatibility on a phone.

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

1. Install and launch the generated debug APK on the target Android 15 phone; verify startup, navigation and launcher icon.
2. Test small `.mcworld` import, then a large ZIP64 `.mcworld` archive (including the user's approximately 2.7 GB case) on a copied world. The importer now uses libarchive seek callbacks with 64-bit offsets and 64 KB streamed extraction; no fixed 2 GB importer cap remains. This has compiled but has not yet been runtime-tested with a multi-gigabyte world.
3. Measure and improve touch targets after testing the map, chunk editor, NBT editor and 3D controls on a real Android phone.
4. Validate Android 15 SAF import/export, persistent folder access and the all-files-access permission flow. The complete permission and copy workflow still needs device verification.
5. Test world opening, map rendering, chunk editing, NBT editing, structure tools, save/reopen and recovery on copied Bedrock 1.26.x worlds. Keep original worlds backed up.
6. Do not claim compatibility with a specific 1.26.x build until tested.

## Android build pipeline

- `scripts/checkout_upstream.sh` fetches the pinned BedrockMap and bedrock-level revisions.
- `scripts/apply_branding.sh` changes the Android application ID and display name, installs `assets/minecraft-map-editor-icon.png` as the launcher icon resource, and retains upstream Java component names and license notices.
- `scripts/build_android_native.sh` configures Qt 6.11.1, explicitly selects Android NDK r30, compiles the ARM64 native editor library, and validates the generated deployment metadata.
- `scripts/prepare_android_deployment.sh` uses Qt `androiddeployqt --aux-mode` to prepare the Android Gradle project, verifies the launcher/storage integration files and debug-signing cleanup, and deliberately does not build an APK.
- `scripts/patch_fit_explored_map.py` adds the non-destructive Fit Explored Map toolbar action.
- `scripts/patch_large_mcworld_import.py` replaces the Qt private ZIP reader in the import path with pinned libarchive v3.7.7 ZIP/ZIP64 streaming extraction. SAF sequential streams are spooled in chunks to a temporary seekable file; seekable inputs are read directly. Each extracted file is written in 64 KB blocks. Path traversal, links, duplicate paths, encrypted entries, truncated files and incomplete worlds are rejected.
- `.github/workflows/android.yml` runs archive tests, source-contract audits, ARM64 compilation, Qt deployment validation, APK packaging and artifact upload.
- Latest successful APK build: [46422858388](https://github.com/supermanjbn2013-sketch/Minecraft-Map-Editor/actions/runs/46422858388), commit `6b2d7e378147a4fd29bf98a6983b4a56187ab663`.
- Import only is updated for large archives. The existing `.mcworld` export path has not been converted to ZIP64 streaming and may retain its previous size limitations.
- No Android phone runtime test or actual 2.7 GB world import has yet passed.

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


### SAF working-copy status and remaining gap

The normal import caller creates a unique `.import-<UUID>` staging directory, uses a scope guard to recursively remove it on failure, validates the staged world's `level.dat` and `db` directory, and only then renames it to the final internal path. Therefore, the normal import path does not publish a partial staging directory. An earlier isolated review of the Java helper missed this caller-level cleanup; that warning is superseded.

The remaining gap is copy integrity: the SAF Java helper does not independently verify every copied file with a read-back checksum or a complete source manifest, and it cannot guarantee a consistent snapshot if Minecraft changes the source during copying. The import staging cleanup is not a complete verified-working-copy system. Require Minecraft to be closed, add file-set/content verification and source-change checks before treating an imported copy as safe for editing, and test provider errors and interruption on Android 15. No such verification manager or Android 15 device test exists yet.

## Explored-map viewport fix (2026-11-30)

The Android build now applies a small maintained patch to the pinned BedrockMap source. The 2D map toolbar includes **Fit explored map**. It uses the current dimension's indexed chunk bounding box, fits that rectangle inside the available viewport with padding, and centers the camera on it. It does not modify world data. The command is available after the chunk-coordinate preload has completed; if the index is not ready or the selected dimension has no indexed chunks, it safely returns without changing the view.

The patch is applied by `scripts/patch_fit_explored_map.py` after the pinned source checkout. CI source-contract checks verify the command and toolbar action are present. This is not yet an Android runtime confirmation that every explored chunk in the user's world is indexed or painted correctly. The control fits the indexed bounding rectangle, including empty space between distant explored areas; it does not imply those intervening chunks were explored.


## Planned feature: World-to-World Merge (not implemented yet)

The requested workflow is to add terrain from a second Bedrock world into an existing destination world. This is a separate feature from importing a previously exported `.bchks` selection.

Required user workflow:

1. Open the destination world and choose **Add another world**.
2. Select a second `.mcworld` archive or an accessible Bedrock world folder. Open it as a read-only source; never edit the source world.
3. Preview the source terrain over the destination map in 2D. Show its footprint, source/destination coordinates, dimension, and collision/overlap information.
4. Open a 3D placement preview. Allow horizontal movement and vertical height offset, with numeric controls as well as touch gestures. Keep the preview transform synchronized between 2D and 3D.
5. Provide boundary blending options. A simple chunk overwrite is not terrain blending: a real merge must reconcile height transitions, surface blocks, biome data, subchunk ranges, block entities, entities, and dimension metadata at the seam. Show a preview of the affected boundary before committing.
6. Require an explicit confirmation and create a separate destination working copy/backup. The original destination and source worlds must remain unchanged.
7. Apply the merge to the working copy, refresh the 2D/3D views, save, reopen, and validate the result. Export the merged world as a new `.mcworld`.

Implementation findings and constraints:

- The pinned upstream editor already has a `.bchks` region import preview with 2D horizontal placement and drag-to-move. Its current `RegionImportController` stores target X/Z only.
- The current commit path relocates each raw chunk horizontally and writes it into the destination. It does not load a second complete world as a source, does not support vertical offset, and does not blend terrain edges.
- The existing 3D voxel view is a view of the destination area's blocks, not yet a transformed source-world placement preview.
- A vertical offset cannot safely be implemented by merely changing a chunk coordinate. It must reindex subchunks and correctly transform Y-dependent terrain metadata and any block/entity data, with world-height bounds and format validation.
- Boundary blending must be implemented as a separate, testable terrain operation; it must not silently overwrite destination chunks or claim a seamless join when only chunk replacement occurred.
- This feature is not included in the current APK. No source-world merge, vertical placement, 3D merge preview, or edge blending is claimed until implemented and tested on copied worlds.

Acceptance tests before release: source and destination remain byte-for-byte unchanged; horizontal and vertical placement match between 2D and 3D previews; overlapping and non-overlapping placements behave predictably; all affected subchunks and Y-dependent data remain valid; seam blending is deterministic; save/reopen succeeds; and Minecraft opens the exported merged copy.
