#!/usr/bin/env python3
"""Add a true orthographic top-down 2D mode for imported-area placement preview."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"


def replace_once(path: str, old: str, new: str) -> None:
    target = UP / path
    source = target.read_text(encoding="utf-8")
    if new in source:
        return
    if old not in source:
        raise SystemExit(f"Patch context not found in {path}: {old!r}")
    target.write_text(source.replace(old, new, 1), encoding="utf-8")


replace_once(
    "src/include/model/voxelviewstate.h",
    "    void focusFrontFace();\n",
    "    void focusTopFace();\n    void focusFrontFace();\n",
)
replace_once(
    "src/model/voxelviewstate.cpp",
    "void VoxelViewState::focusFrontFace() {\n",
    "void VoxelViewState::focusTopFace() {\n"
    "    camera_.yaw = 0.0f;\n"
    "    camera_.pitch = 90.0f;\n"
    "}\n\n"
    "void VoxelViewState::focusFrontFace() {\n",
)
replace_once(
    "src/qml/voxelquickitem.h",
    "    Q_INVOKABLE void focusFrontFace();\n",
    "    Q_INVOKABLE void focusTopFace();\n    Q_INVOKABLE void focusFrontFace();\n",
)
replace_once(
    "src/qml/voxelquickitem.cpp",
    "void VoxelQuickItem::focusFrontFace() {\n",
    "void VoxelQuickItem::focusTopFace() {\n"
    "    view_state_.focusTopFace();\n"
    "    view_state_.setOrthoMode(true);\n"
    "    emit viewOptionsChanged();\n"
    "    update();\n"
    "}\n\n"
    "void VoxelQuickItem::focusFrontFace() {\n",
)
replace_once(
    "src/qml/VoxelPreview.qml",
    "    property bool controlsVisible: true\n",
    "    property bool controlsVisible: true\n"
    "    property bool topDownPreview: false\n",
)
replace_once(
    "src/qml/VoxelPreview.qml",
    "    function shortcutEnabled(command, requiresSelection) {\n",
    "    function setPreviewMode(index) {\n"
    "        if (index === 1) {\n"
    "            camera.focusTopFace()\n"
    "            camera.orthoMode = true\n"
    "            topDownPreview = true\n"
    "        } else {\n"
    "            camera.resetView()\n"
    "            camera.orthoMode = false\n"
    "            topDownPreview = false\n"
    "        }\n"
    "    }\n\n"
    "    function shortcutEnabled(command, requiresSelection) {\n",
)
replace_once(
    "src/qml/VoxelPreview.qml",
    "            else\n"
    "                root.camera.deactivateImportSelection()\n",
    "            else {\n"
    "                root.camera.deactivateImportSelection()\n"
    "                root.setPreviewMode(0)\n"
    "            }\n",
)
replace_once(
    "src/qml/VoxelPreview.qml",
    "                VoxelSelectionSection {\n",
    "                AppSegmentedControl {\n"
    "                    objectName: \"voxelPlacementPreviewMode\"\n"
    "                    Layout.fillWidth: true\n"
    "                    visible: root.importPreviewActive\n"
    "                    options: [qsTr(\"3D\"), qsTr(\"2D\")]\n"
    "                    currentIndex: root.topDownPreview ? 1 : 0\n"
    "                    onActivated: index => root.setPreviewMode(index)\n"
    "                }\n\n"
    "                VoxelSelectionSection {\n",
)
print("Orthographic top-down placement preview mode integrated.")
