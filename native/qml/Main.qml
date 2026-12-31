import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import PreceptorPanel

Kirigami.ApplicationWindow {
    id: root
    visible: true
    width: 1180
    height: 760
    minimumWidth: 860
    minimumHeight: 560
    title: panel.t("window_title")
    color: "#171A20"

    Shortcut {
        sequence: "Ctrl+L"
        onActivated: panel.toggleLocale()
    }
    Shortcut {
        sequence: "F5"
        onActivated: panel.scanAll()
    }
    Shortcut {
        sequence: "Ctrl+F"
        onActivated: sidebar.focusSearch()
    }

    pageStack.initialPage: Kirigami.Page {
        id: shell
        padding: 0
        leftPadding: 0
        rightPadding: 0
        topPadding: 0
        bottomPadding: 0
        globalToolBarStyle: Kirigami.ApplicationHeaderStyle.None

        RowLayout {
            anchors.fill: parent
            spacing: 0

            Sidebar {
                id: sidebar
                Layout.preferredWidth: 268
                Layout.fillHeight: true
            }

            Rectangle {
                Layout.preferredWidth: 1
                Layout.fillHeight: true
                color: "#2B3242"
            }

            ContentPane {
                Layout.fillWidth: true
                Layout.fillHeight: true
            }
        }
    }
}
