#!/usr/bin/env python3
"""Add a protected source-world session entry point for cross-world region extraction.

The source .mcworld is extracted to the app's internal import area by the existing
streaming importer. Its opened session is marked read-only: map editing is blocked,
Save is hidden/disabled, and WorldSession refuses commits. The destination session
remains independently editable.
"""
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


# Also lock global NBT editors and their structure-preview controllers in
# source sessions; this prevents metadata edits from becoming dirty in memory.
replace_once(
    "src/include/controller/globaldatacontroller.h",
    "    void start(AsyncLevelLoader* loader, bl::nbt::compound_tag* level_dat_root);\n",
    "    void setReadOnly(bool value);\n"
    "    void start(AsyncLevelLoader* loader, bl::nbt::compound_tag* level_dat_root);\n",
)
replace_once(
    "src/include/controller/globaldatacontroller.h",
    "    std::vector<OverlayRect> village_rects_;\n",
    "    std::vector<OverlayRect> village_rects_;\n    bool read_only_{false};\n",
)
replace_once(
    "src/controller/globaldatacontroller.cpp",
    "    map_preview_ = std::make_unique<MapItemController>(document_);\n",
    "    map_preview_ = std::make_unique<MapItemController>(document_);\n",
)
replace_once(
    "src/controller/globaldatacontroller.cpp",
    "    structure_preview_ = std::make_unique<BlockVolumeController>(std::make_unique<McstructureVolumeSource>(), context_);\n",
    "    structure_preview_ = std::make_unique<BlockVolumeController>(std::make_unique<McstructureVolumeSource>(), context_);\n"
    "    structure_preview_->setReadOnlySource(document_->readOnly());\n",
)
replace_once(
    "src/controller/globaldatacontroller.cpp",
    "GlobalNbtSection* GlobalDataController::addSection(std::unique_ptr<GlobalNbtSection> section) {\n"
    "    auto* section_ptr = section.get();\n",
    "GlobalNbtSection* GlobalDataController::addSection(std::unique_ptr<GlobalNbtSection> section) {\n"
    "    auto* section_ptr = section.get();\n"
    "    if (read_only_) {\n"
    "        if (auto* document = section_ptr->document()) document->setReadOnly(true);\n"
    "        if (auto* preview = section_ptr->structurePreview()) preview->setReadOnlySource(true);\n"
    "    }\n",
)
replace_once(
    "src/controller/globaldatacontroller.cpp",
    "void GlobalDataController::start(AsyncLevelLoader* loader, bl::nbt::compound_tag* level_dat_root) {\n",
    "void GlobalDataController::setReadOnly(bool value) {\n"
    "    if (read_only_ == value) return;\n"
    "    read_only_ = value;\n"
    "    for (const auto& section : sections_storage_) {\n"
    "        if (auto* document = section->document()) document->setReadOnly(value);\n"
    "        if (auto* preview = section->structurePreview()) preview->setReadOnlySource(value);\n"
    "    }\n"
    "}\n\n"
    "void GlobalDataController::start(AsyncLevelLoader* loader, bl::nbt::compound_tag* level_dat_root) {\n",
)
# Protect chunk-editor NBT documents and hardcoded-spawn-area edits too.
replace_once(
    "src/include/controller/chunkeditorcontroller.h",
    "    Q_PROPERTY(bool hasChunk READ hasChunk NOTIFY chunkChanged)\n",
    "    Q_PROPERTY(bool hasChunk READ hasChunk NOTIFY chunkChanged)\n"
    "    Q_PROPERTY(bool readOnlySource READ readOnlySource NOTIFY readOnlySourceChanged)\n",
)
replace_once(
    "src/include/controller/chunkeditorcontroller.h",
    "    void setLoader(AsyncLevelLoader* loader);\n",
    "    void setLoader(AsyncLevelLoader* loader);\n    void setReadOnlySource(bool value);\n"
    "    [[nodiscard]] bool readOnlySource() const { return read_only_source_; }\n",
)
replace_once(
    "src/include/controller/chunkeditorcontroller.h",
    "    void chunkChanged();\n",
    "    void chunkChanged();\n    void readOnlySourceChanged();\n",
)
replace_once(
    "src/include/controller/chunkeditorcontroller.h",
    "    bool hsa_dirty_{false};\n",
    "    bool hsa_dirty_{false};\n    bool read_only_source_{false};\n",
)
replace_once(
    "src/controller/chunkeditorcontroller.cpp",
    "void ChunkEditorController::setLoader(AsyncLevelLoader* loader) {\n",
    "void ChunkEditorController::setReadOnlySource(bool value) {\n"
    "    if (read_only_source_ == value) return;\n"
    "    read_only_source_ = value;\n"
    "    entities_document_.setReadOnly(value);\n"
    "    block_entities_document_.setReadOnly(value);\n"
    "    pending_ticks_document_.setReadOnly(value);\n"
    "    emit readOnlySourceChanged();\n"
    "}\n\n"
    "void ChunkEditorController::setLoader(AsyncLevelLoader* loader) {\n",
)
replace_once(
    "src/controller/chunkeditorcontroller.cpp",
    "    if (!has_chunk_ || !supportedHsaType(static_cast<bl::HSAType>(type))",
    "    if (read_only_source_ || !has_chunk_ || !supportedHsaType(static_cast<bl::HSAType>(type))",
)
replace_once(
    "src/controller/chunkeditorcontroller.cpp",
    "    if (!has_chunk_ || index < 0 || index >= static_cast<int>(hsa_areas_.size()) || minX > maxX",
    "    if (read_only_source_ || !has_chunk_ || index < 0 || index >= static_cast<int>(hsa_areas_.size()) || minX > maxX",
)
replace_once(
    "src/controller/chunkeditorcontroller.cpp",
    "    if (!has_chunk_ || index < 0 || index >= static_cast<int>(hsa_areas_.size())) return false;\n"
    "    if (!supportedHsaType(static_cast<bl::HSAType>(type))) return false;\n",
    "    if (read_only_source_ || !has_chunk_ || index < 0 || index >= static_cast<int>(hsa_areas_.size())) return false;\n"
    "    if (!supportedHsaType(static_cast<bl::HSAType>(type))) return false;\n",
)
replace_once(
    "src/controller/chunkeditorcontroller.cpp",
    "bool ChunkEditorController::removeHsa(int index) {\n    if (!has_chunk_",
    "bool ChunkEditorController::removeHsa(int index) {\n    if (read_only_source_ || !has_chunk_",
)
replace_once(
    "src/controller/chunkeditorcontroller.cpp",
    "bool ChunkEditorController::saveToCache() {\n    if (!dirty()) return true;\n",
    "bool ChunkEditorController::saveToCache() {\n    if (read_only_source_) return false;\n    if (!dirty()) return true;\n",
)
# WorldSession: make source status explicit and enforce it in the save/edit boundary.
# Numeric X/Y/Z placement for an imported preview. The selection remains a
# fixed-size box while its origin is adjusted; the bounds are clamped so the
# destination import cannot exceed the loaded 3D area.
replace_once(
    "src/include/model/voxelviewstate.h",
    "    bool activateImportSelection(const QVector3D& size);\n",
    "    bool setImportPosition(const QVector3D& minimum, const QVector3D& modelSize);\n"
    "    bool activateImportSelection(const QVector3D& size);\n",
)
replace_once(
    "src/model/voxelviewstate.cpp",
    "bool VoxelViewState::activateImportSelection(const QVector3D& size) {\n",
    "bool VoxelViewState::setImportPosition(const QVector3D& minimum, const QVector3D& modelSize) {\n"
    "    if (!selection_locked_ || !selection_.bounds.is_valid()) return false;\n"
    "    if (!std::isfinite(minimum.x()) || !std::isfinite(minimum.y()) || !std::isfinite(minimum.z())) return false;\n"
    "    const auto size = selection_.bounds.max_pos - selection_.bounds.min_pos;\n"
    "    const bl::block_box requested{{qRound(minimum.x()), qRound(minimum.y()), qRound(minimum.z())},\n"
    "                                   {qRound(minimum.x()) + size.x, qRound(minimum.y()) + size.y, qRound(minimum.z()) + size.z}};\n"
    "    const auto bounds = voxel_selection::clamp(requested, modelSize);\n"
    "    if (!bounds.is_valid() || bounds.size_x() != size.x || bounds.size_y() != size.y || bounds.size_z() != size.z ||\n"
    "        (bounds.min_pos == selection_.bounds.min_pos && bounds.max_pos == selection_.bounds.max_pos)) return false;\n"
    "    selection_.bounds = bounds;\n"
    "    selection_.active = VoxelSelectionHandle::None;\n"
    "    selection_drag_ = {};\n"
    "    return true;\n"
    "}\n\n"
    "bool VoxelViewState::activateImportSelection(const QVector3D& size) {\n",
)
replace_once(
    "src/qml/voxelquickitem.h",
    "    Q_INVOKABLE void activateImportSelection(const QVector3D& size);\n",
    "    Q_INVOKABLE void setImportPosition(const QVector3D& minimum);\n"
    "    Q_INVOKABLE void activateImportSelection(const QVector3D& size);\n",
)
replace_once(
    "src/qml/voxelquickitem.cpp",
    "void VoxelQuickItem::activateImportSelection(const QVector3D& size) {\n",
    "void VoxelQuickItem::setImportPosition(const QVector3D& minimum) {\n"
    "    if (!scene_ || !view_state_.setImportPosition(minimum, scene_->modelSize)) return;\n"
    "    emit selectionChanged();\n"
    "}\n\n"
    "void VoxelQuickItem::activateImportSelection(const QVector3D& size) {\n",
)
replace_once(
    "src/qml/VoxelSelectionSection.qml",
    "    property bool importPreviewActive: false\n",
    "    property bool importPreviewActive: false\n    property vector3d importSize: Qt.vector3d(0, 0, 0)\n",
)
replace_once(
    "src/qml/VoxelSelectionSection.qml",
    "    component AxisCaption: Text {\n",
    "    component ImportPositionCoordinate: AppSpinBox {\n"
    "        required property int axis\n"
    "        readonly property int origin: section.worldOrigin[axis]\n"
    "        readonly property int lower: section.axisValue(section.camera.selectionMinimum, axis)\n"
    "        readonly property int available: Math.round(section.axisValue(section.camera.modelSize, axis) -\n"
    "                                                       section.axisValue(section.importSize, axis))\n"
    "        Layout.fillWidth: true\n"
    "        Layout.minimumWidth: 0\n"
    "        Layout.preferredWidth: 110\n"
    "        from: origin\n"
    "        to: Math.max(from, origin + available)\n"
    "        value: Math.max(from, Math.min(to, origin + lower))\n"
    "        onValueModified: {\n"
    "            const current = section.camera.selectionMinimum\n"
    "            const next = [current.x, current.y, current.z]\n"
    "            next[axis] = value - origin\n"
    "            section.camera.setImportPosition(Qt.vector3d(next[0], next[1], next[2]))\n"
    "        }\n"
    "        Accessible.name: qsTr(\"Placement\") + \" \" + [\"X\", \"Y\", \"Z\"][axis]\n"
    "    }\n\n"
    "    component AxisCaption: Text {\n",
)
replace_once(
    "src/qml/VoxelSelectionSection.qml",
    "        }\n    }\n}\n",
    "        }\n\n"
    "        GridLayout {\n"
    "            objectName: \"voxelImportPlacementCoordinates\"\n"
    "            Layout.fillWidth: true\n"
    "            Layout.minimumWidth: 0\n"
    "            visible: section.importPreviewActive\n"
    "            columns: 4\n"
    "            columnSpacing: Theme.gapSmall\n"
    "            rowSpacing: Theme.gapSmall\n"
    "            Item {}\n"
    "            Repeater {\n"
    "                model: [\"X\", \"Y\", \"Z\"]\n"
    "                delegate: AxisCaption {\n"
    "                    required property string modelData\n"
    "                    Layout.fillWidth: true\n"
    "                    Layout.minimumWidth: 0\n"
    "                    text: modelData\n"
    "                    horizontalAlignment: Text.AlignHCenter\n"
    "                }\n"
    "            }\n"
    "            AxisCaption { text: qsTr(\"Place at\") }\n"
    "            Repeater {\n"
    "                model: 3\n"
    "                delegate: ImportPositionCoordinate {\n"
    "                    required property int index\n"
    "                    axis: index\n"
    "                    objectName: \"voxelImportPosition\" + [\"X\", \"Y\", \"Z\"][axis]\n"
    "                }\n"
    "            }\n"
    "        }\n"
    "    }\n"
    "}\n",
)
# The 3D editor must also become view/export-only in a source session.
replace_once(
    "src/include/controller/blockvolumecontroller.h",
    '    Q_PROPERTY(bool blockVolumeEditingEnabled READ blockVolumeEditingEnabled CONSTANT)\n',
    '    Q_PROPERTY(bool blockVolumeEditingEnabled READ blockVolumeEditingEnabled NOTIFY editingEnabledChanged)\n',
)
replace_once(
    "src/include/controller/blockvolumecontroller.h",
    '    void setLoader(AsyncLevelLoader* loader);\n',
    '    void setLoader(AsyncLevelLoader* loader);\n'
    '    void setReadOnlySource(bool value);\n',
)
replace_once(
    "src/include/controller/blockvolumecontroller.h",
    '    [[nodiscard]] bool blockVolumeEditingEnabled() const { return source_ && source_->blockEditingEnabled(); }\n',
    '    [[nodiscard]] bool blockVolumeEditingEnabled() const { return source_ && source_->blockEditingEnabled() && !read_only_source_; }\n',
)
replace_once(
    "src/include/controller/blockvolumecontroller.h",
    '    void operationChanged();\n',
    '    void operationChanged();\n    void editingEnabledChanged();\n',
)
replace_once(
    "src/include/controller/blockvolumecontroller.h",
    '    QString error_;\n',
    '    QString error_;\n    bool read_only_source_{false};\n',
)
replace_once(
    "src/controller/blockvolumecontroller.cpp",
    '    if (!source_ || !volume_ || !import_volume_ || busy()) return false;\n',
    '    if (!blockVolumeEditingEnabled() || !source_ || !volume_ || !import_volume_ || busy()) return false;\n',
)
replace_once(
    "src/controller/blockvolumecontroller.cpp",
    'void BlockVolumeController::setLoader(AsyncLevelLoader* loader) {\n',
    'void BlockVolumeController::setReadOnlySource(bool value) {\n'
    '    if (read_only_source_ == value) return;\n'
    '    read_only_source_ = value;\n'
    '    emit editingEnabledChanged();\n'
    '}\n\n'
    'void BlockVolumeController::setLoader(AsyncLevelLoader* loader) {\n',
)
replace_once(
    "src/include/controller/worldsession.h",
    '    Q_PROPERTY(bool canSave READ canSave NOTIFY canSaveChanged)\n',
    '    Q_PROPERTY(bool canSave READ canSave NOTIFY canSaveChanged)\n'
    '    Q_PROPERTY(bool readOnlySource READ readOnlySource NOTIFY readOnlySourceChanged)\n',
)
replace_once(
    "src/include/controller/worldsession.h",
    '    bool canSave() const { return ready() && !saving() && !voxel_view_.busy() && !voxel_view_.importPreviewActive(); }\n',
    '    bool canSave() const { return !read_only_source_ && ready() && !saving() && !voxel_view_.busy() && !voxel_view_.importPreviewActive(); }\n'
    '    bool readOnlySource() const { return read_only_source_; }\n'
    '    void setReadOnlySource(bool value);\n',
)
replace_once(
    "src/include/controller/worldsession.h",
    '    void canSaveChanged();\n',
    '    void canSaveChanged();\n    void readOnlySourceChanged();\n',
)
replace_once(
    "src/include/controller/worldsession.h",
    '    bool closing_{false};\n',
    '    bool closing_{false};\n    bool read_only_source_{false};\n',
)
replace_once(
    "src/include/controller/worldsession.h",
    '    [[nodiscard]] bool titleBarSaveVisible() const override { return true; }\n',
    '    [[nodiscard]] bool titleBarSaveVisible() const override { return !read_only_source_; }\n',
)
replace_once(
    "src/controller/worldsession.cpp",
    '    const auto refreshVoxelEditingState = [this] {\n',
    '    const auto refreshVoxelEditingState = [this] {\n',
)
replace_once(
    "src/controller/worldsession.cpp",
    '        map_controller_.setEditingBlocked(closing_ || saving() || (voxel_view_.busy() && !voxel_view_.loading()) ||\n'
    '                                          voxel_view_.importPreviewActive());\n',
    '        map_controller_.setEditingBlocked(read_only_source_ || closing_ || saving() ||\n'
    '                                          (voxel_view_.busy() && !voxel_view_.loading()) || voxel_view_.importPreviewActive());\n',
)
replace_once(
    "src/controller/worldsession.cpp",
    '    map_controller_.setLevelLoader(loader_.get());\n',
    '    map_controller_.setLevelLoader(loader_.get());\n'
    '    map_controller_.setEditingBlocked(read_only_source_);\n',
)
replace_once(
    "src/controller/worldsession.cpp",
    'bool WorldSession::commit() {\n    if (closing_ || saving()) return false;\n',
    'bool WorldSession::commit() {\n'
    '    if (read_only_source_) {\n'
    '        emit saveFailed(tr("This source world is read-only. Switch back to the destination world to apply changes."));\n'
    '        return true;\n'
    '    }\n'
    '    if (closing_ || saving()) return false;\n',
)
replace_once(
    "src/controller/worldsession.cpp",
    'void WorldSession::setState(State state) {\n',
    'void WorldSession::setReadOnlySource(bool value) {\n'
    '    if (read_only_source_ == value) return;\n'
    '    read_only_source_ = value;\n'
    '    voxel_view_.setReadOnlySource(read_only_source_);\n    global_data_.setReadOnly(read_only_source_);\n    chunk_editor_.setReadOnlySource(read_only_source_);\n    if (read_only_source_) map_controller_.setEditingBlocked(true);\n'
    '    else map_controller_.setEditingBlocked(closing_ || saving());\n'
    '    emit readOnlySourceChanged();\n'
    '    emit canSaveChanged();\n'
    '    emit titleBarActionsChanged();\n'
    '}\n\n'
    'void WorldSession::setState(State state) {\n',
)

