// SPDX-License-Identifier: GPL-3.0-or-later
// Welcome page, shown at first boot.
import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

Kirigami.Page {
    id: page

    signal start()

    title: qsTr("Welcome to CapivaraOS Marsh")
    padding: Kirigami.Units.largeSpacing * 2

    ColumnLayout {
        anchors.centerIn: parent
        width: Math.min(parent.width - Kirigami.Units.largeSpacing * 4,
                        Kirigami.Units.gridUnit * 30)
        spacing: Kirigami.Units.largeSpacing * 2

        Kirigami.Icon {
            Layout.alignment: Qt.AlignHCenter
            source: "org.capivaraos.Central"
            fallback: "applications-development"
            implicitWidth: Kirigami.Units.iconSizes.enormous
            implicitHeight: Kirigami.Units.iconSizes.enormous
        }

        Kirigami.Heading {
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            level: 1
            text: qsTr("Your dev workstation, ready in minutes")
        }

        Controls.Label {
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            opacity: 0.85
            text: qsTr("The basics are already installed. The Dev Center turns on "
                     + "the optional extras — local AI, language tracks and more — "
                     + "in one click, no terminal needed.")
        }

        Controls.Button {
            Layout.alignment: Qt.AlignHCenter
            Layout.topMargin: Kirigami.Units.largeSpacing
            text: qsTr("Get started")
            icon.name: "go-next"
            highlighted: true
            onClicked: page.start()
        }
    }
}
