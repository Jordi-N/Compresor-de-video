"""Animaciones (GIF, WebP animado, APNG, clips MP4/WebM): conversión a otro archivo junto al original.

La escala, los fps, el fondo, la paleta del GIF y la codificación los hace ffmpeg. Los GIF, WebP y APNG
los decodifica Pillow a un APNG temporal sin pérdida (fotogramas, duraciones y alfa exactos) que ffmpeg
lee bien: el decodificador webp de ffmpeg 7 no lee WebP animados, y Pillow compone los GIF como los
navegadores. Los clips MP4/WebM los lee ffmpeg directamente.
"""
import json
import math
import os
import tempfile
from fractions import Fraction
from app.i18n import tr
from .images import MB, check_pixels, fit_size
from .jobs import FfmpegJob
from .media import collect_media
from .system import FFPROBE, human_size, run, unique_path


ANIMATION_EXTENSIONS = [".gif", ".webp", ".png", ".mp4", ".webm"]
IMAGE_KINDS = (".gif", ".webp", ".png")          # las lee Pillow; el resto, ffprobe
FORMATS = {"gif": ".gif", "webp": ".webp", "mp4": ".mp4", "webm": ".webm"}
MAX_SIDES = [0, 512, 320, 256, 128]              # 0 = original
MAX_FPS = [0, 30, 24, 15, 10]                    # 0 = original
WEB_SIDES = [512, 384, 320, 256, 192, 160, 128]
WEB_FPS = [24, 15, 12, 10]                       # por debajo de 10 fps o 128 px ya no se reconoce
# ffmpeg pierde la duración del último fotograma al escribir MP4 y WebP con tiempos variables:
# a ritmo constante el último dura lo mismo que los demás y el total sale exacto. La salida va en
# milisegundos (-enc_time_base): con la base de tiempo por defecto, 1/fps medio, 60/70 ms salían 70/60
CONSTANT_RATE = ("mp4", "webp")


def natural_fps(durations_ms):
    """Ritmo que representa los tiempos de los fotogramas. Si el máximo común divisor da ≤ 50 fps, ese
    (40/80/120 ms → 25 fps, sin perder ninguna pausa); si no, la media: un GIF de 15 fps alterna 60 y
    70 ms (mcd 10 ms = 100 fps) y uno sacado de un vídeo, 33 y 34 ms."""
    ms = [max(1, round(d)) for d in durations_ms]
    g = math.gcd(*ms)
    return Fraction(1000, g) if g >= 20 else Fraction(1000 * len(ms), sum(ms))


def output_fps(fps, src_fps, fmt):
    """fps del filtro de salida (fps = el objetivo, ≤ src_fps), o None si se dejan los tiempos del original.

    El GIF guarda los tiempos en centésimas y los navegadores frenan por debajo de 2: máximo 50 fps.
    """
    fps = min(fps, Fraction(50 if fmt == "gif" else 60))
    return fps if fps < src_fps or fmt in CONSTANT_RATE else None


def output_size(w, h, max_side, fmt):
    """Tamaño de salida con el lado largo ≤ max_side (0 = sin límite), sin agrandar ni deformar.
    MP4 (H.264 4:2:0) exige ancho y alto pares."""
    w, h = fit_size(w, h, (max_side, max_side) if max_side else None)
    if fmt == "mp4":
        w, h = max(2, w - w % 2), max(2, h - h % 2)
    return w, h


def web_steps(side, fps):
    """(lado, fps) a probar para caber en un tamaño, de más a menos datos por segundo (lado² × fps)."""
    sides = [side] + [s for s in WEB_SIDES if s < side]
    rates = [fps] + [Fraction(f) for f in WEB_FPS if f < fps]
    return sorted(((s, f) for s in sides for f in rates), key=lambda x: -x[0] ** 2 * x[1])


