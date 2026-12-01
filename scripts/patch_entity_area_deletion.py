#!/usr/bin/env python3
"""Add a dedicated, area-bounded entity deletion operation for Bedrock worlds."""
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
UP=ROOT/"upstream"/"BedrockMap"

def replace(path, old, new, label):
    p=UP/path
    s=p.read_text(encoding="utf-8")
    if new in s:
        return
    if old not in s:
        raise SystemExit(f"{label}: insertion anchor missing in {path}")
    p.write_text(s.replace(old,new,1),encoding="utf-8")

# Storage operation: only actors whose floored world-space position lies in
# the half-open selected block box are erased. Blocks and block entities stay.
p=UP/"src/loader/blockvolumeoperator.cpp"
s=p.read_text(encoding="utf-8")
anchor="""bool BlockVolumeOperator::deleteWorldBlocks(AsyncLevelLoader& loader, int dim, const bl::block_box& blockBounds, bool deleteEntities) {
    if (!blockBounds.is_valid()) return false;
    return deleteBlocksInRegion(chunkRegionForBounds(blockBounds), loader, dim, blockBounds, deleteEntities);
}
"""
addition=anchor+"""
bool BlockVolumeOperator::deleteWorldEntities(AsyncLevelLoader& loader, int dim, const bl::block_box& blockBounds) {
    if (!blockBounds.is_valid()) return false;
    const auto chunkRegion = chunkRegionForBounds(blockBounds);
    if (chunkRegion.isEmpty()) return false;
    const auto chunks = loadChunks(chunkRegion, loader, dim);
    if (chunks.empty()) return false;

    std::vector<bl::chunk_pos> edited;
    edited.reserve(chunks.size());
    for (const auto& [key, source] : chunks) {
        if (!source) continue;
        bool changed = false;
        auto& actors = source->entities();
        for (auto it = actors.begin(); it != actors.end();) {
            const auto* actor = *it;
            if (!actor) {
                ++it;
                continue;
            }
            const auto position = actor->pos();
            const bl::block_pos blockPosition{
                static_cast<int>(std::floor(position.x)),
                static_cast<int>(std::floor(position.y)),
                static_cast<int>(std::floor(position.z))
            };
            if (blockBounds.contains(blockPosition)) {
                delete actor;
                it = actors.erase(it);
                changed = true;
            } else {
                ++it;
            }
        }
        if (!changed) continue;
        loader.putRawChunk(source->to_raw_chunk());
        edited.emplace_back(key.first, key.second, dim);
    }
    if (edited.empty()) return false;
    loader.invalidateRegionTiles(edited);
    return true;
}
"""
if "BlockVolumeOperator::deleteWorldEntities" not in s:
    if anchor not in s: raise SystemExit("deleteWorldBlocks implementation anchor missing")
    s=s.replace(anchor,addition,1)
p.write_text(s,encoding="utf-8")

replace("src/include/loader/blockvolumeoperator.h",
"""    static bool deleteWorldBlocks(AsyncLevelLoader& loader, int dim, const bl::block_box& blockBounds, bool deleteEntities = false);
""",
"""    static bool deleteWorldBlocks(AsyncLevelLoader& loader, int dim, const bl::block_box& blockBounds, bool deleteEntities = false);
    /// Remove actors whose floored world position lies inside a selected block box; preserve all blocks.
    static bool deleteWorldEntities(AsyncLevelLoader& loader, int dim, const bl::block_box& blockBounds);
""","BlockVolumeOperator entity declaration")

replace("src/include/controller/blockvolumesource.h",
"""    [[nodiscard]] virtual BlockVolumeMutationResult deleteBlocks(const BlockVolume&, const bl::block_box&, bool) { return {}; }
""",
"""    [[nodiscard]] virtual BlockVolumeMutationResult deleteBlocks(const BlockVolume&, const bl::block_box&, bool) { return {}; }
    [[nodiscard]] virtual BlockVolumeMutationResult deleteEntities(const BlockVolume&, const bl::block_box&) { return {}; }
""","BlockVolumeSource entity deletion interface")

