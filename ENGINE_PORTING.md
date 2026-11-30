# Blocktopograph engine adaptation

## Objective

Reduce implementation work by following the Blocktopograph architecture and reusing compatible open-source Bedrock world-format code. Keep the Android application native and focused on the editor workflow. The target is Minecraft Bedrock 1.26.x; compatibility must be proven from world data, not inferred from the game version label.

## Upstream assessment

- `Blocktopograph/Blocktopograph` is Apache-2.0 according to its GitHub repository metadata. Its current `dev` tree contains a README, licenses and a technology proposal; it is not a complete Android editor implementation that can be dropped into this project.
- The technology proposal recommends a shared Rust core with a native Android UI and identifies `bleveldb` as the Bedrock LevelDB layer.
- `Blocktopograph/bleveldb` exposes a Rust API for opening a Bedrock LevelDB database and reading/writing key-value records. It depends on `bleveldb-sys`, so the native build and exact database implementation must be checked before Android integration.
- There is a license metadata discrepancy to resolve before copying or linking code: the GitHub repository metadata reports GPL-3.0, while the checked `Cargo.toml` declares `AGPL-3.0-only`. The `bleveldb-sys` dependency and its native sources need a separate license review. Do not bundle this crate until the exact applicable license chain is documented.

## Integration sequence

1. Confirm the source revision, license texts and transitive dependency licenses.
2. Build the database layer for Android ARM64 with the Android NDK. Do not add it to the app until a reproducible native build succeeds.
3. Open copied Bedrock world databases read-only first. Enumerate keys and verify expected world records without changing the source world.
4. Implement version-aware chunk and subchunk record decoding. Bedrock 1.26.x is the initial target; unknown versions or palette encodings must fail closed rather than be guessed.
5. Add a 2D chunk map renderer and block inspection using decoded block states.
6. Add edits through a transaction/backup layer only after decode/encode round-trip tests pass.
7. Test save, close, reopen, Minecraft load, and recovery on disposable copies of real 1.26.x worlds before enabling export of modified worlds.

## Compatibility test matrix

Each fixture must record the exact Minecraft version/build, Android ABI, database key samples, chunk version, subchunk format, palette encoding and expected decoded blocks. Keep fixtures free of personal world data.

Required tests:
- Database open and close without mutation.
- Iterate records and read selected keys.
- Decode known chunk and subchunk records.
- Decode palette entries and block states.
- Encode/decode round trip with byte-level or semantic equality as appropriate.
- Reject truncated, malformed and unknown-format records safely.
- Write to a copied world, reopen it, and verify Minecraft can load it.
- Restore from backup after an intentionally interrupted write test.

## Current state

The Android project currently imports/exports `.mcworld` archives and reads `level.dat` metadata. It does not yet open LevelDB, decode chunks, render maps or edit blocks. The current APK build passing only verifies the Android foundation compiles; it does not establish Bedrock 1.26.x editor compatibility.

## Android native-build assessment (source review)

The candidate database crate is not ready to add directly to the Android Gradle build:

- The wrapper crate declares AGPL-3.0-only in its Cargo manifest. The sys crate also declares AGPL-3.0-only. Treat the code as AGPL-3.0-only unless maintainers clarify otherwise; do not bundle it until the distribution/licensing choice is confirmed.
- The sys crate uses a Git submodule pointing to Mojang's LevelDB fork. The build must pin and fetch the exact submodule commit reproducibly.
- Its current build.rs has platform branches for Windows, Linux and macOS, but no Android branch. For Android it would compile sources without setting the POSIX platform define or emitting the required native link directives. Android NDK cross-compilation is therefore not established and likely needs a maintained build-script patch.
- The published lockfile names the dependency bleveldb-sys, while the inspected sys repository Cargo manifest names its package bedrock-leveldb-sys. Confirm the exact published source revision and package alias before wiring the dependency; do not assume the Git repository and published package are identical.
- The wrapper exposes LevelDB key/value operations only. It does not itself decode Bedrock chunk keys, subchunk records, palettes or block states, and its presence does not establish Minecraft 1.26.x compatibility.

### Current integration decision

Do not add the crate to Gradle or enable world writes yet. First resolve the license/distribution decision, pin the exact native source/submodule revision, patch and test Android NDK builds for ARM64, then prove read-only database opening against copied 1.26.x worlds. If these gates fail, choose another compatible Bedrock LevelDB implementation rather than shipping an unreliable native layer.


## Updated primary codebase decision: BedrockMap

