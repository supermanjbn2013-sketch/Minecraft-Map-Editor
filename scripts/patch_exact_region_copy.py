#!/usr/bin/env python3
"""Make world copying use only an explicitly selected block cuboid, never a whole map/chunk fallback."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"


def replace_once(path: str, old: str, new: str) -> None:
    target = UP / path
    source = target.read_text(encoding="utf-8")
    if new in source:
        return
    if old not in source:
        raise SystemExit(f"Exact-region copy patch context not found in {path}")
    target.write_text(source.replace(old, new, 1), encoding="utf-8")


replace_once(
    "src/qml/VoxelPreview.qml",
    """    function copySelection() {
        if (!operationsEnabled)
            return
        const range = exportRange()
        if (!controller.copySelection(range.minimum, range.maximum, structureSection.includeEntities,
                                      structureSection.newFormat, structureSection.includeAir,
                                      structureSection.includeStructureVoid))
            App.notifications.error(qsTr("Copy failed"), "", qsTr("Could not copy the selected blocks."))
    }""",
    """    function copySelection() {
        // Copy is deliberately stricter than general export: never fall back to
        // the entire loaded model when no explicit block cuboid is selected.
        if (!operationsEnabled || !camera.selectionEnabled)
            return
        const minimum = camera.selectionMinimum
        const maximum = camera.selectionMaximum
        if (maximum.x <= minimum.x || maximum.y <= minimum.y || maximum.z <= minimum.z)
            return
        if (!controller.copySelection(minimum, maximum, structureSection.includeEntities,
                                      structureSection.newFormat, structureSection.includeAir,
                                      structureSection.includeStructureVoid))
            App.notifications.error(qsTr("Copy failed"), "", qsTr("Could not copy the selected blocks."))
    }""",
)

replace_once(
    "src/qml/VoxelStructureSection.qml",
    'text: qsTr("1. Enable selection and drag the box around the blocks, or set the Start and End X/Y/Z values. 2. Tap Copy selected area. 3. Tap Paste copied area. 4. Set Place at X and Z for the destination; change Y to raise or lower the structure. 5. Enable terrain blending and set its width, then tap Confirm import.")',
    'text: qsTr("Select the exact 3D block area by dragging the selection box or setting Start and End X/Y/Z. End coordinates are exclusive. Copy captures only blocks inside this box, not whole 16×16 chunks. Then paste, adjust destination X/Y/Z, set terrain blending if needed, and confirm.")',
)

print("Exact-region copy now requires an explicit 3D block cuboid and passes only its XYZ bounds to the structure exporter.")
