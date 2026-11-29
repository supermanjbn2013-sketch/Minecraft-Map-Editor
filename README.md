# Minecraft Map Editor

An independent Android editor for Minecraft Bedrock worlds, inspired by the classic Blocktopograph workflow.

## Target compatibility

- Minecraft Bedrock 1.26.0 and later 1.26.x releases.
- Future Bedrock releases are targets, not guaranteed compatibility until validated against real sample worlds.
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
