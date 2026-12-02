#!/usr/bin/env python3
"""Audit Tools panel back navigation and compact-screen scrolling."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
source = (ROOT / "upstream/BedrockMap/src/qml/ToolsPage.qml").read_text(encoding="utf-8")

checks = [
    'id: toolsPanelHeader',
    'backVisible: true',
    'if (pageGroup.isChildOpen)',
    'pageGroup.pop()',
    'App.navigateToPage(page.navigation.pageWorlds)',
    'anchors.top: toolsPanelHeader.bottom',
    'contentWidth: width',
    'contentHeight: column.implicitHeight + column.y + Theme.gapMedium',
    'flickableDirection: Flickable.VerticalFlick',
    'ScrollBar.vertical: AppScrollBar {}',
]
missing = [item for item in checks if item not in source]
if missing:
    raise SystemExit(f"Tools panel navigation/scroll audit failed: {missing}")
print("Tools panel Back button, root-to-Worlds return, child-page pop, and vertical scrolling passed.")
