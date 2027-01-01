import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Rectangle {
    id: root
    color: "#11141B"
    border.color: "#2B3242"
    border.width: 1
    radius: 8
    signal hideRequested()
    signal unhideRequested()

    readonly property var finding: panel.selectedFinding
    readonly property bool hasFinding: finding && finding.id

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 16
        spacing: 8

        Kirigami.Heading {
            Layout.fillWidth: true
            level: 3
            text: root.hasFinding ? root.finding.title : panel.t("detail_title")
            wrapMode: Text.WordWrap
            color: "#F8FAFC"
        }

        QQC2.Label {
            visible: !root.hasFinding
            Layout.fillWidth: true
            text: panel.t("select_hint")
            color: "#94A0B4"
            wrapMode: Text.WordWrap
        }

        GridLayout {
            visible: root.hasFinding
            columns: 2
            columnSpacing: 12
            rowSpacing: 6
            Layout.fillWidth: true

            QQC2.Label { text: panel.t("detail_status"); color: "#94A0B4" }
            QQC2.Label { text: root.hasFinding ? root.finding.status : ""; color: "#F8FAFC" }
            QQC2.Label { text: panel.t("detail_severity"); color: "#94A0B4" }
            QQC2.Label { text: root.hasFinding ? root.finding.severity : ""; color: "#F8FAFC" }
            QQC2.Label { text: panel.t("detail_module"); color: "#94A0B4" }
            QQC2.Label { text: root.hasFinding ? root.finding.module : ""; color: "#F8FAFC" }
            QQC2.Label { text: panel.t("detail_id"); color: "#94A0B4" }
            QQC2.Label {
                Layout.fillWidth: true
                text: root.hasFinding ? root.finding.id : ""
                color: "#F8FAFC"
                wrapMode: Text.WrapAnywhere
            }
            QQC2.Label {
                visible: root.hasFinding && root.finding.hidden
                text: panel.t("detail_reason")
                color: "#94A0B4"
            }
            QQC2.Label {
                visible: root.hasFinding && root.finding.hidden
                text: root.hasFinding ? (root.finding.reason_label || root.finding.reason) : ""
                color: "#F8FAFC"
                wrapMode: Text.WordWrap
                Layout.fillWidth: true
            }
        }

        QQC2.Label {
            visible: root.hasFinding
            text: panel.t("detail_evidence")
            color: "#94A0B4"
            font.weight: Font.Bold
        }
        QQC2.ScrollView {
            id: evidenceScroll
            visible: root.hasFinding
            Layout.fillWidth: true
            Layout.fillHeight: true
            contentWidth: availableWidth
            QQC2.Label {
                width: evidenceScroll.availableWidth
                text: root.hasFinding ? root.finding.detail : ""
                color: "#ECEAE4"
                wrapMode: Text.Wrap
            }
        }

        QQC2.Label {
            visible: root.hasFinding
            text: panel.t("detail_reco")
            color: "#94A0B4"
            font.weight: Font.Bold
        }
        QQC2.Label {
            visible: root.hasFinding
            Layout.fillWidth: true
            text: root.hasFinding ? (root.finding.recommendation || "—") : ""
            color: "#ECEAE4"
            wrapMode: Text.WordWrap
        }

        RowLayout {
            visible: root.hasFinding
            Layout.fillWidth: true
            Item { Layout.fillWidth: true }
            QQC2.Button {
                visible: root.hasFinding && !root.finding.hidden
                text: panel.t("hide")
                enabled: !panel.busy
                onClicked: root.hideRequested()
            }
            QQC2.Button {
                visible: root.hasFinding && root.finding.hidden
                text: panel.t("unhide")
                enabled: !panel.busy
                onClicked: root.unhideRequested()
            }
            QQC2.Button {
                text: panel.t("close")
                onClicked: panel.clearSelection()
            }
        }
    }
}
