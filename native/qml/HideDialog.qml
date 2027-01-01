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
        spacing: 12
        width: root.preferredWidth - 32

        QQC2.Label {
            Layout.fillWidth: true
            text: root.findingTitle
            color: "#F8FAFC"
            wrapMode: Text.WordWrap
            font.weight: Font.DemiBold
        }
        QQC2.Label {
            Layout.fillWidth: true
            text: panel.t("hide_body")
            color: "#94A0B4"
            wrapMode: Text.WordWrap
        }
        QQC2.Label {
            text: panel.t("hide_reason")
            color: "#94A0B4"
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

    footer: RowLayout {
        Item { Layout.fillWidth: true }
        QQC2.Button {
            text: panel.t("cancel")
            onClicked: root.close()
        }
        QQC2.Button {
            text: panel.t("confirm_hide")
            enabled: !panel.busy
            onClicked: {
                panel.hideFinding(root.moduleName, root.findingId, root.selectedReason)
                root.close()
            }
        }
    }
}