# AppController: use the existing streamed .mcworld importer, then protect the
# resulting app-private source copy as a non-editable source session.
replace_once(
    "src/include/controller/appcontroller.h",
    '    Q_INVOKABLE void openMcworldFile(const QUrl& url);\n',
    '    Q_INVOKABLE void openMcworldFile(const QUrl& url);\n'
    '    Q_INVOKABLE void openSourceMcworldFile(const QUrl& url);\n',
)
replace_once(
    "src/include/controller/appcontroller.h",
    '    WorldFileCompletion world_file_completion_;\n',
    '    WorldFileCompletion world_file_completion_;\n'
    '    bool source_world_pending_{false};\n',
)
replace_once(
    "src/controller/appcontroller.cpp",
    '    if (auto* session = sessions_.openWorld(path, title)) {\n'
    '        if (auto* world = qobject_cast<WorldSession*>(session)) world->ensureTerrainData();\n'
    '        setWorkspaceOpen(true);\n'
    '    }\n',
    '    if (auto* session = sessions_.openWorld(path, title)) {\n'
    '        if (auto* world = qobject_cast<WorldSession*>(session)) {\n'
    '            world->ensureTerrainData();\n'
    '            if (source_world_pending_) {\n'
    '                world->setReadOnlySource(true);\n'
    '                world->setTitle(tr("Source: %1").arg(world->title()));\n'
    '                notifications_.info(tr("Source world opened read-only. Select an area and export it as a structure, then switch back to your destination world."));\n'
    '                source_world_pending_ = false;\n'
    '            }\n'
    '        }\n'
    '        setWorkspaceOpen(true);\n'
    '    } else if (source_world_pending_) {\n'
    '        source_world_pending_ = false;\n'
    '    }\n',
)
replace_once(
    "src/controller/appcontroller.cpp",
    'void AppController::openMcworldFile(const QUrl& url) { importWorldToInternal(url, true); }\n',
    'void AppController::openMcworldFile(const QUrl& url) { importWorldToInternal(url, true); }\n'
    'void AppController::openSourceMcworldFile(const QUrl& url) {\n'
    '    if (url.isEmpty() || !checkWorldFileOperationIdle()) return;\n'
    '    source_world_pending_ = true;\n'
    '    importWorldToInternal(url, true);\n'
    '}\n',
)
# Clear the pending flag on validation failures before an asynchronous
# extraction is started.
replace_once(
    "src/controller/appcontroller.cpp",
    '    if (url.isEmpty()) {\n'
    '        notifications_.error(tr("Import failed"), {}, tr("No source file was provided."));\n',
    '    if (url.isEmpty()) {\n'
    '        source_world_pending_ = false;\n'
    '        notifications_.error(tr("Import failed"), {}, tr("No source file was provided."));\n',
)
replace_once(
    "src/controller/appcontroller.cpp",
    '    if (source.isEmpty()) {\n'
    '        notifications_.error(tr("Import failed"), import_name, tr("The selected file location could not be identified."));\n',
    '    if (source.isEmpty()) {\n'
    '        source_world_pending_ = false;\n'
    '        notifications_.error(tr("Import failed"), import_name, tr("The selected file location could not be identified."));\n',
)
replace_once(
    "src/controller/appcontroller.cpp",
    '    if (target.isEmpty()) {\n'
    '        notifications_.error(tr("Import failed"), import_name, tr("Could not create a destination path for the imported world."));\n',
    '    if (target.isEmpty()) {\n'
    '        source_world_pending_ = false;\n'
    '        notifications_.error(tr("Import failed"), import_name, tr("Could not create a destination path for the imported world."));\n',
)