After comparing available projects, the most direct reuse path is the full [bedrock-dev/BedrockMap](https://github.com/bedrock-dev/BedrockMap) application rather than integrating only the small bleveldb wrapper. The upstream project already contains a Qt 6/C++20 editor, Android-specific storage integration, and an ARM64 Android build path. Its README lists map browsing, chunk editing, NBT editing, chunk copy/paste, mcstructure tools and 3D voxel viewing. Its stated compatibility is Bedrock 1.2 onward.

- Upstream latest release inspected: 1.6.0, published 2026-11-27.
- Android release asset exists for arm64-v8a.
- Minimum Android version stated by upstream: Android 9.
- Upstream license: AGPL-3.0. Our distributed modified version must comply and include complete corresponding source and license notices.
- Upstream app has Android-specific SAF/Shizuku storage integration. Keep those existing mechanisms rather than recreating them.

The earlier bleveldb-only plan is no longer the primary route. It remains a fallback reference only; its AGPL crate and Android build-script gaps make it less useful than adopting the complete editor.

### Adaptation steps

1. Pin the BedrockMap upstream revision and preserve its license/notices.
2. Bring its source and bedrock-level submodule into this repository as the application base.
3. Adapt package/application branding to Minecraft Map Editor without removing upstream attribution.
4. Build an unsigned/debug ARM64 APK in GitHub Actions using the upstream Android Qt build requirements; do not depend on a private developer keystore.
5. Test import, map display, block/chunk editing, export and reopening on copied MCPE 1.26.x worlds.
6. Keep compatibility claims limited to exact 1.26.x builds that pass these tests.

The existing Kotlin archive/metadata foundation is superseded by this adoption plan; do not continue expanding it as a separate editor engine.


## Pinned backend format audit (2026-11-30)

The pinned backend source at `dc219869e3b515689c95c3174e675982f37e80c9` was inspected after the Android ARM64 native build passed:

- `SubChunkVersion` explicitly recognizes on-disk versions 1, 8 and 9. Its source comments associate v8 with Bedrock 1.2–1.17 and v9 with 1.18 onward.
- Unknown subchunk version bytes are rejected by the parser rather than silently decoded. Truncated headers, missing layer data, invalid palette counts and incomplete palette data also fail parsing.
- The code includes chunk-format marker handling, multi-layer palettes and the 1.18+ Y-index field.
- The backend repository README still describes the library as an early demo with possible bugs and says it is only on MinGW64 (POSIX). Our pinned Qt application does compile for Android ARM64 using its supplied Android LevelDB library, but this build result does not remove the backend's documented maturity warning.
- The upstream BedrockMap README claims all Bedrock versions from 1.2 onward, but the inspected source/tests do not establish that this exact backend revision has passed real Minecraft 1.26.x world fixtures.

**Decision:** keep editing and export untrusted until a disposable 1.26.x fixture passes read-only open, chunk/subchunk decode, palette checks, save/reopen and Minecraft re-open tests. The v9 marker alone is not proof of complete 1.26.x compatibility.

## Save-path safety audit (2026-11-30)

A static review of the pinned BedrockMap revision `bdd451016ffd68f31a4d7cf304b5ee53ff6ebb39` found an important save-path limitation in `src/loader/chunkstorage.cpp`:

- Pending chunk edits and global LevelDB key changes are assembled into a LevelDB `WriteBatch` and committed with one database `Write`.
- If a `level.dat` update is also requested, its NBT is serialized first, but the file is written only after the LevelDB batch succeeds.
- If the later `level.dat` file write fails, the function reports failure and retains dirty in-memory state, but the LevelDB batch has already been committed. The database and `level.dat` therefore do not form one atomic transaction.
- This behavior is explicitly logged by the upstream code; a reported save failure can mean some database changes have already reached disk.

**Required safety work before general editing is enabled:** make edits against a disposable copy or a recoverable snapshot; add a save journal or coordinated staging/recovery strategy for LevelDB plus `level.dat`; test failures between the database and file writes; verify recovery after process termination; and only then allow export of the modified world. A successful LevelDB batch alone is not proof that the complete world save succeeded.

This is a static source finding, not a reproduced runtime failure. No user world has been modified or uploaded to the repository.

## Interrupted-save recovery design investigation (2026-11-30)

The pinned backend's bundled LevelDB is version 1.23. Its `WriteBatch` public API exposes `Put`, `Delete`, `Append` and `Iterate(Handler*)`; it does not expose a public serialized `Contents()` / `SetContents()` pair. A recovery journal therefore cannot safely assume it can persist and reload LevelDB's private internal batch byte representation.

A viable journal must use an application-owned, versioned record format:

1. Before touching either store, enumerate the complete prepared LevelDB batch through `WriteBatch::Iterate` and encode each operation as a typed PUT or DELETE record with explicit key/value lengths. Include the complete serialized replacement `level.dat` bytes.
2. Add a format version, operation count, total-size limits and an integrity checksum. Reject unknown versions, truncated records, duplicate/invalid fields and unreasonable lengths; never partially replay a malformed journal.
3. Persist the complete journal through a storage API that provides documented durability for the selected storage provider. Do not assume a successful SAF stream close is equivalent to an fsync or atomic rename.
4. Replay all journaled LevelDB operations as one batch using synchronous write options where supported. PUT and DELETE replay must be idempotent.
5. Replace `level.dat` using a provider-supported safe replacement protocol. Keep the journal until both the database batch and the file replacement have been confirmed.
6. On every world open, detect a pending journal before exposing the world for viewing or editing. Validate it, replay the batch, complete the `level.dat` replacement, then remove the journal. If recovery cannot finish, keep the world read-only and show a clear error; never silently discard the journal.
7. Keep a recoverable pre-edit copy/snapshot until recovery and save/reopen checks have passed. A journal is not a substitute for a backup.

### Required failure-injection tests

- Terminate after journal persistence but before LevelDB write.
- Terminate during/after LevelDB write but before `level.dat` replacement.
- Simulate `level.dat` replacement failure and retry recovery.
- Terminate after replacement but before journal deletion.
- Corrupt/truncate the journal and verify fail-closed read-only behavior.
- Run recovery twice and verify identical database and `level.dat` results.
- Repeat with normal filesystem access and Android SAF document-provider access; verify the provider's actual durability and replacement behavior.

**Implementation status:** design only. No journal, automatic recovery, backup or failure-injection implementation has been added. The current upstream save code remains unchanged. This work must be implemented in a maintained patch/fork and tested against disposable real-world fixtures before enabling unrestricted editing.

## Android SAF write-path constraint (2026-11-30)

A further source review of the pinned Android VFS found that `SafTreeVfsBackend::writeStream()` explicitly returns an error stating that SAF directories are read-only. Its `copyDirectory()` implementation supports copying a selected SAF tree to a local destination, while `resolveNativeDirectory()` only yields a native path when the provider can be resolved to a real filesystem directory.

This affects the recovery plan: a journal cannot simply be written beside a SAF-backed world through the current document VFS. Before implementing automatic recovery, the application must establish which storage mode is active:

- **Resolved local directory:** use a journal and backup on the same native filesystem, with tested flush and replacement semantics.
- **Unresolved SAF provider:** keep the provider source untouched, work on an app-private local copy, and export the completed copy through a separately verified SAF destination flow. Do not claim that a local temporary journal protects the original SAF tree.
- **Unsupported or ambiguous provider behavior:** refuse in-place editing and preserve the source as read-only.

The pinned SAF backend does not currently provide a general write-stream or atomic replacement API for arbitrary document providers. Therefore SAF persistence, backup durability and export replacement need explicit implementation and device tests; the save journal design is not yet safe to apply to every Android storage provider.

## World-open and recovery integration points (2026-11-30)

The pinned editor source review identified the concrete lifecycle for a future recovery implementation:

- `SessionController::openWorld()` canonicalizes the supplied path and constructs `WorldSession`.
- `WorldSession::open()` starts a worker and calls `AsyncLevelLoader::open()`.
- `AsyncLevelLoader::open()` delegates to `ChunkStorage::open()`, which opens the Bedrock LevelDB.
- `WorldSession::commit()` collects pending global database changes and the optional `level.dat` snapshot, then invokes `AsyncLevelLoader::commitEdits()`.
- `ChunkStorage::commit()` is the point where the LevelDB batch is written and the separate `level.dat` write follows.

This means a pre-open recovery check must run before `AsyncLevelLoader::open()` is allowed to expose the world. The save journal must be created from the exact pending operations before `ChunkStorage::commit()` writes anything. Recovery must run on a closed database before LevelDB is opened; it must not copy or replace database files while the database has open handles.

The session path is a canonical local path. The world-open path does not itself create a backup or app-private working copy. Android SAF tree access is handled elsewhere by the VFS and is not a transparent writable LevelDB directory. Therefore the next implementation must explicitly establish a local working-copy policy and map it to the selected source/destination before allowing edits. No recovery hook or copy-on-open behavior has been implemented in the pinned upstream code.


## SAF copy helper review (2026-11-30; caller-level correction below)

The isolated `SafTreeIo.copyTree()` helper has no standalone rollback, destination-emptiness guarantee or content checksum verification. The following observations describe that helper in isolation, not the normal import flow. The caller-level cleanup correction below supersedes the earlier concern that the normal import path publishes or leaves partial staging behind.

A deeper review of the pinned `SafTreeIo.copyTree()` implementation found that the helper alone is not a fully verified working-copy primitive:

- It creates the destination directory and copies files directly into it while recursively traversing the provider tree.
- If a later document cannot be read, a provider query fails, or the process is interrupted, the method returns an error but does not remove the files and directories already copied.
- It accepts an already-existing destination directory through `mkdirs()` semantics and then merges into it, rejecting encountered filename collisions but not proving that the destination started empty.
- It checks path names and limits nesting depth, but it does not compute per-file checksums or verify that the copied file set and contents match the source.
- No source snapshot/lock is taken. A world changing during the copy could produce an inconsistent copy.

**Decision:** do not use the current `copyTree()` directly as the editor's working-copy preparation step. Before integration, implement a dedicated copy-to-new-staging-directory flow that refuses pre-existing destinations, cleans up only its own staging directory on every failure, records a complete manifest (relative paths, entry types and sizes, with content hashes), verifies the staged copy, and only then marks it ready to open. The source must remain read-only throughout. The app must detect incomplete staging after process death and discard or resume it safely; it must never expose an unverified staging directory as a valid world.

A manifest and checksums can detect incomplete or altered copies, but they cannot guarantee a consistent snapshot if Minecraft is actively writing the source LevelDB. The workflow must require Minecraft to be closed and must still fail closed if the source changes during copying. SAF provider behavior and persistence must be tested on Android 15 before relying on it.

This is a static source review. No working-copy manager, cleanup, manifest, checksum verification, source-change detection or Android runtime test has been implemented.

## Correction: SAF import staging behavior (2026-11-30)

A follow-up trace through the actual caller (`LevelOperator::copyToInternal()`) corrects the earlier isolated review of `SafTreeIo.copyTree()`:

- `copyToInternal()` creates a unique `.import-<UUID>` staging directory before calling `DocumentIo::copyDirectory()`.
- A scope guard recursively removes that staging directory on every return path unless publication succeeds.
- The destination is then checked with `isCompleteWorld()` before it is renamed to the final internal-world path.
- Therefore, for the normal SAF import path, a failed copy is already cleaned up by the caller. The earlier statement that the normal caller leaves partial staging behind was incorrect; the Java helper itself has no standalone rollback, but it is not called as a published destination.

The remaining verified gap is that the SAF branch relies on this minimum `level.dat`/`db` validation and does not independently verify every copied file's bytes against a post-copy manifest/checksum. The helper checks names and recursion depth, but it does not perform an independent read-back digest or detect all possible source changes during the copy. The local-filesystem copy branch has per-file size and modification-time checks; the SAF helper currently does not.

The next hardening step is to add per-file copy verification to the SAF helper and tests for interruption/provider errors, while retaining the existing caller-owned staging cleanup. This is still static source analysis; Android 15 provider behavior has not been runtime-tested.

## Partial explored-map display investigation (2026-11-30)

The user reports that only part of the already-explored map appears in the Android app. The pinned BedrockMap source was traced to distinguish a camera/viewport issue from missing chunk data:

- `MapController::centerOnInitialMapPosition()` initially centers on the origin by default (the configurable alternatives are world spawn or local player). It does not fit the explored chunk bounds.
- `MapViewState::DEFAULT_SCALE` is 64 pixels per chunk, so a phone viewport initially shows only a small number of chunks around that center.
- The renderer has an overview mode, but it is a zoom/LOD mode; it does not automatically move the camera to encompass every explored chunk.
- `ChunkCoordsIndex` maintains per-dimension explored-chunk bounds and can produce overview images for a requested chunk rectangle. The existing camera initialization does not use those bounds to fit the full explored area.

This makes an initial camera/zoom explanation plausible, but it does not prove that the user's unseen chunks are indexed or rendered correctly. The map must be tested against the user's world or a disposable equivalent before calling this a confirmed root cause.

**Next implementation:** add an explicit “Fit explored map” camera action that uses the current dimension's indexed chunk bounds, viewport dimensions and a safe padding factor. It must wait until coordinate preloading is complete, handle an empty dimension, clamp the resulting zoom to the overview renderer's supported minimum, and avoid changing world data. Consider invoking it automatically on first open only if it does not override a saved/user camera position. Add unit tests for single-chunk, wide/tall, negative-coordinate and empty-world bounds, then verify overview coverage on Android. No source change to the upstream renderer has been made yet; this is a documented finding and implementation plan, not a completed fix.
