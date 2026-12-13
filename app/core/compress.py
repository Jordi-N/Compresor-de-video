"""Compresión de un vídeo: recodificar o solo rehacer pistas, Dolby Vision y reemplazo seguro del original."""
import os
import re
import subprocess
import threading
import time
from app.i18n import tr
from .encoders import encoder_args, encoder_name
from .media import CONVERTIBLE, MARKER, probe
from .system import DOVI_TOOL, EXIFTOOL, FFMPEG, MKVMERGE, MKVPROPEDIT, NO_WINDOW, dolby_supported, no_link, run
from .tracks import apply_plan_mkv, clean_name, plan_describe, plan_ffmpeg_args, probe_streams, tag_plan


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
            raise RuntimeError("Dolby Vision: " + (tail[-1] if tail else tr("ha fallado un paso")))

    def _rpu_frames(self, rpu):
        ok, out = run([DOVI_TOOL, "info", "-i", rpu, "--summary"], capture=True)
        m = re.search(r"Frames:\s*(\d+)", out or "")
        return int(m.group(1)) if m else -1

    def _apply_dolby(self, base):
        """Vuelve a meter los datos Dolby Vision del original en el vídeo comprimido y empaqueta con mkvmerge."""
        rpu, enc, inj = base + "_dv_rpu.bin", base + "_dv_video.hevc", base + "_dv_video_rpu.hevc"
        out, check = base + "_optimized_dv.mkv", base + "_dv_check.bin"
        self.temps += [no_link(p) for p in (rpu, enc, inj, out, check)]
        annexb = ["-map", "0:v:0", "-c", "copy", "-bsf:v", "hevc_mp4toannexb", "-f", "hevc"]
        self.on_status(tr("Dolby Vision: leyendo datos del original…"))
        self._step([[FFMPEG, "-hide_banner", "-loglevel", "error", "-i", self.path, *annexb, "-"],
                    [DOVI_TOOL, "extract-rpu", "-", "-o", rpu]])
        self.on_status(tr("Dolby Vision: preparando vídeo…"))
        self._step([[FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", self.output, *annexb, enc]])
        self.on_status(tr("Dolby Vision: insertando datos…"))
        self._step([[DOVI_TOOL, "inject-rpu", "-i", enc, "--rpu-in", rpu, "-o", inj]])
        os.remove(enc)
        self.on_status(tr("Dolby Vision: empaquetando…"))
        fps = self.info.get("fps") or "24000/1001"
        lang = self.info.get("lang") or "und"
        self._step([[MKVMERGE, "-q", "-o", out, "--language", f"0:{lang}", "--default-duration", f"0:{fps}p",
                     inj, "--no-video", self.output]])
        os.remove(inj)
        self.on_status(tr("Dolby Vision: comprobando…"))
        self._step([[FFMPEG, "-hide_banner", "-loglevel", "error", "-i", out, *annexb, "-"],
                    [DOVI_TOOL, "extract-rpu", "-", "-o", check]])
        a, b = self._rpu_frames(rpu), self._rpu_frames(check)
        if a <= 0 or a != b:
            raise RuntimeError(tr("Dolby Vision: los datos no cuadran ({b} de {a} fotogramas). Se mantiene el original.",
                                  a=a, b=b))
        os.remove(self.output)
        self.output = out

    def _preflight(self, kind):
        ok, _ = run([FFMPEG, "-hide_banner", "-loglevel", "error", "-nostats", "-t", "1", "-i", self.path,
                     "-map", "0:v:0", "-frames:v", "1", "-an", "-sn",
                     *encoder_args(kind, self.s["codec"], self.s["gpu_cq"], self.s["cpu_crf"]), "-f", "null", "-"])
        return ok

    def _plan(self, base):
        s = self.s
        title = os.path.basename(base).strip() if s["update_title"] else None
        plan = tag_plan(self.path, title, s.get("clean_names", True), s.get("default_castellano", True),
                        s.get("audio_keep", "all"), s.get("subs_keep", "all"), s.get("tracks"))
        if not s["update_title"] and s.get("clean_names", True):
            t0 = self.info.get("title") or ""
            if clean_name(t0) != t0:
                plan["title"] = clean_name(t0)
        return plan

    def _check_streams(self, plan):
        got = {"v": 0, "a": 0, "s": 0}
        for st in probe_streams(self.output):
            got[st["t"]] += 1
        if got != plan["count"]:
            raise RuntimeError(tr("El vídeo generado no tiene las pistas esperadas ({a} audios y {s} subtítulos en vez "
                                  "de {want_a} y {want_s}). Se mantiene el original.", a=got["a"], s=got["s"],
                                  want_a=plan["count"]["a"], want_s=plan["count"]["s"]))

    def run(self):
        """Devuelve dict con resultado. Lanza Cancelled si se detiene."""
        base, ext = os.path.splitext(self.path)
        ext = ext.lower()
        compress = self.s.get("compress", True)
        dolby = self.dolby and compress   # copiando el vídeo, el Dolby Vision viaja tal cual
        out_ext = ext if self.s["keep_extension"] or ext not in CONVERTIBLE else ".mkv"
        if dolby:
            out_ext = ".mkv"
            if not dolby_supported():
                raise RuntimeError(tr("Faltan dovi_tool/mkvmerge en la carpeta 'herramientas' para conservar el Dolby Vision."))
        final_path = base + out_ext
        if final_path != self.path and os.path.lexists(final_path):
            raise RuntimeError(tr("Ya existe {name}; no se sobrescribe.", name=os.path.basename(final_path)))
        self.output = no_link(f"{base}_optimized{out_ext}")
        original_size = os.path.getsize(self.path)

        try:
            plan = self._plan(base)
            if not compress and ext == out_ext == ".mkv" and not plan["layout"] and MKVPROPEDIT:
                # solo título, nombres y predeterminada: mkvpropedit lo cambia en el sitio al instante
                self.on_status(tr("Arreglando título y pistas…"))
                self.output = None
                ok, msg = apply_plan_mkv(self.path, plan)
                if not ok:
                    raise RuntimeError(tr("mkvpropedit falló: {error}", error=msg))
                return {"result": "etiquetas", "path": self.path, "original": original_size,
                        "nuevo": os.path.getsize(self.path), "encoder": "", "tags": plan_describe(plan)}

            if compress:
                self.on_status(tr("Probando encoder…"))
                kind = next((k for k in self.chain if self._preflight(k)), None)
                if self.cancelled:
                    raise Cancelled()
                if kind is None:
                    raise RuntimeError(tr("Ningún encoder ha podido leer este vídeo."))
                label = encoder_name(kind, self.s["codec"])
                video = [*encoder_args(kind, self.s["codec"], self.s["gpu_cq"], self.s["cpu_crf"]),
                         "-metadata", f"comment={MARKER}"]
            else:
                label, video = "", ["-c:v", "copy"]
            cmd = [FFMPEG, "-hide_banner", "-loglevel", "error", "-nostats", "-progress", "pipe:1", "-y",
                   "-i", self.path, *plan_ffmpeg_args(plan), "-map_metadata", "0", "-map_chapters", "0",
                   "-c:a", "copy", "-c:s", "copy", "-c:t", "copy", *video]
            if plan["title"]:
                cmd += ["-metadata", f"title={plan['title']}"]
            if out_ext in (".mp4", ".mov", ".m4v"):
                cmd += ["-c:s", "mov_text"]
            cmd.append(self.output)

            self.on_status(tr("Comprimiendo ({encoder})", encoder=label) if compress else
                           tr("Convirtiendo a MKV…") if out_ext != ext else tr("Rehaciendo pistas…"))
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
                raise RuntimeError(tr("ffmpeg falló: {error}", error=msg[-1] if msg else
                                         tr("código {code}", code=self.proc.returncode)))

            if dolby:
                self._apply_dolby(base)
            self.on_status(tr("Verificando…"))
            self.on_progress(100, 0)
            if not probe(self.output)["ok"]:
                raise RuntimeError(tr("El vídeo generado parece corrupto. Se mantiene el original."))
            self._check_streams(plan)

            new_size = os.path.getsize(self.output)
            if compress and self.s["discard_if_bigger"] and new_size >= original_size:
                # no compensa recomprimir, pero sí se aplican título, pistas y MKV copiando el vídeo
                self._cleanup()
                self.s["compress"], self.temps = False, []
                res = self.run()
                res.update(result="sin_ganancia", encoder=label)
                return res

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
            return {"result": "ok" if compress else "remux", "path": final_path, "original": original_size,
                    "nuevo": new_size, "encoder": label, "tags": plan_describe(plan)}
        except BaseException:
            self._cleanup()
            raise
