#!/usr/bin/env python3
"""Add persistent 2D painted-mask controls to Tools and the map canvas."""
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
    "src/include/controller/appcontroller.h",
    "#include <QVariantList>\n",
    "#include <QVariantList>\n#include <QSet>\n",
)
replace_once(
    "src/include/controller/appcontroller.h",
    "    Q_PROPERTY(bool importingWorld READ importingWorld NOTIFY importingWorldChanged)\n",
    "    Q_PROPERTY(bool importingWorld READ importingWorld NOTIFY importingWorldChanged)\n"
    "    Q_PROPERTY(bool freeCropEnabled READ freeCropEnabled NOTIFY freeCropChanged)\n"
    "    Q_PROPERTY(int freeCropMode READ freeCropMode NOTIFY freeCropChanged)\n"
    "    Q_PROPERTY(int freeCropMinimumY READ freeCropMinimumY NOTIFY freeCropChanged)\n"
    "    Q_PROPERTY(int freeCropMaximumY READ freeCropMaximumY NOTIFY freeCropChanged)\n"
    "    Q_PROPERTY(QVariantList freeCropColumns READ freeCropColumns NOTIFY freeCropChanged)\n",
)
replace_once(
    "src/include/controller/appcontroller.h",
    "    [[nodiscard]] bool importingWorld() const { return world_file_operation_ == WorldFileOperation::Import; }\n",
    "    [[nodiscard]] bool importingWorld() const { return world_file_operation_ == WorldFileOperation::Import; }\n"
    "    [[nodiscard]] bool freeCropEnabled() const { return free_crop_enabled_; }\n"
    "    [[nodiscard]] int freeCropMode() const { return free_crop_mode_; }\n"
    "    [[nodiscard]] int freeCropMinimumY() const { return free_crop_minimum_y_; }\n"
    "    [[nodiscard]] int freeCropMaximumY() const { return free_crop_maximum_y_; }\n"
    "    [[nodiscard]] QVariantList freeCropColumns() const { return free_crop_columns_; }\n",
)
replace_once(
    "src/include/controller/appcontroller.h",
    "    Q_INVOKABLE void openSourceMcworldFile(const QUrl& url);\n",
    "    Q_INVOKABLE void openSourceMcworldFile(const QUrl& url);\n"
    "    Q_INVOKABLE void setFreeCropEnabled(bool enabled);\n"
    "    Q_INVOKABLE void setFreeCropMode(int mode);\n"
    "    Q_INVOKABLE void setFreeCropHeightRange(int minimumY, int maximumY);\n"
    "    Q_INVOKABLE void paintFreeCropColumn(int x, int z);\n"
    "    Q_INVOKABLE void clearFreeCropSelection();\n",
)
replace_once(
    "src/include/controller/appcontroller.h",
    "    void importingWorldChanged();\n",
    "    void importingWorldChanged();\n    void freeCropChanged();\n",
)
replace_once(
    "src/include/controller/appcontroller.h",
    "    bool source_world_pending_{false};\n",
    "    bool source_world_pending_{false};\n"
    "    bool free_crop_enabled_{false};\n"
    "    int free_crop_mode_{0};\n"
    "    int free_crop_minimum_y_{0};\n"
    "    int free_crop_maximum_y_{255};\n"
    "    QVariantList free_crop_columns_;\n"
    "    QSet<QString> free_crop_column_keys_;\n",
)
replace_once(
    "src/controller/appcontroller.cpp",
    "void AppController::openFile(const QUrl& url) {\n",
    "void AppController::setFreeCropEnabled(bool enabled) {\n"
    "    if (free_crop_enabled_ == enabled) return;\n"
    "    free_crop_enabled_ = enabled;\n"
    "    emit freeCropChanged();\n"
    "}\n\n"
    "void AppController::setFreeCropMode(int mode) {\n"
    "    mode = std::clamp(mode, 0, 1);\n"
    "    if (free_crop_mode_ == mode) return;\n"
    "    free_crop_mode_ = mode;\n"
    "    emit freeCropChanged();\n"
    "}\n\n"
    "void AppController::setFreeCropHeightRange(int minimumY, int maximumY) {\n"
    "    if (minimumY > maximumY) return;\n"
    "    minimumY = std::clamp(minimumY, -64, 1024);\n"
    "    maximumY = std::clamp(maximumY, -64, 1024);\n"
    "    if (free_crop_minimum_y_ == minimumY && free_crop_maximum_y_ == maximumY) return;\n"
    "    free_crop_minimum_y_ = minimumY;\n"
    "    free_crop_maximum_y_ = maximumY;\n"
    "    emit freeCropChanged();\n"
    "}\n\n"
    "void AppController::paintFreeCropColumn(int x, int z) {\n"
    "    const QString key = QString::number(x) + QLatin1Char(':') + QString::number(z);\n"
    "    const bool exists = free_crop_column_keys_.contains(key);\n"
    "    if (free_crop_mode_ == 0) {\n"
    "        if (exists || free_crop_columns_.size() >= 100000) return;\n"
    "        QVariantMap cell; cell.insert(QStringLiteral(\"x\"), x); cell.insert(QStringLiteral(\"z\"), z);\n"
    "        free_crop_columns_.append(cell); free_crop_column_keys_.insert(key);\n"
    "    } else {\n"
    "        if (!exists) return;\n"
    "        for (qsizetype i = free_crop_columns_.size() - 1; i >= 0; --i) {\n"
    "            const auto cell = free_crop_columns_.at(i).toMap();\n"
    "            if (cell.value(QStringLiteral(\"x\")).toInt() == x && cell.value(QStringLiteral(\"z\")).toInt() == z)\n"
    "                free_crop_columns_.removeAt(i);\n"
    "        }\n"
    "        free_crop_column_keys_.remove(key);\n"
    "    }\n"
    "    emit freeCropChanged();\n"
    "}\n\n"
    "void AppController::clearFreeCropSelection() {\n"
    "    if (free_crop_columns_.isEmpty()) return;\n"
    "    free_crop_columns_.clear(); free_crop_column_keys_.clear(); emit freeCropChanged();\n"
    "}\n\n"
    "void AppController::openFile(const QUrl& url) {\n",
)
# std::clamp is already used in this translation unit; keep the include explicit.
replace_once(
    "src/controller/appcontroller.cpp",
    "#include <QRegularExpression>\n",
    "#include <QRegularExpression>\n#include <algorithm>\n",
)

