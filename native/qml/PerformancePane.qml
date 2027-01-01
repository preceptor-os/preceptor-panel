import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2

ColumnLayout {
    id: root
    spacing: 12

    readonly property string mode: (panel.prefs.perf_mode || "work")
    readonly property var preview: panel.applyPreview || ({})

    QQC2.Label {
        text: panel.t("perf_mode_heading")
        color: "#94A0B4"
        font.pixelSize: 12
        font.weight: Font.Bold
    }

    RowLayout {
        id: modeRow
        Layout.fillWidth: true
        spacing: 8
        Repeater {
            model: [
                { id: "work", title: panel.t("perf_mode_work"), body: panel.t("perf_mode_work_body") },
                { id: "game", title: panel.t("perf_mode_game"), body: panel.t("perf_mode_game_body") },
                { id: "battery", title: panel.t("perf_mode_battery"), body: panel.t("perf_mode_battery_body") }
            ]
            delegate: Rectangle {
                required property var modelData
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.minimumHeight: 108
                radius: 8
                color: root.mode === modelData.id ? "#1D222D" : "#11141B"
                border.width: 1
                border.color: root.mode === modelData.id ? "#D11F2C" : "#2B3242"
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 10
                    spacing: 4
                    QQC2.Label {
                        Layout.fillWidth: true
                        text: modelData.title
                        color: "#F8FAFC"
                        font.pixelSize: 14
                        font.weight: Font.DemiBold
                    }
                    QQC2.Label {
                        Layout.fillWidth: true
                        text: modelData.body
                        color: "#94A0B4"
                        font.pixelSize: 12
                        wrapMode: Text.WordWrap
                    }
                }
                MouseArea {
                    anchors.fill: parent
                    enabled: !panel.busy
                    onClicked: panel.setPref("perf_mode", modelData.id)
                    Accessible.name: modelData.title
                }
            }
        }
    }

    QQC2.Label {
        Layout.fillWidth: true
        text: panel.t("perf_current_profile") + " " + ((root.preview.power_profile || panel.t("perf_unknown")))
        color: "#C5CDD8"
        font.pixelSize: 12
    }

    QQC2.Label {
        text: panel.t("perf_actions_heading")
        color: "#94A0B4"
        font.pixelSize: 12
        font.weight: Font.Bold
    }

    Repeater {
        model: root.preview.actions || []
        delegate: Rectangle {
            required property var modelData
            Layout.fillWidth: true
            implicitHeight: actionCol.implicitHeight + 16
            radius: 8
            color: "#11141B"
            border.color: "#2B3242"
            border.width: 1
            ColumnLayout {
                id: actionCol
                anchors.fill: parent
                anchors.margins: 10
                spacing: 2
                QQC2.Label {
                    Layout.fillWidth: true
                    text: modelData.title
                    color: "#F8FAFC"
                    font.pixelSize: 13
                    font.weight: Font.DemiBold
                }
                QQC2.Label {
                    Layout.fillWidth: true
                    text: modelData.effect
                    color: "#94A0B4"
                    font.pixelSize: 12
                    wrapMode: Text.WordWrap
                }
            }
        }
    }

}

