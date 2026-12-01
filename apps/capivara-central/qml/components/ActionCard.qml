// SPDX-License-Identifier: GPL-3.0-or-later
// Card for one optional action of the catalog.
import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

Kirigami.AbstractCard {
    id: card

    property string heading: ""
    property string description: ""
    property string iconName: "applications-other"
    property string actionText: qsTr("Install")
    property bool installed: false
    // Optional summary of what is installed, for multiple-choice cards. It does
    // not hide the action button, since more can be installed.
    property string statusText: ""
    // Offers an "Open" button once installed.
    property bool openable: false
    property string openText: qsTr("Open")
    // Disables the button while another task is running.
    property bool globalBusy: false

    signal activated()
    signal openRequested()

    contentItem: RowLayout {
        spacing: Kirigami.Units.largeSpacing

        Kirigami.Icon {
            source: card.iconName
            Layout.alignment: Qt.AlignTop
            implicitWidth: Kirigami.Units.iconSizes.large
            implicitHeight: Kirigami.Units.iconSizes.large
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing

            Kirigami.Heading {
                Layout.fillWidth: true
                level: 3
                text: card.heading
            }
            Controls.Label {
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                opacity: 0.8
                text: card.description
            }
            RowLayout {
                Layout.fillWidth: true
                visible: card.statusText !== ""
                spacing: Kirigami.Units.smallSpacing
                Kirigami.Icon {
                    source: "emblem-success"
                    implicitWidth: Kirigami.Units.iconSizes.small
                    implicitHeight: Kirigami.Units.iconSizes.small
                }
                Controls.Label {
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    color: Kirigami.Theme.positiveTextColor
                    text: qsTr("Installed: %1").arg(card.statusText)
                }
            }
        }

        RowLayout {
            Layout.alignment: Qt.AlignVCenter
            spacing: Kirigami.Units.smallSpacing
            visible: card.installed
            Kirigami.Icon {
                source: "emblem-success"
                implicitWidth: Kirigami.Units.iconSizes.small
                implicitHeight: Kirigami.Units.iconSizes.small
            }
            Controls.Label {
                text: qsTr("Installed")
                opacity: 0.8
            }
        }
        Controls.Button {
            Layout.alignment: Qt.AlignVCenter
            visible: card.installed && card.openable
            enabled: !card.globalBusy
            text: card.openText
            icon.name: "media-playback-start"
            onClicked: card.openRequested()
        }
        Controls.Button {
            Layout.alignment: Qt.AlignVCenter
            visible: !card.installed
            enabled: !card.globalBusy
            text: card.actionText
            icon.name: "install"
            highlighted: true
            onClicked: card.activated()
        }
    }
}
