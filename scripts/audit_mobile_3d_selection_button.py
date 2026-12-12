#!/usr/bin/env python3
"""Verify the touch-toolbar 3D action uses the highlighted selection loader."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
qml = (ROOT / "upstream/BedrockMap/src/qml/WorldWorkspace.qml").read_text(encoding="utf-8")
for token in (
    'label: qsTr("Open highlighted chunks in 3D")',
    'onClicked: workspace.openVoxelView()',
    'const area = mapController.voxelViewArea()',
    'session.voxelView.openArea(Number(area.minX), Number(area.minZ), Number(area.maxX), Number(area.maxZ),',
    'Number(area.dimension))',
):
    if token not in qml:
        raise SystemExit(f"Missing highlighted-chunk 3D navigation contract: {token}")
print("Touch-toolbar 3D navigation to the highlighted chunk region passed.")
