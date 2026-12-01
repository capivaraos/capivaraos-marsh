# SPDX-License-Identifier: GPL-3.0-or-later
# Backend of the COS Dev Center (CapivaraOS Marsh).
#
# Exposes installation actions to QML and streams their progress line by line.
# Each action runs a script of /usr/libexec/capivara-central through QProcess;
# the part that needs root is elevated by pkexec inside that script, so the app
# itself never runs as root.

import codecs
import os
import re
import shutil
import subprocess

from PySide6.QtCore import QObject, Signal, Slot, Property, QProcess

from i18n import _, translate_line

# Alpaca app ID on Flathub.
ALPACA_APP_ID = "com.jeffser.Alpaca"

# Supported language tracks (mise tool IDs).
LANG_TRACKS = ("node", "python", "go", "rust", "java")

# Items of the "Dev tools" card.
DEV_TOOLS = ("vscode", "cline", "openwebui", "docker")

# In-place version upgrade tool. Its card is shown only when the tool is
# installed; there is no hard RPM dependency.
UPGRADE_TOOL = "capivaraos-upgrade"

# Helper directory: installed by the RPM, or libexec/ next to this file in
# development.
_HERE = os.path.dirname(os.path.abspath(__file__))
LIBEXEC_DIRS = [
    "/usr/libexec/capivara-central",
    os.path.join(_HERE, "libexec"),
]


def _helper(name: str) -> str:
    for d in LIBEXEC_DIRS:
        p = os.path.join(d, name)
        if os.path.exists(p):
            return p
    # Last resort: the bare name, so that QProcess fails with a clear error.
    return name


