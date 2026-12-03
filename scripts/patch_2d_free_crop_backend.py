#!/usr/bin/env python3
"""Add mask-aware Bedrock structure export for 2D freeform block cropping."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"


def replace_once(path: str, old: str, new: str) -> None:
    target = UP / path
    source = target.read_text(encoding="utf-8")
    if new in source:
        return
    if old not in source:
        raise SystemExit(f"Patch context not found in {path}: {old!r}")
    target.write_text(source.replace(old, new, 1), encoding="utf-8")


replace_once(
    "src/include/loader/blockvolumeoperator.h",
    "#include <string>\n",
    "#include <string>\n#include <utility>\n#include <vector>\n",
)
replace_once(
    "src/include/loader/blockvolumeoperator.h",
    "    /// Import an mcstructure at a world position. Air in the structure replaces world blocks.\n",
    "    /// Export only painted X/Z columns inside an inclusive world-Y interval. Unselected\n"
    "    /// cells and source air are omitted, so destination blocks in those gaps survive import.\n"
    "    static std::string exportWorldMcstructureMaskData(AsyncLevelLoader& loader, int dim,\n"
    "                                                       const std::vector<std::pair<int, int>>& selectedColumns,\n"
    "                                                       int minimumY, int maximumY, int32_t version = 1,\n"
    "                                                       bool exportEntities = false,\n"
    "                                                       bool includeStructureVoid = false);\n\n"
    "    /// Import an mcstructure at a world position. Air in the structure replaces world blocks.\n",
)
replace_once(
    "src/include/controller/blockvolumesource.h",
    "#include <variant>\n",
    "#include <variant>\n#include <utility>\n#include <vector>\n",
)
replace_once(
    "src/include/controller/blockvolumesource.h",
    "    [[nodiscard]] virtual QByteArray exportStructure(const BlockVolume& volume, const bl::block_box& localBounds,\n"
    "                                                     const StructureExportOptions& options) const = 0;\n",
    "    [[nodiscard]] virtual QByteArray exportStructure(const BlockVolume& volume, const bl::block_box& localBounds,\n"
    "                                                     const StructureExportOptions& options) const = 0;\n"
    "    [[nodiscard]] virtual QByteArray exportStructureMask(const BlockVolume&,\n"
    "                                                         const std::vector<std::pair<int, int>>&, int, int,\n"
    "                                                         const StructureExportOptions&) const { return {}; }\n",
)
replace_once(
    "src/include/controller/worldvolumesource.h",
    "    [[nodiscard]] QByteArray exportStructure(const BlockVolume& volume, const bl::block_box& localBounds,\n"
    "                                             const StructureExportOptions& options) const override;\n",
    "    [[nodiscard]] QByteArray exportStructure(const BlockVolume& volume, const bl::block_box& localBounds,\n"
    "                                             const StructureExportOptions& options) const override;\n"
    "    [[nodiscard]] QByteArray exportStructureMask(const BlockVolume& volume,\n"
    "                                                 const std::vector<std::pair<int, int>>& selectedColumns,\n"
    "                                                 int minimumY, int maximumY,\n"
    "                                                 const StructureExportOptions& options) const override;\n",
)
replace_once(
    "src/controller/worldvolumesource.cpp",
    "BlockVolumeMutationResult WorldVolumeSource::commitImport(const BlockVolume& target, const BlockVolume& import,\n",
    "QByteArray WorldVolumeSource::exportStructureMask(const BlockVolume& volume,\n"
    "                                                   const std::vector<std::pair<int, int>>& selectedColumns,\n"
    "                                                   int minimumY, int maximumY,\n"
    "                                                   const StructureExportOptions& options) const {\n"
    "    if (!loader_ || !loader_->isOpen() || !volume.scene || selectedColumns.empty() || minimumY > maximumY) return {};\n"
    "    const auto raw = BlockVolumeOperator::exportWorldMcstructureMaskData(\n"
    "        *loader_, volume.dimension, selectedColumns, minimumY, maximumY, options.useNewFormat ? 2 : 1,\n"
    "        options.includeEntities, options.includeStructureVoid);\n"
    "    return QByteArray(raw.data(), static_cast<qsizetype>(raw.size()));\n"
    "}\n\n"
    "BlockVolumeMutationResult WorldVolumeSource::commitImport(const BlockVolume& target, const BlockVolume& import,\n",
)
replace_once(
    "src/include/controller/blockvolumecontroller.h",
    "#include <QVector3D>\n",
    "#include <QVector3D>\n#include <QVariantList>\n",
)
replace_once(
    "src/include/controller/blockvolumecontroller.h",
    "    Q_INVOKABLE bool exportMcstructure(const QUrl& url, const QVector3D& minimum, const QVector3D& maximum, bool exportEntities,\n"
    "                                       bool useNewFormat, bool includeAir, bool includeStructureVoid);\n",
    "    Q_INVOKABLE bool exportMcstructure(const QUrl& url, const QVector3D& minimum, const QVector3D& maximum, bool exportEntities,\n"
    "                                       bool useNewFormat, bool includeAir, bool includeStructureVoid);\n"
    "    /// Export only painted world X/Z columns and non-air blocks in an inclusive Y interval.\n"
    "    Q_INVOKABLE bool exportMcstructureMask(const QUrl& url, const QVariantList& selectedColumns, int minimumY, int maximumY,\n"
    "                                           bool exportEntities, bool useNewFormat, bool includeStructureVoid);\n",
)
replace_once(
    "src/controller/blockvolumecontroller.cpp",
    "bool BlockVolumeController::exportGlb(const QUrl& url, const QVector3D& minimum, const QVector3D& maximum, bool compressMesh) {\n",
    "bool BlockVolumeController::exportMcstructureMask(const QUrl& url, const QVariantList& selectedColumns, int minimumY,\n"
    "                                                  int maximumY, bool exportEntities, bool useNewFormat,\n"
    "                                                  bool includeStructureVoid) {\n"
    "    const auto scene = voxelScene();\n"
    "    if (url.isEmpty() || !source_ || !volume_ || !scene || busy() || selectedColumns.isEmpty() ||\n"
    "        selectedColumns.size() > 100000 || minimumY > maximumY ||\n"
    "        minimumY < qRound(scene->origin.y()) || maximumY >= qRound(scene->origin.y()) + scene->modelSize.y()) return false;\n"
    "    std::vector<std::pair<int, int>> columns;\n"
    "    columns.reserve(static_cast<size_t>(selectedColumns.size()));\n"
    "    for (const auto& value : selectedColumns) {\n"
    "        const auto item = value.toMap();\n"
    "        bool validX = false;\n"
    "        bool validZ = false;\n"
    "        const int x = item.value(QStringLiteral(\"x\")).toInt(&validX);\n"
    "        const int z = item.value(QStringLiteral(\"z\")).toInt(&validZ);\n"
    "        if (!validX || !validZ || x < qRound(scene->origin.x()) || z < qRound(scene->origin.z()) ||\n"
    "            x >= qRound(scene->origin.x()) + scene->modelSize.x() || z >= qRound(scene->origin.z()) + scene->modelSize.z()) return false;\n"
    "        columns.emplace_back(x, z);\n"
    "    }\n"
    "    std::sort(columns.begin(), columns.end());\n"
    "    columns.erase(std::unique(columns.begin(), columns.end()), columns.end());\n"
    "    if (columns.empty()) return false;\n"
    "    const QUrl output = withDefaultSuffix(url, QStringLiteral(\"mcstructure\"));\n"
    "    const StructureExportOptions options{.includeEntities = exportEntities, .includeAir = false,\n"
    "                                          .includeStructureVoid = includeStructureVoid, .useNewFormat = useNewFormat};\n"
    "    auto* source = source_.get();\n"
    "    run(Operation::Exporting,\n"
    "        [this, source, volume = volume_, columns = std::move(columns), minimumY, maximumY, options, output]() -> std::function<void()> {\n"
    "            QString error;\n"
    "            const QByteArray raw = source->exportStructureMask(*volume, columns, minimumY, maximumY, options);\n"
    "            if (raw.isEmpty()) error = tr(\"No blocks could be exported from the painted selection.\");\n"
    "            else if (const QString writeError = io::DocumentIo::writeBytes(output, raw); !writeError.isEmpty())\n"
    "                error = tr(\"Could not export the selected blocks: %1\").arg(writeError);\n"
    "            return [this, output, error] { emit exportFinished(output, error); };\n"
    "        },\n"
    "        [this, output](const QString& detail) {\n"
    "            emit exportFinished(output, detail.isEmpty() ? tr(\"Could not export the painted selection.\") : detail);\n"
    "        });\n"
    "    return true;\n"
    "}\n\n"
    "bool BlockVolumeController::exportGlb(const QUrl& url, const QVector3D& minimum, const QVector3D& maximum, bool compressMesh) {\n",
)
replace_once(
    "src/loader/blockvolumeoperator.cpp",
    "BlockVolumeMutationResult BlockVolumeOperator::importMcstructureIntoWorld(const bl::mcstructure& structure, const bl::block_pos& position,\n",
    "std::string BlockVolumeOperator::exportWorldMcstructureMaskData(\n"
    "    AsyncLevelLoader& loader, int dim, const std::vector<std::pair<int, int>>& selectedColumns, int minimumY,\n"
    "    int maximumY, int32_t version, bool exportEntities, bool includeStructureVoid) {\n"
    "    if (selectedColumns.empty() || minimumY > maximumY) return {};\n"
    "    std::set<std::pair<int, int>> mask(selectedColumns.begin(), selectedColumns.end());\n"
    "    if (mask.empty()) return {};\n"
    "    int minX = mask.begin()->first;\n"
    "    int maxX = minX;\n"
    "    int minZ = mask.begin()->second;\n"
    "    int maxZ = minZ;\n"
    "    for (const auto& [x, z] : mask) {\n"
    "        minX = std::min(minX, x); maxX = std::max(maxX, x);\n"
    "        minZ = std::min(minZ, z); maxZ = std::max(maxZ, z);\n"
    "    }\n"
    "    if (maxX == std::numeric_limits<int>::max() || maxZ == std::numeric_limits<int>::max() ||\n"
    "        maximumY == std::numeric_limits<int>::max()) return {};\n"
    "    const bl::block_box bounds{{minX, minimumY, minZ}, {maxX + 1, maximumY + 1, maxZ + 1}};\n"
    "    const auto chunks = loadChunks(chunkRegionForBounds(bounds), loader, dim);\n"
    "    const bl::block_pos origin = bounds.min_pos;\n"
    "    const bl::block_pos size{bounds.size_x(), bounds.size_y(), bounds.size_z()};\n"
    "    bl::mcstructure_builder builder(size, origin, version);\n"
    "    for (const auto& [x, z] : mask) {\n"
    "        const auto chunkPosition = bl::block_pos{x, 0, z}.to_chunk_pos();\n"
    "        const auto found = chunks.find({chunkPosition.x, chunkPosition.z});\n"
    "        if (found == chunks.end() || !found->second) continue;\n"
    "        const auto& chunk = found->second;\n"
    "        const int localX = x - chunkPosition.x * 16;\n"
    "        const int localZ = z - chunkPosition.z * 16;\n"
    "        const auto [chunkMinY, chunkMaxY] = chunk->get_y_range();\n"
    "        const int y0 = std::max(minimumY, chunkMinY);\n"
    "        const int y1 = std::min(maximumY, chunkMaxY);\n"
    "        for (int y = y0; y <= y1; ++y) {\n"
    "            for (int layer = 0;; ++layer) {\n"
    "                const auto* block = chunk->get_block_raw(localX, y, localZ, layer);\n"
    "                if (!block) break;\n"
    "                const auto name = blockName(block);\n"
    "                if (isAirBlockName(name) || (!includeStructureVoid && bl::is_structure_void_block_name(name))) continue;\n"
    "                builder.set_block(layer, {x - origin.x, y - origin.y, z - origin.z}, block);\n"
    "            }\n"
    "        }\n"
    "        for (const auto* entity : chunk->block_entities()) {\n"
    "            bl::block_pos position;\n"
    "            if (!readBlockEntityPosition(entity, position) || position.x != x || position.z != z ||\n"
    "                position.y < minimumY || position.y > maximumY) continue;\n"
    "            builder.set_block_entity(position - origin, entity);\n"
    "        }\n"
    "        if (exportEntities) {\n"
    "            for (const auto* entity : chunk->entities()) {\n"
    "                if (!entity || !entity->root()) continue;\n"
    "                const auto position = entity->pos();\n"
    "                const bl::block_pos blockPosition{static_cast<int>(std::floor(position.x)),\n"
    "                                                  static_cast<int>(std::floor(position.y)),\n"
    "                                                  static_cast<int>(std::floor(position.z))};\n"
    "                if (blockPosition.x == x && blockPosition.z == z && blockPosition.y >= minimumY &&\n"
    "                    blockPosition.y <= maximumY) builder.add_entity(entity->root());\n"
    "            }\n"
    "        }\n"
    "    }\n"
    "    return builder.build().to_raw();\n"
    "}\n\n"
    "BlockVolumeMutationResult BlockVolumeOperator::importMcstructureIntoWorld(const bl::mcstructure& structure, const bl::block_pos& position,\n",
)
replace_once(
    "src/loader/blockvolumeoperator.cpp",
    "#include <memory>\n",
    "#include <memory>\n#include <limits>\n",
)


replace_once(
    "src/include/loader/blockvolumeoperator.h",
    "#include <string>\n",
    "#include <string>\n#include <string_view>\n",
)

# Optional block substitution is applied to the exported copy only. The source
# world is read-only and the replacement NBT is cloned by mcstructure_builder.
replace_once(
    "src/include/loader/blockvolumeoperator.h",
    "                                                       bool includeStructureVoid = false);",
    "                                                       bool includeStructureVoid = false,\\n"
    "                                                       std::string_view sourceBlockName = {},\\n"
    "                                                       std::string_view replacementBlockName = {});",
)
replace_once(
    "src/include/controller/blockvolumesource.h",
    "#include <utility>\\n#include <vector>\\n",
    "#include <utility>\\n#include <vector>\\n#include <string_view>\\n",
)
replace_once(
    "src/include/controller/blockvolumesource.h",
    "                                                         const StructureExportOptions&) const { return {}; }",
    "                                                         const StructureExportOptions&, std::string_view = {},\\n"
    "                                                         std::string_view = {}) const { return {}; }",
)
replace_once(
    "src/include/controller/worldvolumesource.h",
    "                                                 const StructureExportOptions& options) const override;",
    "                                                 const StructureExportOptions& options, std::string_view sourceBlockName = {},\\n"
    "                                                 std::string_view replacementBlockName = {}) const override;",
)
replace_once(
    "src/controller/worldvolumesource.cpp",
    "                                                   const StructureExportOptions& options) const {",
    "                                                   const StructureExportOptions& options, std::string_view sourceBlockName,\\n"
    "                                                   std::string_view replacementBlockName) const {",
)
replace_once(
    "src/controller/worldvolumesource.cpp",
    "        options.includeEntities, options.includeStructureVoid);",
    "        options.includeEntities, options.includeStructureVoid, sourceBlockName, replacementBlockName);",
)
replace_once(
    "src/include/controller/blockvolumecontroller.h",
    "                                           bool exportEntities, bool useNewFormat, bool includeStructureVoid);",
    "                                           bool exportEntities, bool useNewFormat, bool includeStructureVoid,\\n"
    "                                           const QString& sourceBlockName, const QString& replacementBlockName);",
)
replace_once(
    "src/controller/blockvolumecontroller.cpp",
    "                                                  bool includeStructureVoid) {",
    "                                                  bool includeStructureVoid, const QString& sourceBlockName,\\n"
    "                                                  const QString& replacementBlockName) {",
)
replace_once(
    "src/controller/blockvolumecontroller.cpp",
    "            const QByteArray raw = source->exportStructureMask(*volume, columns, minimumY, maximumY, options);",
    "            const QByteArray raw = source->exportStructureMask(*volume, columns, minimumY, maximumY, options,\\n"
    "                                                               sourceBlockName.toStdString(), replacementBlockName.toStdString());",
)
replace_once(
    "src/loader/blockvolumeoperator.cpp",
    "    int maximumY, int32_t version, bool exportEntities, bool includeStructureVoid) {",
    "    int maximumY, int32_t version, bool exportEntities, bool includeStructureVoid,\\n"
    "    std::string_view sourceBlockName, std::string_view replacementBlockName) {",
)
replace_once(
    "src/loader/blockvolumeoperator.cpp",
    "    bl::mcstructure_builder builder(size, origin, version);\\n"
    "    for (const auto& [x, z] : mask) {",
    "    bl::mcstructure_builder builder(size, origin, version);\\n"
    "    std::unique_ptr<bl::nbt::compound_tag> replacementBlock;\\n"
    "    if (!sourceBlockName.empty() && !replacementBlockName.empty()) {\\n"
    "        replacementBlock = std::make_unique<bl::nbt::compound_tag>(\\\"\\\");\\n"
    "        replacementBlock->put(new bl::nbt::string_tag(\\\"name\\\", std::string(replacementBlockName)));\\n"
    "        replacementBlock->put(new bl::nbt::compound_tag(\\\"states\\\"));\\n"
    "    }\\n"
    "    for (const auto& [x, z] : mask) {",
)
replace_once(
    "src/loader/blockvolumeoperator.cpp",
    "                builder.set_block(layer, {x - origin.x, y - origin.y, z - origin.z}, block);",
    "                const auto* outputBlock = block;\\n"
    "                if (replacementBlock && name == sourceBlockName) outputBlock = replacementBlock.get();\\n"
    "                builder.set_block(layer, {x - origin.x, y - origin.y, z - origin.z}, outputBlock);",
)


replace_once(
    "src/controller/blockvolumecontroller.cpp",
    "columns = std::move(columns), minimumY, maximumY, options, output]() -> std::function<void()>",
    "columns = std::move(columns), minimumY, maximumY, options, sourceBlockName, replacementBlockName, output]() -> std::function<void()>",
)
replace_once(
    "src/loader/blockvolumeoperator.cpp",
    "            if (!readBlockEntityPosition(entity, position) || position.x != x || position.z != z ||\\n"
    "                position.y < minimumY || position.y > maximumY) continue;\\n"
    "            builder.set_block_entity(position - origin, entity);",
    "            if (!readBlockEntityPosition(entity, position) || position.x != x || position.z != z ||\\n"
    "                position.y < minimumY || position.y > maximumY) continue;\\n"
    "            bool blockWasReplaced = false;\\n"
    "            if (replacementBlock && replacementBlockName != sourceBlockName) {\\n"
    "                for (int layer = 0;; ++layer) {\\n"
    "                    const auto* atEntity = chunk->get_block_raw(localX, position.y, localZ, layer);\\n"
    "                    if (!atEntity) break;\\n"
    "                    if (blockName(atEntity) == sourceBlockName) { blockWasReplaced = true; break; }\\n"
    "                }\\n"
    "            }\\n"
    "            if (!blockWasReplaced) builder.set_block_entity(position - origin, entity);",
)
