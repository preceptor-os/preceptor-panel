import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import PreceptorPanel

Rectangle {
    id: root
    color: "#171A20"

    HideDialog { id: hideDialog }
    ApplyDialog { id: applyDialog }
    ModuleApplyDialog { id: moduleApplyDialog }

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
                    font.weight: Font.DemiBold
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
                visible: panel.currentPage === "security" || panel.currentPage === "updates"
                text: panel.t("scan_offline")
                enabled: !panel.busy
                onClicked: panel.scanOffline()
                Accessible.name: panel.t("scan_offline")
            }
            QQC2.Button {
                visible: panel.currentPage === "security"
                text: panel.t("export_json")
                enabled: !panel.busy
                onClicked: panel.exportSnapshot()
                Accessible.name: panel.t("export_json")
            }
            QQC2.Button {
                visible: panel.currentPage === "performance"
                text: panel.t("apply_perf")
                enabled: !panel.busy
                onClicked: moduleApplyDialog.openFor("performance")
                Accessible.name: panel.t("apply_perf")
            }
            QQC2.Button {
                visible: panel.currentPage === "performance"
                text: panel.t("revert_perf")
                enabled: !panel.busy
                onClicked: moduleApplyDialog.openRevert()
                Accessible.name: panel.t("revert_perf")
            }
            QQC2.Button {
                visible: panel.currentPage === "drivers"
                text: panel.t("apply_drivers")
                enabled: !panel.busy
                onClicked: moduleApplyDialog.openFor("drivers")
                Accessible.name: panel.t("apply_drivers")
            }
            QQC2.Button {
                visible: panel.currentPage !== "overview" && panel.currentPage !== "hidden"
                    && panel.currentPage !== "knight" && panel.currentPage !== "settings"
                text: panel.t("scan")
                enabled: !panel.busy
                onClicked: panel.scanSection()
                Accessible.name: panel.t("scan")
            }
            QQC2.Button {
                icon.name: "view-refresh"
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
            text: panel.statusText
            color: "#94A0B4"
            font.pixelSize: 12
        }

        KpiStrip {
            Layout.fillWidth: true
            visible: panel.currentPage !== "hidden" && panel.currentPage !== "knight"
                && panel.currentPage !== "settings" && panel.currentPage !== "updates"
        }

        QQC2.ScrollView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: panel.currentPage === "updates"
            contentWidth: availableWidth
            UpdatesPane {
                width: parent.width
                onApplyRequested: applyDialog.openFor(provider)
            }
        }

        KnightPane {
            Layout.fillWidth: true
            visible: panel.currentPage === "knight"
        }

        SettingsPane {
            Layout.fillWidth: true
            visible: panel.currentPage === "settings"
        }

        QQC2.ScrollView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: panel.currentPage === "performance"
            contentWidth: availableWidth
            ColumnLayout {
                width: parent.width
                spacing: 12
                PerformancePane {
                    Layout.fillWidth: true
                }
                QQC2.Label {
                    text: panel.t("findings_heading")
                    color: "#94A0B4"
                    font.pixelSize: 12
                    font.weight: Font.Bold
                }
                Repeater {
                    model: panel.findings
                    delegate: FindingRow {
                        required property var modelData
                        width: parent.width
                        finding: modelData
                        onHideRequested: hideDialog.openFor(modelData.module, modelData.id, modelData.title)
                    }
                }
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            visible: panel.currentPage === "security" && panel.hasSnapshot
            spacing: 6
            QQC2.Label {
                text: panel.t("health_heading")
                color: "#94A0B4"
                font.pixelSize: 12
                font.weight: Font.Bold
            }
            Repeater {
                model: (panel.snapshot.updates && panel.snapshot.updates.health_checks) || []
                delegate: QQC2.Label {
                    required property var modelData
                    Layout.fillWidth: true
                    text: (modelData.status || "") + "  " + (modelData.name || modelData.id) + " — " + (modelData.detail || "")
                    color: "#C5CDD8"
                    font.pixelSize: 12
                    wrapMode: Text.WordWrap
                }
            }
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
                model: ["security", "updates", "performance", "drivers"]
                delegate: QQC2.ItemDelegate {
                    id: moduleRow
                    required property string modelData
                    Layout.fillWidth: true
                    Layout.preferredHeight: 40
                    leftInset: 0
                    rightInset: 0
                    horizontalPadding: 14
                    background: Rectangle {
                        radius: 8
                        color: moduleRow.hovered ? "#1D222D" : "#11141B"
                        border.color: moduleRow.visualFocus ? "#D11F2C" : "#2B3242"
                        border.width: 1
                    }
                    contentItem: RowLayout {
                        QQC2.Label {
                            Layout.fillWidth: true
                            text: {
                                if (modelData === "security") return panel.t("nav_security")
                                if (modelData === "updates") return panel.t("nav_updates")
                                if (modelData === "performance") return panel.t("nav_performance")
                                return panel.t("nav_drivers")
                            }
                            color: "#F8FAFC"
                            font.pixelSize: 14
                        }
                        QQC2.Label {
                            text: {
                                if (modelData === "updates") {
                                    const updates = panel.snapshot.updates || ({})
                                    return panel.t("updates_summary")
                                        .arg((updates.pacman && updates.pacman.count) || 0)
                                        .arg((updates.flatpak && updates.flatpak.count) || 0)
                                        .arg((updates.antigravity && updates.antigravity.count) || 0)
                                }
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
                        Kirigami.Icon {
                            Layout.preferredWidth: 16
                            Layout.preferredHeight: 16
                            source: "go-next"
                            color: "#94A0B4"
                        }
                    }
                    onClicked: panel.currentPage = modelData
                }
            }
        }

        QQC2.Label {
            visible: panel.currentPage === "overview" || panel.currentPage === "security"
                || panel.currentPage === "drivers"
                || panel.currentPage === "hidden"
            text: panel.t("findings_heading")
            color: "#94A0B4"
            font.pixelSize: 12
            font.weight: Font.Bold
        }

        RowLayout {
            visible: panel.currentPage === "overview" || panel.currentPage === "security"
                || panel.currentPage === "drivers"
                || panel.currentPage === "hidden"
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
