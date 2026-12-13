"""Escaneo de carpetas y lectura de vídeos con ffprobe."""
import json
import os
import re
from .system import FFPROBE, run
from .tracks import probe_streams


VIDEO_EXTENSIONS = [".mkv", ".mp4", ".avi", ".mov", ".wmv", ".flv", ".mpg", ".webm", ".mpeg", ".m4v"]
CONVERTIBLE = [e for e in VIDEO_EXTENSIONS if e != ".mkv"]
IGNORED_DIRS = [".@__thumb"]
MARKER = "multimedia-utils-py"  # mismo comentario que ponía el script original


# ---------------------------------------------------------------- análisis
def collect_media(folder, recursive=True, exts=None):
    """Vídeos (o las extensiones de exts) de la carpeta, ordenados por nombre."""
    exts = exts or VIDEO_EXTENSIONS
    out = []
    if recursive:
        for root, dirs, files in os.walk(folder):
            dirs[:] = [d for d in dirs if not any(i in d for i in IGNORED_DIRS)]
            out += [os.path.join(root, f) for f in files if os.path.splitext(f)[1].lower() in exts]
    else:
        out = [os.path.join(folder, f) for f in os.listdir(folder)
               if os.path.splitext(f)[1].lower() in exts and os.path.isfile(os.path.join(folder, f))]
    # temporales a medias y copias para web, que no son parte de la biblioteca
    out = [p for p in out if "_optimized" not in os.path.basename(p)
           and not os.path.splitext(os.path.basename(p))[0].endswith("_web")]
    return sorted(out, key=lambda p: os.path.basename(p).lower())


def probe(path):
    ok, out = run([FFPROBE, "-v", "error", "-show_entries",
                   "format=duration:format_tags=title,comment:stream=codec_type,codec_name,width,height,color_transfer,r_frame_rate"
                   ":stream_tags=language"
                   ":stream_side_data=side_data_type",
                   "-of", "json", path], capture=True)
    info = {"duration": None, "codec": "", "res": "", "comment": "", "title": "", "ok": False, "hdr": False, "dovi": False, "fps": "", "lang": ""}
    if not ok or not out:
        return info
    try:
        d = json.loads(out)
    except json.JSONDecodeError:
        return info
    fmt = d.get("format", {})
    tags = {k.lower(): v for k, v in (fmt.get("tags") or {}).items()}
    info["comment"] = tags.get("comment", "")
    info["title"] = tags.get("title", "")
    try:
        info["duration"] = float(fmt.get("duration"))
    except (TypeError, ValueError):
        pass
    for s in d.get("streams", []):
        if s.get("codec_type") == "video" and s.get("codec_name") not in ("mjpeg", "png"):
            info["codec"] = s.get("codec_name", "")
            info["hdr"] = s.get("color_transfer") in ("smpte2084", "arib-std-b67")
            info["dovi"] = any("DOVI" in (sd.get("side_data_type") or "") for sd in s.get("side_data_list", []))
            info["fps"] = s.get("r_frame_rate", "")
            info["lang"] = (s.get("tags") or {}).get("language", "")
            if s.get("width"):
                info["res"] = f"{s['width']}x{s['height']}"
            info["ok"] = True
            break
    return info


def eval_fps(rate):
    num, _, den = (rate or "0/1").partition("/")
    try:
        return float(num) / float(den or 1)
    except (ValueError, ZeroDivisionError):
        return 0.0


def probe_has_audio(path):
    return any(s["t"] == "a" for s in probe_streams(path))


def natural_key(path):
    """10-video va después de 9-video, no antes de 2-video."""
    return [int(p) if p.isdigit() else p.lower() for p in re.split(r"(\d+)", os.path.basename(path))]
