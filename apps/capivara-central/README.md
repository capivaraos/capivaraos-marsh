# COS Dev Center

Onboarding app of **CapivaraOS Marsh**. At the first login it offers one-click
installation of the **optional** extras of the development workstation.

- **Interface:** QML/Kirigami (native to KDE Plasma).
- **Backend:** PySide6 (`backend.py`) runs the installs and streams their
  progress to QML line by line.
- **Privilege:** the steps that need root (dnf, systemctl, flatpak `--system`)
  are elevated by `pkexec` through the polkit actions in
  `data/org.capivaraos.central.policy`. The app never runs as root.

## Running in development

Needs `python3-pyside6`, `kf6-kirigami` and `kf6-qqc2-desktop-style`:

```bash
python3 capivara-central.py
```

Without the package installed, the QML and the helpers come from the folders
next to the app. The root step only works on an installed system
(`/usr/libexec`).

## Translations

The helpers print their own messages as fixed English lines (`echo "..."`, the
only form the check reads), and the app translates them for display (`msgctxt "log"` in the po file). A variable is only allowed at the
end of the line, after `: `.

The source text is English. Mark text with `qsTr()` in QML and `_()` in Python,
and add its translation to every file in `po/`. The check runs in the RPM build
and by hand (needs `gettext`):

```bash
python3 tests/check-i18n.py
```

To try a translation without the package installed:

```bash
mkdir -p locale/pt_BR/LC_MESSAGES
msgfmt po/pt_BR.po -o locale/pt_BR/LC_MESSAGES/capivara-central.mo
LANGUAGE=pt_BR python3 capivara-central.py
```

## Building the RPM

```bash
./rpm/build-rpm.sh   # writes ~/rpmbuild/RPMS/noarch/capivara-central-*.rpm
```

## Layout

| Path | Role |
|---|---|
| `capivara-central.py` | Entry point (loads the QML and the backend) |
| `backend.py` | Bridge between QML and the system (QProcess, progress signals) |
| `i18n.py` | Translation loading |
| `po/` | Translations |
| `qml/` | Kirigami pages (welcome, catalog, cards) |
| `libexec/` | Scripts run by the app; `install-*` and `upgrade-system` run as root through pkexec |
| `data/` | `.desktop` files, polkit policy, icons |
