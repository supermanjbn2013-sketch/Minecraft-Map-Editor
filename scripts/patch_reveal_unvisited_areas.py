#!/usr/bin/env python3
"""Add a non-destructive Bedrock behavior-pack exporter for selected chunks."""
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

replace_once("src/include/controller/mapcontroller.h",
    "    Q_INVOKABLE bool exportSelectionAsync(const QUrl& destination);\n",
    "    Q_INVOKABLE bool exportSelectionAsync(const QUrl& destination);\n    Q_INVOKABLE bool exportRevealPack(const QUrl& destination);\n")
replace_once("src/controller/mapcontroller.cpp", "#include <QGuiApplication>\n",
    "#include <QGuiApplication>\n#include <QBuffer>\n#include <QUuid>\n#include <QJsonArray>\n#include <QJsonDocument>\n#include <QJsonObject>\n#include <QtCore/private/qzipwriter_p.h>\n")
replace_once("src/controller/mapcontroller.cpp", '#include "loader/exportedregion.h"\n',
    '#include "loader/exportedregion.h"\n#include "io/documentio.h"\n')

replace_once("src/controller/mapcontroller.cpp", "bool MapController::beginImportAsync(const QUrl& source, int chunkX, int chunkZ) {\n", r'''bool MapController::exportRevealPack(const QUrl& destination) {
    if (destination.isEmpty() || !hasSelection()) {
        emit operationFailed(tr("Select one or more chunks before exporting the reveal pack."));
        return false;
    }
    QString dimension_id;
    switch (dimension()) {
        case 0: dimension_id = QStringLiteral("minecraft:overworld"); break;
        case 1: dimension_id = QStringLiteral("minecraft:nether"); break;
        case 2: dimension_id = QStringLiteral("minecraft:the_end"); break;
        default:
            emit operationFailed(tr("Reveal pack export supports the Overworld, Nether, and End dimensions only."));
            return false;
    }
    QJsonArray regions;
    for (const QRect& rect : map_view_state_.selection().region()) {
        QJsonObject item;
        item.insert(QStringLiteral("minX"), rect.x());
        item.insert(QStringLiteral("minZ"), rect.y());
        item.insert(QStringLiteral("maxX"), rect.x() + rect.width() - 1);
        item.insert(QStringLiteral("maxZ"), rect.y() + rect.height() - 1);
        regions.append(item);
    }
    if (regions.isEmpty()) {
        emit operationFailed(tr("The current selection is empty."));
        return false;
    }
    QString script = QString::fromUtf8(R"JS(
import { world, system } from "@minecraft/server";
const REGIONS = __REGIONS__;
const DIMENSION_ID = "__DIMENSION__";
const DONE_KEY = "mapeditor:reveal_done_v1";
async function revealSelectedChunks() {
    if (world.getDynamicProperty(DONE_KEY) === true) {
        world.sendMessage("[Map Editor] This selected-area reveal has already completed. You can now disable or remove the Reveal Unvisited Areas pack.");
        return;
    }
    const dimension = world.getDimension(DIMENSION_ID);
    const minY = dimension.heightRange.min;
    const maxY = dimension.heightRange.max;
    const manager = world.tickingAreaManager;
    const total = REGIONS.reduce((sum, r) => sum + (r.maxX - r.minX + 1) * (r.maxZ - r.minZ + 1), 0);
    let completed = 0;
    let saved = 0;
    let failed = 0;
    if (!manager || typeof manager.createTickingArea !== "function" || typeof manager.hasCapacity !== "function") {
        world.sendMessage("[Map Editor] ERROR: This Minecraft version does not provide the required TickingAreaManager API. No chunks were changed.");
        return;
    }
    world.sendMessage("[Map Editor] Reveal starting: " + total + " selected chunks. Ticking-area capacity: " + manager.chunkCount + "/" + manager.maxChunkCount + ". Existing blocks and explored chunks will not be deleted.");
    for (const region of REGIONS) {
        for (let cx = region.minX; cx <= region.maxX; cx++) {
            for (let cz = region.minZ; cz <= region.maxZ; cz++) {
                const id = "mapeditor_reveal_" + cx + "_" + cz;
                let areaCreated = false;
                const areaOptions = {
                    dimension: dimension,
                    from: { x: cx * 16, y: minY, z: cz * 16 },
                    to: { x: cx * 16 + 15, y: maxY - 1, z: cz * 16 + 15 }
                };
                try {
                    if (!manager.hasCapacity(areaOptions)) {
                        world.sendMessage("[Map Editor] STOPPED before changing chunk " + cx + ", " + cz + ": ticking-area capacity unavailable (" + manager.chunkCount + "/" + manager.maxChunkCount + "). No further chunks were attempted.");
                        return;
                    }
                    await manager.createTickingArea(id, areaOptions);
                    areaCreated = true;
                    let persisted = false;
                    // Do not assume the chunk center column contains air. Search
                    // every column and the full dimension height so tall builds,
                    // caves, and uneven terrain do not cause false failures.
                    for (let x = cx * 16; x < cx * 16 + 16 && !persisted; x++) {
                        for (let z = cz * 16; z < cz * 16 + 16 && !persisted; z++) {
                            for (let y = maxY - 1; y >= minY; y--) {
                                const block = dimension.getBlock({ x: x, y: y, z: z });
                                if (block && block.isAir) {
                                    const original = block.permutation;
                                    block.setType("minecraft:barrier");
                                    block.setPermutation(original);
                                    persisted = true;
                                    break;
                                }
                            }
                        }
                    }
                    if (persisted) saved++;
                    else failed++;
                } catch (error) {
                    failed++;
                    const detail = error && error.stack ? String(error.stack) : String(error);
                    world.sendMessage("[Map Editor] STOPPED at first chunk failure " + cx + ", " + cz + ": " + detail + ". Ticking-area capacity: " + manager.chunkCount + "/" + manager.maxChunkCount + ". No more chunks were attempted.");
                    return;
                } finally {
                    if (areaCreated) {
                        try { manager.removeTickingArea(id); } catch (_) {}
                    }
                }
                completed++;
                if (completed % 16 === 0 || completed === total) {
                    world.sendMessage("[Map Editor] Reveal progress: " + completed + "/" + total + " chunks. Saved: " + saved + ". Skipped/failed: " + failed + ".");
                }
            }
        }
    }
    if (failed === 0) {
        world.setDynamicProperty(DONE_KEY, true);
        world.sendMessage("[Map Editor] Reveal complete. " + saved + " chunks were loaded and marked for saving. You may now disable or remove this behavior pack.");
    } else {
        world.sendMessage("[Map Editor] Finished with " + failed + " chunks not confirmed saved. Keep the pack enabled and reopen the world to retry.");
    }
}
system.runTimeout(() => {
    revealSelectedChunks().catch(error => world.sendMessage("[Map Editor] Reveal failed: " + String(error)));
}, 40);
)JS");
    script.replace(QStringLiteral("__REGIONS__"), QString::fromUtf8(QJsonDocument(regions).toJson(QJsonDocument::Compact)));
    script.replace(QStringLiteral("__DIMENSION__"), dimension_id);
    const QJsonObject manifest{
        {QStringLiteral("format_version"), 2},
        {QStringLiteral("header"), QJsonObject{
             {QStringLiteral("name"), QStringLiteral("Minecraft Map Editor - Reveal Unvisited Areas")},
             {QStringLiteral("description"), QStringLiteral("Non-destructive selected-area chunk generation and save helper.")},
             {QStringLiteral("uuid"), QUuid::createUuid().toString(QUuid::WithoutBraces)},
             {QStringLiteral("version"), QJsonArray{1, 0, 0}},
             {QStringLiteral("min_engine_version"), QJsonArray{1, 26, 30}}
         }},
        {QStringLiteral("modules"), QJsonArray{QJsonObject{
             {QStringLiteral("type"), QStringLiteral("script")},
             {QStringLiteral("language"), QStringLiteral("javascript")},
             {QStringLiteral("uuid"), QUuid::createUuid().toString(QUuid::WithoutBraces)},
             {QStringLiteral("version"), QJsonArray{1, 0, 0}},
             {QStringLiteral("entry"), QStringLiteral("scripts/main.js")}
         }}},
        {QStringLiteral("dependencies"), QJsonArray{QJsonObject{
             {QStringLiteral("module_name"), QStringLiteral("@minecraft/server")},
             {QStringLiteral("version"), QStringLiteral("2.8.0")}
         }}}
    };
    // Build the ZIP in a seekable memory buffer first. Android SAF document
    // providers often expose non-seekable output streams; QZipWriter must not
    // write its ZIP central directory directly to those provider streams.
    QByteArray archiveBytes;
    QBuffer archiveBuffer(&archiveBytes);
    if (!archiveBuffer.open(QIODevice::WriteOnly)) {
        emit operationFailed(tr("Could not open the temporary reveal-pack archive buffer."));
        return false;
    }
    QZipWriter archive(&archiveBuffer);
    archive.addFile(QStringLiteral("manifest.json"), QJsonDocument(manifest).toJson(QJsonDocument::Compact));
    archive.addFile(QStringLiteral("scripts/main.js"), script.toUtf8());
    archive.close();
    archiveBuffer.close();
    if (archive.status() != QZipWriter::NoError || archiveBytes.isEmpty()) {
        emit operationFailed(tr("Could not create the reveal behavior pack archive."));
        return false;
    }
    const QString error = io::DocumentIo::writeBytes(destination, archiveBytes);
    if (!error.isEmpty()) {
        emit operationFailed(tr("Could not save the reveal pack to the selected location: %1").arg(error));
        return false;
    }
    return true;
}

bool MapController::beginImportAsync(const QUrl& source, int chunkX, int chunkZ) {
''')

