import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2

RowLayout {
    id: root
    spacing: 10

    readonly property var kpis: panel.snapshot.kpis || ({})

    component KpiCell: Rectangle {
        id: cell
        property string label
        property string value
        property color valueColor: "#F8FAFC"
        Layout.fillWidth: true
        implicitHeight: 64
        radius: 8
        color: "#11141B"
        border.color: "#2B3242"
        border.width: 1

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 10
            spacing: 2
            QQC2.Label {
                text: cell.label
                color: "#94A0B4"
                font.pixelSize: 11
                font.weight: Font.Bold
            }
            QQC2.Label {
                text: cell.value
                color: cell.valueColor
                font.pixelSize: 22
                font.weight: Font.Bold
                font.family: "Noto Sans"
                font.features: ({ "tnum": 1 })
            }
        }
    }

    KpiCell {
        label: panel.t("kpi_fail")
        value: root.kpis.fail !== undefined ? String(root.kpis.fail) : "—"
        valueColor: "#F87171"
    }
    KpiCell {
        label: panel.t("kpi_warn")
        value: root.kpis.warn !== undefined ? String(root.kpis.warn) : "—"
        valueColor: "#FBBF24"
    }
    KpiCell {
        label: panel.t("kpi_pass")
        value: root.kpis.pass !== undefined ? String(root.kpis.pass) : "—"
        valueColor: "#34D399"
    }
    KpiCell {
        label: panel.t("kpi_critical")
        value: root.kpis.critical !== undefined ? String(root.kpis.critical) : "—"
        valueColor: "#F87171"
    }
    KpiCell {
        label: panel.t("kpi_kev")
        value: root.kpis.kev !== undefined ? String(root.kpis.kev) : "—"
        valueColor: "#FB923C"
    }
    KpiCell {
        label: panel.t("kpi_hidden")
        value: root.kpis.hidden !== undefined ? String(root.kpis.hidden) : "—"
        valueColor: "#94A0B4"
    }
}
