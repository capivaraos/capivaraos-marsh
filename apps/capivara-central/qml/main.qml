// SPDX-License-Identifier: GPL-3.0-or-later
// Main window of the COS Dev Center.
import QtQuick
import QtQuick.Controls as Controls
import org.kde.kirigami as Kirigami

Kirigami.ApplicationWindow {
    id: root

    title: qsTr("COS Dev Center")
    width: Kirigami.Units.gridUnit * 44
    height: Kirigami.Units.gridUnit * 32
    minimumWidth: Kirigami.Units.gridUnit * 30
    minimumHeight: Kirigami.Units.gridUnit * 24

    // Single column: in a wide window the pageStack would show the welcome page
    // and the catalog side by side, so "Get started" would seem to do nothing.
    pageStack.globalToolBar.style: Kirigami.ApplicationHeaderStyle.ToolBar
    pageStack.columnView.columnResizeMode: Kirigami.ColumnView.SingleColumn
    pageStack.initialPage: welcomePage

    WelcomePage {
        id: welcomePage
        onStart: root.pageStack.push(catalogComponent)
    }

    Component {
        id: catalogComponent
        CatalogPage {}
    }
}
