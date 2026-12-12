"""Motor de compresión: misma lógica que comprimir.py, pero con progreso en vivo y sin consola."""
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime

VIDEO_EXTENSIONS = [".mkv", ".mp4", ".avi", ".mov", ".wmv", ".flv", ".mpg", ".webm", ".mpeg", ".m4v"]
CONVERTIBLE = [e for e in VIDEO_EXTENSIONS if e != ".mkv"]
IGNORED_DIRS = [".@__thumb"]
MARKER = "multimedia-utils-py"  # mismo comentario que ponía el script original
IS_WINDOWS = os.name == "nt"
NO_WINDOW = 0x08000000 if IS_WINDOWS else 0
EXE = ".exe" if IS_WINDOWS else ""


def _app_dir():
    if IS_WINDOWS:
        return os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "CompresorVideo")
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "compresor-video")


APP_DIR = _app_dir()
_OLD_APP_DIR = os.path.join(os.path.dirname(APP_DIR), "CompresorPeliculas")  # nombre anterior del programa
if IS_WINDOWS and not os.path.exists(APP_DIR) and os.path.isdir(_OLD_APP_DIR):
    try:
        os.rename(_OLD_APP_DIR, APP_DIR)   # conserva historial y ajustes
    except OSError:
        pass
HISTORY_FILE = os.path.join(APP_DIR, "historial.json")
SETTINGS_FILE = os.path.join(APP_DIR, "ajustes.json")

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
}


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
    dirs.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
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
        """Importa las hechas del multimedia_utils.json del script antiguo."""
        data = load_json(legacy_file, {})
        added = 0
        for folder in data.get("multimedia", []):
            for entries in folder.get("files", {}).values():
                for e in entries:
                    if e.get("revisado") and not e.get("errores"):
                        p = os.path.join(folder["folder"], e["nombre"])
                        if not self.has(p):
                            self.items[key_of(p)] = {"ruta": p, "fecha": "", "origen": "script antiguo"}
                            added += 1
        if added:
            self.save()
        return added


# ---------------------------------------------------------------- análisis
def collect_videos(folder, recursive=True):
    out = []
    if recursive:
        for root, dirs, files in os.walk(folder):
            dirs[:] = [d for d in dirs if not any(i in d for i in IGNORED_DIRS)]
            out += [os.path.join(root, f) for f in files if os.path.splitext(f)[1].lower() in VIDEO_EXTENSIONS]
    else:
        out = [os.path.join(folder, f) for f in os.listdir(folder)
               if os.path.splitext(f)[1].lower() in VIDEO_EXTENSIONS and os.path.isfile(os.path.join(folder, f))]
    out = [p for p in out if "_optimized" not in os.path.basename(p)]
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


# ---------------------------------------------------------------- títulos y audio
_WEB = r"(?:https?://[^\s\]\)]+|www\.[\w.-]+|\b[\w-]{3,}\.(?:com|net|org|info|biz|xyz|club|site|top)\b)"
_WEB_RE = re.compile(_WEB, re.I)
# grupo [..] o (..) con una web dentro, junto con los [..] pegados (p. ej. "[www.newpct.com][toni32]")
_BRACKET_CHAIN = re.compile(r"(?:\s*\[[^\[\]]*\])*\s*[\[(][^\[\]()]*" + _WEB + r"[^\[\]()]*[\])](?:\s*\[[^\[\]]*\]|\w*\])*", re.I)
_JUNK = re.compile(r"\b(?:toni32|by|por)\b", re.I)


def clean_name(name):
    """Quita publicidad tipo '[www.newpct1.com][toni32]' de un nombre. Devuelve el nombre limpio."""
    if not name or not _WEB_RE.search(name):
        return name
    out = _BRACKET_CHAIN.sub(" ", name)
    out = _WEB_RE.sub(" ", out)
    out = re.sub(r"\[\s*\]|\(\s*\)", " ", out)
    out = re.sub(r"\s{2,}", " ", out).strip(" -_|·.,!:[]")
    if not re.sub(r"\W", "", _JUNK.sub("", out)):
        return ""
    return out


SPA_LANGS = {"spa", "es", "esp", "spanish", "es-es", "cas", "castellano"}
LAT_LANGS = {"lat", "es-419", "es-mx", "es-la", "es-us"}