replace("src/include/controller/worldvolumesource.h",
"""    [[nodiscard]] BlockVolumeMutationResult deleteBlocks(const BlockVolume& volume, const bl::block_box& localBounds,
                                                         bool deleteEntities) override;
""",
"""    [[nodiscard]] BlockVolumeMutationResult deleteBlocks(const BlockVolume& volume, const bl::block_box& localBounds,
                                                         bool deleteEntities) override;
    [[nodiscard]] BlockVolumeMutationResult deleteEntities(const BlockVolume& volume, const bl::block_box& localBounds) override;
""","WorldVolumeSource entity declaration")

replace("src/controller/worldvolumesource.cpp",
"""BlockVolumeMutationResult WorldVolumeSource::deleteBlocks(const BlockVolume& volume, const bl::block_box& localBounds,
                                                          bool deleteEntities) {
    BlockVolumeMutationResult result;
    if (!loader_ || !loader_->isOpen() || !volume.scene || !localBounds.is_valid()) return result;
    const auto worldBounds = localBounds.translated(volume.blockOrigin());
    result.region = BlockVolumeOperator::regionForBounds(worldBounds);
    result.dimension = volume.dimension;
    result.success =
        !result.region.isEmpty() && BlockVolumeOperator::deleteWorldBlocks(*loader_, volume.dimension, worldBounds, deleteEntities);
    return result;
}
""",
"""BlockVolumeMutationResult WorldVolumeSource::deleteBlocks(const BlockVolume& volume, const bl::block_box& localBounds,
                                                          bool deleteEntities) {
    BlockVolumeMutationResult result;
    if (!loader_ || !loader_->isOpen() || !volume.scene || !localBounds.is_valid()) return result;
    const auto worldBounds = localBounds.translated(volume.blockOrigin());
    result.region = BlockVolumeOperator::regionForBounds(worldBounds);
    result.dimension = volume.dimension;
    result.success =
        !result.region.isEmpty() && BlockVolumeOperator::deleteWorldBlocks(*loader_, volume.dimension, worldBounds, deleteEntities);
    return result;
}

BlockVolumeMutationResult WorldVolumeSource::deleteEntities(const BlockVolume& volume, const bl::block_box& localBounds) {
    BlockVolumeMutationResult result;
    if (!loader_ || !loader_->isOpen() || !volume.scene || !localBounds.is_valid()) return result;
    const auto worldBounds = localBounds.translated(volume.blockOrigin());
    result.region = BlockVolumeOperator::regionForBounds(worldBounds);
    result.dimension = volume.dimension;
    result.success = !result.region.isEmpty() && BlockVolumeOperator::deleteWorldEntities(*loader_, volume.dimension, worldBounds);
    return result;
}
""","WorldVolumeSource entity implementation")

replace("src/include/controller/blockvolumecontroller.h",
"""    Q_INVOKABLE bool deleteBlockVolumeAsync(const QVector3D& minimum, const QVector3D& maximum, bool deleteEntities);
""",
"""    Q_INVOKABLE bool deleteBlockVolumeAsync(const QVector3D& minimum, const QVector3D& maximum, bool deleteEntities);
    Q_INVOKABLE bool deleteEntitiesInVolumeAsync(const QVector3D& minimum, const QVector3D& maximum);
""","BlockVolumeController entity method declaration")

