#!/usr/bin/env python3
"""Audit Home and Next navigation wiring in the main application shell."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT / "upstream" / "BedrockMap" / "src/qml/Main.qml"
source = MAIN.read_text(encoding="utf-8")
checks = {
    "home action is visible in shell":'label: qsTr("Main menu")' in source and 'iconName: "home"' in source,
    "home returns to Worlds page":"function returnToMainMenu()" in source and "App.navigateToPage(window.navigation.pageWorlds)" in source,
    "next action is visible outside workspace":'label: qsTr("Next section")' in source and "visible: !window.workspaceOpen" in source,
    "next advances top-level navigation":"function navigateToNextSection()" in source and "window.navigation.pages.length" in source and "(window.currentPage + 1) % count" in source,
    "session is not explicitly closed by home":"function returnToMainMenu()" in source and "closeActiveSession()" not in source[source.find("function returnToMainMenu()"):source.find("function navigateToNextSection()")],
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit(f"Navigation audit failed: {failed}")
print(f"Main menu and next-section navigation passed {len(checks)} source checks.")
