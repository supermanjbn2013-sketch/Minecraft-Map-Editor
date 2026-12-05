#!/usr/bin/env python3
"""Audit the RealWorld2MCPE -> active destination world .mcstructure handoff."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream" / "BedrockMap"

def require(path: str, fragments: tuple[str, ...]) -> str:
    target = UP / path
    if not target.is_file():
        raise SystemExit(f"Missing required source: {path}")
    source = target.read_text(encoding="utf-8")
    missing = [item for item in fragments if item not in source]
    if missing:
        raise SystemExit(f"{path} is missing external structure handoff contracts: {missing}")
    return source

def main() -> int:
    cpp = require("src/controller/appcontroller.cpp", (
        "void AppController::openMcstructureFile(const QUrl& url)",
        "qobject_cast<WorldSession*>(sessions_.activeSession())",
        "if (world->ready())",
        "if (importStructureIntoActiveWorld(url))",
        "Structure received. Adjust its XYZ placement, then confirm import into this world.",
        "sessions_.openMcstructureFile(url)",
    ))
    body = cpp.split("void AppController::openMcstructureFile(const QUrl& url)", 1)[1].split(
        "void AppController::openNbtFile", 1)[0]
    if body.index("importStructureIntoActiveWorld(url)") > body.index("sessions_.openMcstructureFile(url)"):
        raise SystemExit("Incoming structure must be routed to the active world before standalone preview fallback.")

    manifest = require("android/AndroidManifest.xml", (
        'android:name="io.github.hhhxiao.bedrockmap.BedrockMapActivity"',
        'android:name="android.intent.action.VIEW"',
        'android:mimeType="application/x-mcstructure"',
        'android:name="android.intent.action.SEND"',
    ))
    activity = require("android/src/io/github/hhhxiao/bedrockmap/BedrockMapActivity.java", (
        "Intent.ACTION_SEND",
        "Intent.ACTION_VIEW",
        "Intent.EXTRA_STREAM",
        "Intent.FLAG_GRANT_READ_URI_PERMISSION",
    ))
    require("src/controller/appcontroller.cpp", (
        "bool AppController::importStructureIntoActiveWorld(const QUrl& url)",
        "voxel->importStructure(url)",
    ))
    print("Android .mcstructure VIEW/SEND receive path and active-world placement-preview routing passed.")
    print("LIMIT: source audit only; phone-to-phone app handoff and final world save still require device verification.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
