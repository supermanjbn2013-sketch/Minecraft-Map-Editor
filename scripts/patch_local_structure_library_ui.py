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
property_new = property_line + """    readonly property var structureEntries: App.structureLibrary ? App.structureLibrary.entries : []
    property string structureSearch: ""
    property string structureFilterCategory: "all"
    readonly property var filteredStructureEntries: structureEntries.filter(function(entry) {
        const query = page.structureSearch.trim().toLowerCase()
        const category = page.structureFilterCategory
        const text = String(entry.title || "").toLowerCase() + " " + String(entry.description || "").toLowerCase()
        return (category === "all" || entry.category === category) && (!query || text.indexOf(query) >= 0)
    })
"""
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
            const importedId = App.structureLibrary.importStructure(selectedUrl, "", structureCategory.currentValue)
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
                            text: qsTr("Import category")
                            color: Theme.muted
                            anchors.verticalCenter: parent.verticalCenter
                        }
                        ComboBox {
                            id: structureCategory
                            model: [
                                {text: qsTr("Villages"), value: "village"}, {text: qsTr("Cities"), value: "city"},
                                {text: qsTr("Mansions"), value: "mansion"}, {text: qsTr("Castles"), value: "castle"},
                                {text: qsTr("Modern mansions"), value: "modern_mansion"}, {text: qsTr("Modern cities"), value: "modern_city"},
                                {text: qsTr("Big houses"), value: "big_house"}, {text: qsTr("Beautiful terrain"), value: "terrain"},
                                {text: qsTr("Skyscrapers"), value: "skyscraper"}, {text: qsTr("Underground cities"), value: "underground_city"},
                                {text: qsTr("Tree houses"), value: "tree_house"}, {text: qsTr("Medieval villages"), value: "medieval_village"},
                                {text: qsTr("Fortresses"), value: "fortress"}, {text: qsTr("Other"), value: "other"}
                            ]
                            textRole: "text"
                            valueRole: "value"
                            currentIndex: 0
                            width: Math.min(parent.width - 80, Theme.ui(190))
                        }
                    }
                    TextField {
                        width: parent.width
                        placeholderText: qsTr("Search villages, cities, mansions, castles and terrain…")
                        onTextChanged: page.structureSearch = text
                    }
                    Row {
                        width: parent.width
                        spacing: Theme.gapSmall
                        Text {
                            text: qsTr("Show")
                            color: Theme.muted
                            anchors.verticalCenter: parent.verticalCenter
                        }
                        ComboBox {
                            id: structureFilterCategory
                            model: [
                                {text: qsTr("All categories"), value: "all"}, {text: qsTr("Villages"), value: "village"},
                                {text: qsTr("Cities"), value: "city"}, {text: qsTr("Mansions"), value: "mansion"},
                                {text: qsTr("Castles"), value: "castle"}, {text: qsTr("Modern mansions"), value: "modern_mansion"},
                                {text: qsTr("Modern cities"), value: "modern_city"}, {text: qsTr("Big houses"), value: "big_house"},
                                {text: qsTr("Beautiful terrain"), value: "terrain"}, {text: qsTr("Skyscrapers"), value: "skyscraper"},
                                {text: qsTr("Underground cities"), value: "underground_city"}, {text: qsTr("Tree houses"), value: "tree_house"},
                                {text: qsTr("Medieval villages"), value: "medieval_village"}, {text: qsTr("Fortresses"), value: "fortress"}
                            ]
                            textRole: "text"
                            valueRole: "value"
                            currentIndex: 0
                            width: Math.min(parent.width - 60, Theme.ui(220))
                            onCurrentValueChanged: page.structureFilterCategory = currentValue
                        }
                    }
                    Text {
                        visible: page.filteredStructureEntries.length === 0
                        width: parent.width
                        text: page.structureEntries.length === 0 ? qsTr("No offline structures are installed.") : qsTr("No structures match this search or category.")
                        color: Theme.muted
                        wrapMode: Text.WordWrap
                    }
                    ListView {
                        id: offlineStructureList
                        visible: page.filteredStructureEntries.length > 0
                        width: parent.width
                        height: Math.min(480, contentHeight)
                        clip: true
                        spacing: Theme.gapSmall
                        model: page.filteredStructureEntries
                        delegate: Rectangle {
                            required property var modelData
                            width: offlineStructureList.width
                            height: 102
                            radius: Theme.radiusMedium
                            color: Theme.surfaceAlt
                            Column {
                                anchors.fill: parent
                                anchors.margins: Theme.gapSmall
                                spacing: 2
                                Row {
                                    width: parent.width
                                    spacing: Theme.gapSmall
                                    Column {
                                        width: Math.max(0, parent.width - libraryOpenButton.width - libraryPlaceButton.width - libraryDeleteButton.width - Theme.gapSmall * 5)
                                        Text {
                                            width: parent.width
                                            text: modelData.title || qsTr("Structure")
                                            color: Theme.text
                                            elide: Text.ElideRight
                                            font.pixelSize: Theme.fontMedium
                                        }
                                        Text {
                                            width: parent.width
                                            text: (modelData.category || "other") + " · " + (modelData.dimensions || []).join(" × ") + " · " + (Number(modelData.fileSizeBytes || 0) / 1024).toFixed(1) + " KB"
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
                                        visible: modelData.importedAt !== "bundled"
                                        width: visible ? implicitWidth : 0
                                        text: qsTr("Delete")
                                        anchors.verticalCenter: parent.verticalCenter
                                        onClicked: {
                                            removeLibraryStructureDialog.structureId = modelData.id
                                            removeLibraryStructureDialog.structureTitle = modelData.title
                                            removeLibraryStructureDialog.open()
                                        }
                                    }
                                }
                                Text {
                                    width: parent.width
                                    text: modelData.description || ""
                                    color: Theme.muted
                                    elide: Text.ElideRight
                                    font.pixelSize: Theme.fontSmall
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
