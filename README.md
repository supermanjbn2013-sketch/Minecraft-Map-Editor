# Minecraft Map Editor

An Android Minecraft Bedrock world editor adapted from the existing BedrockMap open-source project. The goal is to reuse its working editor and world-format engine rather than rebuild those systems independently.

## Target compatibility

- Initial target: Minecraft Bedrock 1.26.x.
- BedrockMap upstream states support from Bedrock 1.2 onward. This is an upstream compatibility claim, not yet our own verified 1.26.x test result.
- Android target: arm64-v8a, Android 9 or newer, matching the upstream Android target.
- Compatibility is determined by actual LevelDB/chunk formats and regression tests, not by changing a displayed version number.

**Current status (2026-11-30):** GitHub Actions successfully compiled the pinned Qt/C++ editor for Android arm64-v8a, ran the `.mcworld` archive validator, prepared and validated the Qt Android deployment project, packaged a debug APK, and uploaded it. The latest successful run is [46441106855](https://github.com/supermanjbn2013-sketch/Minecraft-Map-Editor/actions/runs/46441106855), commit `24cf004a3703da2693f89c2cb20441c1b7bc1b28`. The build applies the Fit Explored Map UI patch and the libarchive ZIP64 streaming importer patch. The APK build passing proves compilation and packaging only; it does not prove installation, launch, actual large-world import, editing, save/reopen, or Minecraft 1.26.x compatibility on a phone.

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

## Online .mcworld catalog

The Android world-list screen includes an online catalog and a persistent **My World Library**. The catalog source is `catalog/worlds.json` in this repository and is intentionally initialized with an empty `worlds` array. No sample or third-party worlds are preloaded; the repository owner can add listings they have permission to distribute.

Validate changes before committing:

```bash
python3 scripts/validate_online_world_catalog.py
```

Each listing requires a unique safe `id`, `title`, `creator`, `category`, `description`, and an HTTPS `downloadUrl` pointing to a Bedrock `.mcworld` archive. Optional fields are `sha256` (64 hexadecimal characters) and `previewImageUrl` (HTTPS). Supported categories are `city`, `village`, `castle`, `terrain`, `structure`, and `other`. The complete JSON Schema is [catalog/worlds.schema.json](catalog/worlds.schema.json).

Downloads are streamed into app-private storage, checked for an optional SHA-256 digest, and fully streamed through libarchive to verify ZIP entry data/CRC, safe unique paths, size and entry-count limits, and the required root `level.dat` plus LevelDB files before they are indexed in the app's local library. **Download & Open** saves the verified archive to the library and immediately passes it through the editor's normal world-import path; the saved copy remains in **My World Library** for later use. **Open** reopens a saved entry, and **Delete** removes only the app-library copy. It does not delete a Minecraft world already imported elsewhere. Catalog downloads require an internet connection; the local library remains available without one.

CI validates the manifest and audits the Qt/QML integration. A successful Android compile is still not proof of a successful live catalog refresh, download, archive import, or Minecraft in-game launch; those require runtime testing on Android.

## Android build pipeline

- `scripts/checkout_upstream.sh` fetches the pinned BedrockMap and bedrock-level revisions.
- `scripts/apply_branding.sh` changes the Android application ID and display name, installs `assets/minecraft-map-editor-icon.png` as the launcher icon resource, and retains upstream Java component names and license notices.
- `scripts/build_android_native.sh` configures Qt 6.11.1, explicitly selects Android NDK r30, compiles the ARM64 native editor library, and validates the generated deployment metadata.
- `scripts/prepare_android_deployment.sh` uses Qt `androiddeployqt --aux-mode` to prepare the Android Gradle project, verifies the launcher/storage integration files and debug-signing cleanup, and deliberately does not build an APK.
- `scripts/patch_fit_explored_map.py` adds the non-destructive Fit Explored Map toolbar action.
- `scripts/patch_large_mcworld_import.py` replaces the Qt private ZIP reader in the import path with pinned libarchive v3.7.7 ZIP/ZIP64 streaming extraction. SAF sequential streams are spooled in chunks to a temporary seekable file; seekable inputs are read directly. Each extracted file is written in 64 KB blocks. Path traversal, links, duplicate paths, encrypted entries, truncated files and incomplete worlds are rejected.
- `.github/workflows/android.yml` runs archive tests, source-contract audits, ARM64 compilation and Qt deployment validation on pushes. APK packaging and artifact upload are reserved for a manual `workflow_dispatch` after the requested features are implemented.
- Latest successful APK build: [46441106855](https://github.com/supermanjbn2013-sketch/Minecraft-Map-Editor/actions/runs/46441106855), commit `24cf004a3703da2693f89c2cb20441c1b7bc1b28`. The debug APK artifact is `minecraft-map-editor-android-debug-apk` (about 31.9 MB; available from the workflow run for 7 days).
- Import only is updated for large archives. The existing `.mcworld` export path has not been converted to ZIP64 streaming and may retain its previous size limitations.
- No Android phone runtime test or actual 2.7 GB world import has yet passed.

## Safety

World editing is applied to the selected destination world. Make your own backup before editing if you want a rollback copy; the editor does not create a separate edited world or automatically preserve an original copy.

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


## ## Structure copy, cross-world import, XYZ placement, and terrain blending

The editor now has source-level integrations for two structure workflows that both commit into the currently opened destination world.

### Copy and paste within the same world

1. Open the destination world and load a 3D area containing the structure.
2. Enable selection in the 3D view. Drag the selection box around the desired blocks, or adjust the Start and End X/Y/Z coordinates.
3. Tap **Copy selected area**. The selected blocks are written to the app's structure clipboard.
4. Tap **Paste copied area**. The clipboard data opens as a movable import preview; the original blocks remain in place until confirmation.
5. Adjust **Place at X**, **Y**, and **Z**. X and Z move the structure horizontally; Y raises or lowers it within the loaded destination model bounds.
6. Optionally enable **Blend surrounding terrain edges** and set the blend width (0–16 blocks; default 6).
7. Tap **Confirm import** to apply the structure and any requested terrain transition to the active destination world. Cancel discards the pending preview.

The copy and paste actions use the same structure clipboard and import/commit path. The same terrain-blending setting is passed to clipboard pastes as well as file/source-world imports. No separate edited world is created by this workflow.

### Import a selected area from another world

1. Open and load the destination world first.
2. Choose **Import from another world** and select a source `.mcworld`. The source session is opened read-only.
3. Load the source 3D area and select the city, village, buildings, or terrain area with the 3D selection controls.
4. Choose **Send selected area to destination**. The selected region is exported temporarily as a structure and handed to the already-open destination session.
5. In the destination preview, adjust X/Y/Z and optional terrain blending, then confirm or cancel.

The source session is not the destination. The selected source region is transferred as structure data; this is not a whole-world merge. The original source archive is not edited.

### What the placement and blending controls do

- The placement preview has perspective **3D** and orthographic top-down **2D** viewing modes.
- X/Y/Z controls reposition the preview within the loaded destination 3D model bounds.
- Terrain blending uses the copied/imported structure's terrain surface to form a gradual height transition around its footprint.
- Blending is bounded by the configured width (0–16 blocks). The implementation protects columns containing player-built blocks, entities, or block entities rather than treating the entire perimeter as disposable natural terrain.
- The blend operation is applied during confirmation; the current preview modes show the structure placement, not a fully simulated rendering of every final blended terrain block.
- This path transfers block/structure data. Do not assume biome data is copied or blended.

### Verification status and limits

The same-world clipboard, XYZ placement, source-world handoff, and terrain-blending source audits have passed. The Android ARM64 native engine compilation has also passed. The generated Android Gradle validation has encountered Maven Central HTTP 429 rate limiting while resolving build dependencies; it is being retried. No final APK has been built for these latest changes, and no Minecraft PE runtime test has been performed. The user will verify the completed app in Minecraft PE after the final APK is available.

These source-level checks do not replace the final on-device acceptance test: copy a structure, paste it at a different X/Y/Z position, try blending on and off, save the destination world, reopen it, and verify the result in Minecraft PE.

### Existing chunk-selection workflow

The Android map view includes a visible touch selection toolbar: enable **Select chunks**, drag across the map to highlight the desired chunk rectangle, then use the selected-chunk deletion command. **Clear** removes the current selection. Deletion removes selected chunk records; Minecraft PE is responsible for regenerating missing chunks when the world is reopened or the area is revisited.

## Offline large-build library

The Android build generates and bundles a curated offline pack of 1,008 substantial .mcstructure builds. Its categories are villages, cities, mansions, castles, modern mansions, modern cities, big houses, terrain, skyscrapers, underground cities, tree houses, medieval villages, and fortresses. The pack contains procedurally varied builds based on large architectural and terrain archetypes. It varies building layouts, facades, heights, materials, terrain profiles, and district arrangements; it does not fill the library with small decorations.

The generator enforces a 10 MiB maximum for the combined structure files. CI parses every generated version-2 compressed Bedrock NBT file, checks its block-index volume against its dimensions, checks the palette, validates all 1,008 entries and categories, rejects duplicate structure data, and includes the manifest in the final pack-size check. The app expands the compressed structure payload at its parser boundary before passing it to the pinned Bedrock structure parser, so the private offline library retains the compact files instead of expanding them to hundreds of megabytes. CI reports the generated pack size. APK packaging is intentionally deferred until the requested feature work is complete.

On first launch, bundled structures are copied into the app-private structure library. They are available offline for search, category filtering, preview, and placement into the currently open destination world through the existing XYZ placement and terrain-edge blending workflow. Bundled entries are protected from accidental deletion; user-imported structures can be removed from the private library.


## Selected-area entity deletion

In the 3D editor, highlight a block-volume selection and choose **Delete entities** to remove only entities whose world-space positions fall inside that selected area. This action preserves blocks and block entities. The separate **Delete blocks** action remains available. Entity deletion applies to the currently opened destination world and is written through the normal world-chunk commit path.