def castellano_score(lang, name):
    lang, name = (lang or "").lower(), (name or "").lower()
    if re.search(r"castell|castil|españa|espana|spain|\bes-es\b", name):
        return 2 if re.search(r"latin", name) else 3
    if lang in LAT_LANGS or re.search(r"latin|latam|\blat\b|m[eé]xic|neutro|am[eé]rica", name):
        return 0
    if lang in SPA_LANGS:
        return 2
    if re.search(r"español|espanol|spanish", name):
        return 1
    return 0


def probe_streams(path):
    ok, out = run([FFPROBE, "-v", "error", "-show_entries",
                   "stream=index,codec_type:stream_tags=title,language:stream_disposition=default,attached_pic",
                   "-of", "json", path], capture=True)
    try:
        d = json.loads(out or "{}")
    except json.JSONDecodeError:
        return []
    res, ff_cnt, mkv_cnt = [], {}, {}
    letter = {"video": "v", "audio": "a", "subtitle": "s"}
    for st in d.get("streams", []):
        t = letter.get(st.get("codec_type"))
        if not t:
            continue
        disp = st.get("disposition") or {}
        tags = {k.lower(): v for k, v in (st.get("tags") or {}).items()}
        ff_i = ff_cnt.get(t, 0)
        ff_cnt[t] = ff_i + 1
        mkv_i = None
        if not disp.get("attached_pic"):
            mkv_i = mkv_cnt.get(t, 0) + 1
            mkv_cnt[t] = mkv_i
        res.append({"t": t, "ff": ff_i, "mkv": mkv_i, "lang": tags.get("language", ""),
                    "name": tags.get("title", ""), "default": bool(disp.get("default"))})
    return res


def tag_plan(path, title=None, clean=True, default_es=True):
    """Qué cambiar: título general, nombres de pista con publicidad y pista de audio predeterminada."""
    streams = probe_streams(path)
    tracks = []
    for st in streams:
        ch = {}
        if clean:
            new = clean_name(st["name"])
            if new != st["name"]:
                ch["name"] = new
        tracks.append((st, ch))
    es = None
    if default_es:
        audios = [st for st in streams if st["t"] == "a"]
        best = max(audios, key=lambda a: castellano_score(a["lang"], a["name"]), default=None)
        if best and castellano_score(best["lang"], best["name"]) > 0 and len(audios) > 0:
            es = best
            for st, ch in tracks:
                if st["t"] == "a":
                    want = st is best
                    if st["default"] != want or len(audios) == 1:
                        ch["default"] = want
    return {"title": title, "tracks": [(st, ch) for st, ch in tracks if ch], "es": es}


def plan_ffmpeg_args(plan):
    args = []
    for st, ch in plan["tracks"]:
        sel = f"{st['t']}:{st['ff']}"
        if "name" in ch:
            args += [f"-metadata:s:{sel}", f"title={ch['name']}"]
        if "default" in ch:
            args += [f"-disposition:{sel}", "+default" if ch["default"] else "-default"]
    return args


def plan_describe(plan):
    bits = []
    if any("name" in ch for _, ch in plan["tracks"]):
        bits.append("nombres limpiados")
    if plan["es"]:
        bits.append("audio castellano predeterminado")
    return ", ".join(bits)


def apply_plan_mkv(path, plan):
    """Aplica el plan a un MKV en el sitio con mkvpropedit (instantáneo, sin recomprimir)."""
    if not MKVPROPEDIT or not path.lower().endswith(".mkv"):
        return False, "solo MKV"
    cmd = [MKVPROPEDIT, path]
    if plan.get("title"):
        cmd += ["--edit", "info", "--set", f"title={plan['title']}"]
    for st, ch in plan["tracks"]:
        if st["mkv"] is None:
            continue
        sel = ["--edit", f"track:{st['t']}{st['mkv']}"]
        ops = []
        if "name" in ch:
            ops += ["--set", f"name={ch['name']}"] if ch["name"] else ["--delete", "name"]
        if "default" in ch:
            ops += ["--set", f"flag-default={1 if ch['default'] else 0}"]
        if ops:
            cmd += sel + ops
    if len(cmd) == 2:
        return True, "nada que cambiar"
    st = os.stat(path)
    ok, out = run(cmd, capture=True)
    try:
        os.utime(path, (st.st_atime, st.st_mtime))
    except OSError:
        pass
    return ok, (out or "").strip().splitlines()[-1] if out else ""


