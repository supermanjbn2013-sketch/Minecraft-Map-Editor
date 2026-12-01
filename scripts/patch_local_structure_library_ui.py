#!/usr/bin/env python3
"""Connect the persistent structure library to the worlds screen."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"

service = UP / "src/controller/structurelibrary.cpp"
source = service.read_text(encoding="utf-8")
old = "        result.append(obj.toVariantMap());"
new = """        auto entry = obj.toVariantMap();
        entry.insert(QStringLiteral("url"), QUrl::fromLocalFile(path));
        result.append(entry);"""
if old in source:
    source = source.replace(old, new, 1)
elif new not in source:
    raise SystemExit("StructureLibrary entries() insertion point missing")
service.write_text(source, encoding="utf-8")

page = UP / "src/qml/WorldListPage.qml"
qml = page.read_text(encoding="utf-8")
property_line = "    property var allWorlds: App.worlds ? App.worlds.allWorlds : []\n"
property_new = property_line + "    readonly property var structureEntries: App.structureLibrary ? App.structureLibrary.entries : []\n"
if "property var structureEntries:" not in qml:
    if property_line not in qml:
        raise SystemExit("WorldListPage property insertion point missing")
    qml = qml.replace(property_line, property_new, 1)

dialog_anchor = "    component SectionTitle: Row {"
dialogs = r"""
    FileUrlDialog {
        id: structureLibraryImportDialog
        title: qsTr("Add structure to library")
        fileMode: FileDialog.OpenFile
        nameFilters: FileDialogSupport.mcstructureFilters
        onAccepted: {
            const importedId = App.structureLibrary.importStructure(selectedUrl, "", structureCategory.currentText)
            if (!importedId)
                App.notifications.error(qsTr("Structure import failed"), "", App.structureLibrary.lastError)
            else
                App.notifications.info(qsTr("Structure added to your library"))
        }
    }

    ConfirmDialog {
        id: removeLibraryStructureDialog
        property string structureId: ""
        property string structureTitle: ""
        title: qsTr("Remove saved structure?")
        message: qsTr('Remove "%1" from this app library? The original file you imported will not be changed.').arg(structureTitle)
        confirmText: qsTr("Remove")
        danger: true
        onConfirmed: {
            const id = structureId
            structureId = ""
            structureTitle = ""
            if (!App.structureLibrary.removeStructure(id))
                App.notifications.error(qsTr("Could not remove structure"), "", App.structureLibrary.lastError)
        }
        onCancelled: {
            structureId = ""
            structureTitle = ""
        }
    }

"""
if "id: structureLibraryImportDialog" not in qml:
    if dialog_anchor not in qml:
        raise SystemExit("WorldListPage dialog insertion point missing")
    qml = qml.replace(dialog_anchor, dialogs + dialog_anchor, 1)

ui_anchor = """            }
        }
    }
}
"""
ui = r"""
            }

            Rectangle {
                width: parent.width
                radius: Theme.radiusLarge
                color: Theme.surface
                border.width: Theme.borderWidth
                border.color: Theme.border
                implicitHeight: structureLibraryColumn.implicitHeight + Theme.gapLarge * 2
                Column {
                    id: structureLibraryColumn
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.top: parent.top
                    anchors.margins: Theme.gapLarge
                    spacing: Theme.gapMedium

                    Row {
                        width: parent.width
                        spacing: Theme.gapMedium
                        Text {
                            width: Math.max(0, parent.width - addStructureButton.width - Theme.gapMedium)
                            text: qsTr("My Structure Library") + " (" + page.structureEntries.length + ")"
                            color: Theme.text
                            font.pixelSize: Theme.fontLarge
                            anchors.verticalCenter: parent.verticalCenter
                        }
                        Button {
                            id: addStructureButton
                            text: qsTr("Import .mcstructure")
                            onClicked: structureLibraryImportDialog.open()
                        }
                    }
                    Row {
                        width: parent.width
                        spacing: Theme.gapSmall
                        Text {
                            text: qsTr("Category")
                            color: Theme.muted
                            anchors.verticalCenter: parent.verticalCenter
                        }
                        ComboBox {
                            id: structureCategory
                            model: ["other", "house", "castle", "mansion", "village", "city", "tower", "modern", "medieval"]
                            currentIndex: 0
                            width: Math.min(parent.width - 80, Theme.ui(190))
                        }
                    }
                    Text {
                        visible: page.structureEntries.length === 0
                        width: parent.width
                        text: qsTr("Your library is empty. Import your own .mcstructure files to keep them here.")
                        color: Theme.muted
                        wrapMode: Text.WordWrap
                    }
                    Repeater {
                        model: page.structureEntries
                        delegate: Rectangle {
                            required property var modelData
                            width: structureLibraryColumn.width
                            height: 66
                            radius: Theme.radiusMedium
                            color: Theme.surfaceAlt
                            Row {
                                anchors.fill: parent
                                anchors.margins: Theme.gapSmall
                                spacing: Theme.gapSmall
                                Column {
                                    width: Math.max(0, parent.width - libraryOpenButton.width - libraryPlaceButton.width - libraryDeleteButton.width - Theme.gapSmall * 5)
                                    anchors.verticalCenter: parent.verticalCenter
                                    Text {
                                        width: parent.width
                                        text: modelData.title || qsTr("Structure")
                                        color: Theme.text
                                        elide: Text.ElideRight
                                        font.pixelSize: Theme.fontMedium
                                    }
                                    Text {
                                        width: parent.width
                                        text: (modelData.category || "other") + " · " + Number(modelData.fileSizeBytes || 0).toLocaleString() + " bytes"
                                        color: Theme.muted
                                        elide: Text.ElideRight
                                        font.pixelSize: Theme.fontSmall
                                    }
                                }
                                Button {
                                    id: libraryOpenButton
                                    text: qsTr("Preview")
                                    anchors.verticalCenter: parent.verticalCenter
                                    onClicked: App.openFile(modelData.url)
                                }
                                Button {
                                    id: libraryPlaceButton
                                    visible: App.workspaceOpen
                                    text: qsTr("Place")
                                    anchors.verticalCenter: parent.verticalCenter
                                    onClicked: App.importStructureIntoActiveWorld(modelData.url)
                                }
                                Button {
                                    id: libraryDeleteButton
                                    text: qsTr("Delete")
                                    anchors.verticalCenter: parent.verticalCenter
                                    onClicked: {
                                        removeLibraryStructureDialog.structureId = modelData.id
                                        removeLibraryStructureDialog.structureTitle = modelData.title
                                        removeLibraryStructureDialog.open()
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
"""
if "id: structureLibraryColumn" not in qml:
    if not qml.endswith(ui_anchor):
        raise SystemExit("WorldListPage end-of-file insertion point missing")
    qml = qml[:-len(ui_anchor)] + ui
page.write_text(qml, encoding="utf-8")
print("Local structure library screen connected to WorldListPage.")