def filter_graph(fmt, size, fps, alpha, background=None):
    """Grafo de -filter_complex de [0:v] a [out]. background = color con el que se quita la transparencia."""
    steps = [f"fps={fps}"] if fps else []
    steps.append(f"scale={size[0]}:{size[1]}:flags=lanczos")
    g = "[0:v]" + ",".join(steps)
    if alpha and background:
        # el fondo es una copia del mismo fotograma pintada entera: mismos tiempos que la animación
        g += f",format=rgba,split[f][b];[b]drawbox=c={background}:replace=1:t=fill[bg];[bg][f]overlay=format=auto"
    keep = alpha and not background
    if fmt == "gif":
        g += (f",split[a][c];[a]palettegen=reserve_transparent={int(keep)}[p];"
              "[c][p]paletteuse=alpha_threshold=128:diff_mode=rectangle")
    else:
        g += ",format=yuva420p" if keep else ",format=yuv420p"
    return g + "[out]"


def codec_args(fmt):
    return {
        "gif": ["-f", "gif", "-loop", "0"],
        "webp": ["-f", "webp", "-c:v", "libwebp_anim", "-quality", "80", "-compression_level", "6", "-loop", "0"],
        "mp4": ["-f", "mp4", "-c:v", "libx264", "-preset", "slow", "-crf", "23", "-movflags", "+faststart"],
        "webm": ["-f", "webm", "-c:v", "libvpx-vp9", "-crf", "32", "-b:v", "0", "-row-mt", "1"],
    }[fmt]


# ---------------------------------------------------------------- lectura
def open_image(path):
    """Abre con Pillow. Un WebP animado cuyos subfotogramas son opacos sobre un lienzo transparente
    (libwebp los recorta así) no lleva la marca de alfa: Pillow lo daría como RGB con fondo negro.
    El decodificador siempre entrega RGBA, así que se lee como RGBA y el alfa real sale de los píxeles."""
    from PIL import Image
    img = Image.open(path)
    if img.format == "WEBP" and img.rawmode == "RGBX":
        img.rawmode, img._mode = "RGBA", "RGBA"
    return img


def image_frames(img):
    """Fotogramas RGBA y su duración en ms. Como los navegadores, < 20 ms cuenta como 100 ms."""
    frames, durations = [], []
    check_pixels(*img.size, getattr(img, "n_frames", 1))     # todos los fotogramas se guardan en memoria
    for i in range(getattr(img, "n_frames", 1)):
        img.seek(i)
        img.load()
        frames.append(img.convert("RGBA"))
        d = img.info.get("duration") or 0
        durations.append(d if d >= 20 else 100)
    return frames, durations


def is_animated(path):
    """Los PNG y WebP fijos son de la página Imágenes; los GIF y clips se listan siempre."""
    if os.path.splitext(path)[1].lower() not in (".png", ".webp"):
        return True
    try:
        with open_image(path) as img:
            return getattr(img, "n_frames", 1) > 1
    except (OSError, ValueError):   # archivo dañado o que no es imagen: no se lista
        return False


def collect_animations(folder, recursive, files=None):
    return [p for p in (files or collect_media(folder, recursive, ANIMATION_EXTENSIONS)) if is_animated(p)]


def probe_animation(path):
    """{w, h, frames, duration (s), fps (Fraction), alpha} o None si no se puede leer."""
    try:
        if os.path.splitext(path)[1].lower() in IMAGE_KINDS:
            with open_image(path) as img:
                frames, durations = image_frames(img)
            return {"w": frames[0].width, "h": frames[0].height, "frames": len(frames),
                    "duration": sum(durations) / 1000, "fps": natural_fps(durations),
                    "alpha": any(f.getchannel("A").getextrema()[0] < 255 for f in frames)}
        ok, out = run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries",
                       "stream=codec_name,width,height,avg_frame_rate,nb_frames:stream_tags=alpha_mode"
                       ":format=duration", "-of", "json", path], capture=True)
        data = json.loads(out) if ok and out else {}
        st = (data.get("streams") or [{}])[0]
        fps = Fraction(st.get("avg_frame_rate") or "0/1")
        frames = str(st.get("nb_frames", ""))
        return {"w": int(st["width"]), "h": int(st["height"]), "frames": int(frames) if frames.isdigit() else 0,
                "duration": float(data["format"]["duration"]), "fps": fps or Fraction(25),
                "alpha": st.get("tags", {}).get("alpha_mode") == "1", "codec": st.get("codec_name")}
    except (OSError, ValueError, KeyError, TypeError, ZeroDivisionError):   # archivo ilegible o sin vídeo
        return None


