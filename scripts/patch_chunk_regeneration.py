#!/usr/bin/env python3
"""Expose seed-based chunk regeneration by removing selected chunk records.

Minecraft Bedrock recreates deleted chunks from the world's stored seed when
the world is reopened and those coordinates are visited. This patch does not
run a second generator or create a separate world.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"


def replace_once(path: str, old: str, new: str) -> None:
    target = UP / path
    source = target.read_text(encoding="utf-8")
    if new in source:
        print(f"Already patched: {path}")
        return
    if old not in source:
        raise SystemExit(f"Patch context not found in {path}: {old!r}")
    target.write_text(source.replace(old, new, 1), encoding="utf-8")
    print(f"Patched: {path}")


replace_once(
    "src/qml/MapContextMenu.qml",
    "    signal deleteSelectionRequested\n",
    "    signal deleteSelectionRequested\n    signal regenerateSelectionRequested\n",
)
replace_once(
    "src/qml/MapContextMenu.qml",
    '''        AppMenuItem {
            text: qsTr("Delete outside selection")''',
    '''        AppMenuItem {
            text: qsTr("Regenerate selected chunks")
            enabled: root.operationEnabled
            onTriggered: root.regenerateSelectionRequested()
        }
        AppMenuItem {
            text: qsTr("Delete outside selection")''',
)
replace_once(
    "src/qml/MapCanvas.qml",
    '''        onDeleteSelectionRequested: canvas.deleteSelectedChunks()
''',
    '''        onDeleteSelectionRequested: canvas.deleteSelectedChunks()
        onRegenerateSelectionRequested: canvas.regenerateSelectedChunks()
''',
)
replace_once(
    "src/qml/MapCanvas.qml",
    '''    function deleteSelectedChunks() {
        if (!controller || !controller.hasSelection || controller.operationRunning)
            return
        if (controller.deleteSelectionAsync())
            operationText = qsTr("Deleting selected chunks…")
    }
''',
    '''    function regenerateSelectedChunks() {
        if (!controller || !controller.hasSelection || controller.operationRunning)
            return
        regenerateConfirmDialog.open()
    }
    function deleteSelectedChunks() {
        if (!controller || !controller.hasSelection || controller.operationRunning)
            return
        if (controller.deleteSelectionAsync())
            operationText = qsTr("Deleting selected chunks…")
    }
''',
)
replace_once(
    "src/qml/MapCanvas.qml",
    '''    MapBiomeDialog {
        id: biomeDialog''',
    '''    Dialog {
        id: regenerateConfirmDialog
        title: qsTr("Regenerate selected chunks?")
        modal: true
        standardButtons: Dialog.Ok | Dialog.Cancel
        contentItem: Label {
            text: qsTr("The selected chunk data will be removed from this world. Minecraft will recreate terrain from this world's seed when you reopen the world and visit those areas. Changes inside the selected chunks will be lost.")
            wrapMode: Text.WordWrap
        }
        onAccepted: {
            if (canvas.controller && canvas.controller.hasSelection &&
                    !canvas.controller.operationRunning &&
                    canvas.controller.deleteSelectionAsync())
                canvas.operationText = qsTr("Preparing selected chunks for regeneration…")
        }
    }

    MapBiomeDialog {
        id: biomeDialog''',
)


