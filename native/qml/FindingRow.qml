import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

QQC2.ItemDelegate {
    id: root
    required property var finding
    property bool hiddenPage: false
    signal hideRequested()
    signal unhideRequested()

    width: ListView.view ? ListView.view.width : implicitWidth
    height: Math.max(implicitHeight, 78)
    leftInset: 0
    rightInset: 0
    leftPadding: 10
    rightPadding: 14
    highlighted: panel.selectedFinding.id === finding.id
        && panel.selectedFinding.module === finding.module
    Accessible.name: finding.title
    Accessible.role: Accessible.ListItem

    function statusColor(status) {
        if (status === "FAIL") return "#F87171"
        if (status === "WARN") return "#FBBF24"
        if (status === "PASS") return "#34D399"
        return "#94A0B4"
    }

    function severityColor(severity) {
        if (severity === "CRITICAL") return "#F87171"
        if (severity === "HIGH") return "#FB923C"
        if (severity === "MEDIUM") return "#FACC15"
        if (severity === "LOW") return "#60A5FA"
        return "#94A3B8"
    }

    background: Rectangle {
        radius: 8
        color: root.highlighted ? "#1D222D" : (root.hovered ? "#161B24" : "#11141B")
        border.width: 1
        border.color: root.highlighted ? "#D11F2C" : "#2B3242"
    }

    contentItem: RowLayout {
        spacing: 12

        Rectangle {
            Layout.preferredWidth: 4
            Layout.fillHeight: true
            Layout.topMargin: 8
            Layout.bottomMargin: 8
            radius: 2
            color: root.statusColor(finding.status)
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 4

            RowLayout {
                spacing: 8
                QQC2.Label {
                    text: finding.status
                    color: root.statusColor(finding.status)
                    font.pixelSize: 11
                    font.weight: Font.Bold
                }
                QQC2.Label {
                    text: finding.severity
                    color: root.severityColor(finding.severity)
                    font.pixelSize: 11
                    font.weight: Font.Bold
                }
                QQC2.Label {
                    visible: panel.currentPage === "overview" || panel.currentPage === "hidden"
                    text: finding.module
                    color: "#94A0B4"
                    font.pixelSize: 11
                }
                Item { Layout.fillWidth: true }
            }

            QQC2.Label {
                Layout.fillWidth: true
                text: finding.title
                color: "#F8FAFC"
                font.pixelSize: 14
                font.weight: Font.DemiBold
                wrapMode: Text.WordWrap
                maximumLineCount: 2
                elide: Text.ElideRight
            }

            QQC2.Label {
                Layout.fillWidth: true
                visible: finding.recommendation !== "" || finding.reason_label !== ""
                text: root.hiddenPage ? (finding.reason_label || finding.reason) : finding.recommendation
                color: "#94A0B4"
                font.pixelSize: 12
                wrapMode: Text.WordWrap
                maximumLineCount: 2
                elide: Text.ElideRight
            }
        }

        QQC2.Button {
            text: root.hiddenPage ? panel.t("unhide") : panel.t("hide")
            enabled: !panel.busy
            Accessible.name: text + " " + finding.title
            onClicked: {
                if (root.hiddenPage) {
                    root.unhideRequested()
                } else {
                    root.hideRequested()
                }
            }
        }
    }

    onClicked: panel.selectFinding(finding.module, finding.id)
}
