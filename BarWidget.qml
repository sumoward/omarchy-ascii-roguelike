// Omarchy ASCII Roguelike — bar widget launcher.
import QtQuick
import Quickshell

Item {
    id: root
    implicitWidth: pill.implicitWidth
    implicitHeight: 28

    Rectangle {
        id: pill
        anchors.fill: parent
        implicitWidth: label.implicitWidth + 18
        radius: 6
        color: mouseArea.containsMouse ? "#782445" : "transparent"

        Text {
            id: label
            anchors.centerIn: parent
            text: "@ Rogue"
            color: "#fff1e5"
            font.family: "serif"
            font.pixelSize: 13
            font.bold: true
        }

        MouseArea {
            id: mouseArea
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: {
                const launcher = Qt.resolvedUrl("scripts/launch.sh").toString()
                if (launcher.startsWith("file:///"))
                    Quickshell.execDetached([decodeURIComponent(launcher.slice(7))])
            }
        }
    }
}
