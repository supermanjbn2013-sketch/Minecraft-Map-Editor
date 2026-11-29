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
