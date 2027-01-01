import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2

ColumnLayout {
    spacing: 12

    QQC2.Label {
        Layout.fillWidth: true
        visible: !(panel.knightStatus.plasma)
        text: panel.t("knight_plasma_missing")
        color: "#94A0B4"
        wrapMode: Text.WordWrap
    }
    QQC2.Label {
        Layout.fillWidth: true
        visible: panel.knightStatus.plasma && !(panel.knightStatus.installed)
        text: panel.t("knight_widget_missing")
        color: "#94A0B4"
        wrapMode: Text.WordWrap
    }
    QQC2.Button {
        visible: panel.knightStatus.plasma && !(panel.knightStatus.installed)
        text: panel.t("knight_install")
        enabled: !panel.busy
        onClicked: panel.installKnight()
    }

    QQC2.Switch {
        text: panel.t("knight_show")
        enabled: panel.knightStatus.available && !panel.busy
        checked: panel.knightStatus.visible
        onToggled: panel.setKnightVisible(checked)
    }
    QQC2.Switch {
        text: panel.t("knight_autostart")
        enabled: panel.knightStatus.available && !panel.busy
        checked: panel.prefs.knight_autostart
        onToggled: panel.setPref("knight_autostart", checked ? "true" : "false")
    }
    QQC2.Switch {
        text: panel.t("knight_animations")
        enabled: !panel.busy
        checked: panel.prefs.knight_animations !== false
        onToggled: panel.setPref("knight_animations", checked ? "true" : "false")
    }
    QQC2.Switch {
        text: panel.t("knight_notifications")
        enabled: !panel.busy
        checked: panel.prefs.knight_notifications !== false
        onToggled: panel.setPref("knight_notifications", checked ? "true" : "false")
    }
}
