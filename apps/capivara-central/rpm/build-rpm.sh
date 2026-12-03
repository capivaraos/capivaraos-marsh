#!/bin/bash
# Packs apps/capivara-central into a tarball and builds the capivara-central
# RPM with rpmbuild.
#
# Usage:
#   dnf install -y rpm-build gettext
#   ./build-rpm.sh
#
# The resulting RPM is written to ~/rpmbuild/RPMS/noarch/capivara-central-*.rpm

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR="$(dirname "$SCRIPT_DIR")"                 # apps/capivara-central
PROJECT_DIR="$(dirname "$(dirname "$APP_DIR")")"   # repository root

# VERSION comes from the spec: ~/rpmbuild/SOURCES is shared, and an old tarball
# with the same name would be picked up silently.
VERSION="$(rpmspec -q --qf '%{version}\n' "${SCRIPT_DIR}/capivara-central.spec" 2>/dev/null | head -1)"
[ -n "$VERSION" ] || { echo "ERROR: could not read Version: from the spec" >&2; exit 1; }
NAME="capivara-central"
WORKDIR="$(mktemp -d)"
SRCDIR="${WORKDIR}/${NAME}-${VERSION}"

mkdir -p "$SRCDIR"
# App code and assets.
cp -a "${APP_DIR}/capivara-central.py" \
      "${APP_DIR}/backend.py" \
      "${APP_DIR}/i18n.py" \
      "${APP_DIR}/capivara-central" \
      "${APP_DIR}/README.md" \
      "$SRCDIR/"
cp -a "${APP_DIR}/qml"     "$SRCDIR/"
cp -a "${APP_DIR}/data"    "$SRCDIR/"
cp -a "${APP_DIR}/libexec" "$SRCDIR/"
cp -a "${APP_DIR}/po"      "$SRCDIR/"
cp -a "${APP_DIR}/tests"   "$SRCDIR/"
# LICENSE comes from the repository root.
cp -a "${PROJECT_DIR}/LICENSE" "$SRCDIR/"

mkdir -p "$HOME/rpmbuild/SOURCES" "$HOME/rpmbuild/SPECS"
rm -f "$HOME/rpmbuild/SOURCES/${NAME}-${VERSION}.tar.gz"
tar -C "$WORKDIR" -czf "$HOME/rpmbuild/SOURCES/${NAME}-${VERSION}.tar.gz" "${NAME}-${VERSION}"
cp "${SCRIPT_DIR}/capivara-central.spec" "$HOME/rpmbuild/SPECS/"

rm -rf "$WORKDIR"

rpmbuild -bb "$HOME/rpmbuild/SPECS/capivara-central.spec"

echo
echo "RPM written to: $HOME/rpmbuild/RPMS/noarch/"
ls -1 "$HOME/rpmbuild/RPMS/noarch/" | grep "^${NAME}"