class Backend(QObject):
    """Bridge between QML and the system. One action at a time (busy)."""

    logLine = Signal(str)        # one line of process output
    stepChanged = Signal(str)    # label of the current step
    busyChanged = Signal()
    finished = Signal(bool, str)  # (success, message)
    # (upgrade available?, target version, ready to restart?)
    upgradeStatus = Signal(bool, str, bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._busy = False
        self._proc: QProcess | None = None
        self._pending = ""                # output after the last line break
        self._decoder = None
        self._action = ""                 # current task, for _on_finished
        self._probe: QProcess | None = None  # non-blocking upgrade probe
        self._upgrade_target = ""         # detected target Fedora version
        self._upgrade_ready = False       # download finished in this session

    # ---- Busy property (disables buttons in QML) --------------------------
    def _is_busy(self) -> bool:
        return self._busy

    busy = Property(bool, _is_busy, notify=busyChanged)

    def _set_busy(self, value: bool):
        if self._busy != value:
            self._busy = value
            self.busyChanged.emit()

    # ---- Actions exposed to QML ------------------------------------------
    @Slot()
    def installAiLocal(self):
        """Installs the local AI package: Ollama, Alpaca and the Continue extension."""
        self._run(_helper("setup-ai"), step=_("Preparing to install local AI…"),
                  guard_dnf=True)

    @Slot()
    def openAiLocal(self):
        """Opens Alpaca, the graphical interface of the local AI."""
        if not QProcess.startDetached("flatpak", ["run", ALPACA_APP_ID]):
            # Fallback: .desktop launcher of the system Flatpak.
            QProcess.startDetached("gtk-launch", [ALPACA_APP_ID])

    @Slot("QVariantList")
    def installLangTracks(self, langs):
        """Installs language tracks with mise (per user, without root)."""
        picks = [str(x) for x in langs if str(x) in LANG_TRACKS]
        if not picks:
            self.logLine.emit(_("No language selected."))
            self.finished.emit(False, _("No language selected."))
            return
        self._run(_helper("setup-langs"),
                  step=_("Preparing language tracks…"), args=picks)

    @Slot()
    def enableGpu(self):
        """Turns on GPU acceleration (ROCm/AMD or CUDA/NVIDIA) for Ollama."""
        self._run(_helper("setup-gpu"), step=_("Preparing to enable the GPU…"),
                  guard_dnf=True)

    @Slot("QVariantList")
    def installDevTools(self, tools):
        """Installs dev tools (VS Code, Cline, Open WebUI, Docker CE)."""
        picks = [str(x) for x in tools if str(x) in DEV_TOOLS]
        if not picks:
            self.logLine.emit(_("No tool selected."))
            self.finished.emit(False, _("No tool selected."))
            return
        self._run(_helper("setup-devtools"),
                  step=_("Preparing dev tools…"), args=picks, guard_dnf=True)

    @Slot()
    def setupGh(self):
        """Installs and configures gh and pre-commit (global hook template)."""
        self._run(_helper("setup-gh"), step=_("Setting up gh + pre-commit…"),
                  guard_dnf=True)

    @Slot()
    def openGhLogin(self):
        """Opens a terminal for the interactive GitHub login (gh auth login)."""
        # gh auth login is interactive (device flow) and needs a terminal.
        for term, args in (
            ("konsole", ["-e", "gh", "auth", "login"]),
            ("x-terminal-emulator", ["-e", "gh", "auth", "login"]),
        ):
            if shutil.which(term) and QProcess.startDetached(term, args):
                return
        # Last resort: gh directly, which may not find a TTY.
        QProcess.startDetached("gh", ["auth", "login"])

    @Slot(str)
    def openApp(self, kind: str):
        """Opens an installed app from the "Installed items" section."""
        if kind == "alpaca":
            self.openAiLocal()
        elif kind == "vscode":
            QProcess.startDetached("code", [])
        elif kind == "openwebui":
            # The container must be running before the browser opens.
            try:
                subprocess.run(["podman", "start", "open-webui"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               timeout=15)
            except (OSError, subprocess.SubprocessError):
                pass
            QProcess.startDetached("xdg-open", ["http://localhost:3000"])
        elif kind == "gh":
            self.openGhLogin()
        # docker and lang:* cannot be opened (daemon / runtimes).

    # ---- CapivaraOS version update ---------------------------------------
    @Slot()
    def checkUpgrade(self):
        """Probes for a new CapivaraOS version without blocking the interface.
        `capivaraos-upgrade check` is read-only; without the tool the card is hidden."""
        if shutil.which(UPGRADE_TOOL) is None:
            self.upgradeStatus.emit(False, "", False)
            return
        probe = QProcess(self)
        probe.setProcessChannelMode(QProcess.MergedChannels)
        buf = {"out": ""}

        def drain():
            buf["out"] += bytes(probe.readAllStandardOutput()).decode("utf-8", "replace")

        def done(code, _st):
            target = ""
            for line in buf["out"].splitlines():
                # The output of capivaraos-upgrade is in Portuguese.
                if "destino" in line:
                    m = re.search(r"(\d+)", line)
                    if m:
                        target = m.group(1)
            self._upgrade_target = target
            # Exit 0 means the target's signed repository exists. The card
            # offers the restart only after a download in this session.
            self.upgradeStatus.emit(code == 0, target, self._upgrade_ready)
            self._probe = None

        probe.readyReadStandardOutput.connect(drain)
        probe.finished.connect(done)
        self._probe = probe
        probe.start(UPGRADE_TOOL, ["check"])

    @Slot()
    def downloadUpgrade(self):
        """Downloads the upgrade transaction (privileged). Does not restart."""
        self._run(_helper("setup-upgrade"),
                  step=_("Downloading the CapivaraOS update…"),
                  args=["download"], kind="upgrade-download", guard_dnf=True)

    @Slot()
    def rebootUpgrade(self):
        """Restarts into the offline upgrade. The process may not return."""
        self._run(_helper("setup-upgrade"),
                  step=_("Restarting to apply the update…"),
                  args=["reboot"], kind="upgrade-reboot")

    # ---- Streaming execution ---------------------------------------------
    @staticmethod
    def _dnf_busy() -> bool:
        """True if a system dnf transaction is running. A second one would wait
        for the lock."""
        try:
            r = subprocess.run(
                ["pgrep", "-f", r"dnf.*(install|upgrade|remove|reinstall|system-upgrade)"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
            return r.returncode == 0
        except (OSError, subprocess.SubprocessError):
            return False

    def _run(self, program: str, step: str = "", args=None, kind: str = "",
             guard_dnf: bool = False):
        if self._busy:
            self.logLine.emit(_("A task is already running; wait for it to finish."))
            return
        if guard_dnf and self._dnf_busy():
            self.logLine.emit(_("A system installation (dnf) is already running; "
                                "wait for it to finish (local AI is large because of ROCm)."))
            self.finished.emit(False, _("An installation is already running on this system."))
            return
        self._action = kind
        if step:
            self.stepChanged.emit(step)
        self._set_busy(True)

        args = list(args or [])
        proc = QProcess(self)
        proc.setProcessChannelMode(QProcess.MergedChannels)  # merges stdout and stderr
        proc.readyReadStandardOutput.connect(lambda: self._drain(proc))
        proc.finished.connect(lambda code, _st: self._on_finished(code))
        proc.errorOccurred.connect(self._on_error)
        self._proc = proc
        self._pending = ""
        self._decoder = codecs.getincrementaldecoder("utf-8")("replace")
        self.logLine.emit(f"$ {os.path.basename(program)} {' '.join(args)}".rstrip())
        proc.start("/bin/bash", [program] + args)

    def _drain(self, proc: QProcess, final: bool = False):
        # A read can end in the middle of a line, of a character or of "\r\n".
        data = bytes(proc.readAllStandardOutput())
        text = self._pending + self._decoder.decode(data, final)
        end = len(text)
        if not final:
            body = text[:-1] if text.endswith("\r") else text
            end = max(body.rfind("\n"), body.rfind("\r")) + 1
        self._pending = text[end:]
        for line in text[:end].splitlines():
            self._emit_line(line)

    def _emit_line(self, line: str):
        # Lines with the ">>> " prefix become the step label.
        if line.startswith(">>> "):
            step = translate_line(line[4:])
            self.stepChanged.emit(step.strip())
            self.logLine.emit(">>> " + step)
        else:
            self.logLine.emit(translate_line(line))

    def _on_error(self, err):
        self.logLine.emit(_("Could not start the process ({error}).").format(error=err))

    def _on_finished(self, code: int):
        if self._proc is not None:
            self._drain(self._proc, final=True)
        self._set_busy(False)
        self._proc = None
        action = self._action
        self._action = ""
        if code == 0:
            self.stepChanged.emit(_("Done!"))
            if action == "upgrade-download":
                self._upgrade_ready = True
                self.finished.emit(
                    True, _("The update has been downloaded. Restart to apply it."))
                self.upgradeStatus.emit(True, self._upgrade_target, True)
            else:
                self.finished.emit(True, _("Installation finished successfully."))
        else:
            self.stepChanged.emit(_("Failed"))
            self.finished.emit(
                False, _("The operation ended with an error (code {code}).").format(code=code))

    # ---- State queries for the cards -------------------------------------
    @Slot(result=bool)
    def isAiLocalInstalled(self) -> bool:
        """True only when both Ollama and Alpaca are installed, so that the card
        offers to install again if one of them failed."""
        return shutil.which("ollama") is not None and self._alpaca_installed()

    @staticmethod
    def _alpaca_installed() -> bool:
        """True if Alpaca (Flatpak) is installed system-wide."""
        try:
            r = subprocess.run(
                ["flatpak", "info", "--system", ALPACA_APP_ID],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=10,
            )
            return r.returncode == 0
        except (OSError, subprocess.SubprocessError):
            return False

    @Slot(result=bool)
    def isGpuEnabled(self) -> bool:
        """Approximation: true if the NVIDIA (nvidia-smi) or ROCm (rocminfo)
        utility exists."""
        return (shutil.which("nvidia-smi") is not None
                or shutil.which("rocminfo") is not None)

    @Slot(result=bool)
    def isGhReady(self) -> bool:
        """True when the GitHub CLI (gh) is installed."""
        return shutil.which("gh") is not None

    # ---- Detection of installed items -------------------------------------
    @staticmethod
    def _lang_installed(lang: str) -> bool:
        """True if mise has any version of `lang` installed."""
        base = os.path.expanduser(f"~/.local/share/mise/installs/{lang}")
        try:
            return os.path.isdir(base) and bool(os.listdir(base))
        except OSError:
            return False

    @staticmethod
    def _openwebui_present() -> bool:
        """True if the "open-webui" container exists, running or stopped."""
        try:
            r = subprocess.run(
                ["podman", "ps", "-a", "--format", "{{.Names}}",
                 "--filter", "name=^open-webui$"],
                capture_output=True, text=True, timeout=10,
            )
            return "open-webui" in r.stdout
        except (OSError, subprocess.SubprocessError):
            return False

    @staticmethod
    def _cline_installed() -> bool:
        """True if the Cline extension is in code or codium."""
        for d in ("~/.vscode-oss/extensions", "~/.vscode/extensions"):
            p = os.path.expanduser(d)
            try:
                if os.path.isdir(p):
                    for name in os.listdir(p):
                        if name.startswith("saoudrizwan.claude-dev"):
                            return True
            except OSError:
                pass
        return False

    @Slot(result="QVariantList")
    def installedApps(self):
        """Items installed by the Dev Center. Each one: {kind, name, icon, launch};
        launch=True becomes a button, launch=False a plain indicator."""
        apps = []
        if self._alpaca_installed():
            apps.append({"kind": "alpaca", "name": "Alpaca",
                         "icon": "com.jeffser.Alpaca", "launch": True})
        if shutil.which("code"):
            apps.append({"kind": "vscode", "name": "VS Code",
                         "icon": "vscode", "launch": True})
        if self._openwebui_present():
            apps.append({"kind": "openwebui", "name": "Open WebUI",
                         "icon": "internet-web-browser", "launch": True})
        if shutil.which("gh"):
            apps.append({"kind": "gh", "name": "GitHub CLI",
                         "icon": "git", "launch": True})
        if shutil.which("docker"):
            apps.append({"kind": "docker", "name": "Docker",
                         "icon": "application-x-executable", "launch": False})
        for lang in LANG_TRACKS:
            if self._lang_installed(lang):
                apps.append({"kind": "lang:" + lang, "name": lang.capitalize(),
                             "icon": "media-playlist-shuffle", "launch": False})
        return apps

    @Slot(result=str)
    def installedLangs(self) -> str:
        """Language tracks already installed, for the card summary."""
        got = [l.capitalize() for l in LANG_TRACKS if self._lang_installed(l)]
        return ", ".join(got)

    @Slot(result=str)
    def installedDevTools(self) -> str:
        """Dev tools already installed, for the card summary."""
        got = []
        if shutil.which("code"):
            got.append("VS Code")
        if self._cline_installed():
            got.append("Cline")
        if self._openwebui_present():
            got.append("Open WebUI")
        if shutil.which("docker"):
            got.append("Docker")
        return ", ".join(got)
