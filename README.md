# Minecraft Map Editor

An Android Minecraft Bedrock world editor adapted from the existing BedrockMap open-source project. The goal is to reuse its working editor and world-format engine rather than rebuild those systems independently.

## Target compatibility

- Initial target: Minecraft Bedrock 1.26.x.
- BedrockMap upstream states support from Bedrock 1.2 onward. This is an upstream compatibility claim, not yet our own verified 1.26.x test result.
- Android target: arm64-v8a, Android 9 or newer, matching the upstream Android target.
- Compatibility is determined by actual LevelDB/chunk formats and regression tests, not by changing a displayed version number.

**Current status: upstream source pinned; our adapted APK is not yet built or device-tested.**

## Reused editor code

The main editor source is pinned as a Git submodule:

- Project: https://github.com/bedrock-dev/BedrockMap
- Pinned revision: `bdd451016ffd68f31a4d7cf304b5ee53ff6ebb39`
- Backend revision: `bedrock-level` at `dc219869e3b515689c95c3174e675982f37e80c9` (the upstream recorded submodule SHA is no longer fetchable, so our checkout script pins a reachable revision)
- Upstream release inspected: 1.6.0, including an Android arm64-v8a APK.
- Existing features include world browsing, terrain maps, chunk inspection/editing, NBT editing, chunk copy/paste, structure tools and 3D voxel viewing.
- Android storage integration includes SAF and optional Shizuku/root-assisted access.

Initialize the complete source with:

```bash
git clone https://github.com/supermanjbn2013-sketch/Minecraft-Map-Editor.git
cd Minecraft-Map-Editor
bash scripts/checkout_upstream.sh
bash scripts/apply_branding.sh
```

The earlier Kotlin archive/metadata app remains only as a temporary foundation and is not the main editor implementation.

## Licensing

BedrockMap and its bedrock-level backend are licensed under AGPL-3.0. Any distributed modified version must comply with AGPL-3.0, retain required notices, and provide the corresponding source code. The upstream source and its submodules are retained rather than silently relicensed.

## Remaining adaptation and test work

1. Apply the reproducible Android package/display-name patch (`com.jabin.minecraftmapeditor`, `Minecraft Map Editor`) while retaining attribution and license notices.
2. Configure a reproducible GitHub Actions Android build for the upstream Qt 6/C++20 project.
3. Remove any requirement for a private upstream signing keystore from our debug/test build path.
4. Validate import/export and world-folder access on Android 15.
5. Test world opening, map rendering, chunk editing, NBT editing, structure tools, save/reopen and recovery on copied Bedrock 1.26.x worlds.
6. Keep write operations disabled for unsupported or unverified formats. Do not claim compatibility with a specific 1.26.x build until tested.

## Build status

The previous Kotlin foundation build passed, but that does not build the pinned BedrockMap application. The current GitHub Actions workflow validates the pinned upstream source and its submodule only. APK builds will be enabled after the upstream Android build is adapted and reproducible.

## Safety

Always test on a duplicate world. Do not use the original Minecraft world as a test fixture. Keep automatic backups and verify the edited copy opens in Minecraft before relying on it.

## Project requirements

No Emergent, no paid APIs, no subscriptions, and no account requirement. Keep the app offline-capable and use open-source dependencies only.
