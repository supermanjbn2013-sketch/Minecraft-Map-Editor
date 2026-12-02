#!/usr/bin/env python3
"""Audit automatic persistence of confirmed structure placements."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"

def require(path: str, fragments: tuple[str, ...]) -> str:
    source = (UP / path).read_text(encoding="utf-8")
    missing = [fragment for fragment in fragments if fragment not in source]
    if missing:
        raise SystemExit(f"{path} is missing placement autosave contracts: {missing}")
    return source

def main() -> None:
    header = require("src/include/controller/worldsession.h", (
        "void saveAfterVoxelImportIfReady();",
        "bool voxel_import_save_pending_{false};",
    ))
    cpp = require("src/controller/worldsession.cpp", (
        "&BlockVolumeController::importFinished",
        "voxel_import_save_pending_ = true;",
        "&BlockVolumeController::operationChanged",
        "&MapController::operationChanged",
        "&ChunkEditorController::dirtyChanged",
        "saveAfterVoxelImportIfReady();",
        "void WorldSession::saveAfterVoxelImportIfReady()",
        "!ready() || saving()",
        "voxel_view_.busy() || voxel_view_.importPreviewActive() || map_controller_.operationRunning()",
        "chunk_editor_.dirty()",
        "(void)commit();",
        "QtConcurrent::run([loader, global_modifies, level_dat] { return loader->commitEdits(global_modifies, level_dat); })",
    ))
    if cpp.index("&BlockVolumeController::importFinished") > cpp.index("void WorldSession::saveAfterVoxelImportIfReady()"):
        raise SystemExit("Autosave helper is not connected to successful structure placement.")
    print("Confirmed structure placement -> wait for voxel reload -> WorldSession commit autosave audit passed.")
    print("LIMIT: source audit only; final Minecraft PE runtime verification remains necessary.")

if __name__ == "__main__":
    main()
