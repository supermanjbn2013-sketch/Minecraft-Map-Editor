# Minecraft Map Editor

An independent Android project for editing Minecraft Bedrock worlds, inspired by the classic Blocktopograph workflow.

## Current status

**Foundation stage — not a complete map editor yet.**

- Android Kotlin + Jetpack Compose app shell
- Import a `.mcworld` archive into app-private storage
- Export the imported world as a `.mcworld` archive
- Safe archive extraction checks against ZIP path traversal
- GitHub Actions workflow to build a debug APK

## Planned editor stages

1. Read and validate Bedrock world metadata and LevelDB database.
2. Render a 2D chunk/map overview.
3. Add block palette and safe block replacement/fill operations.
4. Add 3D chunk preview and selection.
5. Add terrain tools and structure copy/paste.
6. Add backups, undo/redo, and regression tests before writing edited chunks.

## Build

Open this repository in Android Studio, or run:

```bash
gradle assembleDebug
```

The APK is generated at `app/build/outputs/apk/debug/app-debug.apk`.

GitHub Actions also builds the debug APK on every push to `main` and on manual workflow dispatch.

## Important

The current app only imports and exports world archives. It does **not** modify blocks or terrain yet. Keep a separate copy of important Minecraft worlds before testing future editing features.
