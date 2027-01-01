import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import PreceptorPanel

ColumnLayout {
    id: root
    spacing: 12
    signal applyRequested(string provider)

    readonly property var updates: panel.snapshot.updates || ({})

    Repeater {
        model: ["pacman", "flatpak", "antigravity"]
        delegate: Rectangle {
            required property string modelData
            Layout.fillWidth: true
            implicitHeight: col.implicitHeight + 24
            radius: 8
            color: "#11141B"
            border.color: "#2B3242"
            border.width: 1
            readonly property var view: root.updates[modelData] || ({})

            ColumnLayout {
                id: col
                anchors.fill: parent
                anchors.margins: 12
                spacing: 8
                RowLayout {
                    Layout.fillWidth: true
                    QQC2.Label {
                        Layout.fillWidth: true
                        text: {
                            if (modelData === "flatpak") return panel.t("provider_flatpak")
                            if (modelData === "antigravity") return panel.t("provider_antigravity")
                            return panel.t("provider_pacman")
                        }
                        color: "#F8FAFC"
                        font.pixelSize: 14
                        font.weight: Font.DemiBold
                    }
                    QQC2.Label {
                        text: panel.updateStateLabel(view.state || "missing") + " · " + (view.count !== undefined ? view.count : "—")
                        color: "#94A0B4"
                        font.pixelSize: 12
                    }
                    QQC2.Button {
                        text: panel.t("confirm_apply")
                        enabled: !panel.busy && view.action_available
                        onClicked: root.applyRequested(modelData)
                    }
                }
                Repeater {
                    model: view.items || []
                    delegate: QQC2.Label {
                        required property var modelData
                        Layout.fillWidth: true
                        text: (modelData.name || modelData.id) + "  "
                            + (modelData.installed_version || "—") + " → "
                            + (modelData.available_version || "—")
                        color: "#C5CDD8"
                        font.pixelSize: 12
                        wrapMode: Text.WordWrap
                    }
                }
            }
        }
    }

    QQC2.Label {
        visible: root.updates.reboot_recommended
        text: panel.t("reboot_yes")
        color: "#FBBF24"
        wrapMode: Text.WordWrap
        Layout.fillWidth: true
    }
    QQC2.Label {
        text: panel.t("plan_heading")
        color: "#94A0B4"
        font.weight: Font.Bold
    }
    QQC2.Label {
        Layout.fillWidth: true
        text: {
            const updates = panel.snapshot.updates || ({})
            const steps = updates.steps || []
            const warning = updates.warning_note || ""
            return steps.concat(warning ? [warning] : []).join("\n")
        }
        color: "#ECEAE4"
        wrapMode: Text.WordWrap
    }
    RowLayout {
        QQC2.Button {
            text: panel.t("copy_plan")
            onClicked: {
                const updates = panel.snapshot.updates || ({})
                const steps = updates.steps || []
                const warning = updates.warning_note || ""
                panel.copyText(steps.concat(warning ? [warning] : []).join("\n"))
            }
        }
        QQC2.Button {
            text: panel.t("scan_offline")
            enabled: !panel.busy
            onClicked: panel.scanOffline()
        }
        QQC2.Button {
            text: panel.t("export_json")
            enabled: !panel.busy
            onClicked: panel.exportSnapshot()
        }
    }
    QQC2.Label {
        visible: panel.applyLog !== ""
        text: panel.t("log_heading")
        color: "#94A0B4"
        font.weight: Font.Bold
    }
    QQC2.Label {
        visible: panel.applyLog !== ""
        Layout.fillWidth: true
        text: panel.applyLog
        color: "#ECEAE4"
        wrapMode: Text.WordWrap
    }
}
