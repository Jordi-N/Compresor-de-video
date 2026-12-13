"""Conversión de audio (copia en otro formato) y compresión sin pérdida que reemplaza el original."""
import json
import os
from app.i18n import tr
from .images import fit_size
from .compress import Cancelled
from .jobs import FfmpegJob
from .system import FFPROBE, no_link, run, unique_path
from .tracks import clean_name


AUDIO_EXTENSIONS = [".mp3", ".m4a", ".aac", ".ogg", ".opus", ".flac", ".wav", ".aif", ".aiff", ".wma"]
LOSSLESS_CODECS = {"flac", "alac", "wmalossless"}

# formato -> (extensión, encoder, ¿guarda carátula?). El muxer Ogg de ffmpeg no escribe carátulas.
FORMATS = {"mp3": (".mp3", "libmp3lame", True), "m4a": (".m4a", "aac", True), "opus": (".opus", "libopus", False),
           "flac": (".flac", "flac", True)}
# códec que produce cada formato: convertir a ese mismo códec solo recodifica y no tiene sentido
FORMAT_CODECS = {"mp3": "mp3", "m4a": "aac", "opus": "opus", "flac": "flac"}
# Puntos de partida razonables, sin medir (R4): no hay mediciones de calidad que los respalden.
QUALITIES = {
    "mp3": {"v0": ["-q:a", "0"], "v2": ["-q:a", "2"], "v4": ["-q:a", "4"], "320": ["-b:a", "320k"]},
    "m4a": {"256": ["-b:a", "256k"], "192": ["-b:a", "192k"], "128": ["-b:a", "128k"], "96": ["-b:a", "96k"]},
    "opus": {"192": ["-b:a", "192k"], "128": ["-b:a", "128k"], "96": ["-b:a", "96k"], "64": ["-b:a", "64k"],
             "32": ["-b:a", "32k"]},
    "flac": {"8": ["-compression_level", "8"], "5": ["-compression_level", "5"]},
}
COVER_PX = 1000
CLEAN_TAGS = ("title", "artist", "album")


def is_lossless(codec):
    return codec in LOSSLESS_CODECS or codec.startswith("pcm_")


def probe_audio(path):
    """Códec, canales y duración de la primera pista de audio, etiquetas (claves en minúscula) y carátulas."""
    info = {"ok": False, "codec": "", "channels": 0, "duration": None, "tags": {}, "stream_tags": False,
            "covers": []}
    ok, out = run([FFPROBE, "-v", "error", "-show_entries",
                   "format=duration:format_tags:stream=index,codec_type,codec_name,channels,width,height"
                   ":stream_tags:stream_disposition=attached_pic", "-of", "json", path], capture=True)
    if not ok or not out:
        return info
    try:
        d = json.loads(out)
    except json.JSONDecodeError:
        return info
    fmt = d.get("format", {})
    try:
        info["duration"] = float(fmt.get("duration"))
    except (TypeError, ValueError):
        pass
    streams = d.get("streams", [])
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if audio:
        info.update(ok=True, codec=audio.get("codec_name", ""), channels=audio.get("channels") or 0)
    info["covers"] = [(s["index"], s.get("width") or 0, s.get("height") or 0) for s in streams
                      if s.get("codec_type") == "video" and (s.get("disposition") or {}).get("attached_pic")]
    info["tags"] = _tags(fmt)
    if not info["tags"] and audio:      # Ogg y Opus guardan las etiquetas en la pista, no en el archivo
        info["tags"] = _tags(audio)
        info["stream_tags"] = bool(info["tags"])
    return info


def _tags(entry):
    return {k.lower(): v for k, v in (entry.get("tags") or {}).items() if k.lower() != "encoder"}


def tag_overrides(tags, title=None, clean=False):
    """Etiquetas que hay que reescribir: el título pedido y, si clean, las que llevan publicidad."""
    out = {}
    if clean:
        for k in CLEAN_TAGS:
            if tags.get(k) and clean_name(tags[k]) != tags[k]:
                out[k] = clean_name(tags[k])
    if title is not None:
        out["title"] = title
    return out


