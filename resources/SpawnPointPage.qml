import BedrockMap 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "controls"

Item {
    id: page
    property var globalData: null

    function refreshCoordinates() {
        if (!globalData || !globalData.loaded)
            return
        xField.text = String(globalData.spawnX)
        yField.text = String(globalData.spawnY)
        zField.text = String(globalData.spawnZ)
    }

    function applySpawnPoint() {
        if (!globalData || !globalData.loaded ||
                !xField.acceptableInput || !yField.acceptableInput || !zField.acceptableInput) {
            App.notifications.warning(qsTr("Enter valid whole-number X, Y and Z coordinates."))
            return
        }
        const x = Number(xField.text)
        const y = Number(yField.text)
        const z = Number(zField.text)
        if (!Number.isSafeInteger(x) || !Number.isSafeInteger(y) || !Number.isSafeInteger(z)) {
            App.notifications.warning(qsTr("Coordinates must be valid whole numbers."))
            return
        }
        if (!globalData.setSpawnPoint(x, y, z)) {
            App.notifications.error(qsTr("The spawn point could not be updated."))
            return
        }
        App.notifications.info(qsTr("World spawn point updated. Save the world to write the changes."))
    }

    onGlobalDataChanged: refreshCoordinates()
    Connections {
        target: page.globalData
        function onLoadedChanged() { page.refreshCoordinates() }
        function onSpawnPointChanged() { page.refreshCoordinates() }
    }

    Flickable {
        anchors.fill: parent
        contentWidth: width
        contentHeight: editor.implicitHeight + Theme.gapSection * 2
        clip: true
        ScrollBar.vertical: AppScrollBar {}

        ColumnLayout {
            id: editor
            x: Theme.gapSection
            y: Theme.gapSection
            width: parent.width - Theme.gapSection * 2
            spacing: Theme.gapMedium

            AppCard {
                Layout.fillWidth: true
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: Theme.gapSection
                    spacing: Theme.gapMedium

                    Text {
                        Layout.fillWidth: true
                        text: qsTr("Set the world spawn location")
                        color: Theme.text
                        font.pixelSize: Theme.fontLarge
                        font.bold: true
                        wrapMode: Text.WordWrap
                    }
                    Text {
                        Layout.fillWidth: true
                        text: qsTr("Edit the world's global spawn coordinates. These values are stored as the SpawnX, SpawnY and SpawnZ integer tags in level.dat.")
                        color: Theme.muted
                        font.pixelSize: Theme.fontSmall
                        wrapMode: Text.WordWrap
                    }

                    GridLayout {
                        Layout.fillWidth: true
                        columns: page.width < Theme.ui(520) ? 1 : 3
                        columnSpacing: Theme.gapMedium
                        rowSpacing: Theme.gapSmall

                        ColumnLayout {
                            Layout.fillWidth: true
                            Text { text: qsTr("X coordinate"); color: Theme.text; font.pixelSize: Theme.fontSmall }
                            TextField {
                                id: xField
                                objectName: "spawnXField"
                                Layout.fillWidth: true
                                placeholderText: "X"
                                inputMethodHints: Qt.ImhFormattedNumbersOnly
                                validator: IntValidator { bottom: -2147483648; top: 2147483647 }
                            }
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            Text { text: qsTr("Y coordinate"); color: Theme.text; font.pixelSize: Theme.fontSmall }
                            TextField {
                                id: yField
                                objectName: "spawnYField"
                                Layout.fillWidth: true
                                placeholderText: "Y"
                                inputMethodHints: Qt.ImhFormattedNumbersOnly
                                validator: IntValidator { bottom: -2147483648; top: 2147483647 }
                            }
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            Text { text: qsTr("Z coordinate"); color: Theme.text; font.pixelSize: Theme.fontSmall }
                            TextField {
                                id: zField
                                objectName: "spawnZField"
                                Layout.fillWidth: true
                                placeholderText: "Z"
                                inputMethodHints: Qt.ImhFormattedNumbersOnly
                                validator: IntValidator { bottom: -2147483648; top: 2147483647 }
                            }
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: Theme.gapSmall
                        AppButton {
                            Layout.fillWidth: true
                            text: qsTr("Reload current values")
                            enabled: !!page.globalData && page.globalData.loaded
                            onClicked: page.refreshCoordinates()
                        }
                        AppButton {
                            Layout.fillWidth: true
                            text: qsTr("Apply spawn point")
                            enabled: !!page.globalData && page.globalData.loaded
                            onClicked: page.applySpawnPoint()
                        }
                    }
                    Text {
                        Layout.fillWidth: true
                        text: page.globalData && page.globalData.loaded
                              ? qsTr("Current saved spawn: %1, %2, %3").arg(page.globalData.spawnX).arg(page.globalData.spawnY).arg(page.globalData.spawnZ)
                              : qsTr("Loading world data…")
                        color: Theme.muted
                        font.pixelSize: Theme.fontSmall
                        wrapMode: Text.WordWrap
                    }
                    Text {
                        Layout.fillWidth: true
                        text: qsTr("After applying, use the app's Save command to write the modified level.dat. Close Minecraft before editing its world.")
                        color: Theme.muted
                        font.pixelSize: Theme.fontSmall
                        wrapMode: Text.WordWrap
                    }
                }
            }
        }
    }
}