# ---------------------------------------------------------------- encoders
def encoder_name(kind, codec):
    base = "h264" if codec == "h264" else "hevc"
    return {"nvenc": f"{base}_nvenc", "qsv": f"{base}_qsv", "vaapi": f"{base}_vaapi", "cpu": "libx264" if base == "h264" else "libx265"}[kind]


VAAPI_DEVICE = os.environ.get("VAAPI_DEVICE", "/dev/dri/renderD128")


def encoder_args(kind, codec, cq, crf):
    """Ajustes elegidos con pruebas VMAF en las películas reales (ver README)."""
    name = encoder_name(kind, codec)
    ten = codec == "hevc10"   # 10 bits: menos peso con la misma calidad y conserva el HDR
    if kind == "nvenc":
        return ["-c:v", name, "-pix_fmt", "p010le" if ten else "yuv420p", "-rc:v", "vbr", "-cq:v", str(cq),
                "-b:v", "0", "-preset", "p5"]
    if kind == "qsv":
        return ["-c:v", name, "-pix_fmt", "p010le" if ten else "nv12", "-global_quality", str(cq), "-preset", "medium"]
    if kind == "vaapi":   # Linux con gráfica AMD o Intel
        return ["-init_hw_device", f"vaapi=va:{VAAPI_DEVICE}", "-filter_hw_device", "va",
                "-vf", f"format={'p010' if ten else 'nv12'},hwupload", "-c:v", name, "-rc_mode", "CQP", "-qp", str(cq)]
    return ["-c:v", name, "-pix_fmt", "yuv420p10le" if ten else "yuv420p", "-crf", str(crf), "-preset", "medium"]


def encoder_works(kind, codec):
    ok, _ = run([FFMPEG, "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=black:s=1280x720:d=1",
                 "-frames:v", "1", "-an", *encoder_args(kind, codec, 24, 23), "-f", "null", "-"])
    return ok


def detect_encoders(preferred, codec):
    """Devuelve la cadena de encoders a probar, en orden (igual que el fallback del script)."""
    if preferred == "cpu":
        return ["cpu"]
    gpu = ["nvenc", "qsv"] if IS_WINDOWS else ["nvenc", "vaapi", "qsv"]
    order = {"auto": gpu, "nvenc": gpu, "qsv": ["qsv"] + [k for k in gpu if k != "qsv"],
             "vaapi": ["vaapi"] + [k for k in gpu if k != "vaapi"]}.get(preferred, gpu) + ["cpu"]
    return [k for k in order if k == "cpu" or encoder_works(k, codec)]


def gpu_name():
    ok, out = run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], capture=True)
    if ok and out.strip():
        return out.strip().splitlines()[0]
    return ""


# ---------------------------------------------------------------- compresión
class Cancelled(Exception):
    pass


