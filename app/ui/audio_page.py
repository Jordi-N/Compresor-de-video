"""Página Audio."""
import os
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QFileDialog, QHeaderView, QAbstractItemView
from qfluentwidgets import (CheckBox, FluentIcon as FIF, TableWidget, PushButton, PrimaryPushButton, LineEdit, SwitchButton,
                            ComboBox, BodyLabel, StrongBodyLabel, SimpleCardWidget, FlowLayout)

from app import core as E
from app.core import audio as A
from app.i18n import tr
from .common import bar_item, item, table_card, title_row
from .threads import ScanThread


MODES = [("convert", tr("Convertir (crea un archivo nuevo)")), ("compress", tr("Comprimir sin pérdida (reemplaza)"))]
FORMAT_NAMES = {"mp3": "MP3", "m4a": "M4A (AAC)", "opus": "Opus", "flac": tr("FLAC (sin pérdida)")}
QUALITY_NAMES = {
    "mp3": {"v0": "VBR V0 · ~245 kbps", "v2": "VBR V2 · ~190 kbps", "v4": "VBR V4 · ~165 kbps", "320": "CBR 320 kbps"},
    "m4a": {k: f"{k} kbps" for k in A.QUALITIES["m4a"]},
    "opus": {**{k: f"{k} kbps" for k in A.QUALITIES["opus"]}, "32": tr("32 kbps (voz)")},
    "flac": {"8": tr("Compresión máxima"), "5": tr("Compresión normal")},
}


def audio_info(path):
    info = A.probe_audio(path)
    codec = info["codec"].split("_")[0].upper() or "?"
    return {"duration": E.human_time(info["duration"]),
            "format": tr("{codec} · sin pérdida", codec=codec) if A.is_lossless(info["codec"]) else codec}


class AudioThread(QThread):
    started_one = Signal(str)
    progress = Signal(str, float)
    done = Signal(str, dict)
    failed = Signal(str, str)
    cancelled = Signal(str)

    def __init__(self, paths, options):
        super().__init__()
        self.paths, self.options, self.stop, self.job = paths, options, False, None

    def cancel(self):
        self.stop = True
        if self.job:
            self.job.cancel()

    def run(self):
        for p in self.paths:
            if self.stop:
                return
            self.started_one.emit(p)
            self.job = A.AudioJob(p, *self.options, lambda pct, _eta, p=p: self.progress.emit(p, pct), lambda _t: None)
            try:
                self.done.emit(p, self.job.run())
            except E.Cancelled:
                self.cancelled.emit(p)
            except Exception as ex:
                self.failed.emit(p, str(ex))


