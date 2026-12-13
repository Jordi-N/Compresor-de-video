"""Trabajos de ffmpeg sobre vídeos que crean otro archivo: copia web y unión."""
import os
import subprocess
import threading
import time
from app.i18n import tr
from .compress import Cancelled
from .encoders import encoder_args, encoder_name
from .images import web_output
from .media import eval_fps, natural_key, probe, probe_has_audio
from .system import FFMPEG, NO_WINDOW, human_size


# ---------------------------------------------------------------- copia web de un vídeo
WEB_HEIGHTS = [1080, 720, 480, 360, 240]


def web_video_plan(duration, width, height, target_bytes):
    """(alto, kbps de vídeo, kbps de audio) para que el MP4 quepa en target_bytes, o None si no cabe.

    Se reserva un 5 % para el contenedor y se baja de resolución hasta que haya ~0,06 bits por píxel.
    """
    if not duration or duration <= 0:
        return None
    total = target_bytes * 8 * 0.95 / duration / 1000
    audio = 96 if total > 600 else 64 if total > 200 else 32
    video = total - audio
    if video < 60:
        return None
    heights = [x for x in WEB_HEIGHTS if x <= height] or [height]
    h = next((x for x in heights if video * 1000 / (width * x / height * x * 24) >= 0.06), heights[-1])
    return h, int(video), audio


def join_filter(count, width, height, fps, audio_src=None):
    """Cada vídeo se escala sin deformarse, se centra en el lienzo del primero y se pasa al mismo fps y audio.

    audio_src[i] = entrada de la que sale el audio del vídeo i (un silencio si no tiene); None = sin audio.
    """
    audio = audio_src is not None
    video = [f"[{i}:v]scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:"
             f"(oh-ih)/2,setsar=1,fps={fps},format=yuv420p[v{i}]" for i in range(count)]
    sound = [f"[{src}:a]aresample=48000,aformat=channel_layouts=stereo[a{i}]" for i, src in enumerate(audio_src)] \
        if audio else []
    pairs = "".join(f"[v{i}][a{i}]" if audio else f"[v{i}]" for i in range(count))
    return ";".join(video + sound) + f";{pairs}concat=n={count}:v=1:a={int(audio)}" + ("[v][a]" if audio else "[v]")


class FfmpegJob:
    """Un ffmpeg con progreso y cancelable. Subclases: WebVideo y Joiner."""

    def __init__(self, on_progress, on_status):
        self.on_progress, self.on_status = on_progress, on_status
        self.proc, self.cancelled, self.output = None, False, None

    def cancel(self):
        self.cancelled = True
        if self.proc and self.proc.poll() is None:
            self.proc.kill()

    def _ffmpeg(self, args, duration):
        cmd = [FFMPEG, "-hide_banner", "-loglevel", "error", "-nostats", "-progress", "pipe:1", "-y", *args]
        err = []
        self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                     encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
        t = threading.Thread(target=lambda: err.extend(self.proc.stderr.readlines()), daemon=True)
        t.start()
        start = time.time()
        for line in self.proc.stdout:
            k, _, v = line.strip().partition("=")
            if k == "out_time_us" and v.isdigit() and duration:
                pct = max(0.0, min(100.0, int(v) / 1e6 / duration * 100))
                self.on_progress(pct, (time.time() - start) / pct * (100 - pct) if pct > 0.5 else None)
        self.proc.wait()
        t.join(timeout=2)
        if self.cancelled:
            raise Cancelled()
        if self.proc.returncode != 0:
            msg = "".join(err).strip().splitlines()
            raise RuntimeError(tr("ffmpeg falló: {error}", error=msg[-1] if msg else
                                  tr("código {code}", code=self.proc.returncode)))

    def run(self):
        try:
            return self._run()
        except BaseException:
            if self.output and os.path.exists(self.output):
                os.remove(self.output)
            raise


