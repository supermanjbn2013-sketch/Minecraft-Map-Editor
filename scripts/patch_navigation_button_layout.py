#!/usr/bin/env python3
"""Make workspace navigation name buttons fit without colliding on phones."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"
path = UP / "src/qml/WorkspaceNavigationPanel.qml"
source = path.read_text(encoding="utf-8")
changes = [
    ("    readonly property real itemHeight: Theme.ui(48)\n",
     "    readonly property real itemHeight: Theme.ui(64)\n"),
    ("        columns: 4\n",
     "        columns: root.width < Theme.ui(420) ? 3 : 4\n"),
    ("                    font.pixelSize: Theme.fontSmall\n                    horizontalAlignment: Text.AlignHCenter\n                    wrapMode: Text.Wrap\n                    maximumLineCount: 2\n",
     "                    font.pixelSize: Theme.fontSmall * 0.9\n                    horizontalAlignment: Text.AlignHCenter\n                    wrapMode: Text.Wrap\n                    maximumLineCount: 2\n                    lineHeight: 0.9\n"),
]
for old, new in changes:
    if new in source:
        continue
    if old not in source:
        raise SystemExit(f"Navigation button layout context missing: {old!r}")
    source = source.replace(old, new, 1)
path.write_text(source, encoding="utf-8")
print("Workspace navigation buttons now use compact labels, adaptive columns and sufficient row height.")
