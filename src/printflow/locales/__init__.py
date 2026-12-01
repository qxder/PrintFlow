"""PrintFlow desktop language catalogs."""

import ctypes
import locale
import os
import re
from collections.abc import Iterable

from . import en, zh

CATALOGS = {"en": en, "zh": zh}


def resolve_language(preference: object, languages: Iterable[str]) -> str:
    if isinstance(preference, str) and preference in CATALOGS:
        return preference
    for language in languages:
        base = re.split(r"[-_.]", language.lower(), maxsplit=1)[0]
        if base in CATALOGS:
            return base
    return "en"


def system_languages() -> tuple[str, ...]:
    if os.name == "nt":
        try:
            identifier = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            if language := locale.windows_locale.get(identifier):
                return (language,)
        except (AttributeError, OSError):
            pass
    return tuple(value for value in (os.getenv("LC_ALL"), os.getenv("LC_MESSAGES"), os.getenv("LANG"),
                                     locale.getlocale()[0]) if value)
