#!/usr/bin/env python3
"""Add persistent Home and Next navigation controls to the mobile app shell."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT / "upstream" / "BedrockMap" / "src/qml/Main.qml"
source = MAIN.read_text(encoding="utf-8")

function_anchor = """    function navigateToPage(index) {
        App.navigateToPage(index)
    }
"""
function_replacement = """    function navigateToPage(index) {
        App.navigateToPage(index)
    }
    // Home returns to the main Worlds menu without closing the active session.
    function returnToMainMenu() {
        App.navigateToPage(window.navigation.pageWorlds)
    }
    // Next advances through the four top-level sections. The active world
    // remains open in the session list and is never silently discarded.
    function navigateToNextSection() {
        if (window.workspaceOpen)
            return
        const count = window.navigation.pages.length
        if (count < 1)
            return
        App.navigateToPage((window.currentPage + 1) % count)
    }
"""
if "function returnToMainMenu()" not in source:
    if function_anchor not in source:
        raise SystemExit("Main.qml navigation function insertion point missing")
    source = source.replace(function_anchor, function_replacement, 1)

actions_anchor = """                actions: [
                    AppIconButton {
                        visible: window.currentPage === window.navigation.pageSettings && !window.workspaceOpen
"""
actions_replacement = """                actions: [
                    AppIconButton {
                        iconName: "home"
                        label: qsTr("Main menu")
                        onClicked: window.returnToMainMenu()
                    },
                    AppIconButton {
                        visible: !window.workspaceOpen
                        iconName: "chevron-right"
                        label: qsTr("Next section")
                        onClicked: window.navigateToNextSection()
                    },
                    AppIconButton {
                        visible: window.currentPage === window.navigation.pageSettings && !window.workspaceOpen
"""
if 'label: qsTr("Next section")' not in source:
    if actions_anchor not in source:
        raise SystemExit("Main.qml topbar actions insertion point missing")
    source = source.replace(actions_anchor, actions_replacement, 1)

MAIN.write_text(source, encoding="utf-8")
print("Added persistent Main menu and Next section controls.")
