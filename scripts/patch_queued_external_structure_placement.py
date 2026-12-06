#!/usr/bin/env python3
"""Queue incoming RealWorld2MCPE structures until the destination 3D world volume is ready."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"

def replace_once(path, old, new):
    target = UP / path
    source = target.read_text(encoding="utf-8")
    if new in source:
        return
    if old not in source:
        raise SystemExit(f"Patch context not found in {path}: {old!r}")
    target.write_text(source.replace(old, new, 1), encoding="utf-8")

# Store a pending Android content/file URL while the world workspace opens its 3D area.
replace_once("src/include/controller/appcontroller.h",
    "#include <QImage>\n",
    "#include <QImage>\n#include <QMetaObject>\n#include <QPointer>\n")
replace_once("src/include/controller/appcontroller.h",
    "    WorldFileCompletion world_file_completion_;\n",
    "    WorldFileCompletion world_file_completion_;\n"
    "    QPointer<WorldSession> pending_structure_world_;\n"
    "    QUrl pending_structure_url_;\n"
    "    QMetaObject::Connection pending_structure_connection_;\n")

cpp = UP / "src/controller/appcontroller.cpp"
source = cpp.read_text(encoding="utf-8")
start = source.find("bool AppController::importStructureIntoActiveWorld(const QUrl& url) {")
if start < 0:
    raise SystemExit("Active-world structure import method was not found.")
end = source.find("\n}\n", start)
if end < 0:
    raise SystemExit("Could not locate end of active-world structure import method.")
end += 3
old = source[start:end]
new = r"""bool AppController::importStructureIntoActiveWorld(const QUrl& url) {
    auto* world = qobject_cast<WorldSession*>(sessions_.activeSession());
    if (!world || !world->ready() || url.isEmpty()) {
        notifications_.warning(tr("Open the destination world before placing a structure."));
        return false;
    }
    auto* voxel = world->voxelView();
    if (!voxel->blockVolumeEditingEnabled()) {
        notifications_.warning(tr("This destination world does not support block placement."));
        return false;
    }

    // The previous implementation changed the route and immediately tested
    // hasVoxelModel(). The 3D page loads its area asynchronously, so this
    // check almost always failed on first entry and discarded the handoff.
    if (voxel->hasVoxelModel()) {
        if (!voxel->importStructure(url)) {
            notifications_.warning(tr("Could not start structure placement. Wait for current 3D operations to finish."));
            return false;
        }
        world->setWorkspaceRoute(QStringLiteral("voxel"));
        return true;
    }

    QObject::disconnect(pending_structure_connection_);
    pending_structure_world_ = world;
    pending_structure_url_ = url;
    pending_structure_connection_ = connect(voxel, &BlockVolumeController::voxelChanged, this,
        [this, guard = QPointer<WorldSession>(world), voxel] {
            if (!guard || pending_structure_world_ != guard) {
                QObject::disconnect(pending_structure_connection_);
                pending_structure_world_ = nullptr;
                pending_structure_url_.clear();
                return;
            }
            if (!voxel->hasVoxelModel() || voxel->busy()) return;
            const QUrl incoming = pending_structure_url_;
            QObject::disconnect(pending_structure_connection_);
            pending_structure_world_ = nullptr;
            pending_structure_url_.clear();
            if (!voxel->importStructure(incoming))
                notifications_.error(tr("Structure placement failed"), {}, tr("The destination 3D area is ready, but the structure preview could not start."));
            else
                notifications_.info(tr("Structure loaded. Position it, then confirm import into the destination world."));
        });
    world->setWorkspaceRoute(QStringLiteral("voxel"));
    return true;
}"""
source = source[:start] + new + source[end:]
cpp.write_text(source, encoding="utf-8")

# Restore a saved "voxel" route through openVoxelView(), which actually requests
# the current map viewport's ChunkArea. Merely resetting PageGroup to "voxel"
# does not load the backing BlockVolume.
qml_path = UP / "src/qml/WorldWorkspace.qml"
qml = qml_path.read_text(encoding="utf-8")
old = """        const route = session ? session.workspaceRoute : "root"
        childPages.reset(childPages.routeDefinition(route) ? route : "root")
        // onSectionChanged closes the panels only when leaving the map section."""
new = """        const route = session ? session.workspaceRoute : "root"
        if (route === "voxel") {
            childPages.reset("root")
            Qt.callLater(function() {
                if (workspace.session && workspace.session.workspaceRoute === "voxel")
                    workspace.openVoxelView()
            })
        } else {
            childPages.reset(childPages.routeDefinition(route) ? route : "root")
        }
        // onSectionChanged closes the panels only when leaving the map section."""
if new not in qml:
    if old not in qml:
        raise SystemExit("WorldWorkspace route restoration insertion point missing.")
    qml = qml.replace(old, new, 1)
qml_path.write_text(qml, encoding="utf-8")

# Route changes originate in AppController/WorldSession, not in the active-session
# property. Listen explicitly so an incoming share can navigate the existing
# destination workspace without closing or replacing that world session.
qml = qml_path.read_text(encoding="utf-8")
connection = """    Connections {
        target: workspace.session
        function onWorkspaceRouteChanged() { workspace.restoreSessionState() }
    }

"""
if "function onWorkspaceRouteChanged()" not in qml:
    marker = "    onSessionChanged: restoreSessionState()\n"
    if marker not in qml:
        raise SystemExit("WorldWorkspace session-change insertion point missing.")
    qml = qml.replace(marker, connection + marker, 1)
    qml_path.write_text(qml, encoding="utf-8")

print("Incoming .mcstructure handoff now waits for the destination 3D area to load before opening placement preview.")
