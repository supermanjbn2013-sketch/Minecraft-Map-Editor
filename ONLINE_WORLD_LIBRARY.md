# Online World Library

Status: requested feature specification; not implemented in the current APK.

## User experience

The Online Worlds screen is a browsable catalog, similar in interaction to a Minecraft building-download app. Each catalog item is a complete downloadable Bedrock world (.mcworld), not merely a screenshot or a link that the user must manage manually.

1. Browse and search worlds with preview images, title, short description, category, approximate download size, Minecraft compatibility notes, creator/source attribution, and license/permission information.
2. Categories include cities, towns, villages, castles, mansions, modern builds, medieval builds, survival maps, adventure maps, and terrain.
3. Open a detail page and tap Download.
4. Download into app-managed storage. Show progress, pause/resume where supported, retry failures, and verify the completed file before adding it to the library.
5. Automatically register a successfully downloaded world in My World Library. The user must not need to locate or import the file manually.
6. The library persists across app restarts and shows thumbnail, title, size, date downloaded, and validation status.
7. Each library item supports Open in Editor, Export/Share .mcworld, and Delete from Library. Deleting a library copy must never delete the user's original Minecraft world.
8. Open in Editor opens the downloaded world as its own world/session. It must not silently overwrite or merge into the currently open world. Merging a selected area into another world remains a separate editor operation.

## Storage and download behavior

- Store downloads in the app's private files area under a dedicated world-library directory, not in cache and not in a temporary download folder.
- Maintain a persistent manifest (JSON or SQLite) with stable catalog ID, title, source URL, attribution/license, local relative path, byte size, SHA-256 when available, download timestamp, and validation result.
- Write to a temporary .part file and atomically rename only after the download completes and archive validation succeeds. Never show a partial or corrupt download as ready in the library.
- Use streaming I/O; do not load an entire multi-gigabyte world into RAM. Enforce available-storage checks and report insufficient space clearly.
- Verify HTTP status, expected content length when available, ZIP integrity, safe archive paths, and the required Bedrock world layout (level.dat and db files). A structurally valid archive is not proof of Minecraft-version compatibility; show compatibility as unknown until tested.
- Preserve downloaded files across app updates and restarts. Provide an explicit export action because app-private files are not directly visible in ordinary file browsers.
- Keep a catalog cache for browsing, but never treat cached catalog metadata as a downloaded world.
- Do not bundle copyrighted third-party worlds without permission. Catalog entries must use sources that permit redistribution/download or link to creator-authorized files, and show attribution/license terms.

## Safety and acceptance tests

- Interrupted downloads never appear as complete library entries; retry/resume does not duplicate files.
- A successful download appears in My World Library automatically and remains there after force-stop/relaunch and app update.
- Invalid ZIPs, path traversal, encrypted archives, missing world databases, and checksum mismatches are rejected and cleaned up.
- Large downloads stream to disk without whole-file memory allocation.
- Opening a library world does not modify the catalog file or the user's existing worlds.
- Exported .mcworld revalidates and can be opened by Minecraft on a supported test version.
- Delete removes only the selected app-library copy and its manifest entry.
- Test low-storage, network loss, HTTP errors, duplicate download, and Android process death.

## Integration note

The active Android launcher is the Qt/QML BedrockMap editor, not the older Kotlin prototype screen. The library UI and download manager must be integrated into the actual Qt-launched application or a deliberately connected Android service. Adding screens only to the unused Kotlin prototype does not implement this feature.
