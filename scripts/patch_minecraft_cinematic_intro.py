#!/usr/bin/env python3
"""Install a full-screen Minecraft voxel cinematic intro and block-inspired palettes."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
UP=ROOT/"upstream"/"BedrockMap"
main=UP/"src/qml/Main.qml"
s=main.read_text(encoding="utf-8")
startup_old = '''    Component.onCompleted: {
        sidebarCollapsed = App.runtimeSettings.collapseSidebarOnStartup
        Qt.callLater(function () {
            if (App.settings.startupNoticeRequired)
                startupNoticeDialog.open()
            else
                App.checkForUpdates()
        })
    }
'''
startup_new = '''    Component.onCompleted: {
        sidebarCollapsed = App.runtimeSettings.collapseSidebarOnStartup
    }
    function continueStartupAfterIntro() {
        Qt.callLater(function () {
            if (App.settings.startupNoticeRequired)
                startupNoticeDialog.open()
            else
                App.checkForUpdates()
        })
    }
'''
if startup_old not in s:
    raise SystemExit("Startup notice lifecycle block not found")
s = s.replace(startup_old, startup_new, 1)
start=s.find("    // A short, skippable branded opening sequence.")
anchor="    // Open dropped world folders, world archives and standalone structure files."
end=s.find(anchor,start)
if start<0 or end<0: raise SystemExit("Existing startup intro insertion bounds not found")
intro=r'''
    // Full-screen cinematic voxel intro with a skippable reveal.
    Rectangle {
        id: startupIntro
        anchors.fill: parent
        z: 2000
        visible: true
        opacity: 1
        color: "#172b22"
        clip: true
        Behavior on opacity { NumberAnimation { duration: 520; easing.type: Easing.InOutCubic } }
        property bool introStarted: false
        onOpacityChanged: {
            if (opacity <= 0.01 && visible) {
                visible = false
                window.continueStartupAfterIntro()
            }
        }
        function dismiss() { introTimer.stop(); startupIntro.opacity = 0 }
        Timer {
            id: introTimer
            interval: 6200
            running: false
            repeat: false
            onTriggered: startupIntro.dismiss()
        }
        // Start the duration only after Qt has presented the first frame.
        Connections {
            target: window
            function onFrameSwapped() {
                if (!startupIntro.introStarted && startupIntro.visible) {
                    startupIntro.introStarted = true
                    introTimer.start()
                }
            }
        }
        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0.0; color: "#172b42" }
                GradientStop { position: 0.55; color: "#557d83" }
                GradientStop { position: 1.0; color: "#9ab27a" }
            }
        }
        // Stepped voxel hills made from individual grass and dirt blocks.
        Item {
            id: rearVoxelHills
            anchors.fill: parent
            Repeater {
                model: Math.ceil(startupIntro.width / 52) + 2
                delegate: Item {
                    required property int index
                    width: 52
                    height: startupIntro.height * 0.34
                    x: index * 52 - 52
                    y: startupIntro.height * 0.37 + Math.abs((index % 9) - 4) * 7
                    Rectangle {
                        width: parent.width; height: 13
                        color: index % 3 === 0 ? "#82ad52" : "#6f9848"
                        border.width: 1; border.color: "#547b3d"
                    }
                    Rectangle {
                        y: 13; width: parent.width; height: parent.height - 13
                        gradient: Gradient {
                            GradientStop { position: 0; color: "#765238" }
                            GradientStop { position: 1; color: "#493324" }
                        }
                        border.width: 1; border.color: "#61442f"
                    }
                }
            }
        }
        Item {
            id: frontVoxelHills
            anchors.fill: parent
            Repeater {
                model: Math.ceil(startupIntro.width / 68) + 2
                delegate: Item {
                    required property int index
                    width: 68
                    height: startupIntro.height * 0.25
                    x: index * 68 - 34
                    y: startupIntro.height * 0.49 + Math.abs((index % 7) - 3) * 6
                    Rectangle {
                        width: parent.width; height: 15
                        color: index % 2 === 0 ? "#527f3e" : "#659447"
                        border.width: 1; border.color: "#3e6532"
                    }
                    Rectangle {
                        y: 15; width: parent.width; height: parent.height - 15
                        color: "#62452f"
                        border.width: 1; border.color: "#4c3829"
                    }
                }
            }
        }
        // Floating voxel tiles animate subtly behind the title.
        Repeater {
            model: 28
            delegate: Rectangle {
                required property int index
                width: Math.max(18, Math.min(startupIntro.width, startupIntro.height) * 0.07) * (index % 3 === 0 ? 1.45 : 1)
                height: width
                x: ((index * 79) % Math.max(1, startupIntro.width + 100)) - 50
                y: ((index * 53) % Math.max(1, startupIntro.height + 80)) - 40
                color: ["#78a94c", "#507c3e", "#765238", "#9a754d", "#858d88", "#3c8b91"][index % 6]
                opacity: 0.2
                SequentialAnimation on opacity {
                    running: startupIntro.visible; loops: Animation.Infinite
                    NumberAnimation { to: 0.38; duration: 900 + (index % 5) * 120 }
                    NumberAnimation { to: 0.12; duration: 1000 + (index % 4) * 140 }
                }
                SequentialAnimation on scale {
                    running: startupIntro.visible; loops: Animation.Infinite
                    NumberAnimation { to: 1.0; duration: 900 + (index % 4) * 110; easing.type: Easing.OutBack }
                    PauseAnimation { duration: 850 }
                    NumberAnimation { to: 0.72; duration: 700; easing.type: Easing.InOutCubic }
                }
            }
        }
        // Grass top and layered dirt foreground.
        Row {
            anchors.bottom: parent.bottom
            width: parent.width; height: parent.height * 0.23; spacing: 0
            Repeater {
                model: Math.ceil(startupIntro.width / 42) + 1
                delegate: Column {
                    required property int index
                    width: 42; spacing: 0
                    Rectangle { width: 42; height: parent.height * 0.18; color: index % 3 === 0 ? "#85b653" : "#6e9d43" }
                    Rectangle {
                        width: 42; height: parent.height * 0.82
                        gradient: Gradient {
                            GradientStop { position: 0; color: "#765338" }
                            GradientStop { position: 1; color: "#493324" }
                        }
                    }
                }
            }
        }
        Column {
            anchors.centerIn: parent
            width: Math.min(parent.width - 36, 560)
            spacing: Math.max(9, parent.height * 0.016)
            Item {
                width: parent.width; height: Math.min(parent.height * 0.29, 190)
                Grid {
                    id: voxelLogo
                    anchors.centerIn: parent
                    columns: 5; rows: 4; spacing: 3
                    scale: 0.58; opacity: 0
                    Repeater {
                        model: [1,0,0,0,1, 1,1,0,1,1, 1,0,1,0,1, 1,0,0,0,1]
                        delegate: Rectangle {
                            required property int index
                            required property var modelData
                            width: Math.min(40, parent.parent.width * 0.074)
                            height: width; visible: modelData === 1; radius: 2
                            border.width: 1; border.color: "#c0dca1"
                            gradient: Gradient {
                                GradientStop { position: 0; color: index % 2 === 0 ? "#a5d26b" : "#78ae4e" }
                                GradientStop { position: 1; color: "#416d35" }
                            }
                        }
                    }
                    ParallelAnimation {
                        running: startupIntro.visible
                        NumberAnimation { target: voxelLogo; property: "scale"; from: 0.58; to: 1; duration: 950; easing.type: Easing.OutBack }
                        NumberAnimation { target: voxelLogo; property: "opacity"; from: 0; to: 1; duration: 700 }
                    }
                }
            }
            Column {
                width: parent.width; spacing: 3
                Text {
                    width: parent.width; text: qsTr("MINECRAFT")
                    color: "#f4f4e8"
                    font.pixelSize: Math.min(52, Math.max(30, parent.width * 0.105))
                    font.bold: true; font.letterSpacing: 3
                    horizontalAlignment: Text.AlignHCenter
                    style: Text.Outline; styleColor: "#263d2b"; opacity: 0
                    NumberAnimation on opacity { running: startupIntro.visible; from: 0; to: 1; duration: 900 }
                }
                Text {
                    width: parent.width; text: qsTr("MAP EDITOR")
                    color: "#d8efb4"
                    font.pixelSize: Math.min(28, Math.max(19, parent.width * 0.052))
                    font.bold: true; font.letterSpacing: 5
                    horizontalAlignment: Text.AlignHCenter; opacity: 0
                    NumberAnimation on opacity { running: startupIntro.visible; from: 0; to: 1; duration: 1050 }
                }
                Text {
                    width: parent.width; text: qsTr("BUILD  •  SHAPE  •  EXPLORE")
                    color: "#e4e8d7"; font.pixelSize: 11; font.letterSpacing: 2
                    horizontalAlignment: Text.AlignHCenter
                }
            }
            Rectangle {
                id: introProgressTrack
                width: parent.width * 0.64; height: 5; radius: 2
                anchors.horizontalCenter: parent.horizontalCenter
                color: "#324d38"; border.width: 1; border.color: "#a0c47a"; clip: true
                Rectangle {
                    id: introProgressFill
                    width: 0; height: parent.height; radius: 2
                    gradient: Gradient {
                        GradientStop { position: 0; color: "#b6e36d" }
                        GradientStop { position: 1; color: "#e0c56a" }
                    }
                    NumberAnimation on width {
                        running: startupIntro.visible; from: 0
                        to: introProgressTrack.width; duration: 3200
                        easing.type: Easing.InOutCubic
                    }
                }
            }
            Text {
                width: parent.width; text: qsTr("GENERATING YOUR WORLD EDITING SPACE")
                color: "#e4e8d7"; font.pixelSize: 10; font.letterSpacing: 1.4
                horizontalAlignment: Text.AlignHCenter
            }
        }
        Text {
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            anchors.rightMargin: 22
            anchors.bottomMargin: parent.height * 0.26
            text: qsTr("TAP TO SKIP")
            color: "#f4f4e8"
            font.pixelSize: 10
            font.bold: true
            font.letterSpacing: 1.6
            opacity: 0.72
        }
        MouseArea { anchors.fill: parent; onClicked: startupIntro.dismiss() }
    }

'''
s=s[:start]+intro+s[end:]
main.write_text(s,encoding="utf-8")
theme=UP/"src/qml/Theme.qml"
t=theme.read_text(encoding="utf-8")
repl={
'background: "#111419"':'background: "#18231b"',
'surface: "#191e26"':'surface: "#29372b"',
'surfaceAlt: "#202631"':'surfaceAlt: "#39483a"',
'border: "#303846"':'border: "#56634a"',
'accent: "#72d572"':'accent: "#8fbd55"',
'accentSoft: "#24452d"':'accentSoft: "#344d2c"',
'map: "#18241f"':'map: "#24372a"',
'background: "#f4f6f8"':'background: "#dce4cf"',
'surface: "#ffffff"':'surface: "#edf0df"',
'surfaceAlt: "#edf1f4"':'surfaceAlt: "#d4dfc3"',
'border: "#d9dfe6"':'border: "#a4b18d"',
'accent: "#318b4b"':'accent: "#557d35"',
'accentSoft: "#dcefe0"':'accentSoft: "#d3e3b8"',
'map: "#e1eee5"':'map: "#c8d8b5"',
'background: "#000000"':'background: "#101810"',
'surface: "#080808"':'surface: "#1b251b"',
'surfaceAlt: "#111111"':'surfaceAlt: "#2c3829"',
'border: "#272727"':'border: "#48563d"',
}
for a,b in repl.items(): t=t.replace(a,b)
theme.write_text(t,encoding="utf-8")
print("Installed full-screen voxel intro and Minecraft grass/dirt/stone editor palette.")
