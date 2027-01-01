import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.Dialog {
    id: root
    objectName: "moduleApplyDialog"
    property string moduleName: ""
    property bool revertMode: false

    title: revertMode ? panel.t("revert_perf") : (moduleName === "drivers" ? panel.t("apply_drivers") : panel.t("apply_perf"))
    preferredWidth: 480
    padding: 16
    topPadding: 8
    modal: true
    standardButtons: Kirigami.Dialog.NoButton

    function openFor(moduleName) {
        root.moduleName = moduleName
        root.revertMode = false
        panel.previewModule(moduleName)
        root.open()
    }

    function openRevert() {
        root.moduleName = "performance"
        root.revertMode = true
        panel.previewModule("performance")
        root.open()
    }

    ColumnLayout {
        spacing: 10
        QQC2.Label {
            Layout.fillWidth: true
            text: {
                const preview = panel.applyPreview || ({})
                if (root.moduleName === "performance") {
                    const actions = preview.actions || []
                    if (preview.warning_note) return preview.warning_note
                    return actions.map(function(row) { return row.title + ": " + row.effect }).join("\n")
                }
                if ((preview.count || 0) === 0) return panel.t("nothing_to_apply")
                if (preview.warning_note) return preview.warning_note
                return (preview.steps || []).join("\n")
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
            text: root.revertMode ? panel.t("revert_perf") : panel.t("confirm_apply")
            enabled: !panel.busy && (root.revertMode
                || (root.moduleName === "performance" && panel.applyPreview.action_available)
                || ((panel.applyPreview.count || 0) > 0 && panel.applyPreview.action_available))
            onTriggered: {
                if (root.revertMode) {
                    panel.revertPerformance()
                } else {
                    panel.applyModule(root.moduleName)
                }
                root.close()
            }
        }
    ]
}
