#!/usr/bin/env python3
"""Automatically commit successful structure placements after the voxel reload settles."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"

header = UP / "src/include/controller/worldsession.h"
s = header.read_text(encoding="utf-8")
anchor = "    void refreshDirty();\n    void onSaveFinished();"
replacement = "    void refreshDirty();\n    void saveAfterVoxelImportIfReady();\n    void onSaveFinished();"
if replacement not in s:
    if anchor not in s:
        raise SystemExit("WorldSession helper declaration anchor missing")
    s = s.replace(anchor, replacement, 1)
field = "    bool voxel_import_save_pending_{false};\n"
if field not in s:
    anchor = "    bool closing_{false};\n"
    if anchor not in s:
        raise SystemExit("WorldSession state field anchor missing")
    s = s.replace(anchor, field + anchor, 1)
header.write_text(s, encoding="utf-8")

cpp = UP / "src/controller/worldsession.cpp"
s = cpp.read_text(encoding="utf-8")
anchor = """    connect(&voxel_view_, &BlockVolumeController::operationChanged, this, refreshVoxelEditingState);
    connect(&voxel_view_, &BlockVolumeController::importPreviewChanged, this, refreshVoxelEditingState);
}"""
replacement = """    connect(&voxel_view_, &BlockVolumeController::operationChanged, this, refreshVoxelEditingState);
    connect(&voxel_view_, &BlockVolumeController::importPreviewChanged, this, refreshVoxelEditingState);
    // A confirmed structure paste mutates the world's in-memory LevelDB cache.
    // Wait until its follow-up voxel reload is complete, then commit that cache
    // automatically so the placed blocks survive closing and reopening MCPE.
    connect(&voxel_view_, &BlockVolumeController::importFinished, this, [this] {
        voxel_import_save_pending_ = true;
        saveAfterVoxelImportIfReady();
    });
    connect(&voxel_view_, &BlockVolumeController::operationChanged, this, [this] {
        saveAfterVoxelImportIfReady();
    });
    connect(&map_controller_, &MapController::operationChanged, this, [this] {
        saveAfterVoxelImportIfReady();
    });
    connect(&chunk_editor_, &ChunkEditorController::dirtyChanged, this, [this] {
        saveAfterVoxelImportIfReady();
    });
    connect(this, &WorkspaceSession::savingChanged, this, [this] {
        saveAfterVoxelImportIfReady();
    });
}"""
if replacement not in s:
    if anchor not in s:
        raise SystemExit("WorldSession voxel signal connection anchor missing")
    s = s.replace(anchor, replacement, 1)

method_anchor = "bool WorldSession::commit() {"
method = """void WorldSession::saveAfterVoxelImportIfReady() {
    if (!voxel_import_save_pending_ || closing_ || !ready() || saving() ||
        voxel_view_.busy() || voxel_view_.importPreviewActive() || map_controller_.operationRunning() ||
        chunk_editor_.dirty()) {
        return;
    }
    voxel_import_save_pending_ = false;
    // commit() reports asynchronous save failures through saveFailed().
    // If the session is no longer writable, do not retry against a closing world.
    (void)commit();
}

"""
if "void WorldSession::saveAfterVoxelImportIfReady()" not in s:
    if method_anchor not in s:
        raise SystemExit("WorldSession commit method insertion anchor missing")
    s = s.replace(method_anchor, method + method_anchor, 1)

cpp.write_text(s, encoding="utf-8")
print("Confirmed structure placement now schedules an automatic world database commit after the voxel reload completes.")
