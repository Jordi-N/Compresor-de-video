"""Herramientas externas (ffmpeg, MKVToolNix, dovi_tool), procesos y formato de tamaños y tiempos."""
import os
import shutil
import subprocess
import sys


IS_WINDOWS = os.name == "nt"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # raíz del repositorio
NO_WINDOW = 0x08000000 if IS_WINDOWS else 0
EXE = ".exe" if IS_WINDOWS else ""

# Windows busca los programas primero en la carpeta actual; con esto shutil.which no lo hace y un
# «ffmpeg.exe» o «exiftool.exe» puesto en la carpeta desde la que se abre la app no se ejecuta.
if IS_WINDOWS:
    os.environ["NoDefaultCurrentDirectoryInExePath"] = "1"


# ---------------------------------------------------------------- utilidades
def _find(name, extra=()):
    path = shutil.which(name)
    if path:
        return path
    for p in extra:
        if os.path.exists(p):
            return p
    return None


LOCAL = os.environ.get("LOCALAPPDATA", "")


def _tool_dirs():
    dirs = []
    if getattr(sys, "_MEIPASS", None):
        dirs.append(os.path.join(sys._MEIPASS, "herramientas"))
    dirs.append(os.path.join(ROOT, "herramientas"))
    return dirs


def _tool(name, subdir=""):
    """Busca primero en la carpeta 'herramientas' del programa (portable) y luego en el sistema (PATH)."""
    for d in _tool_dirs():
        for p in (os.path.join(d, subdir, name + EXE), os.path.join(d, name + EXE)):
            if os.path.isfile(p):
                return p
    return shutil.which(name)


def _ffmpeg_downloader(name):
    return [os.path.join(LOCAL, "ffmpegio", "ffmpeg-downloader", "ffmpeg", "bin", name + EXE)] if LOCAL else []


FFMPEG = _tool("ffmpeg", "ffmpeg") or _find("ffmpeg", _ffmpeg_downloader("ffmpeg"))
FFPROBE = _tool("ffprobe", "ffmpeg") or _find("ffprobe", _ffmpeg_downloader("ffprobe"))
EXIFTOOL = _find("exiftool", [os.path.join(LOCAL, "Programs", "ExifTool", "exiftool.exe")] if LOCAL else [])
DOVI_TOOL = _tool("dovi_tool")
MKVMERGE = _tool("mkvmerge", "mkvtoolnix")
MKVPROPEDIT = _tool("mkvpropedit", "mkvtoolnix")


def dolby_supported():
    return bool(DOVI_TOOL and MKVMERGE)


def run(cmd, capture=False):
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace",
                           creationflags=NO_WINDOW)
        return r.returncode == 0, r.stdout if capture else None
    except Exception:
        return False, None


def key_of(path):
    return os.path.normcase(os.path.abspath(path))


def no_link(path):
    """Devuelve path si se puede escribir ahí. Si es un enlace, escribir cambiaría el archivo al que apunta
    (un .tar.gz descargado puede traer uno con el nombre de una salida): se rechaza."""
    if os.path.islink(path):
        from app.i18n import tr
        raise RuntimeError(tr("{name} es un enlace a otro archivo; no se sobrescribe.", name=os.path.basename(path)))
    return path


def unique_path(path):
    """path si no existe; si no, «nombre (1).ext», «nombre (2).ext»… Un enlace roto también cuenta como ocupado."""
    stem, ext = os.path.splitext(path)
    n = 0
    while os.path.lexists(path):
        n += 1
        path = f"{stem} ({n}){ext}"
    return path


def human_size(n):
    if n is None:
        return ""
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(n) < 1024 or unit == "TB":
            return f"{n:.1f} {unit}" if unit not in ("B", "KB") else f"{n:.0f} {unit}"
        n /= 1024


def human_time(sec):
    if sec is None or sec < 0:
        return ""
    sec = int(sec)
    h, m = divmod(sec // 60, 60)
    return f"{h}h {m:02d}m" if h else f"{m}m {sec % 60:02d}s"
