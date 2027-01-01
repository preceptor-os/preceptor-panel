import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.Dialog {
    id: root
    objectName: "hideDialog"
    property string moduleName: ""
    property string findingId: ""
    property string findingTitle: ""
    property string selectedReason: "vendor_wait"

    title: panel.t("hide_title")
    preferredWidth: 460
    padding: 16
    topPadding: 8
    modal: true
    standardButtons: Kirigami.Dialog.NoButton

    function openFor(moduleName, findingId, findingTitle) {
        root.moduleName = moduleName
        root.findingId = findingId
        root.findingTitle = findingTitle
        root.selectedReason = "vendor_wait"
        vendorWait.checked = true
        root.open()
    }

    ColumnLayout {
        spacing: 10

        QQC2.Label {
            Layout.fillWidth: true
            text: root.findingTitle
            wrapMode: Text.Wrap
            font.weight: Font.DemiBold
        }
        QQC2.Label {
            Layout.fillWidth: true
            text: panel.t("hide_body")
            wrapMode: Text.WordWrap
        }
        QQC2.Label {
            text: panel.t("hide_reason")
            font.weight: Font.Bold
        }

        QQC2.ButtonGroup { id: reasonGroup }

        QQC2.RadioButton {
            id: vendorWait
            text: panel.reasonLabel("vendor_wait")
            checked: true
            QQC2.ButtonGroup.group: reasonGroup
            onCheckedChanged: if (checked) root.selectedReason = "vendor_wait"
        }
        QQC2.RadioButton {
            text: panel.reasonLabel("accepted")
            QQC2.ButtonGroup.group: reasonGroup
            onCheckedChanged: if (checked) root.selectedReason = "accepted"
        }
        QQC2.RadioButton {
            text: panel.reasonLabel("deferred")
            QQC2.ButtonGroup.group: reasonGroup
            onCheckedChanged: if (checked) root.selectedReason = "deferred"
        }
        QQC2.RadioButton {
            text: panel.reasonLabel("false_positive")
            QQC2.ButtonGroup.group: reasonGroup
            onCheckedChanged: if (checked) root.selectedReason = "false_positive"
        }
    }

    customFooterActions: [
        Kirigami.Action {
            text: panel.t("cancel")
            onTriggered: root.close()
        },
        Kirigami.Action {
            text: panel.t("confirm_hide")
            enabled: !panel.busy
            onTriggered: {
                panel.hideFinding(root.moduleName, root.findingId, root.selectedReason)
                root.close()
            }
        }
    ]
}
