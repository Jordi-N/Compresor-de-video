"""Notas de una release: la sección de esa versión de CHANGELOG.md y de CHANGELOG-es_ES.md.

Uso:  python scripts/release_notes.py 1.2.3 > notas.md
Falla si alguno de los dos no tiene la sección, para no publicar una versión sin explicar qué trae.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def section(text, version):
    """Texto bajo «# version» hasta la siguiente versión, o None si no está."""
    m = re.search(rf"^# {re.escape(version)}\s*\n(.*?)(?=^# \d|\Z)", text, re.M | re.S)
    return m.group(1).strip() if m else None


def notes(version):
    parts = []
    for name, title in (("CHANGELOG.md", "English"), ("CHANGELOG-es_ES.md", "Español")):
        with open(os.path.join(ROOT, name), encoding="utf-8") as f:
            body = section(f.read(), version)
        if not body:
            raise SystemExit(f"{name} no tiene la sección «# {version}».")
        parts.append(f"## {title}\n\n{body}")
    return "\n\n".join(parts)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(notes(sys.argv[1]))