class AudioPage(QWidget):
    """Convierte audios a otro formato (copia nueva) o comprime los que no tienen pérdida, reemplazándolos."""
    COLS = [tr("Nombre"), tr("Tamaño"), tr("Duración"), tr("Formato"), tr("Resultado")]

    def __init__(self, win):
        super().__init__()
        self.setObjectName("audio")
        self.win, self.s = win, win.settings
        self.rows, self.scan, self.worker = [], None, None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(36, 28, 36, 24)
        lay.setSpacing(14)
        lay.addLayout(title_row(tr("Audio"), win.saved_badges))

        card = SimpleCardWidget()
        h = QHBoxLayout(card)
        h.setContentsMargins(16, 12, 16, 12)
        self.folder = LineEdit()
        self.folder.setAcceptDrops(False)   # lo arrastrado lo trata la ventana (dropEvent)
        self.folder.setPlaceholderText(tr("Carpeta de audios, o elige archivos sueltos"))
        self.folder.setText(self.s["audio_folder"])
        self.folder.setClearButtonEnabled(True)
        self.folder.setAccessibleName(tr("Carpeta de audios"))
        self.folder.returnPressed.connect(lambda: self.load())
        pick_dir = PushButton(FIF.FOLDER, tr("Carpeta…"))
        pick_dir.clicked.connect(self.pick_folder)
        pick_files = PushButton(FIF.MUSIC, tr("Audios…"))
        pick_files.clicked.connect(self.pick_files)
        self.rec = SwitchButton()
        self.rec.setOnText(tr("Subcarpetas"))
        self.rec.setOffText(tr("Subcarpetas"))
        self.rec.setChecked(self.s["audio_recursive"])
        self.rec.checkedChanged.connect(lambda v: (self.win.set_opt("audio_recursive", v), self.load()))
        for w in (self.folder, pick_dir, pick_files, self.rec):
            h.addWidget(w, 1 if w is self.folder else 0)
        lay.addWidget(card)

        opts = SimpleCardWidget()
        fl = FlowLayout(opts)
        fl.setContentsMargins(16, 10, 16, 10)
        fl.setHorizontalSpacing(20)
        self.mode = self.combo(fl, tr("Modo:"), [t for _, t in MODES], [k for k, _ in MODES].index(self.s["audio_mode"]),
                               tr("Convertir deja el original y crea otro archivo al lado (si el nombre existe, "
                                  "añade «(1)»). Comprimir solo toca FLAC, WAV, AIFF y ALAC: los reemplaza tras "
                                  "comprobar el resultado; los que ya tienen pérdida se saltan."))
        self.mode.currentIndexChanged.connect(lambda i: (self.win.set_opt("audio_mode", MODES[i][0]),
                                                         self.update_summary()))
        self.fmt = self.combo(fl, tr("Formato:"), list(FORMAT_NAMES.values()),
                              list(FORMAT_NAMES).index(self.s["audio_format"]),
                              tr("MP3 lo reproduce todo. Opus suele ocupar menos con calidad parecida, pero no guarda "
                                 "carátulas."))
        self.quality = self.combo(fl, tr("Calidad:"), [], 0,
                                  tr("Valores de partida habituales, sin mediciones propias. Más kbps = más calidad y "
                                     "más peso."))
        self.fill_qualities()
        self.fmt.currentIndexChanged.connect(self.on_format)
        self.quality.currentIndexChanged.connect(self.on_quality)
        self.title = self.check(fl, tr("Título = nombre del archivo"), "audio_title_from_name",
                                tr("Escribe como título el nombre del archivo, sin la extensión."))
        self.clean = self.check(fl, tr("Quitar publicidad de etiquetas"), "audio_clean_tags",
                                tr("Quita textos tipo «[www.web.com]» del título, el artista y el álbum."))
        self.shrink = self.check(fl, tr("Reducir carátulas a 1000 px"), "audio_shrink_covers",
                                 tr("Las carátulas más grandes se reducen sin deformarse; ahorran espacio y los "
                                    "reproductores las muestran igual."))
        lay.addWidget(opts)

        self.table = TableWidget()
        self.table.setColumnCount(len(self.COLS))
        self.table.setHorizontalHeaderLabels(self.COLS)
        self.table.verticalHeader().hide()
        self.table.setWordWrap(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.Stretch)
        for c, w in [(1, 90), (2, 90), (3, 170), (4, 300)]:
            self.table.setColumnWidth(c, w)
        self.table.verticalHeader().setDefaultSectionSize(38)
        self.table.itemChanged.connect(self.on_item_changed)
        lay.addWidget(table_card(self.table), 1)

        bottom = SimpleCardWidget()
        b = QHBoxLayout(bottom)
        b.setContentsMargins(18, 12, 18, 12)
        self.summary = StrongBodyLabel(tr("Elige una carpeta o unos audios"))
        b.addWidget(self.summary, 1)
        self.stop_btn = PushButton(FIF.CLOSE, tr("Detener"))
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.stop)
        self.start_btn = PrimaryPushButton(FIF.PLAY, tr("Convertir marcados"))
        self.start_btn.setMinimumWidth(190)
        self.start_btn.clicked.connect(self.start)
        b.addWidget(self.stop_btn)
        b.addWidget(self.start_btn)
        lay.addWidget(bottom)
        self.update_summary()
        if self.s["audio_folder"] and os.path.isdir(self.s["audio_folder"]):
            self.load()

    # ------------------------------------------------------------ barra de acciones
    @staticmethod
    def combo(flow, label, items, index, tip):
        box = QWidget()
        h = QHBoxLayout(box)
        h.setContentsMargins(0, 0, 0, 0)
        lbl = BodyLabel(label)
        cb = ComboBox()
        cb.addItems(items)
        cb.setCurrentIndex(index)
        cb.setToolTip(tip)
        lbl.setBuddy(cb)
        h.addWidget(lbl)
        h.addWidget(cb)
        flow.addWidget(box)
        return cb

    def check(self, flow, text, key, tip):
        cb = CheckBox(text)
        cb.setChecked(self.s[key])
        cb.setToolTip(tip)
        cb.toggled.connect(lambda v: self.win.set_opt(key, v))
        flow.addWidget(bar_item(cb))
        return cb

    def format_key(self):
        return list(FORMAT_NAMES)[self.fmt.currentIndex()]

    def fill_qualities(self):
        fmt = self.format_key()
        keys, best = list(A.QUALITIES[fmt]), E.DEFAULT_SETTINGS[f"audio_quality_{fmt}"]
        saved = self.s[f"audio_quality_{fmt}"]
        self.quality.blockSignals(True)
        self.quality.clear()
        self.quality.addItems([tr("{label} (recomendado)", label=QUALITY_NAMES[fmt][k]) if k == best
                               else QUALITY_NAMES[fmt][k] for k in keys])
        self.quality.setCurrentIndex(keys.index(saved) if saved in keys else keys.index(best))
        self.quality.blockSignals(False)

    def on_format(self, i):
        self.win.set_opt("audio_format", list(FORMAT_NAMES)[i])
        self.fill_qualities()

    def on_quality(self, i):
        fmt = self.format_key()
        self.win.set_opt(f"audio_quality_{fmt}", list(A.QUALITIES[fmt])[i])

    # ------------------------------------------------------------ lista
    def pick_folder(self):
        d = QFileDialog.getExistingDirectory(self, tr("Carpeta de audios"), self.folder.text() or "")
        if d:
            self.folder.setText(os.path.normpath(d))
            self.load()

    def pick_files(self):
        exts = " ".join(f"*{e}" for e in A.AUDIO_EXTENSIONS)
        files, _ = QFileDialog.getOpenFileNames(self, tr("Audios"), self.folder.text() or "",
                                                tr("Audios ({exts})", exts=exts))
        if files:
            self.folder.setText(os.path.normpath(os.path.dirname(files[0])))
            self.load([os.path.normpath(f) for f in files])

    def load(self, files=None):
        if self.worker and self.worker.isRunning():
            return
        folder = self.folder.text().strip().strip('"')
        if not files and not os.path.isdir(folder):
            self.win.toast(tr("Esa carpeta no existe o no está disponible."), warn=True)
            return
        self.win.set_opt("audio_folder", folder)
        if self.scan and self.scan.isRunning():
            self.scan.stop = True
            self.scan.wait()
        self.scan = ScanThread(folder, self.rec.isChecked(), A.AUDIO_EXTENSIONS, files, audio_info)
        self.scan.listed.connect(self.on_listed)
        self.scan.probed.connect(self.on_probed)
        self.scan.error.connect(lambda m: self.win.toast(m, warn=True))
        self.scan.start()

    def on_listed(self, files):
        self.rows = [{"path": p, "size": s, "duration": "…", "format": "…", "checked": True, "result": "", "row": i}
                     for i, (p, s) in enumerate(files)]
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.rows))
        for r in self.rows:
            for c in range(len(self.COLS)):
                self.table.setItem(r["row"], c, item("", Qt.AlignRight | Qt.AlignVCenter if c in (1, 2) else
                                                     Qt.AlignLeft | Qt.AlignVCenter))
            self.table.item(r["row"], 0).setFlags(self.table.item(r["row"], 0).flags() | Qt.ItemIsUserCheckable)
            self.paint(r)
        self.table.blockSignals(False)
        self.update_summary()

    def on_probed(self, path, info):
        r = self.row_of(path)
        if r:
            r.update(info)
            self.paint(r)

    def row_of(self, path):
        return next((r for r in self.rows if r["path"] == path), None)

    def paint(self, r):
        was_blocked = self.table.blockSignals(True)
        name = self.table.item(r["row"], 0)
        name.setText(os.path.basename(r["path"]))
        name.setToolTip(r["path"])
        name.setCheckState(Qt.Checked if r["checked"] else Qt.Unchecked)
        for c, text in [(1, E.human_size(r["size"])), (2, r["duration"]), (3, r["format"]), (4, r["result"])]:
            self.table.item(r["row"], c).setText(text)
        self.table.item(r["row"], 4).setToolTip(r["result"])
        self.table.blockSignals(was_blocked)

    def on_item_changed(self, it):
        if it.column() == 0:
            self.rows[it.row()]["checked"] = it.checkState() == Qt.Checked
            self.update_summary()

    def compressing(self):
        return MODES[self.mode.currentIndex()][0] == "compress"

    def update_summary(self):
        marked = [r for r in self.rows if r["checked"]]
        verb = tr("comprimir") if self.compressing() else tr("convertir")
        self.summary.setText(tr("{n} de {total} marcados para {verb} · {size}", n=len(marked),
                                    total=len(self.rows), verb=verb, size=E.human_size(sum(r["size"] for r in marked))))
        self.start_btn.setText(tr("Comprimir marcados") if self.compressing() else tr("Convertir marcados"))
        self.start_btn.setEnabled(bool(marked) and not (self.worker and self.worker.isRunning()))

    # ------------------------------------------------------------ trabajo
    def start(self):
        marked = [r for r in self.rows if r["checked"]]
        if not marked:
            return
        fmt = self.format_key()
        options = (MODES[self.mode.currentIndex()][0], fmt, list(A.QUALITIES[fmt])[self.quality.currentIndex()],
                   self.title.isChecked(), self.clean.isChecked(), self.shrink.isChecked())
        self.worker = AudioThread([r["path"] for r in marked], options)
        self.worker.started_one.connect(lambda p: self.set_result(p, tr("Procesando…")))
        self.worker.progress.connect(lambda p, pct: self.set_result(p, tr("Procesando… {pct} %", pct=int(pct))))
        self.worker.done.connect(self.on_done)
        self.worker.failed.connect(self.on_failed)
        self.worker.cancelled.connect(lambda p: self.set_result(p, tr("Detenido (original intacto)")))
        self.worker.finished.connect(self.on_finished)
        self.run_mode, self.saved, self.created, self.errors = options[0], 0, 0, 0
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.worker.start()

    def set_result(self, path, text):
        r = self.row_of(path)
        r["result"] = text
        self.paint(r)

    def on_failed(self, path, message):
        self.errors += 1
        self.set_result(path, tr("Error: {error}", error=message))

    def on_done(self, path, res):
        r = self.row_of(path)
        if res["result"] == "lossy":
            text = tr("Ya tiene pérdida (sin cambios)")
        elif res["result"] == "same":
            text = tr("Ya está en ese formato (sin cambios)")
        elif res["result"] == "bigger":
            text = tr("No ahorra espacio (sin cambios)")
        elif self.run_mode == "compress":
            self.saved += res["original"] - res["nuevo"]
            self.win.record_saving("audio", res["original"], res["nuevo"])
            text = f"{E.human_size(res['nuevo'])}  (−{(1 - res['nuevo'] / res['original']) * 100:.0f}%)"
            r.update(path=res["path"], size=res["nuevo"], **audio_info(res["path"]))
        else:
            self.created += 1
            text = tr("Creado {name} · {size}", name=os.path.basename(res["path"]), size=E.human_size(res["nuevo"]))
        if res["result"] == "ok" and res["cover_dropped"]:
            text += " · " + tr("sin carátula (Opus no la guarda)")
        r.update(result=text, checked=False)
        self.paint(r)

    def stop(self):
        if self.worker:
            self.worker.cancel()
        self.stop_btn.setEnabled(False)

    def on_finished(self):
        self.stop_btn.setEnabled(False)
        done = (tr("Audio terminado: {size} ahorrados", size=E.human_size(self.saved)) if self.run_mode == "compress" else
                tr("Audio terminado: {n} archivos creados", n=self.created))
        self.win.toast(done + (tr(", {n} con error", n=self.errors) if self.errors else ""), warn=bool(self.errors))
        self.update_summary()
