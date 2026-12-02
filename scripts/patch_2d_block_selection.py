#!/usr/bin/env python3
"""Add exact X/Z block selection on the 2D map and hand its bounds to the 3D voxel editor."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"


def replace_once(path: str, old: str, new: str) -> None:
    target = UP / path
    source = target.read_text(encoding="utf-8")
    if new in source:
        return
    if old not in source:
        raise SystemExit(f"2D block-selection patch context not found in {path}")
    target.write_text(source.replace(old, new, 1), encoding="utf-8")


map_ui = UP / "src/qml/MapCanvas.qml"
source = map_ui.read_text(encoding="utf-8")
if "id: exactBlockSelectionOverlay" not in source:
    anchor = "    MapCoordinateLabels {"
    insert = r'''    // Exact block selection is independent from the chunk-selection tool.
    Rectangle {
        id: exactBlockSelectionToolbar
        z: 32
        anchors.top: parent.top
        anchors.right: parent.right
        anchors.margins: 12
        radius: 8
        color: Theme.surface
        border.color: Theme.outline
        opacity: 0.98
        visible: true
        width: exactBlockControls.implicitWidth + 20
        height: exactBlockControls.implicitHeight + 16

        Column {
            id: exactBlockControls
            anchors.centerIn: parent
            spacing: 6

            Row {
                spacing: 6
                Button {
                    text: exactBlockSelectionOverlay.enabled ? qsTr("Finish block selection") : qsTr("Select blocks")
                    highlighted: exactBlockSelectionOverlay.enabled
                    onClicked: {
                        exactBlockSelectionOverlay.enabled = !exactBlockSelectionOverlay.enabled
                        canvas.selectionToolActive = false
                        canvas.operationText = exactBlockSelectionOverlay.enabled
                                ? qsTr("Drag over the map to highlight exact blocks") : ""
                    }
                }
                Button {
                    text: qsTr("Clear")
                    enabled: exactBlockSelectionOverlay.hasSelection
                    onClicked: {
                        exactBlockSelectionOverlay.hasSelection = false
                        exactBlockSelectionOverlay.startBlock = Qt.point(0, 0)
                        exactBlockSelectionOverlay.endBlock = Qt.point(0, 0)
                    }
                }
            }

            Row {
                spacing: 4
                Text { text: qsTr("Min Y"); color: Theme.text; anchors.verticalCenter: parent.verticalCenter }
                SpinBox {
                    id: exactBlockMinY
                    from: -64
                    to: 319
                    value: -64
                    editable: true
                    width: 88
                }
                Text { text: qsTr("Max Y"); color: Theme.text; anchors.verticalCenter: parent.verticalCenter }
                SpinBox {
                    id: exactBlockMaxY
                    from: -63
                    to: 320
                    value: 320
                    editable: true
                    width: 88
                }
            }

            Row {
                spacing: 5
                Button {
                    text: qsTr("Open in 3D")
                    enabled: exactBlockSelectionOverlay.hasSelection && exactBlockMaxY.value > exactBlockMinY.value
                    onClicked: exactBlockSelectionOverlay.openArea("view")
                }
                Button {
                    text: qsTr("Copy selected")
                    enabled: exactBlockSelectionOverlay.hasSelection && exactBlockMaxY.value > exactBlockMinY.value
                    onClicked: exactBlockSelectionOverlay.openArea("copy")
                }
                Button {
                    text: qsTr("Delete selected")
                    enabled: exactBlockSelectionOverlay.hasSelection && exactBlockMaxY.value > exactBlockMinY.value
                    onClicked: exactBlockSelectionOverlay.openArea("delete")
                }
            }
        }
    }

    Item {
        id: exactBlockSelectionOverlay
        z: 28
        anchors.fill: parent
        property point anchorBlock: Qt.point(0, 0)
        property bool hasSelection: false
        property point startBlock: Qt.point(0, 0)
        property point endBlock: Qt.point(0, 0)
        property point dragStart: Qt.point(0, 0)
        property point dragEnd: Qt.point(0, 0)

        function openArea(action) {
            const a = startBlock
            const b = endBlock
            canvas.blockAreaViewRequested(a.x, exactBlockMinY.value, a.y,
                                          b.x, exactBlockMaxY.value, b.y, canvas.controller.dimension, action)
        }

        Rectangle {
            visible: exactBlockSelectionOverlay.hasSelection
            x: Math.min(exactBlockSelectionOverlay.dragStart.x, exactBlockSelectionOverlay.dragEnd.x)
            y: Math.min(exactBlockSelectionOverlay.dragStart.y, exactBlockSelectionOverlay.dragEnd.y)
            width: Math.max(2, Math.abs(exactBlockSelectionOverlay.dragEnd.x - exactBlockSelectionOverlay.dragStart.x))
            height: Math.max(2, Math.abs(exactBlockSelectionOverlay.dragEnd.y - exactBlockSelectionOverlay.dragStart.y))
            color: "#3355ccff"
            border.color: "#ffcc33"
            border.width: 2
        }

        // Four independent touch handles let each horizontal edge move by individual blocks.
        Repeater {
            model: 4
            delegate: Rectangle {
                z: 3
                width: index % 2 === 0 ? 28 : 44
                height: index % 2 === 0 ? 44 : 28
                radius: 7
                color: "#fff2b84b"
                border.color: "#ff6b3d"
                visible: exactBlockSelectionOverlay.hasSelection
                x: index === 0 ? exactBlockSelectionOverlay.dragStart.x - width / 2
                   : index === 1 ? exactBlockSelectionOverlay.dragEnd.x - width / 2
                   : (exactBlockSelectionOverlay.dragStart.x + exactBlockSelectionOverlay.dragEnd.x - width) / 2
                y: index === 2 ? exactBlockSelectionOverlay.dragStart.y - height / 2
                   : index === 3 ? exactBlockSelectionOverlay.dragEnd.y - height / 2
                   : (exactBlockSelectionOverlay.dragStart.y + exactBlockSelectionOverlay.dragEnd.y - height) / 2
                Text {
                    anchors.centerIn: parent
                    text: index < 2 ? "↔" : "↕"
                    color: "#202020"
                    font.bold: true
                }
                MouseArea {
                    anchors.fill: parent
                    drag.target: parent
                    drag.axis: index < 2 ? Drag.XAxis : Drag.YAxis
                    onPositionChanged: {
                        if (!pressed)
                            return
                        const area = exactBlockSelectionOverlay
                        if (index < 2) {
                            const px = parent.x + parent.width / 2
                            const pz = (area.dragStart.y + area.dragEnd.y) / 2
                            const block = canvas.controller.blockCoordinatesAt(Qt.point(px, pz))
                            const bx = Number(block.blockX)
                            if (index === 0) {
                                area.startBlock = Qt.point(Math.min(bx, area.endBlock.x - 1), area.startBlock.y)
                                area.dragStart = Qt.point(px, area.dragStart.y)
                            } else {
                                area.endBlock = Qt.point(Math.max(bx + 1, area.startBlock.x + 1), area.endBlock.y)
                                area.dragEnd = Qt.point(px, area.dragEnd.y)
                            }
                        } else {
                            const px = (area.dragStart.x + area.dragEnd.x) / 2
                            const py = parent.y + parent.height / 2
                            const block = canvas.controller.blockCoordinatesAt(Qt.point(px, py))
                            const bz = Number(block.blockZ)
                            if (index === 2) {
                                area.startBlock = Qt.point(area.startBlock.x, Math.min(bz, area.endBlock.y - 1))
                                area.dragStart = Qt.point(area.dragStart.x, py)
                            } else {
                                area.endBlock = Qt.point(area.endBlock.x, Math.max(bz + 1, area.startBlock.y + 1))
                                area.dragEnd = Qt.point(area.dragEnd.x, py)
                            }
                        }
                    }
                }
            }
        }

        MouseArea {
            z: 0
            anchors.fill: parent
            enabled: exactBlockSelectionOverlay.enabled
            acceptedButtons: Qt.LeftButton
            preventStealing: true
            function blockAt(px, py) {
                const value = canvas.controller.blockCoordinatesAt(Qt.point(px, py))
                return Qt.point(Number(value.blockX), Number(value.blockZ))
            }
            onPressed: function(mouse) {
                exactBlockSelectionOverlay.dragStart = Qt.point(mouse.x, mouse.y)
                exactBlockSelectionOverlay.dragEnd = exactBlockSelectionOverlay.dragStart
                exactBlockSelectionOverlay.anchorBlock = blockAt(mouse.x, mouse.y)
                exactBlockSelectionOverlay.startBlock = exactBlockSelectionOverlay.anchorBlock
                exactBlockSelectionOverlay.endBlock = Qt.point(exactBlockSelectionOverlay.anchorBlock.x + 1,
                                                               exactBlockSelectionOverlay.anchorBlock.y + 1)
                exactBlockSelectionOverlay.hasSelection = true
            }
            onPositionChanged: function(mouse) {
                if (!pressed)
                    return
                exactBlockSelectionOverlay.dragEnd = Qt.point(mouse.x, mouse.y)
                const current = blockAt(mouse.x, mouse.y)
                const first = exactBlockSelectionOverlay.anchorBlock
                exactBlockSelectionOverlay.startBlock = Qt.point(Math.min(first.x, current.x), Math.min(first.y, current.y))
                exactBlockSelectionOverlay.endBlock = Qt.point(Math.max(first.x, current.x) + 1, Math.max(first.y, current.y) + 1)
            }
            onReleased: function(mouse) {
                exactBlockSelectionOverlay.dragEnd = Qt.point(mouse.x, mouse.y)
                const current = blockAt(mouse.x, mouse.y)
                const first = exactBlockSelectionOverlay.anchorBlock
                exactBlockSelectionOverlay.startBlock = Qt.point(Math.min(first.x, current.x), Math.min(first.y, current.y))
                exactBlockSelectionOverlay.endBlock = Qt.point(Math.max(first.x, current.x) + 1, Math.max(first.y, current.y) + 1)
            }
        }
    }

    MapCoordinateLabels {
'''
    if anchor not in source:
        raise SystemExit("MapCoordinateLabels insertion point not found in MapCanvas.qml")
    source = source.replace(anchor, insert, 1)
    source = source.replace("    signal voxelViewRequested(int chunkX, int chunkZ, int dimension)",
                            "    signal voxelViewRequested(int chunkX, int chunkZ, int dimension)\n    signal blockAreaViewRequested(int minX, int minY, int minZ, int maxX, int maxY, int maxZ, int dimension, string action)", 1)
    map_ui.write_text(source, encoding="utf-8")

# Pass the exact world-space selection from the map into the 3D view.
replace_once(
    "src/qml/WorldWorkspace.qml",
    "    function openVoxelView() {",
    '''    property var pendingExactBlockSelection: null
    property string pendingExactBlockAction: "view"

    function openVoxelViewForBlockArea(minX, minY, minZ, maxX, maxY, maxZ, dimension, action) {
        if (!session || !session.voxelView || !Number.isFinite(minX) || !Number.isFinite(maxX)
                || !Number.isFinite(minZ) || !Number.isFinite(maxZ) || maxX <= minX || maxZ <= minZ || maxY <= minY)
            return
        const minChunkX = Math.floor(minX / 16)
        const minChunkZ = Math.floor(minZ / 16)
        const maxChunkX = Math.floor((maxX - 1) / 16)
        const maxChunkZ = Math.floor((maxZ - 1) / 16)
        pendingExactBlockSelection = ({ minimum: [minX, minY, minZ], maximum: [maxX, maxY, maxZ] })
        pendingExactBlockAction = action || "view"
        session.voxelView.openArea(minChunkX, minChunkZ, maxChunkX, maxChunkZ, dimension)
        canvas.selectionToolActive = false
        childPages.open("voxel")
    }

    function openVoxelView() {''',
)
replace_once(
    "src/qml/WorldWorkspace.qml",
    "                onVoxelViewRequested: function (chunkX, chunkZ, dimension) {\n                    workspace.openVoxelView()\n                }",
    '''                onVoxelViewRequested: function (chunkX, chunkZ, dimension) {
                    workspace.openVoxelView()
                }
                onBlockAreaViewRequested: function (minX, minY, minZ, maxX, maxY, maxZ, dimension, action) {
                    workspace.openVoxelViewForBlockArea(minX, minY, minZ, maxX, maxY, maxZ, dimension, action)
                }''',
)
replace_once(
    "src/qml/WorldWorkspace.qml",
    "                    controller: workspace.session ? workspace.session.voxelView : null\n                    onCloseRequested: workspace.childPages.pop()",
    "                    controller: workspace.session ? workspace.session.voxelView : null\n                    initialBlockSelection: workspace.pendingExactBlockSelection\n                    initialBlockAction: workspace.pendingExactBlockAction\n                    onCloseRequested: workspace.childPages.pop()",
)
replace_once(
    "src/qml/VoxelOverviewPanel.qml",
    "    property var controller\n",
    "    property var controller\n    property var initialBlockSelection: null\n    property string initialBlockAction: \"view\"\n",
)
replace_once(
    "src/qml/VoxelOverviewPanel.qml",
    "            controller: root.controller\n",
    "            controller: root.controller\n            initialBlockSelection: root.initialBlockSelection\n            initialBlockAction: root.initialBlockAction\n",
)
replace_once(
    "src/qml/VoxelPreview.qml",
    "    property var controller: null\n",
    "    property var controller: null\n    property var initialBlockSelection: null\n    property string initialBlockAction: \"view\"\n",
)
replace_once(
    "src/qml/VoxelPreview.qml",
    "    function shortcutEnabled(command, requiresSelection) {",
    '''    function applyInitialBlockSelection() {
        if (!initialBlockSelection || !hasModel || !camera.modelSize || camera.modelSize.x <= 0)
            return
        const origin = camera.modelOrigin
        const minimum = initialBlockSelection.minimum
        const maximum = initialBlockSelection.maximum
        const lower = [minimum[0] - origin.x, minimum[1] - origin.y, minimum[2] - origin.z]
        const upper = [maximum[0] - origin.x, maximum[1] - origin.y, maximum[2] - origin.z]
        const size = [camera.modelSize.x, camera.modelSize.y, camera.modelSize.z]
        camera.selectionEnabled = true
        for (let axis = 0; axis < 3; ++axis) {
            const lo = Math.max(0, Math.min(size[axis], lower[axis]))
            const hi = Math.max(0, Math.min(size[axis], upper[axis]))
            if (hi <= lo)
                return
            camera.setSelectionBoundary(axis, false, lo)
            camera.setSelectionBoundary(axis, true, hi)
        }
        const action = initialBlockAction
        initialBlockSelection = null
        initialBlockAction = "view"
        if (action === "copy")
            Qt.callLater(copySelection)
        else if (action === "delete")
            Qt.callLater(deleteSelection)
    }

    onHasModelChanged: if (hasModel) Qt.callLater(applyInitialBlockSelection)

    Connections {
        target: root.camera
        function onModelSizeChanged() {
            root.applyInitialBlockSelection()
        }
    }

    function shortcutEnabled(command, requiresSelection) {''',
)
print("Added a distinct 2D exact-block rectangle with adjustable Y bounds and handoff into the existing 3D block-volume editor.")
