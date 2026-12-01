#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# COS Dev Center: onboarding app of CapivaraOS Marsh.
#
# QML/Kirigami interface; the installation logic is in backend.py (PySide6).
# Entry point: loads qml/main.qml and exposes the Backend to it as "backend".

import os
import sys
import signal

from PySide6.QtCore import QUrl
from PySide6.QtGui import QIcon
from PySide6.QtQml import QQmlApplicationEngine

# Kirigami needs the "org.kde.desktop" QtQuick Controls style on the desktop.
os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "org.kde.desktop")

# The desktop style needs a QApplication (PySide6.QtWidgets), imported after
# the style is set.
from PySide6.QtWidgets import QApplication  # noqa: E402

from backend import Backend  # noqa: E402
from i18n import GettextTranslator, _  # noqa: E402

APP_ID = "org.capivaraos.Central"
_HERE = os.path.dirname(os.path.abspath(__file__))
# Installed by the RPM, or next to this file in development.
QML_DIRS = [
    "/usr/share/capivara-central/qml",
    os.path.join(_HERE, "qml"),
]


def _qml_main() -> str:
    for d in QML_DIRS:
        p = os.path.join(d, "main.qml")
        if os.path.exists(p):
            return p
    sys.exit(_("main.qml not found"))


def main() -> int:
    # Lets Ctrl+C end the app when it is run from a terminal.
    signal.signal(signal.SIGINT, signal.SIG_DFL)

    app = QApplication(sys.argv)
    app.setApplicationName("COS Dev Center")
    app.setOrganizationName("CapivaraOS")
    app.setDesktopFileName(APP_ID)
    QIcon.setThemeName(QIcon.themeName() or "breeze")
    app.setWindowIcon(QIcon.fromTheme(APP_ID, QIcon.fromTheme("applications-development")))

    # Kept in a variable: Qt does not own the translator.
    translator = GettextTranslator()
    app.installTranslator(translator)

    engine = QQmlApplicationEngine()
    backend = Backend()
    engine.rootContext().setContextProperty("backend", backend)
    engine.load(QUrl.fromLocalFile(_qml_main()))
    if not engine.rootObjects():
        return 1
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
