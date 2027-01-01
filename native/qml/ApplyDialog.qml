import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.Dialog {
    id: root
    objectName: "applyDialog"
    property string provider: ""
    property string planId: ""
    property int count: 0

    title: panel.t("apply_title")
    preferredWidth: 480
    padding: 16
    topPadding: 8
    modal: true
    standardButtons: Kirigami.Dialog.NoButton

    function openFor(provider) {
        root.provider = provider
        const updates = panel.snapshot.updates || ({})
        const view = updates[provider] || ({})
        root.count = view.count || 0
        root.planId = ""
        panel.previewApply(provider)
        root.open()
    }

    Connections {
        target: panel
        function onApplyChanged() {
            if (panel.applyPreview.plan_id) {
                root.planId = panel.applyPreview.plan_id
                root.count = panel.applyPreview.count || 0
            }
        }
    }

    ColumnLayout {
        spacing: 10
        QQC2.Label {
            Layout.fillWidth: true
            text: {
                if (root.provider === "flatpak") return panel.t("provider_flatpak")
                if (root.provider === "antigravity") return panel.t("provider_antigravity")
                return panel.t("provider_pacman")
            }
            font.weight: Font.DemiBold
            wrapMode: Text.Wrap
        }
        QQC2.Label {
            Layout.fillWidth: true
            visible: root.provider === "pacman"
            text: panel.t("full_upgrade")
            wrapMode: Text.WordWrap
        }
        QQC2.Label {
            Layout.fillWidth: true
            visible: panel.snapshot.updates && panel.snapshot.updates.reboot_recommended
            text: panel.t("reboot_yes")
            wrapMode: Text.WordWrap
        }
        QQC2.Label {
            Layout.fillWidth: true
            visible: panel.snapshot.updates && panel.snapshot.updates.boot_impact_detected
            text: panel.t("boot_impact")
            wrapMode: Text.WordWrap
        }
        QQC2.Label {
            Layout.fillWidth: true
            text: {
                const updates = panel.snapshot.updates || ({})
                const steps = updates.steps || []
                return steps.join("\n")
            }
            wrapMode: Text.WordWrap
        }
    }

    customFooterActions: [
        Kirigami.Action {
            text: panel.t("cancel")
            onTriggered: root.close()
        },
        Kirigami.Action {
            text: panel.t("confirm_apply")
            enabled: !panel.busy && root.count > 0 && root.planId !== ""
            onTriggered: {
                panel.applyProvider(root.provider, root.planId)
                root.close()
            }
        }
    ]
}
