#!/usr/bin/env python3
"""Audit stable native startup and Minecraft-inspired editor colors."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
UP=ROOT/"upstream"/"BedrockMap"
main=(UP/"src/qml/Main.qml").read_text(encoding="utf-8")
theme=(UP/"src/qml/Theme.qml").read_text(encoding="utf-8")
checks={
 "custom QML startup overlay disabled":"id: startupIntro" not in main and "function onFrameSwapped()" not in main,
 "normal startup notice lifecycle restored":"sidebarCollapsed = App.runtimeSettings.collapseSidebarOnStartup" in main and "App.settings.startupNoticeRequired" in main and "App.checkForUpdates()" in main,
 "no deferred intro callback":"continueStartupAfterIntro" not in main,
 "Minecraft editor colors":'"#18231b"' in theme and '"#29372b"' in theme and '"#8fbd55"' in theme,
}
failed=[k for k,v in checks.items() if not v]
if failed: raise SystemExit(f"Android startup stability audit failed: {failed}")
print(f"Stable startup and Minecraft editor palette passed {len(checks)} checks.")
