#!/usr/bin/env python3
"""Source-contract audit for the app intro animation and persistent named themes."""
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
UP=ROOT/"upstream"/"BedrockMap"
main=(UP/"src/qml/Main.qml").read_text(encoding="utf-8")
theme=(UP/"src/qml/Theme.qml").read_text(encoding="utf-8")
settings=(UP/"src/qml/SettingsPage.qml").read_text(encoding="utf-8")
vm=(UP/"src/controller/settingsviewmodel.cpp").read_text(encoding="utf-8")
entry=(UP/"src/qml/main.cpp").read_text(encoding="utf-8")

checks={
    "one-time startup overlay":"id: startupIntro" in main and "interval: 2450" in main,
    "animated logo and rings":"pulseRingOne" in main and "pulseRingTwo" in main and "Easing.OutBack" in main,
    "animated progress and dismiss":"introProgressFill" in main and "function dismiss()" in main and "onClicked: startupIntro.dismiss()" in main,
    "overlay above editor":"z: 2000" in main,
    "ocean palette":"readonly property var oceanPalette" in theme,
    "forest palette":"readonly property var forestPalette" in theme,
    "sunset palette":"readonly property var sunsetPalette" in theme,
    "violet palette":"readonly property var violetPalette" in theme,
    "theme mode resolution":'mode === "ocean"' in theme and 'mode === "forest"' in theme and 'mode === "sunset"' in theme and 'mode === "violet"' in theme,
    "settings theme choices":'["light", "dark", "black", "ocean", "forest", "sunset", "violet", "system"]' in settings,
    "settings theme labels":'qsTr("Ocean")' in settings and 'qsTr("Forest")' in settings and 'qsTr("Sunset")' in settings and 'qsTr("Violet")' in settings,
    "settings model accepts themes":'QStringLiteral("ocean")' in vm and 'QStringLiteral("forest")' in vm and 'QStringLiteral("sunset")' in vm and 'QStringLiteral("violet")' in vm,
    "Qt system palette hints":'colorTheme == QStringLiteral("ocean")' in entry and 'colorTheme == QStringLiteral("violet")' in entry,
    "theme toggle recognizes dark presets":'["black", "dark", "ocean", "forest", "sunset", "violet"]' in main,
}
failed=[name for name,ok in checks.items() if not ok]
if failed:raise SystemExit(f"Startup animation/theme contract audit failed: {failed}")
print(f"Startup animation and {4} additional named theme presets passed {len(checks)} source checks.")
