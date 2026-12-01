#!/usr/bin/env python3
"""Hand a selected read-only source-world region directly to its destination session."""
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
    "src/include/controller/appcontroller.h",
    "#include <QImage>\n",
    "#include <QImage>\n#include <QPointer>\n#include <QVector3D>\n",
)
replace_once(
    "src/include/controller/appcontroller.h",
    "    Q_PROPERTY(bool importingWorld READ importingWorld NOTIFY importingWorldChanged)\n",
    "    Q_PROPERTY(bool importingWorld READ importingWorld NOTIFY importingWorldChanged)\n"
    "    Q_PROPERTY(bool sourceDestinationAvailable READ sourceDestinationAvailable NOTIFY sourceDestinationAvailableChanged)\n",
)
replace_once(
    "src/include/controller/appcontroller.h",
    "    [[nodiscard]] bool importingWorld() const { return world_file_operation_ == WorldFileOperation::Import; }\n",
    "    [[nodiscard]] bool importingWorld() const { return world_file_operation_ == WorldFileOperation::Import; }\n"
    "    [[nodiscard]] bool sourceDestinationAvailable() const { return source_world_session_ && source_world_destination_ &&\n"
    "        source_world_session_->ready() && source_world_destination_->ready(); }\n",
)
replace_once(
    "src/include/controller/appcontroller.h",
    "    Q_INVOKABLE void openSourceMcworldFile(const QUrl& url);\n",
    "    Q_INVOKABLE void openSourceMcworldFile(const QUrl& url);\n"
    "    Q_INVOKABLE bool sendSourceSelectionToDestination(const QVector3D& minimum, const QVector3D& maximum,\n"
    "                                                       bool includeEntities, bool includeAir,\n"
    "                                                       bool includeStructureVoid, bool useNewFormat);\n",
)
replace_once(
    "src/include/controller/appcontroller.h",
    "    void importingWorldChanged();\n",
    "    void importingWorldChanged();\n    void sourceDestinationAvailableChanged();\n",
)
replace_once(
    "src/include/controller/appcontroller.h",
    "    bool source_world_pending_{false};\n",
    "    bool source_world_pending_{false};\n"
    "    QPointer<WorldSession> source_world_session_;\n"
    "    QPointer<WorldSession> source_world_destination_;\n",
)
replace_once(
    "src/controller/appcontroller.cpp",
    "#include <QRegularExpression>\n",
    "#include <QRegularExpression>\n#include <QStandardPaths>\n#include <QUuid>\n#include <QFile>\n",
)
replace_once(
    "src/controller/appcontroller.cpp",
    "            if (source_world_pending_) {\n                world->setReadOnlySource(true);\n",
    "            if (source_world_pending_) {\n"
    "                if (source_world_destination_ == world) {\n"
    "                    source_world_pending_ = false;\n"
    "                    source_world_session_ = nullptr;\n"
    "                    source_world_destination_ = nullptr;\n"
    "                    emit sourceDestinationAvailableChanged();\n"
    "                    notifications_.warning(tr(\"The selected source world is already the destination world. Choose a different world.\"));\n"
    "                    return;\n"
    "                }\n"
    "                source_world_session_ = world;\n"
    "                connect(world, &WorldSession::readyChanged, this, [this] { emit sourceDestinationAvailableChanged(); });\n"
    "                connect(world, &WorldSession::closed, this, [this, world] {\n"
    "                    if (source_world_session_ == world) source_world_session_ = nullptr;\n"
    "                    emit sourceDestinationAvailableChanged();\n"
    "                });\n"
    "                world->setReadOnlySource(true);\n",
)
replace_once(
    "src/controller/appcontroller.cpp",
    "void AppController::openSourceMcworldFile(const QUrl& url) {\n"
    "    if (url.isEmpty() || !checkWorldFileOperationIdle()) return;\n"
    "    source_world_pending_ = true;\n"
    "    importWorldToInternal(url, true);\n"
    "}\n",
    "void AppController::openSourceMcworldFile(const QUrl& url) {\n"
    "    if (url.isEmpty() || !checkWorldFileOperationIdle()) return;\n"
    "    source_world_session_ = nullptr;\n"
    "    source_world_destination_ = qobject_cast<WorldSession*>(sessions_.activeSession());\n"
    "    if (source_world_destination_ && (!source_world_destination_->ready() || source_world_destination_->readOnlySource()))\n"
    "        source_world_destination_ = nullptr;\n"
    "    if (!source_world_destination_) {\n"
    "        notifications_.warning(tr(\"Open and load the destination world before choosing a source world.\"));\n"
    "        return;\n"
    "    }\n"
    "    if (source_world_destination_) {\n"
    "        auto* destination = source_world_destination_.data();\n"
    "        connect(destination, &WorldSession::readyChanged, this, [this] { emit sourceDestinationAvailableChanged(); });\n"
    "        connect(destination, &WorldSession::closed, this, [this, destination] {\n"
    "            if (source_world_destination_ == destination) source_world_destination_ = nullptr;\n"
    "            emit sourceDestinationAvailableChanged();\n"
    "        });\n"
    "    }\n"
    "    emit sourceDestinationAvailableChanged();\n"
    "    source_world_pending_ = true;\n"
    "    importWorldToInternal(url, true);\n"
    "}\n",
)
replace_once(
    "src/controller/appcontroller.cpp",
    "                source_world_pending_ = false;\n                notifications_.error(tr(\"Import failed\"), import_name, error);\n",
    "                source_world_pending_ = false;\n"
    "                source_world_destination_ = nullptr;\n"
    "                emit sourceDestinationAvailableChanged();\n"
    "                notifications_.error(tr(\"Import failed\"), import_name, error);\n",
)
replace_once(
    "src/controller/appcontroller.cpp",
    "void AppController::openFile(const QUrl& url) {\n",
    "bool AppController::sendSourceSelectionToDestination(const QVector3D& minimum, const QVector3D& maximum,\n"
    "                                                     bool includeEntities, bool includeAir,\n"
    "                                                     bool includeStructureVoid, bool useNewFormat) {\n"
    "    auto* source = source_world_session_.data();\n"
    "    auto* destination = source_world_destination_.data();\n"
    "    if (!source || !destination || !source->ready() || !destination->ready() || sessions_.activeSession() != source) {\n"
    "        notifications_.warning(tr(\"Open a source world and keep its destination session open.\"));\n"
    "        return false;\n"
    "    }\n"
    "    auto* sourceVoxel = source->voxelView();\n"
    "    auto* destinationVoxel = destination->voxelView();\n"
    "    if (!sourceVoxel->hasVoxelModel() || !destinationVoxel->hasVoxelModel() || sourceVoxel->busy() || destinationVoxel->busy()) {\n"
    "        notifications_.warning(tr(\"Load a 3D area in both worlds and wait for current 3D operations to finish.\"));\n"
    "        return false;\n"
    "    }\n"
    "    const QString cache = QStandardPaths::writableLocation(QStandardPaths::CacheLocation);\n"
    "    if (cache.isEmpty() || !QDir().mkpath(cache)) {\n"
    "        notifications_.error(tr(\"Could not prepare a temporary structure file.\"));\n"
    "        return false;\n"
    "    }\n"
    "    const QUrl output = QUrl::fromLocalFile(QDir(cache).filePath(\n"
    "        QStringLiteral(\"source-selection-%1.mcstructure\").arg(QUuid::createUuid().toString(QUuid::WithoutBraces))));\n"
    "    const auto connection = std::make_shared<QMetaObject::Connection>();\n"
    "    *connection = connect(sourceVoxel, &BlockVolumeController::exportFinished, this,\n"
    "        [this, destination = QPointer<WorldSession>(destination), output, connection](const QUrl&, const QString& error) {\n"
    "            QObject::disconnect(*connection);\n"
    "            if (!error.isEmpty()) {\n"
    "                QFile::remove(output.toLocalFile());\n"
    "                notifications_.error(tr(\"Could not export the selected source area.\"), {}, error);\n"
    "                return;\n"
    "            }\n"
    "            if (!destination || !destination->ready()) {\n"
    "                QFile::remove(output.toLocalFile());\n"
    "                notifications_.error(tr(\"The destination preview could not accept the selected area.\"));\n"
    "                return;\n"
    "            }\n"
    "            auto* destinationVoxel = destination->voxelView();\n"
    "            const auto previewCleanup = std::make_shared<QMetaObject::Connection>();\n"
    "            const auto failureCleanup = std::make_shared<QMetaObject::Connection>();\n"
    "            *previewCleanup = connect(destinationVoxel, &BlockVolumeController::importPreviewChanged, this,\n"
    "                [destinationVoxel, output, previewCleanup, failureCleanup] {\n"
    "                    if (!destinationVoxel->importPreviewActive()) return;\n"
    "                    QObject::disconnect(*previewCleanup);\n"
    "                    QObject::disconnect(*failureCleanup);\n"
    "                    QFile::remove(output.toLocalFile());\n"
    "                });\n"
    "            *failureCleanup = connect(destinationVoxel, &BlockVolumeController::importFailed, this,\n"
    "                [output, previewCleanup, failureCleanup](const QString&) {\n"
    "                    QObject::disconnect(*previewCleanup);\n"
    "                    QObject::disconnect(*failureCleanup);\n"
    "                    QFile::remove(output.toLocalFile());\n"
    "                });\n"
    "            if (!destinationVoxel->importStructure(output)) {\n"
    "                QObject::disconnect(*previewCleanup);\n"
    "                QObject::disconnect(*failureCleanup);\n"
    "                QFile::remove(output.toLocalFile());\n"
    "                notifications_.error(tr(\"The destination preview could not accept the selected area.\"));\n"
    "                return;\n"
    "            }\n"
    "            const int index = sessions_.sessions()->indexOf(destination);\n"
    "            if (index >= 0) sessions_.setActiveIndex(index);\n"
    "            destination->setWorkspaceRoute(QStringLiteral(\"voxel\"));\n"
    "            notifications_.info(tr(\"Selected area sent to the destination. Adjust its XYZ placement, then confirm the import.\"));\n"
    "            emit sourceDestinationAvailableChanged();\n"
    "        });\n"
    "    const StructureExportOptions options{.includeEntities = includeEntities, .includeAir = includeAir,\n"
    "                                          .includeStructureVoid = includeStructureVoid, .useNewFormat = useNewFormat};\n"
    "    if (!sourceVoxel->exportMcstructure(output, minimum, maximum, options)) {\n"
    "        QObject::disconnect(*connection);\n"
    "        QFile::remove(output.toLocalFile());\n"
    "        notifications_.warning(tr(\"Could not start source-area export. Enable a valid selection and wait for current operations to finish.\"));\n"
    "        return false;\n"
    "    }\n"
    "    return true;\n"
    "}\n\n"
    "void AppController::openFile(const QUrl& url) {\n",
)
# Add a handoff action only on a source session that has a live destination.
replace_once(
    "src/qml/VoxelStructureSection.qml",
    "    signal importWorldRequested\n",
    "    signal importWorldRequested\n    signal sendSelectionRequested\n",
)
replace_once(
    "src/qml/VoxelStructureSection.qml",
    "        RowLayout {\n            Layout.fillWidth: true\n            Layout.minimumWidth: 0\n            visible: section.importPreviewActive\n",
    "        RowLayout {\n"
    "            objectName: \"voxelSendSelectionActionRow\"\n"
    "            Layout.fillWidth: true\n"
    "            Layout.minimumWidth: 0\n"
    "            visible: !section.editingEnabled && App.sourceDestinationAvailable\n"
    "            AppButton {\n"
    "                Layout.fillWidth: true\n"
    "                compact: true\n"
    "                text: qsTr(\"Send selected area to destination\")\n"
    "                enabled: section.operationsEnabled && section.selectionEnabled\n"
    "                onClicked: section.sendSelectionRequested()\n"
    "            }\n"
    "        }\n\n"
    "        RowLayout {\n"
    "            Layout.fillWidth: true\n"
    "            Layout.minimumWidth: 0\n"
    "            visible: section.importPreviewActive\n",
)
replace_once(
    "src/qml/VoxelPreview.qml",
    "                    importPreviewActive: root.importPreviewActive\n                    enabled: root.sectionsEnabled\n",
    "                    importPreviewActive: root.importPreviewActive\n"
    "                    importSize: root.controller ? root.controller.importSize : Qt.vector3d(0, 0, 0)\n"
    "                    enabled: root.sectionsEnabled\n",
)
replace_once(
    "src/qml/VoxelPreview.qml",
    "                    onImportWorldRequested: root.chooseSourceWorld()\n",
    "                    onImportWorldRequested: root.chooseSourceWorld()\n"
    "                    onSendSelectionRequested: App.sendSourceSelectionToDestination(camera.selectionMinimum, camera.selectionMaximum, structureSection.includeEntities, structureSection.includeAir, structureSection.includeStructureVoid, structureSection.newFormat)\n",
)
replace_once(
    "src/qml/VoxelPreview.qml",
    "    Connections {\n        target: root.controller\n        function onImportPreviewChanged() {\n",
    "    Component.onCompleted: {\n"
    "        if (root.importPreviewActive && root.controller)\n"
    "            root.camera.activateImportSelection(root.controller.importSize)\n"
    "    }\n\n"
    "    Connections {\n"
    "        target: root.controller\n"
    "        function onImportPreviewChanged() {\n",
)

print("Direct selected-region handoff to the open destination session integrated.")