# Clear the pending mode if this specific import fails, so a later ordinary
# world is not accidentally marked read-only.
replace_once(
    "src/controller/appcontroller.cpp",
    '        [this, target, import_name](const QString& error) {\n'
    '            if (!error.isEmpty()) {\n'
    '                notifications_.error(tr("Import failed"), import_name, error);\n'
    '                return;\n'
    '            }\n'
    '            notifications_.info(tr("Import successful"));\n'
    '            openWorld(target);\n'
    '        },\n',
    '        [this, target, import_name](const QString& error) {\n'
    '            if (!error.isEmpty()) {\n'
    '                source_world_pending_ = false;\n'
    '                notifications_.error(tr("Import failed"), import_name, error);\n'
    '                return;\n'
    '            }\n'
    '            notifications_.info(tr("Import successful"));\n'
    '            openWorld(target);\n'
    '        },\n',
)

# Make the source-world action available from the destination's 3D workspace,
# so the user does not have to leave the world they intend to edit.
replace_once(
    "src/qml/VoxelStructureSection.qml",
    "    signal confirmImportRequested\n",
    "    signal confirmImportRequested\n    signal importWorldRequested\n",
)
replace_once(
    "src/qml/VoxelStructureSection.qml",
    '        RowLayout {\n'
    '            Layout.fillWidth: true\n'
    '            Layout.minimumWidth: 0\n'
    '            visible: section.importPreviewActive\n',
    '        RowLayout {\n'
    '            objectName: "voxelImportWorldActionRow"\n'
    '            Layout.fillWidth: true\n'
    '            Layout.minimumWidth: 0\n'
    '            visible: section.editingEnabled\n'
    '            AppButton {\n'
    '                Layout.fillWidth: true\n'
    '                compact: true\n'
    '                text: qsTr("Import from another world")\n'
    '                enabled: section.operationsEnabled\n'
    '                onClicked: section.importWorldRequested()\n'
    '            }\n'
    '        }\n\n'
    '        RowLayout {\n'
    '            Layout.fillWidth: true\n'
    '            Layout.minimumWidth: 0\n'
    '            visible: section.importPreviewActive\n',
)
replace_once(
    "src/qml/VoxelPreview.qml",
    '    function chooseStructureImport() {\n'
    '        if (blockVolumeEditingEnabled && operationsEnabled)\n'
    '            structureImportDialog.open()\n'
    '    }\n',
    '    function chooseStructureImport() {\n'
    '        if (blockVolumeEditingEnabled && operationsEnabled)\n'
    '            structureImportDialog.open()\n'
    '    }\n'
    '    function chooseSourceWorld() {\n'
    '        if (blockVolumeEditingEnabled && operationsEnabled)\n'
    '            sourceWorldImportDialog.open()\n'
    '    }\n',
)
replace_once(
    "src/qml/VoxelPreview.qml",
    '                    onImportRequested: root.chooseStructureImport()\n',
    '                    onImportRequested: root.chooseStructureImport()\n'
    '                    onImportWorldRequested: root.chooseSourceWorld()\n',
)
replace_once(
    "src/qml/VoxelPreview.qml",
    '    FileUrlDialog {\n'
    '        id: structureImportDialog\n',
    '    FileUrlDialog {\n'
    '        id: sourceWorldImportDialog\n'
    '        objectName: "voxelSourceWorldImportDialog"\n'
    '        title: qsTr("Choose source .mcworld")\n'
    '        fileMode: FileDialog.OpenFile\n'
    '        nameFilters: FileDialogSupport.mcworldFilters\n'
    '        onAccepted: App.openSourceMcworldFile(selectedUrl)\n'
    '    }\n\n'
    '    FileUrlDialog {\n'
    '        id: structureImportDialog\n',
)
# Add a dedicated source-world picker to the world landing screen.
replace_once(
    "src/qml/WorldListPage.qml",
    '    FileUrlDialog {\n'
    '        id: openFileDialog\n'
    '        title: qsTr("Open file")\n'
    '        fileMode: FileDialog.OpenFile\n'
    '        nameFilters: FileDialogSupport.minecraftFileFilters\n'
    '        onAccepted: App.openFile(selectedUrl)\n'
    '    }\n',
    '    FileUrlDialog {\n'
    '        id: openFileDialog\n'
    '        title: qsTr("Open file")\n'
    '        fileMode: FileDialog.OpenFile\n'
    '        nameFilters: FileDialogSupport.minecraftFileFilters\n'
    '        onAccepted: App.openFile(selectedUrl)\n'
    '    }\n\n'
    '    FileUrlDialog {\n'
    '        id: sourceWorldDialog\n'
    '        title: qsTr("Choose source .mcworld")\n'
    '        fileMode: FileDialog.OpenFile\n'
    '        nameFilters: FileDialogSupport.mcworldFilters\n'
    '        onAccepted: App.openSourceMcworldFile(selectedUrl)\n'
    '    }\n',
)
replace_once(
    "src/qml/WorldListPage.qml",
    '            }\n\n            Item {\n'
    '                width: parent.width\n'
    '                height: Math.max(worldsTitle.implicitHeight, worldsActions.height)\n',
    '            }\n\n'
    '            AppListRow {\n'
    '                width: parent.width\n'
    '                height: Theme.touch ? implicitHeight : (Theme.compact ? 64 : 68)\n'
    '                iconName: "world_list"\n'
    '                label: qsTr("Import source world")\n'
    '                detail: qsTr("Open another .mcworld read-only to extract a region")\n'
    '                onClicked: sourceWorldDialog.open()\n'
    '            }\n\n'
    '            Item {\n'
    '                width: parent.width\n'
    '                height: Math.max(worldsTitle.implicitHeight, worldsActions.height)\n',
)
print("Read-only source-world import entry point and landing-page action integrated.")
