#!/usr/bin/env python3
"""Wire Delete entities into the 2D highlighted-chunk selection menu."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
UP=ROOT/"upstream"/"BedrockMap"

def edit(path, old, new, label):
    p=UP/path
    s=p.read_text(encoding="utf-8")
    if new in s: return
    if old not in s: raise SystemExit(f"{label}: anchor missing in {path}")
    p.write_text(s.replace(old,new,1),encoding="utf-8")

# Operate on the exact selected chunk region. Actor vectors include dropped
# item actors as well as mobs and other entities. No block APIs are called.
edit("src/controller/mapcontroller.cpp",
"""#include "loader/chunkoperator.h"
""",
"""#include "loader/chunkoperator.h"
#include "loader/blockvolumeoperator.h"
""","MapController BlockVolumeOperator include")

p=UP/"src/include/loader/blockvolumeoperator.h"
s=p.read_text(encoding="utf-8")
anchor="    static bool deleteWorldBlocks(AsyncLevelLoader& loader, int dim, const bl::block_box& blockBounds, bool deleteEntities = false);"
new=anchor+"\n    /// Remove all actors (including dropped items) stored in the selected chunks; preserve blocks.\n    static bool deleteWorldEntitiesInChunks(AsyncLevelLoader& loader, int dim, const QRegion& chunkRegion);"
if "deleteWorldEntitiesInChunks" not in s:
    if anchor not in s: raise SystemExit("BlockVolumeOperator declaration anchor missing")
    p.write_text(s.replace(anchor,new,1),encoding="utf-8")

p=UP/"src/loader/blockvolumeoperator.cpp"
s=p.read_text(encoding="utf-8")
anchor="bool BlockVolumeOperator::deleteWorldBlocks(AsyncLevelLoader& loader, int dim, const bl::block_box& blockBounds, bool deleteEntities) {"
method="""bool BlockVolumeOperator::deleteWorldEntitiesInChunks(AsyncLevelLoader& loader, int dim, const QRegion& chunkRegion) {
    if (chunkRegion.isEmpty()) return false;
    const auto chunks = loadChunks(chunkRegion, loader, dim);
    if (chunks.empty()) return false;
    std::vector<bl::chunk_pos> edited;
    edited.reserve(chunks.size());
    for (const auto& [key, source] : chunks) {
        if (!source) continue;
        auto& actors = source->entities();
        if (actors.empty()) continue;
        for (auto* actor : actors) delete actor;
        actors.clear();
        loader.putRawChunk(source->to_raw_chunk());
        edited.emplace_back(key.first, key.second, dim);
    }
    if (edited.empty()) return false;
    loader.invalidateRegionTiles(edited);
    return true;
}

"""
if "BlockVolumeOperator::deleteWorldEntitiesInChunks" not in s:
    if anchor not in s: raise SystemExit("BlockVolumeOperator implementation anchor missing")
    p.write_text(s.replace(anchor,method+anchor,1),encoding="utf-8")

p=UP/"src/include/controller/mapcontroller.h"
s=p.read_text(encoding="utf-8")
anchor="    Q_INVOKABLE bool deleteSelectionAsync();"
new=anchor+"\n    Q_INVOKABLE bool deleteEntitiesSelectionAsync();"
if "deleteEntitiesSelectionAsync" not in s:
    if anchor not in s: raise SystemExit("MapController declaration anchor missing")
    p.write_text(s.replace(anchor,new,1),encoding="utf-8")

p=UP/"src/controller/mapcontroller.cpp"
s=p.read_text(encoding="utf-8")
anchor="bool MapController::deleteOutsideSelectionAsync() {"
method="""bool MapController::deleteEntitiesSelectionAsync() {
    return startSelectionOperation([](AsyncLevelLoader& loader, const QRegion& region, int dimension) {
        const bool success = BlockVolumeOperator::deleteWorldEntitiesInChunks(loader, dimension, region);
        return SelectionOperationResult::refreshSelection(
            success, success ? QString() : QStringLiteral("No entities or dropped items were removed from the selected chunks."));
    });
}

"""
if "bool MapController::deleteEntitiesSelectionAsync()" not in s:
    if anchor not in s: raise SystemExit("MapController implementation anchor missing")
    p.write_text(s.replace(anchor,method+anchor,1),encoding="utf-8")

edit("src/qml/MapContextMenu.qml",
"""    signal deleteSelectionRequested
    signal deleteOutsideSelectionRequested
""",
"""    signal deleteSelectionRequested
    signal deleteEntitiesSelectionRequested
    signal deleteOutsideSelectionRequested
""","MapContextMenu signal")
edit("src/qml/MapContextMenu.qml",
"""        AppMenuItem {
            text: qsTr("Delete outside selection")
""",
"""        AppMenuItem {
            text: qsTr("Delete entities")
            enabled: root.operationEnabled
            onTriggered: root.deleteEntitiesSelectionRequested()
        }
        AppMenuItem {
            text: qsTr("Delete outside selection")
""","MapContextMenu menu item")
edit("src/qml/MapCanvas.qml",
"""        onDeleteSelectionRequested: canvas.deleteSelectedChunks()
        onDeleteOutsideSelectionRequested: canvas.deleteChunksOutsideSelection()
""",
"""        onDeleteSelectionRequested: canvas.deleteSelectedChunks()
        onDeleteEntitiesSelectionRequested: canvas.deleteSelectedEntities()
        onDeleteOutsideSelectionRequested: canvas.deleteChunksOutsideSelection()
""","MapCanvas menu handler")
edit("src/qml/MapCanvas.qml",
"""    function deleteChunksOutsideSelection() {
""",
"""    function deleteSelectedEntities() {
        if (!controller || !controller.hasSelection || controller.operationRunning)
            return
        if (controller.deleteEntitiesSelectionAsync())
            operationText = qsTr("Deleting entities and dropped items in selected chunks…")
    }
    function deleteChunksOutsideSelection() {
""","MapCanvas entity action")
print("Added Delete entities to 2D chunk-selection operations, including dropped item actors.")
