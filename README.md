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

Downloads are streamed into app-private storage, checked for an optional SHA-256 digest and basic Bedrock archive layout, then indexed in the app's local library. **Open** passes the downloaded archive through the editor's normal world-import path; **Delete** removes only the app-library copy. It does not delete a Minecraft world already imported elsewhere. Catalog downloads require an internet connection; the local library remains available without one.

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


## Planned feature: Import City, Village, or Terrain with Natural Edge Blending (not implemented yet)

The requested feature is a **build/terrain importer**, not simply a whole-world overwrite. The user should be able to take a city, village, town, castle, or landscape from another Bedrock world and integrate the selected area into an existing destination world so the join does not look like a rectangular pasted cut-out.

Required user workflow:

1. Open the destination world and choose **Import from another world**.
2. Select a second `.mcworld` archive or accessible Bedrock world folder. Open it as a read-only source; never edit the source world.
3. Browse the source world and select only the desired rectangular or chunk-aligned region containing the city, village, structures, or terrain. Support selecting a large area; do not require importing the entire source world.
4. Preview the selected region over the destination map in 2D. Show its footprint, source/destination coordinates, dimension, terrain height, and collision/overlap information.
5. Open a 3D placement preview. Allow horizontal movement and vertical height offset, with numeric controls as well as touch gestures. Keep the preview transform synchronized between 2D and 3D.
6. Preserve the imported town/city itself: buildings, roads, interiors, decorations, and their block entities should remain intact unless the user explicitly chooses otherwise.
7. Blend the outer terrain boundary into the destination landscape. The goal is a natural-looking transition, not a visible rectangular wall or abrupt cut line. Provide adjustable blend width and a preview before applying. Blend terrain height and surface layers (for example grass, dirt, stone, sand, and snow) with biome-aware handling where possible. Do not destructively blend through protected structures or roads inside the selected build.
8. Require explicit confirmation and create a separate destination working copy/backup. The original destination and source worlds must remain unchanged.
9. Apply the merge to the working copy, refresh the 2D/3D views, save, reopen, and validate the result. Export the merged world as a new `.mcworld`.

Important blending behavior:

- The imported build area should be treated as a protected core; blending should happen in a configurable perimeter around it.
- Terrain transition should account for both source and destination elevations, not merely replace boundary chunks.
- A gradual height transition can use a distance-based blend from the imported terrain edge toward the destination terrain. The user should be able to preview the proposed transition and adjust its width/strength.
- Surface material and biome transitions should avoid obvious stripes and abrupt material changes. Biome blending must respect Bedrock's actual biome storage format.
- Existing destination structures outside the selected perimeter must be preserved. Block entities, entities, and structure data must not be silently discarded.
- If a safe blend cannot be produced for a particular edge, report that edge and allow placement without blending rather than corrupting world data.

Implementation findings and constraints:

- The pinned upstream editor already has a `.bchks` region import preview with 2D horizontal placement and drag-to-move. Its current `RegionImportController` stores target X/Z only.
- The current commit path relocates each raw chunk horizontally and writes it into the destination. It does not load a second complete world as a source, select arbitrary source-world areas, support vertical offset, or blend terrain edges.
- The existing 3D voxel view is a view of the destination area's blocks, not yet a transformed source-world placement preview.
- A vertical offset cannot safely be implemented by merely changing a chunk coordinate. It must reindex subchunks and correctly transform Y-dependent terrain metadata and block/entity data, with world-height bounds and format validation.
- Boundary blending must be a separate, testable operation around a protected build core. A simple chunk overwrite is not terrain blending and must never be presented as such.
- This feature is not included in the current APK. No source-world area selection, vertical placement, 3D import preview, or natural edge blending is claimed until implemented and tested on copied worlds.

Acceptance tests before release: source and destination remain unchanged; selected region bounds are exact; horizontal and vertical placement match between 2D and 3D previews; buildings and interiors in the protected core remain intact; destination structures outside the blend perimeter survive; seam blending is deterministic and adjustable; save/reopen succeeds; and Minecraft opens the exported merged copy.


### Current build-area transfer workflow

The current editor already supports a limited two-step transfer: open the source world, select its chunk area on the map, use the selection context menu to save it as a `.bchks` region, then open the destination world and place that saved region. The imported region can be moved horizontally in the 2D preview before confirmation. The source world is not modified by exporting its selected raw chunks.

A maintained QML patch now renames the controls to **Save selected build area (.bchks)** and **Place saved build area (.bchks)** so this existing workflow is easier to find. This is a usability improvement to the existing chunk-region transfer, not yet the requested direct second-world browser, transformed 3D source preview, vertical positioning, or natural terrain-edge blending. The .bchks workflow must not be described as a complete city importer or seamless merge.

The Android map view now includes a visible touch selection toolbar: enable Select chunks, drag across the map to highlight the desired chunk rectangle, then use the selected-chunk deletion command. Clear removes the current selection.