replace_once("src/qml/MapContextMenu.qml", "    signal exportSelectionRequested\n",
    "    signal exportSelectionRequested\n    signal revealUnvisitedRequested\n")
replace_once("src/qml/MapContextMenu.qml", '''        AppMenuItem {
            text: qsTr("Save selected build area (.bchks)")
            enabled: root.operationEnabled
            onTriggered: root.exportSelectionRequested()
        }
''', '''        AppMenuItem {
            text: qsTr("Save selected build area (.bchks)")
            enabled: root.operationEnabled
            onTriggered: root.exportSelectionRequested()
        }
        AppMenuItem {
            text: qsTr("Reveal unvisited areas")
            enabled: root.operationEnabled
            onTriggered: root.revealUnvisitedRequested()
        }
''')
replace_once("src/qml/MapCanvas.qml", '''    FileUrlDialog {
        id: screenshotDialog
''', '''    FileUrlDialog {
        id: revealPackDialog
        title: qsTr("Export Reveal Unvisited Areas behavior pack")
        fileMode: FileDialog.SaveFile
        defaultSuffix: "mcpack"
        nameFilters: ["Minecraft behavior pack (*.mcpack)", "All files (*)"]
        onAccepted: {
            if (canvas.controller && canvas.controller.exportRevealPack(selectedUrl))
                App.notifications.info(qsTr("Reveal pack exported"), qsTr("Import the .mcpack into Minecraft, activate it in the selected world, and open that world to reveal the selected chunks."))
        }
    }
    FileUrlDialog {
        id: screenshotDialog
''')
replace_once("src/qml/MapCanvas.qml", "        onExportSelectionRequested: canvas.openChunkRegionExport()\n",
    "        onExportSelectionRequested: canvas.openChunkRegionExport()\n        onRevealUnvisitedRequested: canvas.openRevealPackDialog()\n")
replace_once("src/qml/MapCanvas.qml", "    function openChunkRegionExport() {\n",
    '''    function openRevealPackDialog() {
        if (!controller || !controller.hasSelection || controller.operationRunning)
            return
        revealPackDialog.selectedFile = FileDialogSupport.selectedUrl(revealPackDialog, "RevealUnvisitedAreas.mcpack")
        revealPackDialog.open()
    }
    function openChunkRegionExport() {
''')
print("Reveal Unvisited Areas behavior-pack export integration applied.")
