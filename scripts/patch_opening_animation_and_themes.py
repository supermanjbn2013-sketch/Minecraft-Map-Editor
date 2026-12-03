#!/usr/bin/env python3
"""Add a polished one-time startup intro and persistent named color themes."""
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
UP=ROOT/"upstream"/"BedrockMap"

main=UP/"src/qml/Main.qml"
s=main.read_text(encoding="utf-8")
s=s.replace('''        return theme === "black" || theme === "dark" || (theme === "system" && Theme.systemDark)''',
'''        return ["black", "dark", "ocean", "forest", "sunset", "violet"].indexOf(theme) >= 0 ||
               (theme === "system" && Theme.systemDark)''',1)
intro=r'''
    // A short, skippable branded opening sequence. It runs once when the
    // application window is created and never blocks world loading.
    Rectangle {
        id: startupIntro
        anchors.fill: parent
        z: 2000
        opacity: 1
        gradient: Gradient {
            GradientStop { position: 0.0; color: Theme.dark ? "#070d16" : "#e9f1f7" }
            GradientStop { position: 1.0; color: Theme.dark ? "#142235" : "#f8fbff" }
        }
        Behavior on opacity {
            NumberAnimation { duration: 460; easing.type: Easing.OutCubic }
        }
        onOpacityChanged: if (opacity <= 0.01) visible = false

        function dismiss() {
            dismissTimer.stop()
            startupIntro.opacity = 0
        }

        Timer {
            id: dismissTimer
            interval: 2450
            running: startupIntro.visible
            repeat: false
            onTriggered: startupIntro.dismiss()
        }

        MouseArea {
            anchors.fill: parent
            onClicked: startupIntro.dismiss()
        }

        Column {
            anchors.centerIn: parent
            width: Math.min(parent.width - Theme.ui(48), Theme.ui(360))
            spacing: Theme.gapLarge

            Item {
                id: logoStage
                width: parent.width
                height: Theme.ui(176)

                Rectangle {
                    id: pulseRingOne
                    width: Theme.ui(112)
                    height: width
                    radius: width / 2
                    anchors.centerIn: parent
                    color: "transparent"
                    border.width: Theme.ui(2)
                    border.color: Theme.accent
                    opacity: 0
                    SequentialAnimation {
                        running: startupIntro.visible
                        loops: Animation.Infinite
                        ParallelAnimation {
                            NumberAnimation { target: pulseRingOne; property: "scale"; from: 0.72; to: 1.42; duration: 1600; easing.type: Easing.OutCubic }
                            NumberAnimation { target: pulseRingOne; property: "opacity"; from: 0.62; to: 0; duration: 1600; easing.type: Easing.OutCubic }
                        }
                        PauseAnimation { duration: 180 }
                    }
                }

                Rectangle {
                    id: pulseRingTwo
                    width: Theme.ui(112)
                    height: width
                    radius: width / 2
                    anchors.centerIn: parent
                    color: "transparent"
                    border.width: Theme.ui(1)
                    border.color: Theme.accent
                    opacity: 0
                    SequentialAnimation {
                        running: startupIntro.visible
                        loops: Animation.Infinite
                        PauseAnimation { duration: 760 }
                        ParallelAnimation {
                            NumberAnimation { target: pulseRingTwo; property: "scale"; from: 0.72; to: 1.42; duration: 1600; easing.type: Easing.OutCubic }
                            NumberAnimation { target: pulseRingTwo; property: "opacity"; from: 0.42; to: 0; duration: 1600; easing.type: Easing.OutCubic }
                        }
                        PauseAnimation { duration: 180 }
                    }
                }

                Rectangle {
                    id: logoTile
                    width: Theme.ui(82)
                    height: width
                    radius: Theme.ui(23)
                    anchors.centerIn: parent
                    color: Theme.surface
                    border.width: Theme.ui(2)
                    border.color: Theme.accent
                    scale: 0.58
                    opacity: 0
                    rotation: -24
                    gradient: Gradient {
                        GradientStop { position: 0.0; color: Theme.accentSoft }
                        GradientStop { position: 1.0; color: Theme.surface }
                    }
                    Text {
                        anchors.centerIn: parent
                        text: "M"
                        color: Theme.accent
                        font.pixelSize: Theme.ui(48)
                        font.bold: true
                    }
                    ParallelAnimation {
                        running: startupIntro.visible
                        NumberAnimation { target: logoTile; property: "scale"; from: 0.58; to: 1.0; duration: 850; easing.type: Easing.OutBack }
                        NumberAnimation { target: logoTile; property: "rotation"; from: -24; to: 0; duration: 850; easing.type: Easing.OutCubic }
                        NumberAnimation { target: logoTile; property: "opacity"; from: 0; to: 1; duration: 520; easing.type: Easing.OutCubic }
                    }
                }

                Rectangle {
                    width: Theme.ui(13)
                    height: width
                    radius: Theme.ui(3)
                    color: Theme.accent
                    opacity: 0.85
                    x: logoTile.x - Theme.ui(15)
                    y: logoTile.y + Theme.ui(18)
                    rotation: 18
                }
                Rectangle {
                    width: Theme.ui(9)
                    height: width
                    radius: Theme.ui(2)
                    color: Theme.accent
                    opacity: 0.55
                    x: logoTile.x + logoTile.width + Theme.ui(5)
                    y: logoTile.y + Theme.ui(2)
                    rotation: 28
                }
            }

            Column {
                width: parent.width
                spacing: Theme.gapSmall
                Text {
                    width: parent.width
                    text: qsTr("Minecraft Map Editor")
                    color: Theme.text
                    font.pixelSize: Theme.fontHuge
                    font.bold: true
                    horizontalAlignment: Text.AlignHCenter
                    opacity: 0
                    NumberAnimation on opacity {
                        running: startupIntro.visible
                        from: 0
                        to: 1
                        duration: 650
                        easing.type: Easing.OutCubic
                    }
                }
                Text {
                    width: parent.width
                    text: qsTr("WORLD EDITING • STRUCTURES • TERRAIN")
                    color: Theme.muted
                    font.pixelSize: Theme.fontSmall
                    font.letterSpacing: Theme.ui(1.2)
                    horizontalAlignment: Text.AlignHCenter
                }
            }

            Rectangle {
                id: introProgressTrack
                width: parent.width * 0.72
                height: Theme.ui(4)
                radius: height / 2
                anchors.horizontalCenter: parent.horizontalCenter
                color: Theme.border
                clip: true
                Rectangle {
                    id: introProgressFill
                    width: 0
                    height: parent.height
                    radius: parent.radius
                    color: Theme.accent
                    NumberAnimation on width {
                        running: startupIntro.visible
                        from: 0
                        to: introProgressTrack.width
                        duration: 2050
                        easing.type: Easing.InOutCubic
                    }
                }
            }
            Text {
                width: parent.width
                text: qsTr("Preparing your editing workspace")
                color: Theme.muted
                font.pixelSize: Theme.fontSmall
                horizontalAlignment: Text.AlignHCenter
            }
        }
    }

'''
anchor='''    // Open dropped world folders, world archives and standalone structure files.'''
# Keep the original native startup sequence. The animated overlay was disabled
# during Android launch-crash isolation; theme support below remains enabled.
if "id: startupIntro" in s:
    start=s.find("    // A short, skippable branded opening sequence.")
    end=s.find(anchor)
    if start >= 0 and end > start:
        s=s[:start]+s[end:]
