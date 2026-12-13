"""Traducción de la interfaz. El texto en español es la clave; app/locale_en.py tiene el inglés."""
import os

from .locale_en import EN


def tr(text, **kw):
    if LANG == "en":
        text = EN.get(text, text)
    return text.format(**kw) if kw else text


# store importa app.core, que usa tr: tr tiene que existir antes de esta línea
from .core.store import IS_WINDOWS, SETTINGS_FILE, load_json


def system_lang():
    """'es' si el sistema está en español; si no, 'en'."""
    if IS_WINDOWS:
        import ctypes
        return "es" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x0A else "en"
    for var in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        if os.environ.get(var):
            return "es" if os.environ[var].startswith("es") else "en"
    return "en"


LANG = load_json(SETTINGS_FILE, {}).get("language") or system_lang()