def build_args(src, out, fmt, quality, info, title=None, clean=False, shrink_covers=False):
    """Argumentos de ffmpeg: primera pista de audio, etiquetas y, si el formato las admite, carátulas."""
    _, encoder, keeps_cover = FORMATS[fmt]
    args = ["-i", src, "-map", "0:a:0", "-map_metadata", "0:s:a:0" if info["stream_tags"] else "0",
            "-map_metadata:s:a:0", "-1", "-c:a", encoder, *QUALITIES[fmt][quality]]
    if fmt == "mp3" and info["channels"] > 2:
        args += ["-ac", "2"]                  # MP3 solo admite mono y estéreo
    covers = info["covers"] if keeps_cover else []
    for i, (index, w, h) in enumerate(covers):
        args += ["-map", f"0:{index}"]
        size = fit_size(w, h, (COVER_PX, COVER_PX)) if shrink_covers and w and h else (w, h)
        if size != (w, h):
            args += [f"-filter:v:{i}", f"scale={size[0]}:{size[1]}", f"-c:v:{i}", "mjpeg", f"-q:v:{i}", "2"]
        else:
            args += [f"-c:v:{i}", "copy"]
    if covers and fmt == "m4a":
        args += ["-disposition:v", "attached_pic"]
    for k, v in tag_overrides(info["tags"], title, clean).items():
        args += ["-metadata", f"{k}={v}"]
    if fmt == "mp3":
        args += ["-id3v2_version", "3"]       # ID3v2.4 no lo leen bien algunos reproductores y el Explorador
    return args + [out]


def check_output(out_info, src_duration=None, src_size=None, out_size=None):
    """'ok', o por qué no vale la salida: 'no_audio', 'duration' o 'bigger'.

    Duración y tamaño solo se comprueban al reemplazar: los originales sin pérdida tienen duración exacta, pero la
    de un AAC suelto o un MP3 sin cabecera Xing es una estimación de ffprobe que puede errar en minutos.
    """
    if not out_info["ok"]:
        return "no_audio"
    if src_size is None:
        return "ok"
    if src_duration is None or out_info["duration"] is None or abs(out_info["duration"] - src_duration) > 0.5:
        return "duration"
    if out_size >= src_size:
        return "bigger"
    return "ok"


class AudioJob(FfmpegJob):
    """Convierte (copia nueva junto al original) o comprime (reemplaza un original sin pérdida tras verificar)."""

    def __init__(self, path, mode, fmt, quality, title_from_name, clean, shrink_covers, on_progress, on_status):
        super().__init__(on_progress, on_status)
        self.path, self.mode, self.fmt, self.quality = path, mode, fmt, quality
        self.title_from_name, self.clean, self.shrink = title_from_name, clean, shrink_covers

    def _targets(self, wanted):
        """(archivo final, archivo que escribe ffmpeg). Comprimir escribe en un temporal y no pisa otro archivo."""
        if self.mode == "convert":
            final = unique_path(wanted)
            return final, final
        if os.path.normcase(wanted) != os.path.normcase(self.path) and os.path.lexists(wanted):
            raise RuntimeError(tr("Ya existe {name}; no se sobrescribe.", name=os.path.basename(wanted)))
        stem, ext = os.path.splitext(wanted)
        return wanted, no_link(stem + "_optimized" + ext)

    def _run(self):
        size, st = os.path.getsize(self.path), os.stat(self.path)
        info = probe_audio(self.path)
        if not info["ok"]:
            raise RuntimeError(tr("No tiene pista de audio."))
        result = {"path": self.path, "original": size, "nuevo": size,
                  "cover_dropped": bool(info["covers"]) and not FORMATS[self.fmt][2]}
        if self.mode == "compress" and not is_lossless(info["codec"]):
            return dict(result, result="lossy")
        if self.mode == "convert" and info["codec"] == FORMAT_CODECS[self.fmt]:
            return dict(result, result="same")
        stem = os.path.splitext(self.path)[0]
        title = os.path.basename(stem) if self.title_from_name else None
        final, self.output = self._targets(stem + FORMATS[self.fmt][0])
        if self.cancelled:
            raise Cancelled()
        self._ffmpeg(build_args(self.path, self.output, self.fmt, self.quality, info, title, self.clean, self.shrink),
                     info["duration"])
        new_size = os.path.getsize(self.output)
        sizes = (info["duration"], size, new_size) if self.mode == "compress" else ()
        check = check_output(probe_audio(self.output), *sizes)
        if check == "bigger":
            os.remove(self.output)
            return dict(result, result="bigger")
        if check != "ok":
            raise RuntimeError(tr("La salida no tiene audio.") if check == "no_audio" else
                               tr("La duración de la salida no coincide con la del original."))
        if self.mode == "compress":
            os.replace(self.output, final)
            if os.path.normcase(final) != os.path.normcase(self.path):
                os.remove(self.path)
            os.utime(final, (st.st_atime, st.st_mtime))
        return dict(result, result="ok", path=final, nuevo=new_size)
