#!/usr/bin/env python3
"""Route Android-opened .mcstructure files into the active destination world."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"
path = UP / "src/controller/appcontroller.cpp"
source = path.read_text(encoding="utf-8")

old = """void AppController::openMcstructureFile(const QUrl& url) {
    if (!checkWorldFileOperationIdle()) return;
    if (sessions_.openMcstructureFile(url)) setWorkspaceOpen(true);
}"""
new = """void AppController::openMcstructureFile(const QUrl& url) {
    if (!checkWorldFileOperationIdle()) return;

    // RealWorld2MCPE shares its generated .mcstructure through Android's
    // ACTION_VIEW content URI. When a destination world is already active,
    // treat that incoming file as a placement operation instead of opening
    // it in a separate structure-only session.
    if (auto* world = qobject_cast<WorldSession*>(sessions_.activeSession())) {
        if (world->ready()) {
            if (importStructureIntoActiveWorld(url)) {
                notifications_.info(tr("Structure received. Adjust its XYZ placement, then confirm import into this world."));
            }
            return;
        }
    }

    // With no destination world open, retain the normal standalone preview.
    if (sessions_.openMcstructureFile(url)) setWorkspaceOpen(true);
}"""
if new not in source:
    if old not in source:
        raise SystemExit("Could not locate the existing openMcstructureFile handler.")
    source = source.replace(old, new, 1)
    path.write_text(source, encoding="utf-8")
print("Incoming .mcstructure files now enter the active destination world's placement preview.")
