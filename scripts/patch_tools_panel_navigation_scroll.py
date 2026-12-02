#!/usr/bin/env python3
"""Give the mobile Tools panel an always-visible back header and reliable scrolling."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "upstream" / "BedrockMap" / "src/qml/ToolsPage.qml"
source = TARGET.read_text(encoding="utf-8")

if 'id: toolsPanelHeader' not in source:
    source = source.replace(
        '    readonly property alias childPages: pageGroup\n',
        '''    readonly property alias childPages: pageGroup
    readonly property Navigation navigation: Navigation {}

    AppTitleBar {
        id: toolsPanelHeader
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        embedded: true
        title: pageGroup.isChildOpen ? pageGroup.currentTitle : qsTr("Tools")
        backVisible: true
        showBottomBorder: true
        leftInset: Theme.gapSection
        rightInset: Theme.gapSection
        z: 2
        onBackRequested: {
            if (pageGroup.isChildOpen)
                pageGroup.pop()
            else
                App.navigateToPage(page.navigation.pageWorlds)
        }
    }
''', 1)

# Root list: explicitly size the scroll area from the Column's implicit content
# and reserve the header area. This prevents the header and list from competing
# for the same vertical space on compact Android screens.
source = source.replace(
    '''    Flickable {
        anchors.fill: parent
        visible: pageGroup.isRoot
        contentHeight: column.height + Theme.gapSection
        clip: true
        ScrollBar.vertical: AppScrollBar {}
''',
    '''    Flickable {
        anchors.top: toolsPanelHeader.bottom
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        visible: pageGroup.isRoot
        contentWidth: width
        contentHeight: column.implicitHeight + column.y + Theme.gapMedium
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        flickableDirection: Flickable.VerticalFlick
        ScrollBar.vertical: AppScrollBar {}
''', 1)

# Child page fills the area below the persistent header. Remove the old
# conditional nested title bar, which was hidden on Android when the shell
# topbar was enabled and therefore left no in-panel Back control.
old = '''    ColumnLayout {
        anchors.fill: parent
        visible: pageGroup.isChildOpen
        spacing: 0

        AppTitleBar {
            visible: !Theme.showTopbar
            embedded: true
            title: pageGroup.currentTitle
            backVisible: true
            showBottomBorder: false
            leftInset: Theme.gapSection
            rightInset: Theme.gapSection
            Layout.fillWidth: true
            Layout.topMargin: Theme.gapMedium
            onBackRequested: pageGroup.pop()
        }
        Loader {
            Layout.fillWidth: true
            Layout.fillHeight: true
            sourceComponent: pageGroup.currentComponent
        }
    }
'''
new = '''    ColumnLayout {
        anchors.top: toolsPanelHeader.bottom
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        visible: pageGroup.isChildOpen
        spacing: 0

        Loader {
            Layout.fillWidth: true
            Layout.fillHeight: true
            sourceComponent: pageGroup.currentComponent
        }
    }
'''
if old in source:
    source = source.replace(old, new, 1)
elif 'anchors.top: toolsPanelHeader.bottom' not in source:
    raise SystemExit("Tools child-page layout anchor not found")

TARGET.write_text(source, encoding="utf-8")
print("Tools panel now has a persistent in-panel Back button and a vertically scrollable root list.")
