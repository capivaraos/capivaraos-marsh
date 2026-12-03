#!/usr/bin/python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks the translations.

The QML and Python text and the double-quoted echo messages of the helpers must
have no Portuguese accents. Every marked string and helper message must be
translated in every po file, with the same %n placeholders.

Needs xgettext and msgfmt (gettext). Exits with 1 and the list of problems.
"""

import ast
import pathlib
import re
import subprocess
import sys
import tempfile
import gettext

APP = pathlib.Path(__file__).resolve().parent.parent
QML = sorted(APP.glob("qml/**/*.qml"))
PY = sorted(APP.glob("*.py"))
HELPERS = sorted(p for p in APP.glob("libexec/*") if p.is_file())
ACCENTED = set("áàâãéêíóôõúçÁÀÂÃÉÊÍÓÔÕÚÇ")


def catalog(po):
    with tempfile.TemporaryDirectory() as tmp:
        mo = pathlib.Path(tmp, "c.mo")
        subprocess.run(["msgfmt", "--check", "-o", mo, po], check=True)
        with mo.open("rb") as f:
            t = gettext.GNUTranslations(f)
    return {k: v for k, v in t._catalog.items() if k}


def helper_lines():
    """Messages of the helpers, with the "log" context."""
    ids = set()
    for path in HELPERS:
        for text in re.findall(r'\becho "((?:[^"\\]|\\.)*)"', path.read_text()):
            text = text.removeprefix(">>> ").replace('\\"', '"')
            if text.startswith("$"):
                continue
            # A variable is only translatable at the end, after ": ".
            fixed = re.sub(r": \$(\w+|\{\w+(\[\*\])?\})$", ":", text)
            if "$" in fixed:
                problems.append(f"{path.name}: variable inside the text: {text}")
            ids.add("log\x04" + fixed)
    return ids


def extract(files, language, keyword):
    out = subprocess.run(
        ["xgettext", f"--language={language}", f"--keyword={keyword}",
         "--from-code=UTF-8", "--no-wrap", "-o", "-", *map(str, files)],
        check=True, capture_output=True, text=True).stdout
    ids = set()
    current = None
    for line in out.splitlines():
        if line.startswith("msgid "):
            current = ast.literal_eval(line[6:])
        elif line.startswith('"') and current is not None:
            current += ast.literal_eval(line)
        elif line.startswith("msgstr "):
            if current:
                ids.add(current)
            current = None
    return ids


problems = []
used = helper_lines() | extract(QML, "JavaScript", "qsTr") | extract(PY, "Python", "_")
if len(used) < 120:
    problems.append(f"only {len(used)} strings extracted")
problems += [f"accented text: {s}" for s in sorted(used) if ACCENTED & set(s)]
for path in QML + PY:
    for number, line in enumerate(path.read_text().splitlines(), 1):
        if ACCENTED & set(line):
            problems.append(f"{path.relative_to(APP)}:{number}: accented text")
pos = sorted(APP.glob("po/*.po"))
if not pos:
    problems.append("no po file")
for po in pos:
    known = catalog(po)
    problems += [f"{po.name}: placeholders differ: {s}" for s, t in known.items()
                 if set(re.findall(r"%\d", s)) != set(re.findall(r"%\d", t))]
    problems += [f"{po.name}: missing: {s}" for s in sorted(used - known.keys())]
    problems += [f"{po.name}: unused: {s}" for s in sorted(known.keys() - used)]

print("\n".join(problems) or f"OK: {len(used)} strings")
sys.exit(1 if problems else 0)
