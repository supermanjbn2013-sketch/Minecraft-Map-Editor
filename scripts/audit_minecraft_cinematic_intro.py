#!/usr/bin/env python3
"""Audit the full-screen voxel intro and Minecraft-inspired editor colors."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
UP=ROOT/"upstream"/"BedrockMap"
main=(UP/"src/qml/Main.qml").read_text(encoding="utf-8")
theme=(UP/"src/qml/Theme.qml").read_text(encoding="utf-8")
checks={
 "full-screen overlay":"id: startupIntro" in main and "anchors.fill: parent" in main and "z: 2000" in main,
 "cinematic timed reveal":"interval: 6200" in main and "duration: 3200" in main,
 "intro starts after first rendered frame":"function onFrameSwapped()" in main and "introTimer.start()" in main and "running: false" in main,
 "startup dialogs wait for intro":"function continueStartupAfterIntro()" in main and "window.continueStartupAfterIntro()" in main,
 "voxel hills and tiles":"Stepped voxel hills made from individual grass and dirt blocks" in main and "rearVoxelHills" in main and "frontVoxelHills" in main and "Floating voxel tiles" in main,
 "grass and dirt foreground":"Grass top and layered dirt foreground" in main and '"#765338"' in main,
 "animated block emblem":"voxelLogo" in main and "Easing.OutBack" in main,
 "large title reveal":'qsTr("MINECRAFT")' in main and 'qsTr("MAP EDITOR")' in main,
 "tap to skip":"onClicked: startupIntro.dismiss()" in main,
 "Minecraft editor colors":'"#18231b"' in theme and '"#29372b"' in theme and '"#8fbd55"' in theme,
}
failed=[k for k,v in checks.items() if not v]
if failed: raise SystemExit(f"Voxel intro audit failed: {failed}")
print(f"Minecraft cinematic intro and block palette passed {len(checks)} checks.")
