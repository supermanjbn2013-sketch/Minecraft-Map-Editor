#!/usr/bin/env python3
"""Audit that selected-area entity deletion is independent of block deletion."""
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
UP=ROOT/"upstream"/"BedrockMap"
files={
    "operator":(UP/"src/loader/blockvolumeoperator.cpp").read_text(encoding="utf-8"),
    "chunk_header":(UP/"bedrock-level/src/include/chunk.h").read_text(encoding="utf-8"),
    "operator_header":(UP/"src/include/loader/blockvolumeoperator.h").read_text(encoding="utf-8"),
    "source_interface":(UP/"src/include/controller/blockvolumesource.h").read_text(encoding="utf-8"),
    "world_source_header":(UP/"src/include/controller/worldvolumesource.h").read_text(encoding="utf-8"),
    "world_source":(UP/"src/controller/worldvolumesource.cpp").read_text(encoding="utf-8"),
    "controller_header":(UP/"src/include/controller/blockvolumecontroller.h").read_text(encoding="utf-8"),
    "controller":(UP/"src/controller/blockvolumecontroller.cpp").read_text(encoding="utf-8"),
    "preview":(UP/"src/qml/VoxelPreview.qml").read_text(encoding="utf-8"),
    "section":(UP/"src/qml/VoxelStructureSection.qml").read_text(encoding="utf-8"),
}
def function_body(source, signature):
    start = source.index(signature)
    opening = source.index("{", start)
    depth = 0
    for index in range(opening, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[opening:index + 1]
    raise SystemExit(f"Unclosed function body: {signature}")

entity_operation = function_body(files["operator"], "bool BlockVolumeOperator::deleteWorldEntities")

checks={
    "dedicated entity storage operation":"BlockVolumeOperator::deleteWorldEntities" in files["operator"],
    "mutable actor ownership access":"std::vector<bl::actor*>& entities() &" in files["chunk_header"],
    "half-open selected block bounds":"blockBounds.contains(blockPosition)" in files["operator"] and "std::floor(position.x)" in files["operator"] and "std::floor(position.y)" in files["operator"] and "std::floor(position.z)" in files["operator"],
    "actor ownership released safely":"delete actor;" in files["operator"] and "actors.erase(it)" in files["operator"],
    "no block fill in entity-only operation":"fill_blocks" not in entity_operation,
    "rewrites entity payload through chunk serializer":"loader.putRawChunk(source->to_raw_chunk())" in entity_operation,
    "invalidates affected map tiles":"loader.invalidateRegionTiles(edited)" in entity_operation,
    "public operator API":"deleteWorldEntities(AsyncLevelLoader& loader" in files["operator_header"],
    "source interface":"deleteEntities(const BlockVolume&" in files["source_interface"],
    "world source backend":"WorldVolumeSource::deleteEntities" in files["world_source"] and "BlockVolumeOperator::deleteWorldEntities" in files["world_source"],
    "controller API":"deleteEntitiesInVolumeAsync" in files["controller_header"],
    "controller invokes entity-only source":"source->deleteEntities(*volume, bounds)" in files["controller"],
    "QML handler uses current selection":"deleteEntitiesInVolumeAsync(camera.selectionMinimum, camera.selectionMaximum)" in files["preview"],
    "separate delete entities button":'objectName: "voxelDeleteEntities"' in files["section"] and 'text: section.controller && section.controller.deleting ? qsTr("Deleting…") : qsTr("Delete entities")' in files["section"],
    "selection-gated action":"enabled: section.operationsEnabled && section.selectionEnabled" in files["section"],
    "separate QML signal":"signal deleteEntitiesRequested" in files["section"] and "onDeleteEntitiesRequested: root.deleteEntitiesSelection()" in files["preview"],
}
failed=[name for name,ok in checks.items() if not ok]
if failed:raise SystemExit(f"Selected-area entity deletion audit failed: {failed}")
print(f"Selected-area entity deletion passed {len(checks)} source-contract checks.")