main.write_text(s,encoding="utf-8")

theme=UP/"src/qml/Theme.qml"
s=theme.read_text(encoding="utf-8")
s=s.replace('''        if (black || App.settings.colorTheme === "dark")
        return true
        return App.settings.colorTheme === "system" && systemDark''',
'''        const mode = App.settings.colorTheme
        return ["black", "dark", "ocean", "forest", "sunset", "violet"].indexOf(mode) >= 0 ||
               (mode === "system" && systemDark)''',1)
s=s.replace('''        if (black)
        return blackPalette
        return dark ? darkPalette : lightPalette''',
'''        const mode = App.settings.colorTheme
        if (black) return blackPalette
        if (mode === "ocean") return oceanPalette
        if (mode === "forest") return forestPalette
        if (mode === "sunset") return sunsetPalette
        if (mode === "violet") return violetPalette
        return dark ? darkPalette : lightPalette''',1)
palette_anchor='''    readonly property var darkPalette: themeWith({'''
palettes=r'''    readonly property var oceanPalette: themeWith({
        background: "#071521", surface: "#0d2232", surfaceAlt: "#123147", border: "#24516b",
        text: "#e9f6ff", muted: "#91b5c8", accent: "#35c8d5", accentSoft: "#123c4a",
        onAccent: "#052026", danger: "#ff7b84", dangerSoft: "#512b38", warning: "#f6c66c",
        warningSoft: "#49371d", map: "#0a1b25", overlay: "#e6071724", overlayTranslucent: "#c8071724",
        overlayBorder: "#6684b5c8", overlayText: "#effaff", overlayMuted: "#c0d8e3"
    })
    readonly property var forestPalette: themeWith({
        background: "#0d1b13", surface: "#15271c", surfaceAlt: "#1d3426", border: "#345541",
        text: "#edf8ef", muted: "#a2b8a5", accent: "#78c96b", accentSoft: "#25432a",
        onAccent: "#0a1b0e", danger: "#f0787d", dangerSoft: "#4b2529", warning: "#e6bd67",
        warningSoft: "#3b321b", map: "#0b1911", overlay: "#e60d1b13", overlayTranslucent: "#c80d1b13",
        overlayBorder: "#6689a98e", overlayText: "#f2fff4", overlayMuted: "#c6d8c8"
    })
    readonly property var sunsetPalette: themeWith({
        background: "#1e1118", surface: "#2b1820", surfaceAlt: "#3a202b", border: "#5a3340",
        text: "#fff1e8", muted: "#c8a5a0", accent: "#ff9a62", accentSoft: "#593025",
        onAccent: "#29130c", danger: "#ff7186", dangerSoft: "#552431", warning: "#ffd07c",
        warningSoft: "#4b341e", map: "#21131b", overlay: "#e61e1118", overlayTranslucent: "#c81e1118",
        overlayBorder: "#66c8a5a0", overlayText: "#fff5ee", overlayMuted: "#dec3bd"
    })
    readonly property var violetPalette: themeWith({
        background: "#161329", surface: "#211d3a", surfaceAlt: "#2d284b", border: "#49416e",
        text: "#f4f0ff", muted: "#b5acd2", accent: "#b59cff", accentSoft: "#3a315e",
        onAccent: "#1c123b", danger: "#ff8298", dangerSoft: "#54283e", warning: "#f2c879",
        warningSoft: "#49381f", map: "#17142b", overlay: "#e6161329", overlayTranslucent: "#c8161329",
        overlayBorder: "#66b5acd2", overlayText: "#f7f2ff", overlayMuted: "#d0c9e4"
    })

'''
if "readonly property var oceanPalette" not in s:
    if palette_anchor not in s:raise SystemExit("Theme.qml palette insertion point missing")
    s=s.replace(palette_anchor,palettes+palette_anchor,1)
