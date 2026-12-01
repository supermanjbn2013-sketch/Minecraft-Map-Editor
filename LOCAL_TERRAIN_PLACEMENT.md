# Local terrain and village placement

Status date: 2026-11-30

This work is separate from the online catalog. Online browsing and online downloads remain paused until the core editor is stable. Local-file import and placement remain active development.

## Verified starting point in the pinned editor

The pinned BedrockMap source already contains a real local Bedrock structure workflow:

- The 3D voxel preview opens local `.mcstructure` files through Android-compatible document URL handling.
- The file is parsed as NBT and then as a Bedrock `mcstructure`; invalid dimensions and malformed data are rejected.
- A preview is loaded before the user confirms placement.
- The selection is expressed in three dimensions. The placement operator computes a full XYZ offset from the structure origin and writes block columns at the selected destination.
- Existing target chunks are preloaded and parsed before mutation. Changes are staged in temporary chunk objects, then submitted to the raw-chunk cache after the operation succeeds.
- The import UI provides cancel and confirm actions and a replace-non-air option.

These are source-level findings from the pinned revision, not proof of successful Android device use. The project CI must continue compiling this path.

## Current implementation and remaining work

Implemented in the repository patch and covered by CI:

1. Open a second .mcworld as a protected source session. The archive is streamed into an app-private extracted copy; source-session saving and map/3D mutations are disabled.
2. Select a bounded source region in the 3D voxel view and send it directly to the already-open destination session. The selected region is exported internally, loaded into the destination import preview, and the app switches back to the destination.
3. Position the imported region with numeric X/Y/Z fields or touch dragging. The imported dimensions remain fixed and the position is bounded by the loaded destination preview.
4. Toggle perspective 3D and orthographic top-down 2D placement preview modes.
5. Enable or disable conservative terrain-edge blending and set its radius from 0 to 16 blocks (default 6). The blend affects natural ground outside the imported footprint and protects non-natural top surfaces, actors, block entities, and secondary-layer surface decorations.
6. Apply the import to the currently opened destination world. No second edited destination world or automatic backup is created; the user's own backup remains their responsibility.
7. The local structure library screen and service are present. It remains empty for the user to populate; the online catalog remains paused.

Remaining refinements:

- The current blend is a height/material transition, not full biome blending. It deliberately skips rocky, watery, built, decorated, and otherwise unrecognized columns rather than risk changing player builds.
- The 2D mode is an orthographic top-down view of the loaded voxel area; a separate map-footprint overlay and a changed-block-count preview are not implemented yet.
- 90-degree rotation with block-state and block-entity orientation preservation is not implemented. Scale changes are not planned for the first version.
- CI verifies source contracts, Android ARM64 native compilation, and generated Gradle project configuration. It does not prove Minecraft PE runtime regeneration or the final appearance of terrain blending. The user will perform device/game verification after all requested features are complete and the final APK is built.

## Remaining implementation gates

- Add deterministic tests for negative coordinates, chunk boundaries, height ranges, block entities, malformed source data, and blend-band protection.
- Verify save, close, reopen, and Minecraft loading on the user's target Bedrock version after the final APK is built.
- Do not build or upload the APK until the requested feature set is complete.

## Current delivery boundary

The cross-world region import, direct destination handoff, numeric XYZ placement, top-down 2D/perspective 3D preview, and conservative natural terrain-edge blending are implemented in the Android source patch and have passed CI compilation. The online catalog remains pending by the user's instruction. Minecraft PE device verification is intentionally deferred until the complete feature set is ready.
## Additional architecture audit (2026-12-01)

The pinned engine's existing `.bchks` transfer is a chunk-transfer pipeline, not a source-world region extractor:

- `RegionImportController::loadFile` currently calls `DocumentIo::readAll`, then deserializes the complete payload into an `ExportedRegion`. This is not suitable for arbitrarily large source-world selections without a streaming redesign.
- `ExportedRegion` stores complete `bl::raw_chunk` records. It preserves chunk payloads, but does not crop a chunk to a selected block-level rectangle or Y interval.
- The destination map import controller consumes the serialized region and applies chunk-coordinate movement. It is useful as a destination-side foundation, but cannot by itself extract a city from a different world's LevelDB.
- `WorldSession::open` creates an ordinary `AsyncLevelLoader`; `AsyncLevelLoader::open` delegates to `ChunkStorage::open`. The current session path is designed around an editable destination and its save lifecycle. A second source session must not be opened writable against the same world path, and must not share the destination loader/cache.
- A proper source implementation therefore needs an explicit read-only storage contract in the storage layer, with independent loader/cache lifetime, source-world close/cancel handling, and no commit/write path. Only after that can a bounded selection be extracted and converted to a block-volume/structure payload.

### Refined implementation gate

1. Audit `ChunkStorage` and the underlying `bedrock_level` open/close API to establish whether true read-only open is supported. If it is not, implement it at the storage/backend boundary; do not simulate read-only by merely hiding Save in QML.
2. Add a source-world controller whose loader is explicitly read-only and independent from the destination `WorldSession`.
3. Add bounded block-level extraction (X/Y/Z) from source chunks, preserving block states, block entities and supported metadata. Do not transfer whole chunks when the user selected only part of a chunk.
4. Stream archive extraction and selected chunk reads; avoid `readAll` and giant `QByteArray` allocations for multi-gigabyte `.mcworld` inputs.
5. Feed the extracted block volume into the existing voxel preview/placement path, then add rotation and terrain blending as separate tested stages.

This is a source-architecture audit and design refinement only. It does not claim that source-world extraction or read-only loading has been implemented.