p=UP/"src/controller/blockvolumecontroller.cpp"
s=p.read_text(encoding="utf-8")
anchor="""bool BlockVolumeController::deleteBlockVolumeAsync(const QVector3D& minimum, const QVector3D& maximum, bool deleteEntities) {
    const auto bounds = selectionBounds(minimum, maximum);
    if (!blockVolumeEditingEnabled() || busy() || !bounds) return false;
    logBlockBoundsEvent(loguru::Verbosity_INFO, "started", "block delete", *bounds, QStringLiteral("entities=%1").arg(deleteEntities));
    auto* source = source_.get();
    const auto finish = [this](const BlockVolumeMutationResult& result) {
        applyMutation(result, tr("Could not delete the selected blocks."), false);
    };
    run(
        Operation::Deleting,
        [source, volume = volume_, bounds = *bounds, deleteEntities, finish]() -> std::function<void()> {
            return [finish, result = source->deleteBlocks(*volume, bounds, deleteEntities)] { finish(result); };
        },
        [finish](const QString&) { finish({}); });
    return true;
}
"""
addition=anchor+"""
bool BlockVolumeController::deleteEntitiesInVolumeAsync(const QVector3D& minimum, const QVector3D& maximum) {
    const auto bounds = selectionBounds(minimum, maximum);
    if (!blockVolumeEditingEnabled() || busy() || !bounds) return false;
    logBlockBoundsEvent(loguru::Verbosity_INFO, "started", "entity delete", *bounds);
    auto* source = source_.get();
    const auto finish = [this](const BlockVolumeMutationResult& result) {
        applyMutation(result, tr("Could not delete entities in the selected area."), false);
    };
    run(
        Operation::Deleting,
        [source, volume = volume_, bounds = *bounds, finish]() -> std::function<void()> {
            return [finish, result = source->deleteEntities(*volume, bounds)] { finish(result); };
        },
        [finish](const QString&) { finish({}); });
    return true;
}
"""
if "BlockVolumeController::deleteEntitiesInVolumeAsync" not in s:
    if anchor not in s: raise SystemExit("BlockVolumeController delete method anchor missing")
    s=s.replace(anchor,addition,1)
p.write_text(s,encoding="utf-8")

# A separate action preserves terrain/blocks and only removes actors in the
# currently highlighted 3D selection. The existing Delete action is unchanged.
replace("src/qml/VoxelPreview.qml",
"""    function deleteSelection() {
        if (blockVolumeEditingEnabled && camera.selectionEnabled && operationsEnabled)
            controller.deleteBlockVolumeAsync(camera.selectionMinimum, camera.selectionMaximum,
                                              structureSection.includeEntities)
    }
""",
"""    function deleteSelection() {
        if (blockVolumeEditingEnabled && camera.selectionEnabled && operationsEnabled)
            controller.deleteBlockVolumeAsync(camera.selectionMinimum, camera.selectionMaximum,
                                              structureSection.includeEntities)
    }

    function deleteEntitiesSelection() {
        if (blockVolumeEditingEnabled && camera.selectionEnabled && operationsEnabled)
            controller.deleteEntitiesInVolumeAsync(camera.selectionMinimum, camera.selectionMaximum)
    }
""","VoxelPreview entity deletion handler")

replace("src/qml/VoxelStructureSection.qml",
"""    signal deleteRequested
    signal confirmImportRequested
""",
"""    signal deleteRequested
    signal deleteEntitiesRequested
    signal confirmImportRequested
""","VoxelStructureSection entity deletion signal")

replace("src/qml/VoxelStructureSection.qml",
"""            OperationButton {
                objectName: "voxelDelete"
                visible: section.editingEnabled
                danger: true
                text: section.controller && section.controller.deleting ? qsTr("Deleting…") : qsTr("Delete")
                enabled: section.operationsEnabled && section.selectionEnabled
                onClicked: section.deleteRequested()
            }
""",
"""            OperationButton {
                objectName: "voxelDelete"
                visible: section.editingEnabled
                danger: true
                text: section.controller && section.controller.deleting ? qsTr("Deleting…") : qsTr("Delete blocks")
                enabled: section.operationsEnabled && section.selectionEnabled
                onClicked: section.deleteRequested()
            }
            OperationButton {
                objectName: "voxelDeleteEntities"
                visible: section.editingEnabled
                danger: true
                text: section.controller && section.controller.deleting ? qsTr("Deleting…") : qsTr("Delete entities")
                enabled: section.operationsEnabled && section.selectionEnabled
                onClicked: section.deleteEntitiesRequested()
            }
""","VoxelStructureSection entity deletion action")

replace("src/qml/VoxelPreview.qml",
"""        onDeleteRequested: deleteSelection()
""",
"""        onDeleteRequested: deleteSelection()
        onDeleteEntitiesRequested: deleteEntitiesSelection()
""","VoxelPreview entity deletion signal connection")

print("Installed dedicated selected-area entity deletion without deleting blocks.")
