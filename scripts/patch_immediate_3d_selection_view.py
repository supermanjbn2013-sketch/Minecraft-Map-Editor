#!/usr/bin/env python3
"""Open the 3D page immediately for a highlighted selection and harden area sizing."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"

qml_path = UP / "src/qml/WorldWorkspace.qml"
qml = qml_path.read_text(encoding="utf-8")

old_entry = 'enabled: !!voxelView && voxelView.hasVoxelModel,'
new_entry = 'enabled: !!voxelView,'
if new_entry not in qml:
    if old_entry not in qml:
        raise SystemExit("3D workspace entry enablement context not found.")
    qml = qml.replace(old_entry, new_entry, 1)

old_toggle = """    function toggleVoxelView() {
        if (voxelViewOpen) {
            childPages.pop()
            return
        }
        if (!session || !session.voxelView || !session.voxelView.hasVoxelModel)
            return
        canvas.selectionToolActive = false
        childPages.open("voxel")
    }"""
new_toggle = """    function toggleVoxelView() {
        if (voxelViewOpen) {
            childPages.pop()
            return
        }
        if (!session || !session.voxelView)
            return
        // Always enter the 3D page. openVoxelView chooses the highlighted
        // selection when present, otherwise the current visible map area,
        // and starts the asynchronous volume load before showing the page.
        openVoxelView()
    }"""
if new_toggle not in qml:
    if old_toggle not in qml:
        raise SystemExit("toggleVoxelView implementation context not found.")
    qml = qml.replace(old_toggle, new_toggle, 1)

qml_path.write_text(qml, encoding="utf-8")

# ChunkArea::width()/height() return int, so avoid their potentially overflowing
# subtraction and avoid int multiplication for the progress denominator.
cpp_path = UP / "src/controller/worldvolumesource.cpp"
cpp = cpp_path.read_text(encoding="utf-8")
if "#include <cstdint>" not in cpp:
    cpp = cpp.replace("#include <algorithm>\n", "#include <algorithm>\n#include <cstdint>\n#include <limits>\n", 1)

old_size = """        const int columns = area.width();
        const int rows = area.height();
        const int totalChunks = std::max(1, columns * rows);
        std::vector<std::vector<bl::chunk*>> chunks(static_cast<size_t>(columns),
                                                    std::vector<bl::chunk*>(static_cast<size_t>(rows), nullptr));
        std::vector<std::unique_ptr<bl::chunk>> ownedChunks;
        ownedChunks.reserve(static_cast<size_t>(totalChunks));"""
new_size = """        const int64_t columns64 = int64_t(area.maxChunkX) - int64_t(area.minChunkX) + 1;
        const int64_t rows64 = int64_t(area.maxChunkZ) - int64_t(area.minChunkZ) + 1;
        if (columns64 <= 0 || rows64 <= 0 || columns64 > std::numeric_limits<int>::max() ||
            rows64 > std::numeric_limits<int>::max() ||
            columns64 > std::numeric_limits<int64_t>::max() / rows64)
            return {};
        const int columns = static_cast<int>(columns64);
        const int rows = static_cast<int>(rows64);
        const int64_t totalChunks = columns64 * rows64;
        if (static_cast<uint64_t>(columns64) > std::numeric_limits<size_t>::max() / sizeof(std::vector<bl::chunk*>) ||
            static_cast<uint64_t>(rows64) > std::numeric_limits<size_t>::max() / sizeof(bl::chunk*) ||
            static_cast<uint64_t>(totalChunks) > std::numeric_limits<size_t>::max() / sizeof(std::unique_ptr<bl::chunk>) ||\n            static_cast<uint64_t>(totalChunks) > std::numeric_limits<size_t>::max() / sizeof(bl::chunk*))
            return {};
        std::vector<std::vector<bl::chunk*>> chunks(static_cast<size_t>(columns),
                                                    std::vector<bl::chunk*>(static_cast<size_t>(rows), nullptr));
        std::vector<std::unique_ptr<bl::chunk>> ownedChunks;
        ownedChunks.reserve(static_cast<size_t>(totalChunks));"""
if new_size not in cpp:
    if old_size not in cpp:
        raise SystemExit("3D chunk-area sizing block not found.")
    cpp = cpp.replace(old_size, new_size, 1)

cpp = cpp.replace("reportProgress(5 + completed * 30 / totalChunks);",
                  "reportProgress(5 + static_cast<int>(int64_t(completed) * 30 / totalChunks));", 1)
cpp = cpp.replace("reportProgress(35 + count * 30 / totalChunks);",
                  "reportProgress(35 + static_cast<int>(int64_t(count) * 30 / totalChunks));", 1)
cpp_path.write_text(cpp, encoding="utf-8")


# Do not discard a requested 3D-area load while another voxel operation is active.
controller_path = UP / "src/controller/blockvolumecontroller.cpp"
controller = controller_path.read_text(encoding="utf-8")
old_finish = """void BlockVolumeController::finishOperation() {
    // setLoader() may already have drained and reset this operation.
    if (operation_ == Operation::None) return;
    const bool superseded = operation_ == Operation::Loading && pending_load_;
    auto finish = watcher_.result();
    setOperation(Operation::None);
    if (superseded) {
        std::exchange(pending_load_, {})();
        return;
    }
    if (finish) finish();
}"""
new_finish = """void BlockVolumeController::finishOperation() {
    // setLoader() may already have drained and reset this operation.
    if (operation_ == Operation::None) return;
    const bool hasPending = static_cast<bool>(pending_load_);
    const bool superseded = operation_ == Operation::Loading && hasPending;
    auto finish = watcher_.result();
    setOperation(Operation::None);
    if (superseded) {
        std::exchange(pending_load_, {})();
        return;
    }
    if (finish) finish();
    // Run a queued 3D-area request after any non-loading operation completes.
    if (pending_load_) std::exchange(pending_load_, {})();
}"""
if new_finish not in controller:
    if old_finish not in controller:
        raise SystemExit("BlockVolumeController::finishOperation context not found.")
    controller = controller.replace(old_finish, new_finish, 1)

old_load = """void BlockVolumeController::load(BlockVolumeRequest request) {
    if (!source_) return;
    if (loading()) {
        pending_load_ = [this, request = std::move(request)]() mutable { startLoad(std::move(request), false); };
        return;
    }
    if (busy()) return;
    startLoad(std::move(request), false);
}"""
new_load = """void BlockVolumeController::load(BlockVolumeRequest request) {
    if (!source_) return;
    if (busy()) {
        // Keep the newest requested area and start it when the active operation ends.
        pending_load_ = [this, request = std::move(request)]() mutable { startLoad(std::move(request), false); };
        return;
    }
    startLoad(std::move(request), false);
}"""
if new_load not in controller:
    if old_load not in controller:
        raise SystemExit("BlockVolumeController::load context not found.")
    controller = controller.replace(old_load, new_load, 1)
controller_path.write_text(controller, encoding="utf-8")

# Surface volume-load failures to the user instead of leaving a blank 3D page.
preview_path = UP / "src/qml/VoxelPreview.qml"
preview = preview_path.read_text(encoding="utf-8")
old_connection = """        function onImportFailed(message) {
            App.notifications.error(qsTr("Import failed"), "", message)
        }
        function onImportFinished() {"""
new_connection = """        function onImportFailed(message) {
            App.notifications.error(qsTr("Import failed"), "", message)
        }
        function onLoadFailed(message) {
            App.notifications.error(qsTr("3D area could not be loaded"), "", message)
        }
        function onImportFinished() {"""
if new_connection not in preview:
    if old_connection not in preview:
        raise SystemExit("VoxelPreview load-failure notification insertion point not found.")
    preview = preview.replace(old_connection, new_connection, 1)
preview_path.write_text(preview, encoding="utf-8")

print("3D view opens immediately, queues area loads during busy operations, reports load failures, and uses checked 64-bit area sizing.")
