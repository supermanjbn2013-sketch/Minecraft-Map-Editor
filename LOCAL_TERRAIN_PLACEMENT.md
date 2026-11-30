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
- Allow undo/revert through a disposable working copy and recovery system.

A simple rectangular paste with a dirt border is not acceptable as terrain blending.

### D. Safety and compatibility gates

- Work on a copy or recoverable snapshot, never the only copy of the user's world.
- Preflight every affected chunk and fail the whole placement before mutating if any required chunk cannot be read.
- Add deterministic tests for negative coordinates, chunk boundaries, height ranges, rotation, block entities, malformed source data, and blend-band protection.
- Test save, close, reopen, and Minecraft load on disposable worlds from the exact target Bedrock version.
- Do not claim Minecraft 1.26.x compatibility until real fixtures pass.

## Current delivery boundary

The existing local `.mcstructure` preview-and-place path is the first usable foundation. Direct source-`.mcworld` terrain extraction, city/village library, transform panel, and natural edge blending are not yet shipped. The online catalog remains pending.
