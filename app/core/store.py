"""Ajustes e historial en la carpeta de datos del usuario."""
import json
import os
from datetime import datetime
from .media import VIDEO_EXTENSIONS
from .system import IS_WINDOWS, key_of


def _app_dir():
    if IS_WINDOWS:
        return os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "GestorMultimedia")
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "gestor-multimedia")


APP_DIR = _app_dir()
# Nombres anteriores del programa: su carpeta pasa a la nueva para conservar historial y ajustes.
for _old in (("CompresorVideo", "CompresorPeliculas") if IS_WINDOWS else ("compresor-video",)):
    _old = os.path.join(os.path.dirname(APP_DIR), _old)
    if not os.path.exists(APP_DIR) and os.path.isdir(_old):
        try:
            os.rename(_old, APP_DIR)
        except OSError:
            pass
HISTORY_FILE = os.path.join(APP_DIR, "historial.json")
SETTINGS_FILE = os.path.join(APP_DIR, "ajustes.json")
SAVINGS_FILE = os.path.join(APP_DIR, "ahorro.json")
SAVING_KINDS = ("videos", "images", "audio")

DEFAULT_SETTINGS = {
    "folder": "",
    "recursive": True,
    "encoder": "auto",        # auto | nvenc | qsv | vaapi | cpu
    "codec": "hevc10",        # hevc10 (H.265 10 bits, recomendado) | hevc | h264
    "settings_version": 3,
    "gpu_cq": 26,
    "cpu_crf": 22,
    "keep_extension": False,
    "update_title": True,
    "discard_if_bigger": True,
    "clean_names": True,
    "default_castellano": True,
    "compress": True,
    "audio_keep": "all",      # all | spanish | castellano
    "subs_keep": "all",       # all | spanish | none
    "video_web_mb": 25.0,
    "image_folder": "",
    "image_recursive": False,
    "image_max_res": "1440p",
    "image_web": False,
    "image_web_mb": 2.0,
    "image_quality": 85,      # JPEG; WebP usa 5 menos
    "image_min_gain": 10,     # % mínimo de ahorro para reemplazar una imagen
    "theme": "system",        # system | light | dark
    "language": "",           # "" = el del sistema | es | en
    "check_updates": True,
    # audio (página Audio)
    "audio_folder": "",
    "audio_recursive": False,
    "audio_mode": "convert",            # convert (copia nueva) | compress (reemplaza los sin pérdida)
    "audio_format": "mp3",              # mp3 | m4a | opus | flac
    "audio_quality_mp3": "v2",          # claves de QUALITIES en core/audio.py
    "audio_quality_m4a": "192",
    "audio_quality_opus": "128",
    "audio_quality_flac": "8",
    "audio_title_from_name": False,
    "audio_clean_tags": True,
    "audio_shrink_covers": False,
    # animaciones (página Animaciones)
    "anim_folder": "",
    "anim_recursive": False,
    "anim_format": "gif",     # gif | webp | mp4 | webm
    "anim_flatten": False,
    "anim_background": "#ffffff",
    "anim_max_side": 0,       # px del lado largo; 0 = original
    "anim_max_fps": 0,        # 0 = original
    "anim_web": False,
    "anim_web_mb": 2.0,
}


# ---------------------------------------------------------------- json
def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


class History:
    """Listado de vídeos ya comprimidos. Clave = ruta normalizada."""

    def __init__(self):
        self.items = load_json(HISTORY_FILE, {})

    def save(self):
        save_json(HISTORY_FILE, self.items)

    def has(self, path):
        return key_of(path) in self.items

    def add(self, path, **info):
        info.setdefault("fecha", datetime.now().isoformat(timespec="seconds"))
        info["ruta"] = os.path.abspath(path)
        self.items[key_of(path)] = info
        self.save()

    def remove(self, key):
        self.items.pop(key, None)
        self.save()

    def import_legacy(self, legacy_file):
        """Importa los vídeos ya hechos por el script antiguo (las fotos no van al historial)."""
        added = 0
        for p in legacy_done(load_json(legacy_file, {})):
            if os.path.splitext(p)[1].lower() in VIDEO_EXTENSIONS and not self.has(p):
                self.items[key_of(p)] = {"ruta": p, "fecha": "", "origen": "script antiguo"}
                added += 1
        if added:
            self.save()
        return added


def history_saved(items):
    """Bytes que ahorraron los vídeos del historial comprimidos con la app (los del script antiguo no guardan tamaños)."""
    return sum(h["original"] - h["nuevo"] for h in items.values()
               if not h.get("alias") and h.get("resultado") == "ok" and h.get("original") and h.get("nuevo"))


class Savings:
    """Espacio ahorrado desde siempre, por tipo. Solo cuenta lo que reemplaza al original por un archivo más pequeño;
    las copias nuevas (web, conversiones) no ahorran nada. No baja al quitar un vídeo del historial."""

    def __init__(self, history_items):
        data = load_json(SAVINGS_FILE, None)
        if not isinstance(data, dict):
            data = {"videos": history_saved(history_items)}     # primera vez: lo que ya consta en el historial
        self.bytes = {k: int(data.get(k) or 0) for k in SAVING_KINDS}
        if not os.path.exists(SAVINGS_FILE):
            self.save()

    def save(self):
        save_json(SAVINGS_FILE, self.bytes)

    def add(self, kind, original, new):
        if new < original:
            self.bytes[kind] += original - new
            self.save()

    def total(self):
        return sum(self.bytes.values())


def legacy_done(data):
    """Rutas revisadas sin error en un JSON del script antiguo. Acepta el árbol de multimediaUtils.json /
    multimedia_utils.json ({"multimedia": [{"folder", "files": {ext: [{"nombre", ...}]}}]}) y el formato plano
    de comprimir.json ({ruta: {"revisado", "errores"}})."""
    if not isinstance(data, dict):
        return []
    if isinstance(data.get("multimedia"), list):
        entries = [(os.path.join(folder["folder"], e["nombre"]), e)
                   for folder in data["multimedia"] if isinstance(folder, dict) and folder.get("folder")
                   for group in folder.get("files", {}).values() for e in group
                   if isinstance(e, dict) and e.get("nombre")]
    else:
        entries = [(p, e) for p, e in data.items() if isinstance(e, dict) and os.path.isabs(p)]
    return [p for p, e in entries if e.get("revisado") and not e.get("errores")]