replace_once(
    "src/qml/ToolsPage.qml",
    "            AppListRow {\n                visible: Qt.platform.os === \"android\"\n",
    "            AppListRow {\n"
    "                objectName: \"tools2DFreeCrop\"\n"
    "                label: qsTr(\"2D Free Crop\")\n"
    "                detail: qsTr(\"Paint an irregular block selection on the Map, set its Y range, and copy it to another world\")\n"
    "                iconName: \"selection\"\n"
    "                onClicked: App.setFreeCropEnabled(true)\n"
    "            }\n"
    "            AppListRow {\n                visible: Qt.platform.os === \"android\"\n",
)

replace_once(
    "src/qml/MapCanvas.qml",
    "    property bool selectionToolActive: false\n",
    "    property bool selectionToolActive: false\n"
    "    readonly property bool freeCropActive: App.freeCropEnabled\n"
    "    property point lastFreeCropBlock: Qt.point(0, 0)\n"
    "    property bool hasLastFreeCropBlock: false\n",
)
replace_once(
    "src/qml/MapCanvas.qml",
    "    function openBiomePicker() {\n",
    "    function freeCropBlockAt(position) {\n"
    "        if (!controller || !freeCropActive) return null\n"
    "        const info = controller.blockCoordinatesAt(position)\n"
    "        const x = Number(info.blockX)\n"
    "        const z = Number(info.blockZ)\n"
    "        if (!Number.isFinite(x) || !Number.isFinite(z)) return null\n"
    "        return Qt.point(x, z)\n"
    "    }\n"
    "    function beginFreeCropStroke(position) {\n"
    "        hasLastFreeCropBlock = false\n"
    "        updateFreeCropStroke(position)\n"
    "    }\n"
    "    function updateFreeCropStroke(position) {\n"
    "        const next = freeCropBlockAt(position)\n"
    "        if (!next) return\n"
    "        if (!hasLastFreeCropBlock) {\n"
    "            App.paintFreeCropColumn(next.x, next.y)\n"
    "            lastFreeCropBlock = next\n"
    "            hasLastFreeCropBlock = true\n"
    "            return\n"
    "        }\n"
    "        const dx = next.x - lastFreeCropBlock.x\n"
    "        const dz = next.y - lastFreeCropBlock.y\n"
    "        const steps = Math.max(Math.abs(dx), Math.abs(dz))\n"
    "        for (let i = 1; i <= steps; ++i) {\n"
    "            const t = i / steps\n"
    "            App.paintFreeCropColumn(Math.round(lastFreeCropBlock.x + dx * t),\n"
    "                                    Math.round(lastFreeCropBlock.y + dz * t))\n"
    "        }\n"
    "        lastFreeCropBlock = next\n"
    "    }\n"
    "    function endFreeCropStroke() { hasLastFreeCropBlock = false }\n\n"
    "    function openBiomePicker() {\n",
)
replace_once(
    "src/qml/MapCanvas.qml",
    "            property bool selecting: false\n"
    "            property bool movingImport: false\n",
    "            property bool selecting: false\n"
    "            property bool paintingFreeCrop: false\n"
    "            property bool movingImport: false\n",
)
replace_once(
    "src/qml/MapCanvas.qml",
    "                selecting = points === 1 && !canvas.importActive && canvas.selectionToolActive && !cameraOnlySequence\n"
    "                if (movingImport) {\n",
    "                paintingFreeCrop = points === 1 && !canvas.importActive && canvas.freeCropActive && !cameraOnlySequence\n"
    "                selecting = points === 1 && !canvas.importActive && canvas.selectionToolActive && !canvas.freeCropActive && !cameraOnlySequence\n"
    "                if (movingImport) {\n",
)
replace_once(
    "src/qml/MapCanvas.qml",
    "                } else if (selecting) {\n"
    "                    canvas.beginMapDrag()\n"
    "                    canvas.controller.beginSelectionDragAt(position)\n"
    "                } else if (points === 1) {\n",
    "                } else if (paintingFreeCrop) {\n"
    "                    canvas.beginMapDrag()\n"
    "                    canvas.beginFreeCropStroke(position)\n"
    "                } else if (selecting) {\n"
    "                    canvas.beginMapDrag()\n"
    "                    canvas.controller.beginSelectionDragAt(position)\n"
    "                } else if (points === 1) {\n",
)
replace_once(
    "src/qml/MapCanvas.qml",
    "                if (movingImport)\n"
    "                    canvas.controller.updateImportDragAt(position)\n"
    "                else if (selecting)\n",
    "                if (movingImport)\n"
    "                    canvas.controller.updateImportDragAt(position)\n"
    "                else if (paintingFreeCrop)\n"
    "                    canvas.updateFreeCropStroke(position)\n"
    "                else if (selecting)\n",
)
replace_once(
    "src/qml/MapCanvas.qml",
    "                if (movingImport && canvas.controller)\n"
    "                    canvas.controller.endImportDrag()\n"
    "                if (selecting && canvas.controller) {\n",
    "                if (movingImport && canvas.controller)\n"
    "                    canvas.controller.endImportDrag()\n"
    "                if (paintingFreeCrop) canvas.endFreeCropStroke()\n"
    "                if (selecting && canvas.controller) {\n",
)
replace_once(
    "src/qml/MapCanvas.qml",
    "                if (!canceled && activePoints === 1 && !selecting && !movingImport)\n"
    "                    canvas.endPanGesture()\n",
    "                if (!canceled && activePoints === 1 && !selecting && !movingImport && !paintingFreeCrop)\n"
    "                    canvas.endPanGesture()\n",
)
replace_once(
    "src/qml/MapCanvas.qml",
    "                selecting = false\n"
    "                movingImport = false\n",
    "                selecting = false\n"
    "                paintingFreeCrop = false\n"
    "                movingImport = false\n",
)
replace_once(
    "src/qml/MapImportPlacementOverlay.qml",
    '                    text: qsTr("Import")\n',
    '                    text: App.freeCropEnabled ? qsTr("Paste") : qsTr("Import")\n',
)

