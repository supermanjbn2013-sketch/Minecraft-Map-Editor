#!/usr/bin/env python3
"""Place .mcstructure at the 2D map center cursor with editable XYZ and 2D/3D switching."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"

def replace_once(path, old, new):
    target = UP / path
    source = target.read_text(encoding="utf-8")
    if new in source:
        return
    if old not in source:
        raise SystemExit(f"Patch context not found in {path}: {old[:180]!r}")
    target.write_text(source.replace(old, new, 1), encoding="utf-8")

# A dedicated setter moves the locked import preview without changing its dimensions.
replace_once("src/include/model/voxelviewstate.h",
    "    bool activateImportSelection(const QVector3D& size);\n",
    "    bool setImportPosition(const QVector3D& minimum);\n    bool activateImportSelection(const QVector3D& size);\n")

replace_once("src/model/voxelviewstate.cpp",
    "bool VoxelViewState::activateImportSelection(const QVector3D& size) {\n",
    """bool VoxelViewState::setImportPosition(const QVector3D& minimum) {
    if (!selection_locked_ || !selection_.enabled || !selection_.bounds.is_valid()) return false;
    const auto& current = selection_.bounds;
    const int sizeX = current.max_pos.x - current.min_pos.x;
    const int sizeY = current.max_pos.y - current.min_pos.y;
    const int sizeZ = current.max_pos.z - current.min_pos.z;
    if (sizeX <= 0 || sizeY <= 0 || sizeZ <= 0) return false;
    const bl::block_pos nextMinimum{qRound(minimum.x()), qRound(minimum.y()), qRound(minimum.z())};
    const auto next = bl::block_box::from_min_and_size(nextMinimum, sizeX, sizeY, sizeZ);
    if (!next.is_valid()) return false;
    if (next.min_pos == current.min_pos && next.max_pos == current.max_pos) return false;
    selection_.bounds = next;
    selection_.active = VoxelSelectionHandle::None;
    selection_drag_ = {};
    return true;
}