def to_apng(path):
    """APNG temporal sin pérdida con los fotogramas y tiempos de la animación, para que lo lea ffmpeg."""
    with open_image(path) as img:
        frames, durations = image_frames(img)
    fd, tmp = tempfile.mkstemp(suffix=".png", prefix="anim-")
    os.close(fd)
    try:
        frames[0].save(tmp, "PNG", save_all=True, append_images=frames[1:], duration=durations, loop=0)
    except BaseException:
        os.remove(tmp)
        raise
    return tmp


# ---------------------------------------------------------------- conversión
class AnimationJob(FfmpegJob):
    """Crea «nombre.formato» (o «nombre (n).formato») junto al original, que no se toca."""

    def __init__(self, path, fmt, max_side=0, max_fps=0, flatten=False, background="#ffffff", web_mb=None,
                 on_progress=lambda p, eta: None, on_status=lambda t: None):
        super().__init__(on_progress, on_status)
        self.path, self.fmt, self.max_side, self.max_fps = path, fmt, max_side, max_fps
        self.flatten, self.background, self.web_mb = flatten, background, web_mb

    def _run(self):
        info = probe_animation(self.path)
        if not info:
            raise RuntimeError(tr("No se puede leer la animación."))
        # MP4 no admite transparencia: siempre se pone sobre el color de fondo
        background = self.background if self.flatten or self.fmt == "mp4" else None
        side = max(fit_size(info["w"], info["h"], (self.max_side,) * 2 if self.max_side else None))
        fps = min(info["fps"], Fraction(self.max_fps or info["fps"]))
        steps = web_steps(side, fps) if self.web_mb else [(side, fps)]
        decoder = {"vp9": ["-c:v", "libvpx-vp9"], "vp8": ["-c:v", "libvpx"]}.get(info.get("codec"), [])  # con alfa
        tmp = None
        try:
            if os.path.splitext(self.path)[1].lower() in IMAGE_KINDS:
                tmp = to_apng(self.path)
            self.output = unique_path(os.path.splitext(self.path)[0] + FORMATS[self.fmt])
            for s, f in steps:
                size = output_size(info["w"], info["h"], s, self.fmt)
                rate = output_fps(f, info["fps"], self.fmt)
                self.on_status(tr("Convirtiendo a {w}x{h}, {fps} fps…", w=size[0], h=size[1],
                                  fps=_fps_text(rate or f)))
                graph = filter_graph(self.fmt, size, rate, info["alpha"], background)
                self._ffmpeg([*decoder, "-i", tmp or self.path, "-filter_complex", graph, "-map", "[out]", "-an",
                              "-enc_time_base", "1/1000", "-map_metadata", "-1", *codec_args(self.fmt), self.output],
                             info["duration"])
                new = os.path.getsize(self.output)
                if not self.web_mb or new <= self.web_mb * MB:
                    return {"result": "ok", "path": self.output, "original": os.path.getsize(self.path),
                            "nuevo": new, "w": size[0], "h": size[1], "fps": _fps_text(rate or f)}
            raise RuntimeError(tr("No cabe en {size} ni a {side} px y {fps} fps.", size=human_size(self.web_mb * MB),
                                  side=steps[-1][0], fps=_fps_text(steps[-1][1])))
        finally:
            if tmp:
                os.remove(tmp)


def _fps_text(fps):
    return f"{float(fps):.3g}"