class WebVideo(FfmpegJob):
    """Copia «nombre_web.mp4» (H.264 + AAC, lo que acepta cualquier web) que pesa como mucho target_bytes."""

    def __init__(self, path, target_bytes, on_progress, on_status):
        super().__init__(on_progress, on_status)
        self.path, self.target = path, target_bytes

    def _run(self):
        info = probe(self.path)
        w, h = (int(x) for x in (info["res"] or "0x0").split("x"))
        plan = web_video_plan(info["duration"], w, h, self.target)
        if not plan:
            raise RuntimeError(tr("Este vídeo es demasiado largo para caber en {size}.", size=human_size(self.target)))
        height, vkbps, akbps = plan
        self.output = web_output(self.path, ".mp4")
        for attempt in range(3):         # el bitrate es una media: si se pasa, se repite algo más bajo
            self.on_status(tr("Copia web: {height}p a {kbps} kbps…", height=height, kbps=vkbps))
            self._ffmpeg(["-i", self.path, "-map", "0:v:0", "-map", "0:a:0?", "-vf", f"scale=-2:{height}",
                          "-c:v", "libx264", "-preset", "medium", "-b:v", f"{vkbps}k", "-maxrate", f"{vkbps * 3 // 2}k",
                          "-bufsize", f"{vkbps * 2}k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", f"{akbps}k",
                          "-movflags", "+faststart", "-map_metadata", "-1", self.output], info["duration"])
            size = os.path.getsize(self.output)
            if size <= self.target:
                return {"result": "web", "path": self.output, "original": os.path.getsize(self.path), "nuevo": size}
            vkbps = int(vkbps * self.target / size * 0.93)
        raise RuntimeError(tr("No se consiguió bajar de {size}.", size=human_size(self.target)))


class Joiner(FfmpegJob):
    """Une varios vídeos, por orden de nombre, en un MP4 con la resolución del primero y el fps más alto."""

    def __init__(self, files, output, chain, settings, on_progress, on_status):
        super().__init__(on_progress, on_status)
        self.files, self.out, self.chain, self.s = sorted(files, key=natural_key), output, chain, settings

    def _run(self):
        infos = [probe(f) for f in self.files]
        bad = [os.path.basename(f) for f, i in zip(self.files, infos) if not i["ok"]]
        if bad:
            raise RuntimeError(tr("Sin pista de vídeo: {files}", files=", ".join(bad)))
        has_audio = [probe_has_audio(f) for f in self.files]
        w, h = (int(x) for x in infos[0]["res"].split("x"))
        fps = max(round(eval_fps(i["fps"])) for i in infos) or 30
        kind = next(k for k in self.chain if k != "vaapi")   # VAAPI necesita su propio -vf
        if os.path.lexists(self.out):
            raise RuntimeError(tr("Ya existe {name}; no se sobrescribe.", name=os.path.basename(self.out)))
        self.output = self.out
        args = [x for f in self.files for x in ("-i", f)]
        audio_src, extra = None, len(self.files)
        if any(has_audio):        # los que no tienen audio llevan silencio de su misma duración
            audio_src = []
            for has, info in zip(has_audio, infos):
                if has:
                    audio_src.append(len(audio_src))
                else:
                    args += ["-f", "lavfi", "-t", f"{info['duration'] or 1:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
                    audio_src.append(extra)
                    extra += 1
        audio = audio_src is not None
        args += ["-filter_complex", join_filter(len(self.files), w, h, fps, audio_src), "-map", "[v]"]
        args += ["-map", "[a]", "-c:a", "aac", "-b:a", "192k"] if audio else ["-an"]
        args += [*encoder_args(kind, self.s["codec"], self.s["gpu_cq"], self.s["cpu_crf"]),
                 "-metadata", f"title={os.path.splitext(os.path.basename(self.out))[0]}", "-movflags", "+faststart",
                 self.out]
        self.on_status(tr("Uniendo {n} vídeos ({encoder})", n=len(self.files), encoder=encoder_name(kind, self.s["codec"])))
        self._ffmpeg(args, sum(i["duration"] or 0 for i in infos))
        return {"result": "join", "path": self.out, "original": sum(os.path.getsize(f) for f in self.files),
                "nuevo": os.path.getsize(self.out), "audio": audio}
