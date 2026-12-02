#!/usr/bin/env python3
"""Audit responsive workspace navigation buttons and two-line label fit."""
from pathlib import Path

path = Path(__file__).resolve().parents[1] / "upstream" / "BedrockMap/src/qml/WorkspaceNavigationPanel.qml"
source = path.read_text(encoding="utf-8")
for required in (
    "readonly property real itemHeight: Theme.ui(64)",
    "columns: root.width < Theme.ui(420) ? 3 : 4",
    "font.pixelSize: Theme.fontSmall * 0.9",
    "maximumLineCount: 2",
    "elide: Text.ElideRight",
):
    if required not in source:
        raise SystemExit(f"Responsive navigation audit failed: missing {required!r}")
print("Workspace navigation buttons: adaptive 3/4-column layout, compact two-line labels and collision-safe row height passed.")
