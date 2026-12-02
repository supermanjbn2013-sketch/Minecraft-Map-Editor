#!/usr/bin/env python3
"""Audit 2D selected-chunk entity and dropped-item deletion wiring."""
from pathlib import Path
root=Path(__file__).resolve().parents[1]/"upstream/BedrockMap"
files={
 "operator":(root/"src/loader/blockvolumeoperator.cpp").read_text(),
 "operator_h":(root/"src/include/loader/blockvolumeoperator.h").read_text(),
 "controller":(root/"src/controller/mapcontroller.cpp").read_text(),
 "controller_h":(root/"src/include/controller/mapcontroller.h").read_text(),
 "menu":(root/"src/qml/MapContextMenu.qml").read_text(),
 "canvas":(root/"src/qml/MapCanvas.qml").read_text(),
 "chunk":(root/"bedrock-level/src/include/chunk.h").read_text(),
}
checks={
 "exact selected chunk region passed to operation":"deleteWorldEntitiesInChunks(loader, dimension, region)" in files["controller"],
 "actor collection mutable reference":"std::vector<bl::actor*>& entities() &" in files["chunk"],
 "all actor records removed including dropped item actors":"for (auto* actor : actors) delete actor;" in files["operator"] and "actors.clear();" in files["operator"],
 "only actor vector mutated":"source->entities()" in files["operator"][files["operator"].index("bool BlockVolumeOperator::deleteWorldEntitiesInChunks"):files["operator"].index("bool BlockVolumeOperator::deleteWorldBlocks", files["operator"].index("bool BlockVolumeOperator::deleteWorldEntitiesInChunks"))] and "fill_blocks" not in files["operator"][files["operator"].index("bool BlockVolumeOperator::deleteWorldEntitiesInChunks"):files["operator"].index("bool BlockVolumeOperator::deleteWorldBlocks", files["operator"].index("bool BlockVolumeOperator::deleteWorldEntitiesInChunks"))],
 "changed chunks serialized and refreshed":"loader.putRawChunk(source->to_raw_chunk())" in files["operator"] and "loader.invalidateRegionTiles(edited)" in files["operator"],
 "controller command exposed":"deleteEntitiesSelectionAsync" in files["controller_h"],
 "menu action visible":"text: qsTr(\"Delete entities\")" in files["menu"],
 "menu signal connected":"deleteEntitiesSelectionRequested" in files["menu"] and "onDeleteEntitiesSelectionRequested: canvas.deleteSelectedEntities()" in files["canvas"],
 "canvas uses active highlighted selection":"controller.deleteEntitiesSelectionAsync()" in files["canvas"] and "controller.hasSelection" in files["canvas"],
}
failed=[k for k,v in checks.items() if not v]
if failed: raise SystemExit(f"Entity deletion audit failed: {failed}")
print(f"2D selected-chunk entity/dropped-item deletion passed {len(checks)} source checks.")
