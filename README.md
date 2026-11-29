# Minecraft Map Editor

An Android Minecraft Bedrock world editor based on the existing BedrockMap open-source editor, adapted and branded as Minecraft Map Editor. This replaces the incomplete from-scratch editor foundation with a working upstream editor architecture.

## Target compatibility

- Minecraft Bedrock 1.26.0 and later 1.26.x releases.
- The initial compatibility target is Bedrock 1.26.x. Future releases are not assumed compatible until their database and chunk formats pass regression tests.
- Compatibility is determined by the actual LevelDB/chunk format, not by changing a displayed version number.
- Android 8.0+ is the current minimum project target.

**Compatibility status: not yet verified.** The current APK is a foundation build only. It does not yet parse Bedrock LevelDB chunks or edit blocks.

## Current implementation

- Android Kotlin + Jetpack Compose application shell.
- Import and validate `.mcworld` archives into persistent app-private storage.
- Restore the most recently imported workspace after the app restarts.
- Stream `.mcworld` exports directly to the selected document; no whole-world RAM buffer.
- Read-only parsing of the Bedrock `level.dat` header and little-endian NBT metadata, with size, length, tag-count and nesting limits.
- ZIP path traversal protection and archive entry/size limits during extraction.
- GitHub Actions debug APK build.

## Main upstream implementation

The primary implementation base is now [BedrockMap](https://github.com/bedrock-dev/BedrockMap), not a newly written editor engine. Its upstream project already provides an Android arm64 app, world browsing, terrain maps, chunk editing, NBT editing, chunk copy/paste, structure tools and 3D voxel viewing. Its README states Bedrock compatibility from 1.2 onward. We will adapt and validate it for the target 1.26.x builds rather than reimplement those features.

BedrockMap is licensed AGPL-3.0. Any distributed modified build must comply with that license, including providing the corresponding source. The upstream release/build configuration and branding will be adapted without removing required notices.

## Engine reuse and adaptation

The implementation will follow the architecture described by [Blocktopograph](https://github.com/Blocktopograph/Blocktopograph), with a shared world-format engine and a native Android interface. The current upstream repository is an architecture/technology proposal rather than a complete Android editor that can simply be copied. Its Bedrock database component, [bleveldb](https://github.com/Blocktopograph/bleveldb), is a candidate for evaluation, not yet an integrated dependency. Its crate metadata identifies AGPL-3.0-only while GitHub repository metadata reports GPL-3.0; the exact license and all transitive native dependencies must be reconciled before bundling it. Android NDK compatibility and Bedrock 1.26.x compatibility must also be demonstrated with real world files.

The intended adaptation path is:

1. Reuse a compatible Bedrock LevelDB implementation instead of writing a new database engine.
2. Add a version-aware chunk/subchunk decoder for the formats present in Bedrock 1.26.x.
3. Reuse the existing editor workflow for map display and block selection, adapting its data layer to current Bedrock palettes and block states.
4. Keep world writes disabled until read, edit, save, reopen and recovery tests pass on copied 1.26.x worlds.

See [ENGINE_PORTING.md](ENGINE_PORTING.md) for the compatibility and integration gates.

## Feature completion requirements

Do not label this application feature-complete or publish it as a working world editor until the following are implemented and tested:

1. Bedrock LevelDB open/read/write, with version-aware validation (basic read-only `level.dat` metadata inspection is implemented).
2. 2D top-down chunk/map viewer with coordinates and player markers.
3. Block palette, block inspection, placement, removal, replacement and fill.
4. NBT tree editor for supported world, player and entity records.
5. 3D chunk/world preview with pan, zoom, rotate and selection.
6. Biome, terrain, height and water editing where the Bedrock format permits.
7. Structure selection, copy, cut, paste and duplicate.
8. World settings and player inventory/position/game-mode editing where supported.
9. Import/export and direct folder access through Android's supported document access mechanisms; Shizuku may be required for restricted Minecraft app folders on newer Android versions.
10. Automatic backups, undo/redo, crash-safe writes and corruption checks.
11. Regression tests using real worlds from Bedrock 1.26.0 and later 1.26.x versions.
12. APK installation and on-device testing on Android before release.

## Build

Open the repository in Android Studio or run:

```bash
gradle assembleDebug
```

The debug APK is generated at `app/build/outputs/apk/debug/app-debug.apk`. GitHub Actions also builds it on pushes to `main` and manual workflow dispatch.

## Safety

Always keep a separate copy of important worlds. Until the Bedrock database editor and recovery tests are complete, this app must not be used to modify original worlds.

## Open-source policy

Use free/open-source dependencies only. Keep third-party notices and comply with each dependency's license. No Emergent, paid APIs, subscriptions or account requirement.
