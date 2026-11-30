#!/usr/bin/env python3
"""Apply the maintained fit-explored-map patch to the pinned BedrockMap source."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"

def replace(path, old, new):
    p = UP / path
    s = p.read_text(encoding="utf-8")
    if new in s:
        print(f"Already patched: {path}")
        return
    if old not in s:
        raise SystemExit(f"Patch context not found in {path}")
    p.write_text(s.replace(old, new, 1), encoding="utf-8")
    print(f"Patched: {path}")

replace(
    "src/include/controller/mapcontroller.h",
    "    Q_INVOKABLE bool centerOnInitialMapPosition();\n",
    "    Q_INVOKABLE bool centerOnInitialMapPosition();\n"
    "    /// Fit the current dimension's indexed explored chunks inside the map viewport.\n"
    "    Q_INVOKABLE bool fitExploredMap();\n",
)

replace(
    "src/controller/mapcontroller.cpp",
    "void MapController::gotoBlock(int x, int z) { (void)centerOnBlockPosition(x, z); }\n",
    """void MapController::gotoBlock(int x, int z) { (void)centerOnBlockPosition(x, z); }

bool MapController::fitExploredMap() {
    if (!loader_ || !loader_->isOpen() || !loader_->preloadAllChunkCoords() || !loader_->chunkCoordsReady()) return false;
    const auto bounds = loader_->chunkCoords().boundingBox(map_view_state_.dim());
    const QSize viewport = map_view_state_.viewportSize();
    if (!bounds || !bounds->valid || viewport.width() <= 0 || viewport.height() <= 0) return false;

    constexpr qreal PADDING = 28.0;
    const qreal chunks_wide = static_cast<qreal>(bounds->max_x) - bounds->min_x + 1.0;
    const qreal chunks_high = static_cast<qreal>(bounds->max_z) - bounds->min_z + 1.0;
    const qreal available_width = std::max<qreal>(1.0, viewport.width() - 2.0 * PADDING);
    const qreal available_height = std::max<qreal>(1.0, viewport.height() - 2.0 * PADDING);
    const qreal fit_scale = std::min(available_width / chunks_wide, available_height / chunks_high);

    applyZoomLimits();
    map_view_state_.setScale(fit_scale, QPointF(viewport.width() / 2.0, viewport.height() / 2.0));
    const qreal center_x_blocks = (static_cast<qreal>(bounds->min_x) + bounds->max_x + 1.0) * 8.0;
    const qreal center_z_blocks = (static_cast<qreal>(bounds->min_z) + bounds->max_z + 1.0) * 8.0;
    initial_position_applied_ = true;
    return centerOnBlockPosition(center_x_blocks, center_z_blocks);
}
""",
)

replace(
    "src/qml/WorldWorkspace.qml",
    """                    AppIconButton {
                        iconName: "zoom_out"
                        label: qsTr("Zoom out")
                        onClicked: canvas.zoomOut()
                    }
                    AppIconButton {
                        iconName: "locate"
""",
    """                    AppIconButton {
                        iconName: "zoom_out"
                        label: qsTr("Zoom out")
                        onClicked: canvas.zoomOut()
                    }
                    AppIconButton {
                        iconName: "zoom_out_map"
                        label: qsTr("Fit explored map")
                        onClicked: workspace.mapController.fitExploredMap()
                    }
                    AppIconButton {
                        iconName: "locate"
""",
)
