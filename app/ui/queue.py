"""Cola de trabajos de la página Vídeos."""
import os
from functools import partial

from app import core as E
from app.i18n import tr
from .common import ST_DONE, ST_ERR, ST_PEND, ST_QUEUE, ST_RUN
from .common import keep_awake
from .threads import EncoderThread, JobThread


class QueueMixin:
    # ------------------------------------------------------------------ cola
    def start_queue(self, targets=None, compress=None, web_mb=None, join=None):
        """Encola las marcadas (o targets). Modo de la tanda: comprimir, sin comprimir (compress=False),
        copia web (web_mb) o unir (join = ruta de salida; se hace una sola vez con todos los targets)."""
        compress = self.settings["compress"] if compress is None else compress
        self.run = {"mode": "join" if join else "web" if web_mb else "compress" if compress else "plain",
                    "web_mb": web_mb, "join": join, "files": [r["path"] for r in targets or []]}
        ok_states = (ST_PEND, ST_ERR) if self.run["mode"] == "compress" else (ST_PEND, ST_ERR, ST_DONE)
        pool = targets if targets else [r for r in self.rows if r["checked"]]
        queued = [r for r in pool if r["state"] in ok_states]
        if join:
            queued = queued[:1]          # una sola tarea; se muestra en la fila del primero
        if not queued:
            return
        missing = [n for n, p in [("ffmpeg", E.FFMPEG), ("ffprobe", E.FFPROBE)] if not p]
        if missing:
            self.toast(tr("No encuentro {tools} en el equipo.", tools=", ".join(missing)), warn=True)
            return
        for r in queued:
            r.update(state=ST_QUEUE, msg="", was_done=r["state"] == ST_DONE)
            self.paint_row(r)
        self.running = True
        self.queue_total, self.queue_done = len(queued), 0
        self.saved_bytes = 0
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.scan_btn.setEnabled(False)
        self.settings_page.setEnabled(False)
        self.actions_card.setEnabled(False)
        keep_awake(True)
        want = (self.settings["encoder"], self.settings["codec"])
        if self.run["mode"] in ("plain", "web"):
            self.encoder_label = tr("sin recomprimir") if self.run["mode"] == "plain" else tr("copia web (CPU)")
            self.next_job()
        elif self.chain and self.chain_for == want:
            self.next_job()
        else:
            self.summary.setText(tr("Detectando la tarjeta gráfica…"))
            self.enc_thread = EncoderThread(dict(self.settings))
            self.enc_thread.done.connect(self.on_chain)
            self.enc_thread.start()

    def on_chain(self, chain, gpu):
        self.chain, self.chain_for = chain, (self.settings["encoder"], self.settings["codec"])
        self.encoder_label = gpu if chain[0] == "nvenc" and gpu else {"nvenc": "NVIDIA", "qsv": "Intel QSV", "cpu": "CPU"}[chain[0]]
        if self.running:
            self.next_job()

    def next_job(self):
        if not self.running:
            return
        r = next((r for r in self.rows if r["state"] == ST_QUEUE), None)
        if r is None:
            self.finish_queue()
            return
        r.update(state=ST_RUN, msg=tr("Preparando…"))
        r["bar"].setValue(0)
        self.paint_row(r)
        self.table.scrollToItem(self.table.item(r["row"], 0))
        self.current = r
        mode, path = self.run["mode"], r["path"]
        if mode == "web":
            make = partial(E.WebVideo, path, int(self.run["web_mb"] * E.MB))
        elif mode == "join":
            make = partial(E.Joiner, self.run["files"], self.run["join"], self.chain, dict(self.settings))
        else:
            info = r["info"] if r["info"] and r["info"].get("ok") else E.probe(path)
            settings = dict(self.settings, compress=mode == "compress", tracks=r.get("tracks"))
            make = partial(E.Compressor, path, settings, self.chain, info)
        self.worker = JobThread(r["key"], make)
        self.worker.progress.connect(self.on_progress)
        self.worker.status.connect(self.on_status)
        self.worker.finished_ok.connect(self.on_done)
        self.worker.failed.connect(self.on_failed)
        self.worker.cancelled.connect(self.on_cancelled)
        self.worker.start()
        self.update_running_label(0, None)

    def update_running_label(self, pct, eta):
        n = self.queue_done + 1
        name = os.path.splitext(os.path.basename(self.current["path"]))[0]
        verb = {"compress": tr("Comprimiendo"), "plain": tr("Procesando"), "web": tr("Creando copia web"), "join": tr("Uniendo")}
        if self.run["mode"] == "join":
            self.summary.setText(tr("Uniendo {n} vídeos en {name}", n=len(self.run["files"]),
                                    name=os.path.basename(self.run["join"])))
        else:
            self.summary.setText(tr("{verb} {n} de {total}: {name}", verb=verb[self.run["mode"]], n=n,
                                    total=self.queue_total, name=name))
        extra = " · " + tr("quedan {time} en esta", time=E.human_time(eta)) if eta else ""
        saved = (" · " + tr("ahorrado en esta sesión: {size}", size=E.human_size(self.saved_bytes))
                 if self.saved_bytes else "")
        self.sub.setText(f"{pct:.0f}%{extra} · {getattr(self, 'encoder_label', '')}{saved}")
        total = (self.queue_done + pct / 100) / max(1, self.queue_total) * 100
        self.total_bar.setValue(int(total))

    def on_progress(self, key, pct, eta):
        r = self.by_key.get(key)
        if not r:
            return
        r["bar"].setValue(int(pct))
        r["msg"] = f"{pct:.0f}%" + (f" · {E.human_time(eta)}" if eta else "")
        self.table.item(r["row"], 4).setText(r["msg"])
        self.update_running_label(pct, eta)

    def on_status(self, key, text):
        r = self.by_key.get(key)
        if r:
            r["msg"] = text
            self.paint_row(r)

    def on_done(self, key, res):
        r = self.by_key[key]
        old_key = r["key"]
        moved = E.key_of(res["path"]) != old_key          # avi/mp4 -> mkv
        if res["result"] in ("web", "join"):              # crean otro archivo: la fila no cambia
            r.update(state=ST_DONE if r.get("was_done") else ST_PEND, msg="",
                     result=tr("Copia web: {size}", size=E.human_size(res["nuevo"])) if res["result"] == "web" else
                     tr("Unido: {size}", size=E.human_size(res["nuevo"])))
            r["created"] = res["path"]
            self.paint_row(r)
            self.queue_done += 1
            self.next_job()
            return
        if res["result"] in ("ok", "sin_ganancia"):
            info = {"original": res["original"], "nuevo": res["nuevo"], "encoder": res["encoder"],
                    "resultado": res["result"], "antes": os.path.basename(r["path"]),
                    "dolby": bool((r["info"] or {}).get("dovi")), "etiquetas": res.get("tags", "")}
            state, result = ST_DONE, self.result_text(info)
        else:   # sin comprimir: no cuenta como comprimida, pero si ya lo estaba sigue en el historial
            info = self.history.items.get(old_key) if r.get("was_done") else None
            state = ST_DONE if info else ST_PEND
            result = tr("Sin comprimir: {detail}",
                        detail=res["tags"] or (tr("convertida a MKV") if moved else tr("nada que cambiar")))
        if info:
            self.history.add(res["path"], **{k: v for k, v in info.items() if k not in ("ruta", "alias")})
            if moved:      # recuerda también la ruta antigua
                self.history.add(r["path"], alias=True, **{k: v for k, v in info.items() if k != "ruta"})
        if moved:
            r["key"] = E.key_of(res["path"])
            self.by_key[r["key"]] = r
        r.update(path=res["path"], size=res["nuevo"], state=state, checked=False, msg="", result=result,
                 tracks=None, info=E.probe(res["path"]))     # los índices de pista ya no valen
        if res["result"] in ("ok", "sin_ganancia"):
            self.saved_bytes += res["original"] - res["nuevo"]
        if res["result"] == "ok":
            self.record_saving("videos", res["original"], res["nuevo"])
        self.paint_row(r)
        self.queue_done += 1
        self.next_job()

    def on_failed(self, key, msg):
        r = self.by_key[key]
        r.update(state=ST_ERR, msg=msg, checked=False, result=tr("Pasa el ratón por «Error»"))
        self.paint_row(r)
        self.queue_done += 1
        self.next_job()

    def on_cancelled(self, key):
        r = self.by_key[key]
        r.update(state=ST_DONE if r.get("was_done") else ST_PEND, msg="",
                 result=self.result_text(self.history.items.get(r["key"])))
        self.paint_row(r)
        self.finish_queue(stopped=True)

    def stop_queue(self):
        self.stop_btn.setEnabled(False)
        self.summary.setText(tr("Deteniendo… (se borra el archivo a medias, el original no se toca)"))
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
        else:
            self.finish_queue(stopped=True)

    def finish_queue(self, stopped=False):
        for r in self.rows:
            if r["state"] == ST_QUEUE:
                r["state"] = ST_DONE if r.get("was_done") else ST_PEND
                self.paint_row(r)
        self.running = False
        keep_awake(False)
        self.stop_btn.setEnabled(False)
        self.scan_btn.setEnabled(True)
        self.settings_page.setEnabled(True)
        self.actions_card.setEnabled(True)
        self.total_bar.setValue(0 if stopped else 100)
        errs = sum(1 for r in self.rows if r["state"] == ST_ERR)
        mode = self.run["mode"]
        done = self.queue_done
        msg = {"compress": tr("{n} comprimidas, {size} ahorrados", n=done, size=E.human_size(self.saved_bytes)),
               "plain": tr("{n} procesadas sin comprimir", n=done),
               "web": tr("{n} copias web creadas junto al original", n=done),
               "join": tr("vídeo unido en {path}", path=self.run["join"])}[mode]
        if errs:
            msg += tr(", {n} con error", n=errs)
        self.toast(tr("Detenido: {msg}", msg=msg) if stopped else tr("Terminado: {msg}", msg=msg),
                   warn=bool(errs) or stopped)
        self.apply_filter()
        self.update_summary()
        if mode == "join" and not stopped and not errs:
            self.start_scan()        # para que aparezca el vídeo unido