class Compressor:
    """Comprime un vídeo. on_progress(pct, speed, eta_seg) se llama durante la codificación."""

    def __init__(self, path, settings, chain, info, on_progress, on_status):
        self.path = path
        self.s = dict(settings)
        self.chain = chain
        self.info = info or {}
        self.duration = self.info.get("duration") or 0
        self.dolby = bool(self.info.get("dovi"))
        if self.dolby:
            self.s["codec"] = "hevc10"   # Dolby Vision perfil 8 necesita HEVC 10 bits
        self.temps = []
        self.procs = []
        self.on_progress = on_progress
        self.on_status = on_status
        self.proc = None
        self.cancelled = False
        self.output = None

    def cancel(self):
        self.cancelled = True
        for p in [self.proc, *self.procs]:
            if p and p.poll() is None:
                try:
                    p.kill()
                except Exception:
                    pass

    def _cleanup(self):
        for f in [self.output, *self.temps]:
            if f and os.path.exists(f):
                for _ in range(10):
                    try:
                        os.remove(f)
                        break
                    except OSError:
                        time.sleep(0.3)

    def _cleanup_temps_only(self):
        for f in self.temps:
            if f != self.output and os.path.exists(f):
                try:
                    os.remove(f)
                except OSError:
                    pass

    def _step(self, cmds):
        """Ejecuta uno o varios comandos encadenados con tubería (a | b). Cancelable."""
        if self.cancelled:
            raise Cancelled()
        self.procs = []
        prev = None
        for i, cmd in enumerate(cmds):
            last = i == len(cmds) - 1
            p = subprocess.Popen(cmd, stdin=prev.stdout if prev else subprocess.DEVNULL,
                                 stdout=subprocess.DEVNULL if last else subprocess.PIPE,
                                 stderr=subprocess.PIPE if last else subprocess.DEVNULL,
                                 creationflags=NO_WINDOW)
            if prev:
                prev.stdout.close()
            self.procs.append(p)
            prev = p
        _, err = self.procs[-1].communicate()
        for p in self.procs:
            p.wait()
        if self.cancelled:
            raise Cancelled()
        if any(p.returncode != 0 for p in self.procs):
            tail = (err or b"").decode("utf-8", "replace").strip().splitlines()
            raise RuntimeError("Dolby Vision: " + (tail[-1] if tail else "ha fallado un paso"))

    def _rpu_frames(self, rpu):
        ok, out = run([DOVI_TOOL, "info", "-i", rpu, "--summary"], capture=True)
        m = re.search(r"Frames:\s*(\d+)", out or "")
        return int(m.group(1)) if m else -1

    def _apply_dolby(self, base):
        """Vuelve a meter los datos Dolby Vision del original en el vídeo comprimido y empaqueta con mkvmerge."""
        rpu, enc, inj = base + "_dv_rpu.bin", base + "_dv_video.hevc", base + "_dv_video_rpu.hevc"
        out, check = base + "_optimized_dv.mkv", base + "_dv_check.bin"
        self.temps += [rpu, enc, inj, out, check]
        annexb = ["-map", "0:v:0", "-c", "copy", "-bsf:v", "hevc_mp4toannexb", "-f", "hevc"]
        self.on_status("Dolby Vision: leyendo datos del original…")
        self._step([[FFMPEG, "-hide_banner", "-loglevel", "error", "-i", self.path, *annexb, "-"],
                    [DOVI_TOOL, "extract-rpu", "-", "-o", rpu]])
        self.on_status("Dolby Vision: preparando vídeo…")
        self._step([[FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", self.output, *annexb, enc]])
        self.on_status("Dolby Vision: insertando datos…")
        self._step([[DOVI_TOOL, "inject-rpu", "-i", enc, "--rpu-in", rpu, "-o", inj]])
        os.remove(enc)
        self.on_status("Dolby Vision: empaquetando…")
        fps = self.info.get("fps") or "24000/1001"
        lang = self.info.get("lang") or "und"
        self._step([[MKVMERGE, "-q", "-o", out, "--language", f"0:{lang}", "--default-duration", f"0:{fps}p",
                     inj, "--no-video", self.output]])
        os.remove(inj)
        self.on_status("Dolby Vision: comprobando…")
        self._step([[FFMPEG, "-hide_banner", "-loglevel", "error", "-i", out, *annexb, "-"],
                    [DOVI_TOOL, "extract-rpu", "-", "-o", check]])
        a, b = self._rpu_frames(rpu), self._rpu_frames(check)
        if a <= 0 or a != b:
            raise RuntimeError(f"Dolby Vision: los datos no cuadran ({b} de {a} fotogramas). Se mantiene el original.")
        os.remove(self.output)
        self.output = out

    def _preflight(self, kind):
        ok, _ = run([FFMPEG, "-hide_banner", "-loglevel", "error", "-nostats", "-t", "1", "-i", self.path,
                     "-map", "0:v:0", "-frames:v", "1", "-an", "-sn",
                     *encoder_args(kind, self.s["codec"], self.s["gpu_cq"], self.s["cpu_crf"]), "-f", "null", "-"])
        return ok

    def run(self):
        """Devuelve dict con resultado. Lanza Cancelled si se detiene."""
        base, ext = os.path.splitext(self.path)
        ext = ext.lower()
        out_ext = ext if self.s["keep_extension"] or ext not in CONVERTIBLE else ".mkv"
        if self.dolby:
            out_ext = ".mkv"
            if not dolby_supported():
                raise RuntimeError("Faltan dovi_tool/mkvmerge en la carpeta 'herramientas' para conservar el Dolby Vision.")
        final_path = base + out_ext
        if final_path != self.path and os.path.exists(final_path):
            raise RuntimeError(f"Ya existe {os.path.basename(final_path)}; no se sobrescribe.")
        self.output = f"{base}_optimized{out_ext}"
        original_size = os.path.getsize(self.path)

        try:
            self.on_status("Probando encoder…")
            kind = next((k for k in self.chain if self._preflight(k)), None)
            if self.cancelled:
                raise Cancelled()
            if kind is None:
                raise RuntimeError("Ningún encoder ha podido leer este vídeo.")

            title = os.path.basename(base).strip()
            plan = tag_plan(self.path, title if self.s["update_title"] else None,
                            self.s.get("clean_names", True), self.s.get("default_castellano", True))
            if not self.s["update_title"] and self.s.get("clean_names", True):
                t0 = self.info.get("title") or ""
                if clean_name(t0) != t0:
                    title, plan["title"] = clean_name(t0), clean_name(t0)
            cmd = [FFMPEG, "-hide_banner", "-loglevel", "error", "-nostats", "-progress", "pipe:1", "-y",
                   "-i", self.path, "-map", "0", "-map", "-0:d?", "-map_metadata", "0", "-map_chapters", "0",
                   "-c:a", "copy", "-c:s", "copy", "-c:t", "copy",
                   *encoder_args(kind, self.s["codec"], self.s["gpu_cq"], self.s["cpu_crf"]),
                   "-metadata", f"comment={MARKER}"]
            if plan["title"]:
                cmd += ["-metadata", f"title={plan['title']}"]
            cmd += plan_ffmpeg_args(plan)
            if out_ext in (".mp4", ".mov", ".m4v"):
                cmd += ["-c:s", "mov_text"]
            cmd.append(self.output)

            self.on_status(f"Comprimiendo ({encoder_name(kind, self.s['codec'])})")
            err_lines = []
            self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                         encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
            t = threading.Thread(target=lambda: err_lines.extend(self.proc.stderr.readlines()), daemon=True)
            t.start()
            start = time.time()
            for line in self.proc.stdout:
                k, _, v = line.strip().partition("=")
                if k == "out_time_us" and v.isdigit() and self.duration:
                    done = int(v) / 1_000_000
                    pct = max(0.0, min(100.0, done / self.duration * 100))
                    elapsed = time.time() - start
                    eta = (elapsed / pct * (100 - pct)) if pct > 0.5 else None
                    self.on_progress(pct, eta)
            self.proc.wait()
            t.join(timeout=2)
            if self.cancelled:
                raise Cancelled()
            if self.proc.returncode != 0 or not os.path.exists(self.output):
                msg = "".join(err_lines).strip().splitlines()
                raise RuntimeError("ffmpeg falló: " + (msg[-1] if msg else f"código {self.proc.returncode}"))

            if self.dolby:
                self._apply_dolby(base)
            self.on_status("Verificando…")
            self.on_progress(100, 0)
            if not probe(self.output)["ok"]:
                raise RuntimeError("El vídeo generado parece corrupto. Se mantiene el original.")

            new_size = os.path.getsize(self.output)
            if self.s["discard_if_bigger"] and new_size >= original_size:
                self._cleanup()
                # no se recomprime, pero sí se arreglan título y audio si es MKV (instantáneo)
                if self.path.lower().endswith(".mkv"):
                    self.on_status("Arreglando título y audio…")
                    apply_plan_mkv(self.path, plan)
                return {"result": "sin_ganancia", "path": self.path, "original": original_size,
                        "nuevo": original_size, "encoder": encoder_name(kind, self.s["codec"]),
                        "tags": plan_describe(plan)}

            # MP4/MOV: copiar metadatos extra con ExifTool (MKV no lo admite y ffmpeg ya los copia)
            if EXIFTOOL and out_ext in (".mp4", ".mov", ".m4v"):
                run([EXIFTOOL, "-api", "LargeFileSupport=1", "-TagsFromFile", self.path, "-all:all",
                     "-overwrite_original", "-P", self.output])

            self._cleanup_temps_only()
            st = os.stat(self.path)
            os.replace(self.output, final_path)
            if final_path != self.path and os.path.exists(self.path):
                os.remove(self.path)
            try:
                os.utime(final_path, (st.st_atime, st.st_mtime))  # conserva la fecha original
            except OSError:
                pass
            return {"result": "ok", "path": final_path, "original": original_size, "nuevo": new_size,
                    "encoder": encoder_name(kind, self.s["codec"]), "tags": plan_describe(plan)}
        except BaseException:
            self._cleanup()
            raise
