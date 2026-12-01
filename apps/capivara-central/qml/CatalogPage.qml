// SPDX-License-Identifier: GPL-3.0-or-later
// Catalog of optional extras.
import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import "components" as Components

Kirigami.ScrollablePage {
    id: page

    title: qsTr("Extras for your workstation")

    // Card state, re-evaluated after each installation (onFinished).
    property bool aiInstalled: backend.isAiLocalInstalled()
    property bool gpuEnabled: backend.isGpuEnabled()
    property bool ghReady: backend.isGhReady()
    // "Installed items" strip and the summaries of the multiple-choice cards.
    property var installedApps: backend.installedApps()
    property string langsInstalled: backend.installedLangs()
    property string toolsInstalled: backend.installedDevTools()

    // CapivaraOS version update. Probed asynchronously; the card is only
    // shown when there is a new version.
    property bool upgradeAvailable: false
    property string upgradeTarget: ""
    property bool upgradeReadyToReboot: false

    Component.onCompleted: backend.checkUpgrade()

    function refreshState() {
        aiInstalled = backend.isAiLocalInstalled()
        gpuEnabled = backend.isGpuEnabled()
        ghReady = backend.isGhReady()
        installedApps = backend.installedApps()
        langsInstalled = backend.installedLangs()
        toolsInstalled = backend.installedDevTools()
    }

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        // ---- CapivaraOS version update -------------------------------------
        // The work is done by the capivaraos-upgrade tool.
        Kirigami.AbstractCard {
            Layout.fillWidth: true
            visible: page.upgradeAvailable
            contentItem: ColumnLayout {
                spacing: Kirigami.Units.smallSpacing

                RowLayout {
                    Layout.fillWidth: true
                    spacing: Kirigami.Units.largeSpacing
                    Kirigami.Icon {
                        source: "system-software-update"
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
                            text: qsTr("CapivaraOS update available")
                        }
                        Controls.Label {
                            Layout.fillWidth: true
                            wrapMode: Text.WordWrap
                            opacity: 0.8
                            text: page.upgradeReadyToReboot
                                ? qsTr("The update has been downloaded. Restart to apply it in an "
                                     + "offline environment. We create a restore point (snapshot) "
                                     + "first.")
                                : qsTr("A new version of CapivaraOS is available. You can update "
                                     + "without reformatting, keeping your data and programs. We "
                                     + "create a restore point (snapshot) before applying it.")
                        }
                    }
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: Kirigami.Units.smallSpacing
                    Item { Layout.fillWidth: true }
                    Controls.Button {
                        visible: !page.upgradeReadyToReboot
                        text: qsTr("Download update")
                        icon.name: "download"
                        highlighted: true
                        enabled: !backend.busy
                        onClicked: {
                            logView.clear()
                            progressSheet.title = qsTr("Downloading the update")
                            progressSheet.open()
                            backend.downloadUpgrade()
                        }
                    }
                    Controls.Button {
                        visible: page.upgradeReadyToReboot
                        text: qsTr("Restart and apply")
                        icon.name: "system-reboot"
                        highlighted: true
                        enabled: !backend.busy
                        onClicked: rebootDialog.open()
                    }
                }
            }
        }

        // ---- Launcher for what is already installed ------------------------
        Kirigami.AbstractCard {
            Layout.fillWidth: true
            visible: page.installedApps.length > 0
            contentItem: ColumnLayout {
                spacing: Kirigami.Units.smallSpacing

                Kirigami.Heading {
                    Layout.fillWidth: true
                    level: 3
                    text: qsTr("Installed items")
                }
                Controls.Label {
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    opacity: 0.8
                    text: qsTr("Open here what you have already installed with the Dev Center.")
                }
                Flow {
                    Layout.fillWidth: true
                    spacing: Kirigami.Units.smallSpacing
                    Repeater {
                        model: page.installedApps
                        delegate: Controls.Button {
                            text: modelData.name
                            icon.name: modelData.icon
                            // Items that cannot be opened (Docker, tracks) become chips.
                            flat: !modelData.launch
                            enabled: modelData.launch && !backend.busy
                            onClicked: if (modelData.launch) backend.openApp(modelData.kind)
                        }
                    }
                }
            }
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            visible: true
            position: Kirigami.InlineMessage.Header
            text: qsTr("Choose what to install. We will ask for your administrator "
                     + "password when needed.")
        }

        Components.ActionCard {
            Layout.fillWidth: true
            heading: qsTr("Local AI")
            description: qsTr("Run AI models on your own machine, no cloud: Ollama "
                            + "(engine), Alpaca (interface) and the Continue extension in "
                            + "VSCodium. Note: downloads several GB — on Fedora 45, Ollama "
                            + "already includes AMD GPU support (ROCm).")
            iconName: "system-run"
            actionText: qsTr("Install local AI")
            installed: page.aiInstalled
            openable: true
            openText: qsTr("Open Alpaca")
            globalBusy: backend.busy
            onActivated: {
                logView.clear()
                progressSheet.title = qsTr("Installing local AI")
                progressSheet.open()
                backend.installAiLocal()
            }
            onOpenRequested: backend.openAiLocal()
        }

        Components.ActionCard {
            Layout.fillWidth: true
            heading: qsTr("Language tracks")
            description: qsTr("Install languages on demand with mise (per user, without "
                            + "affecting the system): Web/JS (Node.js), Python, Go, Rust, "
                            + "Java.")
            iconName: "media-playlist-shuffle"
            actionText: qsTr("Choose languages")
            installed: false
            statusText: page.langsInstalled
            globalBusy: backend.busy
            onActivated: langSheet.open()
        }

        Components.ActionCard {
            Layout.fillWidth: true
            heading: qsTr("Turn on GPU (NVIDIA)")
            description: qsTr("Speed up local AI with an NVIDIA card (driver + CUDA, from "
                            + "RPM Fusion). On AMD cards, acceleration (ROCm) already "
                            + "comes with local AI on Fedora 45. Without a dedicated GPU, "
                            + "it runs on the CPU.")
            iconName: "preferences-desktop-display"
            actionText: qsTr("Enable GPU")
            installed: page.gpuEnabled
            globalBusy: backend.busy
            onActivated: {
                logView.clear()
                progressSheet.title = qsTr("Enabling the GPU")
                progressSheet.open()
                backend.enableGpu()
            }
        }

        Components.ActionCard {
            Layout.fillWidth: true
            heading: qsTr("Dev tools")
            description: qsTr("Complete your toolkit: VS Code, the Cline extension "
                            + "(agentic AI in the editor), Open WebUI (web chat for "
                            + "Ollama) and Docker CE.")
            iconName: "applications-development"
            actionText: qsTr("Choose tools")
            installed: false
            statusText: page.toolsInstalled
            globalBusy: backend.busy
            onActivated: toolsSheet.open()
        }

        Components.ActionCard {
            Layout.fillWidth: true
            heading: qsTr("GitHub CLI + pre-commit")
            description: qsTr("Set up gh (GitHub from the terminal) and a pre-commit "
                            + "template with security checks (gitleaks, keys, ShellCheck).")
            iconName: "git"
            actionText: qsTr("Set up")
            installed: page.ghReady
            openable: true
            openText: qsTr("Sign in to GitHub")
            globalBusy: backend.busy
            onActivated: {
                logView.clear()
                progressSheet.title = qsTr("Setting up gh + pre-commit")
                progressSheet.open()
                backend.setupGh()
            }
            onOpenRequested: backend.openGhLogin()
        }
    }

    // ---- Language track selection ----------------------------------------
    Kirigami.OverlaySheet {
        id: langSheet
        title: qsTr("Language tracks")

        ColumnLayout {
            implicitWidth: Kirigami.Units.gridUnit * 26
            spacing: Kirigami.Units.smallSpacing

            Controls.Label {
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: qsTr("Choose the languages to install with mise. They are "
                         + "installed for your user; open a new terminal afterwards.")
            }

            Controls.CheckBox { id: cbNode;   text: qsTr("Web / JavaScript (Node.js)") }
            Controls.CheckBox { id: cbPython; text: qsTr("Python") }
            Controls.CheckBox { id: cbGo;     text: qsTr("Go") }
            Controls.CheckBox { id: cbRust;   text: qsTr("Rust") }
            Controls.CheckBox { id: cbJava;   text: qsTr("Java") }

            Controls.Button {
                Layout.alignment: Qt.AlignRight
                text: qsTr("Install selected")
                icon.name: "install"
                highlighted: true
                enabled: !backend.busy && (cbNode.checked || cbPython.checked
                         || cbGo.checked || cbRust.checked || cbJava.checked)
                onClicked: {
                    var langs = []
                    if (cbNode.checked)   langs.push("node")
                    if (cbPython.checked) langs.push("python")
                    if (cbGo.checked)     langs.push("go")
                    if (cbRust.checked)   langs.push("rust")
                    if (cbJava.checked)   langs.push("java")
                    langSheet.close()
                    logView.clear()
                    progressSheet.title = qsTr("Installing language tracks")
                    progressSheet.open()
                    backend.installLangTracks(langs)
                }
            }
        }
    }

    // ---- Dev tool selection ----------------------------------------------
    Kirigami.OverlaySheet {
        id: toolsSheet
        title: qsTr("Dev tools")

        ColumnLayout {
            implicitWidth: Kirigami.Units.gridUnit * 28
            spacing: Kirigami.Units.smallSpacing

            Controls.Label {
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: qsTr("Choose what to install. VS Code and Docker CE are "
                         + "system-wide (they ask for a password); Cline and Open WebUI "
                         + "are installed for your user.")
            }

            Controls.CheckBox { id: cbVscode;    text: qsTr("VS Code (Microsoft's editor)") }
            Controls.CheckBox { id: cbCline;     text: qsTr("Cline — agentic AI in the editor (code/codium)") }
            Controls.CheckBox { id: cbOpenwebui; text: qsTr("Open WebUI — web chat for Ollama (podman)") }
            Controls.CheckBox { id: cbDocker;    text: qsTr("Docker CE — containers") }

            Controls.Button {
                Layout.alignment: Qt.AlignRight
                text: qsTr("Install selected")
                icon.name: "install"
                highlighted: true
                enabled: !backend.busy && (cbVscode.checked || cbCline.checked
                         || cbOpenwebui.checked || cbDocker.checked)
                onClicked: {
                    var tools = []
                    if (cbVscode.checked)    tools.push("vscode")
                    if (cbCline.checked)     tools.push("cline")
                    if (cbOpenwebui.checked) tools.push("openwebui")
                    if (cbDocker.checked)    tools.push("docker")
                    toolsSheet.close()
                    logView.clear()
                    progressSheet.title = qsTr("Installing dev tools")
                    progressSheet.open()
                    backend.installDevTools(tools)
                }
            }
        }
    }

    // ---- Progress sheet with the installation log ------------------------
    Kirigami.OverlaySheet {
        id: progressSheet

        ColumnLayout {
            implicitWidth: Kirigami.Units.gridUnit * 34
            spacing: Kirigami.Units.largeSpacing

            RowLayout {
                Layout.fillWidth: true
                spacing: Kirigami.Units.largeSpacing
                Controls.BusyIndicator {
                    running: backend.busy
                    visible: backend.busy
                }
                Kirigami.Heading {
                    Layout.fillWidth: true
                    level: 3
                    text: stepLabel.text
                }
            }

            Controls.Label {
                id: stepLabel
                visible: false
                text: qsTr("Preparing…")
            }

            Controls.ScrollView {
                Layout.fillWidth: true
                implicitHeight: Kirigami.Units.gridUnit * 14
                Controls.TextArea {
                    id: logView
                    readOnly: true
                    wrapMode: TextEdit.NoWrap
                    font.family: "monospace"
                    text: ""
                }
            }

            Controls.Button {
                Layout.alignment: Qt.AlignRight
                text: backend.busy ? qsTr("Installing…") : qsTr("Close")
                enabled: !backend.busy
                onClicked: progressSheet.close()
            }
        }
    }

    // ---- Restart confirmation --------------------------------------------
    Kirigami.PromptDialog {
        id: rebootDialog
        title: qsTr("Restart and apply the update?")
        subtitle: qsTr("The machine will restart and apply the update in an offline "
                     + "environment (this may take a few minutes). Save your work "
                     + "and close your applications. If something fails, you can go "
                     + "back using the snapshot.")
        standardButtons: Kirigami.Dialog.NoButton
        customFooterActions: [
            Kirigami.Action {
                text: qsTr("Restart now")
                icon.name: "system-reboot"
                onTriggered: {
                    rebootDialog.close()
                    backend.rebootUpgrade()
                }
            },
            Kirigami.Action {
                text: qsTr("Not now")
                icon.name: "dialog-cancel"
                onTriggered: rebootDialog.close()
            }
        ]
    }

    Connections {
        target: backend
        function onUpgradeStatus(available, target, ready) {
            page.upgradeAvailable = available
            page.upgradeTarget = target
            page.upgradeReadyToReboot = ready
        }
        function onLogLine(line) {
            logView.text += line + "\n"
            logView.cursorPosition = logView.length
        }
        function onStepChanged(step) {
            stepLabel.text = step
        }
        function onFinished(ok, message) {
            logView.text += "\n" + message + "\n"
            // Also after a partial failure: some of the selected items may have
            // been installed.
            page.refreshState()
        }
    }
}
