"""Actualizaciones desde las releases de GitHub: comprobar, descargar con SHA-256 y lanzar el instalador."""
import hashlib
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import urllib.request

from app import __version__
from app.i18n import tr
from .system import IS_WINDOWS, NO_WINDOW

REPO = "Jordi-N/Compresor-de-video"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
LINUX_APP = os.path.join(os.path.expanduser("~"), ".local", "share", "gestor-multimedia")


def parse_version(tag):
    m = re.match(r"v?(\d+)\.(\d+)\.(\d+)", tag or "")
    return tuple(int(x) for x in m.groups()) if m else None


def is_newer(tag, current=__version__):
    new, cur = parse_version(tag), parse_version(current)
    return bool(new and cur and new > cur)


def install_kind():
    """'setup' (instalada en Windows), 'linux' (instalada con install.sh), 'portable' o 'source'."""
    if not getattr(sys, "frozen", False):
        return "source"
    here = os.path.dirname(sys.executable)
    if IS_WINDOWS:
        return "setup" if os.path.exists(os.path.join(here, "unins000.exe")) else "portable"
    return "linux" if os.path.realpath(here).startswith(os.path.realpath(LINUX_APP)) else "portable"


def pick_asset(assets, kind):
    suffix = {"setup": "-windows-x64-setup.exe", "linux": "-linux-x64-portable.tar.gz"}.get(kind)
    return next((a for a in assets if suffix and a["name"].endswith(suffix)), None)


def latest():
    """Última release publicada, o None si no hay red. Lanza nada: sin conexión simplemente no avisa."""
    req = urllib.request.Request(API, headers={"User-Agent": "gestor-multimedia", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.load(r)
    except Exception:
        return None
    return {"tag": data.get("tag_name", ""), "url": data.get("html_url", ""), "notes": data.get("body") or "",
            "assets": [{"name": a["name"], "url": a["browser_download_url"], "digest": a.get("digest") or ""}
                       for a in data.get("assets", [])]}


def download(asset, on_progress=None):
    """Descarga a una carpeta temporal y comprueba el SHA-256 que publica GitHub. Devuelve la ruta."""
    algo, _, expected = asset["digest"].partition(":")
    if algo != "sha256" or not expected:
        raise RuntimeError(tr("La release no publica el SHA-256 del archivo; descárgalo a mano desde GitHub."))
    path = os.path.join(tempfile.mkdtemp(prefix="gestor-multimedia-"), asset["name"])
    h = hashlib.sha256()
    req = urllib.request.Request(asset["url"], headers={"User-Agent": "gestor-multimedia"})
    with urllib.request.urlopen(req, timeout=60) as r, open(path, "wb") as f:
        total, done = int(r.headers.get("Content-Length") or 0), 0
        while chunk := r.read(1 << 20):
            f.write(chunk)
            h.update(chunk)
            done += len(chunk)
            if on_progress and total:
                on_progress(done * 100 / total)
    if h.hexdigest() != expected:
        os.remove(path)
        raise RuntimeError(tr("El archivo descargado no coincide con el SHA-256 de la release."))
    return path


def apply(path, kind):
    """Lanza la instalación en segundo plano; la app debe cerrarse justo después."""
    if kind == "setup":
        # el instalador cierra la app si sigue abierta y la vuelve a abrir al terminar
        subprocess.Popen([path, "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART"], creationflags=NO_WINDOW)
        return
    folder = os.path.dirname(path)
    with tarfile.open(path) as t:
        t.extractall(folder, filter="data")
    inner = next(os.path.join(folder, d) for d in os.listdir(folder) if os.path.isdir(os.path.join(folder, d)))
    launcher = os.path.join(os.path.expanduser("~"), ".local", "bin", "gestor-multimedia")
    subprocess.Popen(["sh", "-c", f'sleep 2; "{inner}/install.sh" && exec "{launcher}"'], start_new_session=True)
