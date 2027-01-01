import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2

ColumnLayout {
    spacing: 12

    QQC2.Label {
        text: panel.t("settings_locale")
        color: "#94A0B4"
        font.weight: Font.Bold
    }
    QQC2.Button {
        text: panel.t("locale_btn")
        onClicked: panel.toggleLocale()
    }
    QQC2.Switch {
        text: panel.t("settings_notifications")
        enabled: !panel.busy
        checked: panel.prefs.notifications !== false
        onToggled: panel.setPref("notifications", checked ? "true" : "false")
    }
}
