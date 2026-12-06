#!/usr/bin/env python3
"""Open the 3D page immediately for a highlighted selection and harden area sizing."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"

qml_path = UP / "src/qml/WorldWorkspace.qml"
qml = qml_path.read_text(encoding="utf-8")

old_entry = 'enabled: !!voxelView && voxelView.hasVoxelModel,'
new_entry = 'enabled: !!voxelView && (voxelView.hasVoxelModel || workspace.selectionChunkCount > 0),'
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
        // A highlighted area can be opened before its voxel model exists.
        // openVoxelView starts the asynchronous load and opens the page now;
        // waiting for hasVoxelModel here made the 3D entry appear unresponsive.
        if (!session.voxelView.hasVoxelModel) {
            openVoxelView()
            return
        }
        canvas.selectionToolActive = false
        childPages.open("voxel")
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

print("3D view now opens immediately for highlighted selections; chunk-area sizing uses checked 64-bit arithmetic.")
