"""Hilos de trabajo: escaneo, detección de encoders y trabajos del motor."""
import os
from PySide6.QtCore import QThread, Signal

from app import core as E


# ======================================================================= hilos
class ScanThread(QThread):
    listed = Signal(list)            # [(path, size)]
    probed = Signal(str, dict)       # path, info
    error = Signal(str)

    def __init__(self, folder, recursive, exts=None, files=None, probe=E.probe):
        super().__init__()
        self.folder, self.recursive, self.exts, self.files, self.probe = folder, recursive, exts, files, probe
        self.stop = False

    def run(self):
        try:
            files = self.files or E.collect_media(self.folder, self.recursive, self.exts)
        except OSError as ex:
            self.error.emit(str(ex))
            return
        self.listed.emit([(p, os.path.getsize(p)) for p in files])
        for p in files:
            if self.stop:
                return
            self.probed.emit(p, self.probe(p))


class EncoderThread(QThread):
    done = Signal(list, str)

    def __init__(self, settings):
        super().__init__()
        self.s = settings

    def run(self):
        chain = E.detect_encoders(self.s["encoder"], self.s["codec"])
        self.done.emit(chain, E.gpu_name())


class JobThread(QThread):
    """Ejecuta un trabajo del motor (Compressor, WebVideo, Joiner) creado con make_job(on_progress, on_status)."""
    progress = Signal(str, float, object)
    status = Signal(str, str)
    finished_ok = Signal(str, dict)
    failed = Signal(str, str)
    cancelled = Signal(str)

    def __init__(self, key, make_job):
        super().__init__()
        self.key = key
        self.c = make_job(lambda p, eta: self.progress.emit(self.key, p, eta), lambda t: self.status.emit(self.key, t))

    def cancel(self):
        self.c.cancel()

    def run(self):
        try:
            self.finished_ok.emit(self.key, self.c.run())
        except E.Cancelled:
            self.cancelled.emit(self.key)
        except Exception as ex:
            self.failed.emit(self.key, str(ex))



def image_info(path):
    try:
        from PIL import Image
        with Image.open(path) as img:
            return {"res": f"{img.width}x{img.height}"}
    except Exception:
        return {"res": "?"}


class ImageThread(QThread):
    started_one = Signal(str)
    done = Signal(str, dict)
    failed = Signal(str, str)

    def __init__(self, paths, max_res, web_mb, quality, min_gain):
        super().__init__()
        self.paths, self.max_res, self.web_mb, self.stop = paths, max_res, web_mb, False
        self.quality, self.min_gain = quality, min_gain

    def run(self):
        for p in self.paths:
            if self.stop:
                return
            self.started_one.emit(p)
            try:
                self.done.emit(p, E.compress_image(p, self.max_res, self.web_mb, self.quality, self.min_gain))
            except Exception as ex:
                self.failed.emit(p, str(ex))
