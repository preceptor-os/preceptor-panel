import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Rectangle {
    id: root
    color: "#11141B"

    function focusSearch() {
        searchField.forceActiveFocus()
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 16
        spacing: 12

        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: 4
            Layout.bottomMargin: 4
            spacing: 10

            Image {
                Layout.preferredWidth: 44
                Layout.preferredHeight: 44
                source: "qrc:/preceptor-panel.png"
                fillMode: Image.PreserveAspectFit
                mipmap: true
                Accessible.ignored: true
            }
            QQC2.Label {
                Layout.fillWidth: true
                text: panel.t("window_title")
                color: "#F8FAFC"
                font.pixelSize: 16
                font.weight: Font.DemiBold
                wrapMode: Text.WordWrap
            }
        }

        Kirigami.SearchField {
            id: searchField
            Layout.fillWidth: true
            placeholderText: panel.t("search_ph")
            text: panel.searchQuery
            onTextChanged: {
                if (panel.searchQuery !== text) {
                    panel.searchQuery = text
                }
            }
            Accessible.name: panel.t("search_ph")
        }

        ListView {
            id: navList
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            spacing: 4
            model: panel.categories
            currentIndex: {
                for (let i = 0; i < panel.categories.length; ++i) {
                    if (panel.categories[i].id === panel.currentPage) {
                        return i
                    }
                }
                return -1
            }

            delegate: QQC2.ItemDelegate {
                id: navItem
                required property var modelData
                width: navList.width
                height: modelData.gate !== "" ? 56 : 46
                leftPadding: 20
                rightPadding: 12
                leftInset: 0
                rightInset: 0
                highlighted: panel.currentPage === modelData.id
                Accessible.name: modelData.label
                Accessible.role: Accessible.Button

                background: Rectangle {
                    radius: 6
                    color: navItem.highlighted ? "#1D222D" : (navItem.hovered ? "#171C26" : "transparent")
                    border.width: navItem.highlighted ? 1 : 0
                    border.color: "#394256"
                    Rectangle {
                        visible: navItem.highlighted
                        width: 3
                        anchors.left: parent.left
                        anchors.top: parent.top
                        anchors.bottom: parent.bottom
                        anchors.margins: 6
                        radius: 2
                        color: "#EF3948"
                    }
                }

                contentItem: RowLayout {
                    spacing: 12
                    Kirigami.Icon {
                        Layout.preferredWidth: 22
                        Layout.preferredHeight: 22
                        source: modelData.id === "security" ? "object-locked" : modelData.icon
                        color: navItem.highlighted ? "#F8FAFC" : "#A4ACB8"
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 1
                        QQC2.Label {
                            Layout.fillWidth: true
                            text: modelData.label
                            color: navItem.highlighted ? "#F8FAFC" : "#C5CDD8"
                            elide: Text.ElideRight
                            font.pixelSize: 14
                            font.weight: navItem.highlighted ? Font.DemiBold : Font.Normal
                        }
                        QQC2.Label {
                            visible: modelData.gate !== ""
                            Layout.fillWidth: true
                            text: panel.gateLabel(modelData.gate)
                            color: {
                                if (modelData.gate === "BLOQUEADO") return "#F87171"
                                if (modelData.gate === "ATENCAO") return "#FBBF24"
                                if (modelData.gate === "PARCIAL") return "#FB923C"
                                if (modelData.gate === "LIMPO") return "#34D399"
                                return "#94A0B4"
                            }
                            font.pixelSize: 11
                            font.weight: Font.Bold
                            elide: Text.ElideRight
                        }
                    }
                }

                onClicked: panel.currentPage = modelData.id
            }
        }

        Rectangle {
            Layout.fillWidth: true
            implicitHeight: 1
            color: "#2B3242"
        }

        QQC2.Button {
            Layout.fillWidth: true
            icon.name: "languages"
            text: panel.t("locale_btn")
            onClicked: panel.toggleLocale()
            Accessible.name: panel.t("locale_btn")
        }
    }
}
