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
7. The local structure library screen and service are present. The Android build bundles 1,008 substantial offline structures across the requested categories and seeds them into the app-private library on first launch. The user-managed local import manifest remains empty for user-added structures. The online world catalog is integrated and intentionally empty until the user populates it.

Remaining refinements:

- The current blend is a height/material transition, not full biome blending. It deliberately skips rocky, watery, built, decorated, and otherwise unrecognized columns rather than risk changing player builds. Before raising a column, it checks the entire fill path and skips it if any non-natural block would be overwritten; lowering likewise refuses to remove non-natural blocks.
- The 2D mode is an orthographic top-down view of the loaded voxel area; a separate map-footprint overlay and a changed-block-count preview are not implemented yet.
- 90-degree rotation with block-state and block-entity orientation preservation is not implemented. Scale changes are not planned for the first version.
- CI verifies source contracts, Android ARM64 native compilation, and generated Gradle project configuration. It does not prove Minecraft PE runtime regeneration or the final appearance of terrain blending. The user will perform device/game verification after all requested features are complete and the final APK is built.

## Remaining implementation gates

- Deterministic geometry tests now cover negative coordinates, chunk boundaries, smooth blend weights, disabled blending, vertical shift limits, and world-height bounds. Source audits cover block entities, actors, secondary-layer decorations, malformed source-selection handoff conditions, and protected build materials. Native LevelDB/world fixtures and malformed-NBT integration tests remain outstanding.
- Verify save, close, reopen, and Minecraft loading on the user's target Bedrock version after the final APK is built.
- Do not build or upload the APK until the requested feature set is complete.

## Current delivery boundary

The cross-world region import, direct destination handoff, numeric XYZ placement, top-down 2D/perspective 3D preview, and conservative natural terrain-edge blending are implemented in the Android source patch and have passed CI compilation. The online catalog is integrated with an intentionally empty user-managed catalog manifest. Minecraft PE device verification is intentionally deferred until the complete feature set is ready.
## Additional architecture audit (2026-12-01)

The existing `.bchks` transfer is still a chunk-transfer pipeline, not the source-region workflow. The implemented source workflow uses a different path:

- The selected `.mcworld` archive is streamed into an app-private extracted world copy. The original archive is not opened as the destination and is not modified.
- The source copy is opened in its own `WorldSession`, separate from the destination session. `WorldSession::setReadOnlySource` blocks map editing, disables 3D mutations and hides/disables Save; `WorldSession::commit` rejects commits for that session.
- The selected block volume is exported from the source session through the existing voxel structure exporter, transferred internally to the destination session, and loaded in the destination import preview.
- The destination session retains its original world path and save lifecycle. The placement operator commits edited chunks through that destination loader; no second edited destination world or automatic destination backup is created.

Important limitation: the source copy still uses the ordinary LevelDB open implementation internally. The original `.mcworld` archive is protected because the app extracts a separate copy and the source session blocks commits, but this is not a backend-level read-only LevelDB handle. Global NBT documents and chunk-editor NBT documents are also marked read-only, and hardcoded-spawn-area edits and chunk-cache saves are blocked. The backend still opens the app-private extracted copy with the ordinary LevelDB API, but the source session has no commit path; the original .mcworld archive remains untouched.

The source-region workflow is now implemented and CI-audited. Remaining verification work is deterministic testing of block-volume extraction and blending, plus the user's final Minecraft PE save/reopen/gameplay check after all requested features are ready.
