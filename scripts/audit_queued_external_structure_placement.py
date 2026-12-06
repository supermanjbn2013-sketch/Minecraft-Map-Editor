#!/usr/bin/env python3
"""Audit queued external .mcstructure placement into an active world."""
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"

def require(path, parts):
    p = UP / path
    if not p.is_file():
        raise SystemExit(f"Missing {path}")
    s = p.read_text(encoding="utf-8")
    missing = [x for x in parts if x not in s]
    if missing:
        raise SystemExit(f"{path} missing queued placement contracts: {missing}")
    return s

def main():
    require("src/include/controller/appcontroller.h", (
        "QPointer<WorldSession> pending_structure_world_;",
        "QUrl pending_structure_url_;",
        "QMetaObject::Connection pending_structure_connection_;",
    ))
    cpp = require("src/controller/appcontroller.cpp", (
        "bool AppController::importStructureIntoActiveWorld(const QUrl& url)",
        "pending_structure_url_ = url;",
        "&BlockVolumeController::voxelChanged",
        "if (!voxel->hasVoxelModel() || voxel->busy()) return;",
        "voxel->importStructure(incoming)",
        "world->setWorkspaceRoute(QStringLiteral(\"voxel\"));",
    ))
    body = cpp.split("bool AppController::importStructureIntoActiveWorld", 1)[1].split(
        "void AppController::openFile", 1)[0]
    # The already-loaded fast path switches immediately. The queued path must
    # retain the URL before its final route switch, after the fast-path branch.
    if body.index("pending_structure_url_ = url;") > body.rindex("world->setWorkspaceRoute"):
        raise SystemExit("Structure URL must be retained before the queued workspace route switch.")
    require("src/qml/WorldWorkspace.qml", (
        'if (route === "voxel")',
        'workspace.openVoxelView()',
        'workspace.session.workspaceRoute === "voxel"',
        "function onWorkspaceRouteChanged() { workspace.restoreSessionState() }",
    ))
    print("Queued external structure placement and asynchronous 3D-area loading contracts passed.")
    print("Runtime placement and saved LevelDB contents still require device verification.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
