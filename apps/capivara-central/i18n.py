# SPDX-License-Identifier: GPL-3.0-or-later
"""Translations: gettext for Python, and a QTranslator that feeds it to QML."""

import gettext
import os
import re

from PySide6.QtCore import QTranslator

DOMAIN = "capivara-central"
_dev_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "locale")
_localedir = _dev_dir if os.path.isdir(_dev_dir) else "/usr/share/locale"


def _languages() -> list[str]:
    """The user's languages, up to the first one the source text covers.

    There is no English catalog: without this limit, gettext would skip English
    and use the next language of the list.
    """
    value = next((v for v in map(os.environ.get, ("LANGUAGE", "LC_ALL",
                                                  "LC_MESSAGES", "LANG")) if v), "")
    languages = []
    for language in filter(None, value.split(":")):
        if re.split(r"[_.@-]", language)[0] in ("en", "C", "POSIX"):
            break
        languages.append(language)
    return languages


# An empty list would make gettext read the environment again.
_catalog = gettext.translation(DOMAIN, _localedir, _languages() or ["C"], fallback=True)


def _(text: str) -> str:
    # gettext returns the catalog header for an empty string.
    return _catalog.gettext(text) if text else text


def translate_line(line: str) -> str:
    """Translates a line printed by a helper, if it is in the "log" context.

    The helpers print fixed English text. A variable part, if any, is at the
    end, after ": ".
    """
    for head, tail in ((line, ""), _split_value(line)):
        translated = _catalog.pgettext("log", head) if head else head
        if translated != head:
            return translated + tail
    return line


def _split_value(line: str):
    head, sep, value = line.rpartition(": ")
    return (head + ":", " " + value) if sep else ("", "")


class GettextTranslator(QTranslator):
    """Resolves qsTr() through the gettext catalog."""

    def isEmpty(self):
        return False

    def translate(self, context, source, disambiguation=None, n=-1):
        # A null result tells Qt to use the source text.
        translated = _(source)
        return translated if translated != source else None
