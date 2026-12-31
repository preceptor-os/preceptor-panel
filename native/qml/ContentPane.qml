import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import PreceptorPanel

Rectangle {
    id: root
    color: "#171A20"

    HideDialog { id: hideDialog }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 24
        spacing: 16

        RowLayout {
            Layout.fillWidth: true
            spacing: 12

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 4
                Kirigami.Heading {
                    Layout.fillWidth: true
                    level: 1
                    text: panel.pageTitle
                    color: "#F8FAFC"
                    wrapMode: Text.WordWrap
                }
                QQC2.Label {
                    Layout.fillWidth: true
                    text: panel.pageSubtitle
                    color: "#94A0B4"
                    font.pixelSize: 13
                    wrapMode: Text.WordWrap
                }
            }

            QQC2.Button {
                visible: panel.currentPage !== "overview" && panel.currentPage !== "hidden"
                text: panel.t("scan")
                enabled: !panel.busy
                onClicked: panel.scanSection()
                Accessible.name: panel.t("scan")
            }
            QQC2.Button {
                text: panel.t("scan_all")
                enabled: !panel.busy
                onClicked: panel.scanAll()
                Accessible.name: panel.t("scan_all")
            }
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            visible: panel.errorText !== ""
            type: Kirigami.MessageType.Error
            text: panel.errorText
        }

        QQC2.Label {
            Layout.fillWidth: true
            visible: panel.statusText !== ""
            text: panel.busy ? panel.t("scanning") : panel.statusText
            color: "#94A0B4"
            font.pixelSize: 12
        }

        KpiStrip {
            Layout.fillWidth: true
            visible: panel.currentPage !== "hidden"
        }

        ColumnLayout {
            Layout.fillWidth: true
            visible: panel.currentPage === "overview" && panel.hasSnapshot
            spacing: 6
            QQC2.Label {
                text: panel.t("modules_heading")
                color: "#94A0B4"
                font.pixelSize: 12
                font.weight: Font.Bold
            }
            Repeater {
                model: ["security", "performance", "drivers"]
                delegate: QQC2.ItemDelegate {
                    required property string modelData
                    Layout.fillWidth: true
                    height: 48
                    background: Rectangle {
                        radius: 8
                        color: "#11141B"
                        border.color: "#2B3242"
                        border.width: 1
                    }
                    contentItem: RowLayout {
                        QQC2.Label {
                            Layout.fillWidth: true
                            text: {
                                if (modelData === "security") return panel.t("nav_security")
                                if (modelData === "performance") return panel.t("nav_performance")
                                return panel.t("nav_drivers")
                            }
                            color: "#F8FAFC"
                            font.pixelSize: 14
                        }
                        QQC2.Label {
                            text: {
                                const mod = (panel.snapshot.modules && panel.snapshot.modules[modelData]) || ({})
                                return panel.gateLabel(mod.gate || "")
                                    + "   FAIL " + (mod.fail !== undefined ? mod.fail : "—")
                                    + "   WARN " + (mod.warn !== undefined ? mod.warn : "—")
                                    + "   PASS " + (mod.pass !== undefined ? mod.pass : "—")
                            }
                            color: "#94A0B4"
                            font.pixelSize: 12
                            font.features: ({ "tnum": 1 })
                        }
                    }
                    onClicked: panel.currentPage = modelData
                }
            }
        }

        QQC2.Label {
            text: panel.t("findings_heading")
            color: "#94A0B4"
            font.pixelSize: 12
            font.weight: Font.Bold
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 12

            ListView {
                id: findingList
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredWidth: panel.selectedFinding.id ? parent.width * 0.58 : parent.width
                clip: true
                spacing: 8
                model: panel.findings
                boundsBehavior: Flickable.StopAtBounds

                delegate: FindingRow {
                    required property var modelData
                    finding: modelData
                    hiddenPage: panel.currentPage === "hidden"
                    onHideRequested: hideDialog.openFor(modelData.module, modelData.id, modelData.title)
                    onUnhideRequested: panel.unhideFinding(modelData.module, modelData.id)
                }

                Kirigami.PlaceholderMessage {
                    anchors.centerIn: parent
                    width: parent.width - 48
                    visible: findingList.count === 0
                    text: {
                        if (panel.searchQuery !== "") return panel.t("no_match")
                        if (panel.currentPage === "hidden") return panel.t("no_hidden")
                        return panel.t("no_findings")
                    }
                }
            }

            FindingDetail {
                visible: panel.selectedFinding.id !== undefined && panel.selectedFinding.id !== ""
                Layout.preferredWidth: 340
                Layout.fillHeight: true
                onHideRequested: hideDialog.openFor(panel.selectedFinding.module,
                                                    panel.selectedFinding.id,
                                                    panel.selectedFinding.title)
                onUnhideRequested: panel.unhideFinding(panel.selectedFinding.module, panel.selectedFinding.id)
            }
        }
    }
}