replace_once(
    "src/qml/MapCanvas.qml",
    "    MapCoordinateLabels {\n",
    "    Repeater {\n"
    "        model: App.freeCropColumns\n"
    "        delegate: Rectangle {\n"
    "            required property var modelData\n"
    "            readonly property real blockPixels: Math.max(1, mapOverlay.viewScale / 16)\n"
    "            x: canvas.width / 2 + (Number(modelData.x) / 16 - mapOverlay.viewCenterX) * mapOverlay.viewScale\n"
    "            y: canvas.height / 2 + (Number(modelData.z) / 16 - mapOverlay.viewCenterZ) * mapOverlay.viewScale\n"
    "            width: blockPixels\n"
    "            height: blockPixels\n"
    "            z: 2.5\n"
    "            color: \"#8066ccff\"\n"
    "            border.width: Math.max(0.5, blockPixels * 0.06)\n"
    "            border.color: \"#ffb8e8ff\"\n"
    "            visible: canvas.freeCropActive && x + width >= 0 && y + height >= 0 && x <= canvas.width && y <= canvas.height\n"
    "        }\n"
    "    }\n\n"
    "    AppCard {\n"
    "        id: freeCropPanel\n"
    "        visible: canvas.freeCropActive\n"
    "        z: 16\n"
    "        x: Theme.gapSmall\n"
    "        y: Theme.gapSmall\n"
    "        width: Math.min(parent.width - Theme.gapSmall * 2, freeCropControls.implicitWidth + Theme.gapMedium * 2)\n"
    "        contentItem: ColumnLayout {\n"
    "            id: freeCropControls\n"
    "            spacing: Theme.gapSmall\n"
    "            RowLayout {\n"
    "                Layout.fillWidth: true\n"
    "                AppButton { text: qsTr(\"Add\"); compact: true; primary: App.freeCropMode === 0; onClicked: App.setFreeCropMode(0) }\n"
    "                AppButton { text: qsTr(\"Deselect\"); compact: true; primary: App.freeCropMode === 1; onClicked: App.setFreeCropMode(1) }\n"
    "                AppButton { text: qsTr(\"Clear\"); compact: true; onClicked: App.clearFreeCropSelection() }\n"
    "            }\n"
    "            RowLayout {\n"
    "                Layout.fillWidth: true\n"
    "                Label { text: qsTr(\"Min Y\") }\n"
    "                SpinBox { from: -64; to: 1024; value: App.freeCropMinimumY; editable: true; onValueModified: App.setFreeCropHeightRange(value, App.freeCropMaximumY) }\n"
    "                Label { text: qsTr(\"Max Y\") }\n"
    "                SpinBox { from: -64; to: 1024; value: App.freeCropMaximumY; editable: true; onValueModified: App.setFreeCropHeightRange(App.freeCropMinimumY, value) }\n"
    "            }\n"
    "            CheckBox { id: freeCropReplaceEnabled; text: qsTr(\"Replace matching blocks\"); checked: false }\n"
    "            RowLayout {\n"
    "                Layout.fillWidth: true\n"
    "                visible: freeCropReplaceEnabled.checked\n"
    "                Label { text: qsTr(\"Replace\") }\n"
    "                TextField { id: freeCropSourceBlock; Layout.fillWidth: true; text: \"minecraft:dirt\"; selectByMouse: true; placeholderText: qsTr(\"Source block ID\") }\n"
    "            }\n"
    "            RowLayout {\n"
    "                Layout.fillWidth: true\n"
    "                visible: freeCropReplaceEnabled.checked\n"
    "                Label { text: qsTr(\"With\") }\n"
    "                TextField { id: freeCropReplacementBlock; Layout.fillWidth: true; text: \"minecraft:stone\"; selectByMouse: true; placeholderText: qsTr(\"Replacement block ID\") }\n"
    "            }\n"
    "            RowLayout {\n"
    "                Layout.fillWidth: true\n"
    "                Label { text: qsTr(\"Painted columns: %1\").arg(App.freeCropColumns.length) }\n"
    "                AppButton { text: qsTr(\"Copy\"); compact: true; primary: true; enabled: App.sourceDestinationAvailable && App.freeCropColumns.length > 0 && App.freeCropMinimumY <= App.freeCropMaximumY && (!freeCropReplaceEnabled.checked || (freeCropSourceBlock.text.trim().length > 0 && freeCropReplacementBlock.text.trim().length > 0)); onClicked: App.sendSourceMaskToDestination(App.freeCropColumns, App.freeCropMinimumY, App.freeCropMaximumY, false, false, false, freeCropReplaceEnabled.checked ? freeCropSourceBlock.text : "", freeCropReplaceEnabled.checked ? freeCropReplacementBlock.text : "") }\n"
    "                AppButton { text: qsTr(\"Close\"); compact: true; onClicked: App.setFreeCropEnabled(false) }\n"
    "            }\n"
    "        }\n"
    "    }\n\n"
    "    MapCoordinateLabels {\n",
)

print("Persistent 2D free-crop controls and map painting integrated.")