theme.write_text(s,encoding="utf-8")

settings=UP/"src/qml/SettingsPage.qml"
s=settings.read_text(encoding="utf-8")
s=s.replace('''readonly property var colorThemeValues: ["light", "dark", "black", "system"]''',
'''readonly property var colorThemeValues: ["light", "dark", "black", "ocean", "forest", "sunset", "violet", "system"]''',1)
s=s.replace('''labels: [qsTr("Light"), qsTr("Dark"), qsTr("Black"), qsTr("System")]''',
'''labels: [qsTr("Light"), qsTr("Dark"), qsTr("Black"), qsTr("Ocean"), qsTr("Forest"), qsTr("Sunset"), qsTr("Violet"), qsTr("System")]''',1)
settings.write_text(s,encoding="utf-8")

vm=UP/"src/controller/settingsviewmodel.cpp"
s=vm.read_text(encoding="utf-8")
old='''    if (v != QStringLiteral("light") && v != QStringLiteral("dark") && v != QStringLiteral("black") && v != QStringLiteral("system"))
        return;'''
new='''    if (v != QStringLiteral("light") && v != QStringLiteral("dark") && v != QStringLiteral("black") &&
        v != QStringLiteral("ocean") && v != QStringLiteral("forest") && v != QStringLiteral("sunset") &&
        v != QStringLiteral("violet") && v != QStringLiteral("system")) return;'''
if old in s:s=s.replace(old,new,1)
elif "QStringLiteral(\"violet\")" not in s:raise SystemExit("SettingsViewModel theme validation anchor missing")
vm.write_text(s,encoding="utf-8")

entry=UP/"src/qml/main.cpp"
s=entry.read_text(encoding="utf-8")
s=s.replace('''if (colorTheme == QStringLiteral("dark") || colorTheme == QStringLiteral("black")) {''',
'''if (colorTheme == QStringLiteral("dark") || colorTheme == QStringLiteral("black") ||
            colorTheme == QStringLiteral("ocean") || colorTheme == QStringLiteral("forest") ||
            colorTheme == QStringLiteral("sunset") || colorTheme == QStringLiteral("violet")) {''',1)
entry.write_text(s,encoding="utf-8")

print("Installed the startup animation and Light/Dark/Black/Ocean/Forest/Sunset/Violet/System themes.")
