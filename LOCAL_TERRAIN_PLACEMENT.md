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

## What is not implemented yet

1. Importing a selected region directly from another `.mcworld` into the currently edited world. A `.mcworld` is a complete world archive; it must not be treated as a single structure. The source world's chunk database needs a read-only extraction/selection path that produces a bounded block volume or temporary `.mcstructure`.
2. A dedicated placement panel with numeric X/Y/Z offsets, rotation, scale policy and a clear 2D/3D preview workflow. The existing voxel selection is 3D, but it is not yet the complete city-placement control set requested.
3. Terrain edge blending. Current structure placement is a direct block-column replacement; it does not calculate a transition band around the imported footprint.
4. A persistent offline library for user-selected structures and extracted terrain regions.

## Planned implementation order

### A. Expand local source formats

- Keep direct `.mcstructure` import.
- Add an offline library that stores only files the user selects or extracts locally.
- Add read-only source-world opening for a second `.mcworld` without changing the destination session.
- Let the user select a bounded region and its Y range in the source world, then export that selection internally as a temporary structure payload.
- Stream large source-world reads; do not load a multi-gigabyte archive or region into one byte array.

### B. Placement controls

- Provide a 2D footprint/map preview and a 3D voxel preview.
- Expose integer X, Y and Z offsets and 90-degree rotations first. Preserve block-state and block-entity orientation when rotating; reject unsupported directional states rather than silently corrupting them.
- Keep source dimensions and destination bounds visible.
- Require explicit confirmation before applying any placement.

### C. Natural terrain blending

Blending must be optional and non-destructive to the imported buildings:

- Define a configurable perimeter band outside the imported footprint.
- Preserve the imported structure interior and its building blocks.
- Sample destination ground height and source terrain height along the perimeter.
- Interpolate the surface height through the band with a smooth falloff; do not flatten the entire source region.
- Replace only eligible natural surface/filler blocks in the transition band. Protect structures, ores, containers, block entities, fluids, and user-placed blocks by default.
- Blend surface materials by biome/height-compatible rules; do not invent biome or block-state data.
- Preview the affected boundary and estimated changed-block count before applying.
- Do not create a separate edited destination world or automatic backup. The user's own pre-import backup is their responsibility; edits are applied to the currently opened destination world.

A simple rectangular paste with a dirt border is not acceptable as terrain blending.

### D. Safety and compatibility gates

- Apply edits directly to the currently opened destination world. Do not create a second edited world or an automatic backup; the user keeps their own backup before importing.
- Preflight every affected chunk and fail the whole placement before mutating if any required chunk cannot be read.
- Add deterministic tests for negative coordinates, chunk boundaries, height ranges, rotation, block entities, malformed source data, and blend-band protection.
- Test save, close, reopen, and Minecraft load on disposable worlds from the exact target Bedrock version.
- Do not claim Minecraft 1.26.x compatibility until real fixtures pass.

## Current delivery boundary

The existing local `.mcstructure` preview-and-place path is the first usable foundation. Direct source-`.mcworld` terrain extraction, city/village library, transform panel, and natural edge blending are not yet shipped. The online catalog remains pending.


### Source-world import foundation (2026-12-01)

The first source-world workflow stage is now wired into the Android build patch:

- The destination 3D workspace has a **From world** action and the landing page has **Import source world**.
- The selected .mcworld is extracted with the existing streamed ZIP64 importer into app-internal storage.
- The resulting source session is labelled **Source:** and protected from saving. Map editing and 3D mutation actions are disabled; structure export remains available.
- The source session and destination session remain separate. The source archive is not edited, and the destination remains the user's currently opened world.
- The source 3D workspace has a **Send selected area to destination** action. It exports the selected volume to app cache, opens it in the destination session's existing import preview, and switches back to that destination.
- The destination preview has numeric X/Y/Z placement fields and touch-drag positioning. The imported volume keeps its dimensions; positions outside the loaded destination preview are rejected.
- The import preview has perspective 3D and orthographic top-down 2D modes. The 2D mode shows the selected destination area and imported volume from above.

Terrain-edge blending is implemented in the import operator and exposed in the destination import controls:

- Enabled by default with a 6-block radius; the checkbox can disable it and the radius can be set from 0 to 16 blocks.
- The operator stages the chunks surrounding the imported footprint and applies a smooth height transition from the source edge terrain toward the destination terrain.
- It only adjusts recognized natural ground surfaces. It skips columns whose top surface is not in the natural-material allowlist, and skips columns containing actors or block entities. It also refuses to remove non-natural blocks while lowering terrain.
- The blend affects the same opened destination world and is saved through the normal world commit path. No second destination world or automatic backup is created.

This is a conservative height/material blend, not a full biome blend or a guarantee that every rocky, watery, built, or decorated edge can be changed. Those columns are intentionally skipped to protect player builds. The user will verify the visual result in Minecraft PE after the requested features are complete and the final APK is built.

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