bool VoxelViewState::activateImportSelection(const QVector3D& size) {
""")

replace_once("src/qml/voxelquickitem.h",
    "    Q_INVOKABLE void setSelectionBounds(const QVector3D& minimum, const QVector3D& maximum, bool allowOutside = false);\n",
    "    Q_INVOKABLE void setSelectionBounds(const QVector3D& minimum, const QVector3D& maximum, bool allowOutside = false);\n    Q_INVOKABLE void setImportPosition(const QVector3D& minimum);\n")

import re
quick_item_cpp = UP / "src/qml/voxelquickitem.cpp"
quick_item_source = quick_item_cpp.read_text(encoding="utf-8")
setter = """void VoxelQuickItem::setImportPosition(const QVector3D& minimum) {
    if (!view_state_.setImportPosition(minimum)) return;
    emit selectionChanged();
    emit selectionInteractionChanged();
    update();
}"""
pattern = r"void VoxelQuickItem::setImportPosition\\(const QVector3D& minimum\\)\\s*\\{.*?\\n\\}"
if re.search(pattern, quick_item_source, re.S):
    quick_item_source = re.sub(pattern, setter, quick_item_source, count=1, flags=re.S)
else:
    anchor = "void VoxelQuickItem::activateImportSelection(const QVector3D& size) {"
    if anchor not in quick_item_source:
        raise SystemExit("Could not find VoxelQuickItem import activation anchor")
    quick_item_source = quick_item_source.replace(anchor, setter + "\\n\\n" + anchor, 1)
quick_item_cpp.write_text(quick_item_source, encoding="utf-8")


# Add editable destination XYZ values while the structure import preview is active.
replace_once("src/qml/VoxelSelectionSection.qml",
    """    component AxisCaption: Text {
        color: Theme.muted
        font.pixelSize: Theme.fontSmall
    }
""",
    """    component AxisCaption: Text {
        color: Theme.muted
        font.pixelSize: Theme.fontSmall
    }

    component ImportPlacementCoordinate: AppSpinBox {
        required property int axis
        readonly property int worldOrigin: section.worldOrigin[axis]
        readonly property int localValue: section.axisValue(section.camera.selectionMinimum, axis)
        Layout.fillWidth: true
        Layout.minimumWidth: 0
        Layout.preferredWidth: 110
        from: -2147483647
        to: 2147483647
        value: worldOrigin + localValue
        onValueModified: {
            const current = section.camera.selectionMinimum
            let x = current.x
            let y = current.y
            let z = current.z
            if (axis === 0) x = value - section.worldOrigin[0]
            else if (axis === 1) y = value - section.worldOrigin[1]
            else z = value - section.worldOrigin[2]
            section.camera.setImportPosition(Qt.vector3d(x, y, z))
        }
        Accessible.name: qsTr("Destination ") + ["X", "Y", "Z"][axis]
    }
""")

replace_once("src/qml/VoxelSelectionSection.qml",
    """        GridLayout {
            objectName: "voxelSelectionCoordinates"
""",
    """        GridLayout {
            objectName: "voxelImportPlacementCoordinates"
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            visible: section.importPreviewActive
            columns: 4
            columnSpacing: Theme.gapSmall
            rowSpacing: Theme.gapSmall

            AxisCaption { text: qsTr("Place at") }
            Repeater {
                model: ["X", "Y", "Z"]
                delegate: AxisCaption {
                    required property string modelData
                    Layout.fillWidth: true
                    Layout.minimumWidth: 0
                    text: modelData
                    horizontalAlignment: Text.AlignHCenter
                }
            }

            AxisCaption { text: qsTr("XYZ") }
            Repeater {
                model: 3
                delegate: ImportPlacementCoordinate {
                    required property int index
                    axis: index
                    objectName: "voxelImportPosition" + ["X", "Y", "Z"][axis]
                }
            }
        }

        GridLayout {
            objectName: "voxelSelectionCoordinates"
""")

# The map cursor position is in world coordinates; the 3D scene uses model-local coordinates.
replace_once("src/qml/VoxelPreview.qml",
    "    readonly property var camera: viewport.camera\n",
    "    readonly property var camera: viewport.camera\n    property var initialPlacementPosition: null\n    property bool placementAppliedForCurrentImport: false\n    signal placementApplied\n    signal mapViewRequested\n    onInitialPlacementPositionChanged: placementAppliedForCurrentImport = false\n")

replace_once("src/qml/VoxelPreview.qml",
    """        function onImportPreviewChanged() {
            if (root.importPreviewActive)
                root.camera.activateImportSelection(root.controller.importSize)
            else
                root.camera.deactivateImportSelection()
        }""",
    """        function onImportPreviewChanged() {
            if (root.importPreviewActive) {
                root.camera.activateImportSelection(root.controller.importSize)
                if (root.initialPlacementPosition !== null && !root.placementAppliedForCurrentImport) {
                    const target = root.initialPlacementPosition
                    root.camera.setImportPosition(Qt.vector3d(target.x - root.camera.modelOrigin.x,
                                                              target.y - root.camera.modelOrigin.y,
                                                              target.z - root.camera.modelOrigin.z))
                    root.placementAppliedForCurrentImport = true
                    root.placementApplied()
                }
            } else {
                root.camera.deactivateImportSelection()
                root.placementAppliedForCurrentImport = false
            }
        }""")

replace_once("src/qml/VoxelPreview.qml",
    """                width: controlsToggle.width + Theme.gapSmall * 2
                height: controlsToggle.height + Theme.gapSmall * 2

                AppIconButton {
                    id: controlsToggle
                    objectName: "voxelControlsToggle"
                    anchors.centerIn: parent
                    iconName: root.controlsVisible ? "caret_down" : "caret_up"
                    label: root.controlsVisible ? qsTr("Hide controls panel") : qsTr("Show controls panel")
                    onClicked: root.controlsVisible = !root.controlsVisible
                }""",
    """                width: controlsToolbarRow.implicitWidth + Theme.gapSmall * 2
                height: controlsToolbarRow.height + Theme.gapSmall * 2

                Row {
                    id: controlsToolbarRow
                    x: Theme.gapSmall
                    height: Theme.touch ? Theme.controlHeight : 34
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: Theme.gapTiny

                    AppIconButton {
                        objectName: "voxelReturnTo2D"
                        iconName: "map"
                        label: qsTr("Return to 2D map")
                        onClicked: root.mapViewRequested()
                    }

                    AppIconButton {
                        id: controlsToggle
                        objectName: "voxelControlsToggle"
                        iconName: root.controlsVisible ? "caret_down" : "caret_up"
                        label: root.controlsVisible ? qsTr("Hide controls panel") : qsTr("Show controls panel")
                        onClicked: root.controlsVisible = !root.controlsVisible
                    }
                }""")

# Pass the one-shot cursor destination into the 3D preview.
replace_once("src/qml/VoxelOverviewPanel.qml",
    "    property var controller\n",
    "    property var controller\n    property var initialPlacementPosition: null\n    signal placementApplied\n")
replace_once("src/qml/VoxelOverviewPanel.qml",
    """                AppIconButton {
                    iconName: "close"
                    label: qsTr("Close 3D view")
                    buttonSize: Theme.iconButtonSmallSize
                    onClicked: root.closeRequested()
                }""",
    """                AppIconButton {
                    iconName: "map"
                    label: qsTr("Return to 2D map")
                    buttonSize: Theme.iconButtonSmallSize
                    onClicked: root.closeRequested()
                }""")
replace_once("src/qml/VoxelOverviewPanel.qml",
    """            controller: root.controller
        }""",
    """            controller: root.controller
            initialPlacementPosition: root.initialPlacementPosition
            onPlacementApplied: root.placementApplied()
            onMapViewRequested: root.closeRequested()
        }""")

# Add a map-mode .mcstructure picker. It captures the exact center-cursor block and
# waits until the destination 3D area is loaded before opening the structure preview.
replace_once("src/qml/WorldWorkspace.qml",
    "    property var pendingChunkOpen: null\n",
    "    property var pendingChunkOpen: null\n    property var pendingStructureUrl: null\n    property var pendingStructurePlacementPosition: null\n")

replace_once("src/qml/WorldWorkspace.qml",
    "    signal saveRequested\n",
    """    signal saveRequested

    FileUrlDialog {
        id: mapStructureImportDialog
        objectName: "mapCursorStructureImportDialog"
        title: qsTr("Choose MCStructure to paste at the center cursor")
        fileMode: FileDialog.OpenFile
        nameFilters: FileDialogSupport.mcstructureFilters
        onAccepted: workspace.requestStructureAtMapCursor(selectedUrl)
    }
""")

replace_once("src/qml/WorldWorkspace.qml",
    "    function openVoxelView() {\n",
    """    function requestStructureAtMapCursor(url) {
        if (!mapController || !session || !session.voxelView || !url || url.toString().length === 0)
            return
        const info = mapController.blockInfoAt(Qt.point(canvas.width / 2, canvas.height / 2))
        const x = Number(info.blockX)
        const z = Number(info.blockZ)
        const groundY = Number(info.altitude)
        if (!Number.isFinite(x) || !Number.isFinite(z) || !Number.isFinite(groundY)) {
            App.notifications.error(qsTr("Could not read the center cursor"), "",
                                    qsTr("Move the map until the center cursor is over loaded terrain, then try again."))
            return
        }
        pendingStructurePlacementPosition = Qt.vector3d(x, Math.floor(groundY) + 1, z)
        pendingStructureUrl = url
        // The 3D loader normally prefers highlighted chunks. Cursor placement
        // instead loads the current map viewport, which contains the cursor.
        canvas.clearMapSelection()
        openVoxelView()
        Qt.callLater(tryStartCursorStructureImport)
    }

    function tryStartCursorStructureImport() {
        if (!pendingStructureUrl || !session || !session.voxelView)
            return
        const voxel = session.voxelView
        if (!voxel.hasVoxelModel || voxel.busy)
            return
        const url = pendingStructureUrl
        pendingStructureUrl = null
        if (!voxel.importStructure(url)) {
            pendingStructureUrl = url
            App.notifications.error(qsTr("Could not start MCStructure paste"), "",
                                    qsTr("Wait for the 3D area to finish loading, then try again."))
        }
    }

    function openVoxelView() {
""")

replace_once("src/qml/WorldWorkspace.qml",
    "    onSessionChanged: restoreSessionState()\n",
    """    Connections {
        target: workspace.session ? workspace.session.voxelView : null
        function onVoxelChanged() { workspace.tryStartCursorStructureImport() }
    }

    onSessionChanged: restoreSessionState()
""")

replace_once("src/qml/WorldWorkspace.qml",
    """                    AppIconButton {
                        id: mapFilterButton
                        iconName: "filter"
                        label: qsTr("Map filters")
                        selected: workspace.mapFilterPanelOpen
                        onClicked: workspace.toggleMapFilterPanel()
                    }""",
    """                    AppIconButton {
                        id: mapFilterButton
                        iconName: "filter"
                        label: qsTr("Map filters")
                        selected: workspace.mapFilterPanelOpen
                        onClicked: workspace.toggleMapFilterPanel()
                    }

                    AppIconButton {
                        objectName: "mapPasteStructureAtCursor"
                        iconName: "structure"
                        label: qsTr("Paste MCStructure at center cursor")
                        enabled: !!workspace.session && !!workspace.session.voxelView
                                 && !workspace.session.voxelView.busy && !workspace.importPending
                        onClicked: mapStructureImportDialog.open()
                    }""")

replace_once("src/qml/WorldWorkspace.qml",
    """                    controller: workspace.session ? workspace.session.voxelView : null
                    onCloseRequested: workspace.childPages.pop()
                }""",
    """                    controller: workspace.session ? workspace.session.voxelView : null
                    initialPlacementPosition: workspace.pendingStructurePlacementPosition
                    onPlacementApplied: workspace.pendingStructurePlacementPosition = null
                    onCloseRequested: workspace.childPages.pop()
                }""")

print("Added map-center MCStructure paste, one-shot cursor placement, editable XYZ, and explicit 2D/3D switching.")
