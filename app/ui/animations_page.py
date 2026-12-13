"""Página Animaciones."""
import os
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QFileDialog, QHeaderView, QAbstractItemView
from qfluentwidgets import (CheckBox, FluentIcon as FIF, TableWidget, PushButton, PrimaryPushButton, LineEdit, SwitchButton,
                            ComboBox, BodyLabel, StrongBodyLabel, SimpleCardWidget, FlowLayout,
                            DoubleSpinBox, ColorPickerButton)

from app import core as E
from app.core import animations as AN
from app.i18n import tr
from .common import bar_item, item, table_card, title_row
from .threads import ScanThread


FORMAT_OPTS = [("gif", "GIF"), ("webp", tr("WebP animado")), ("mp4", "MP4 (H.264)"), ("webm", "WebM (VP9)")]
SIDE_OPTS = [(s, f"{s} px" if s else tr("Original (no reducir)")) for s in AN.MAX_SIDES]
FPS_OPTS = [(f, str(f) if f else tr("Original")) for f in AN.MAX_FPS]


def anim_texts(path):
    """Resolución y duración para la tabla."""
    info = AN.probe_animation(path)
    if not info:
        return {"res": "?", "length": ""}
    length = tr("{seconds} s · {frames} fotogramas", seconds=f"{info['duration']:.1f}", frames=info["frames"]) \
        if info["frames"] else f"{info['duration']:.1f} s"
    return {"res": f"{info['w']}x{info['h']}", "length": length}


class AnimationScanThread(ScanThread):
    """Como ScanThread, pero sin los PNG y WebP fijos, que son de la página Imágenes."""

    def run(self):
        try:
            files = AN.collect_animations(self.folder, self.recursive, self.files)
        except OSError as ex:
            self.error.emit(str(ex))
            return
        self.listed.emit([(p, os.path.getsize(p)) for p in files])
        for p in files:
            if self.stop:
                return
            self.probed.emit(p, self.probe(p))


class AnimationThread(QThread):
    started_one = Signal(str)
    status = Signal(str, str)
    done = Signal(str, dict)
    failed = Signal(str, str)

    def __init__(self, paths, options):
        super().__init__()
        self.paths, self.options, self.job, self.stop = paths, options, None, False

    def cancel(self):
        self.stop = True
        if self.job:
            self.job.cancel()

    def run(self):
        for p in self.paths:
            if self.stop:
                return
            self.started_one.emit(p)
            self.job = AN.AnimationJob(p, **self.options, on_status=lambda t, p=p: self.status.emit(p, t))
            try:
                self.done.emit(p, self.job.run())
            except E.Cancelled:
                self.status.emit(p, tr("Detenida"))
                return
            except Exception as ex:
                self.failed.emit(p, str(ex))


class AnimationsPage(QWidget):
    """Convierte GIF, WebP animados, APNG y clips cortos entre GIF, WebP, MP4 y WebM, sin tocar el original."""
    COLS = [tr("Nombre"), tr("Tamaño"), tr("Resolución"), tr("Duración"), tr("Resultado")]

    def __init__(self, win):
        super().__init__()
        self.setObjectName("animations")
        self.win, self.s = win, win.settings
        self.rows, self.scan, self.worker = [], None, None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(36, 28, 36, 24)
        lay.setSpacing(14)
        lay.addLayout(title_row(tr("Animaciones"), win.saved_badges))

        card = SimpleCardWidget()
        h = QHBoxLayout(card)
        h.setContentsMargins(16, 12, 16, 12)
        self.folder = LineEdit()
        self.folder.setAcceptDrops(False)   # lo arrastrado lo trata la ventana (dropEvent)
        self.folder.setPlaceholderText(tr("Carpeta de GIF, stickers o clips, o elige archivos sueltos"))
        self.folder.setText(self.s["anim_folder"])
        self.folder.setClearButtonEnabled(True)
        self.folder.setAccessibleName(tr("Carpeta de animaciones"))
        self.folder.returnPressed.connect(lambda: self.load())
        pick_dir = PushButton(FIF.FOLDER, tr("Carpeta…"))
        pick_dir.clicked.connect(self.pick_folder)
        pick_files = PushButton(FIF.MOVIE, tr("Animaciones…"))
        pick_files.clicked.connect(self.pick_files)
        self.rec = SwitchButton()
        self.rec.setOnText(tr("Subcarpetas"))
        self.rec.setOffText(tr("Subcarpetas"))
        self.rec.setChecked(self.s["anim_recursive"])
        self.rec.checkedChanged.connect(lambda v: (self.win.set_opt("anim_recursive", v), self.load()))
        for w in (self.folder, pick_dir, pick_files, self.rec):
            h.addWidget(w, 1 if w is self.folder else 0)
        lay.addWidget(card)

        opts = SimpleCardWidget()
        fl = FlowLayout(opts)
        fl.setContentsMargins(16, 10, 16, 10)
        fl.setHorizontalSpacing(20)
        self.fmt = self.combo(fl, tr("Convertir a:"), FORMAT_OPTS, "anim_format",
                              tr("Se crea un archivo nuevo junto al original, que no se toca. GIF: el que se ve en "
                                 "todas partes. WebP animado: stickers de WhatsApp y Telegram. MP4: el más ligero, "
                                 "sin transparencia. WebM: ligero y con transparencia."))
        self.fmt.currentIndexChanged.connect(lambda _: self.update_background())

        self.flatten = CheckBox(tr("Quitar transparencia"))
        self.flatten.setChecked(self.s["anim_flatten"])
        self.flatten.setToolTip(tr("Pone la animación sobre un color de fondo. MP4 no admite transparencia: "
                                   "siempre usa este color."))
        self.flatten.toggled.connect(lambda v: (self.win.set_opt("anim_flatten", v), self.update_background()))
        self.background = ColorPickerButton(QColor(self.s["anim_background"]), tr("Color de fondo"), self)
        self.background.setToolTip(tr("Color de fondo"))
        self.background.setAccessibleName(tr("Color de fondo"))
        self.background.colorChanged.connect(lambda c: self.win.set_opt("anim_background", c.name()))
        fl.addWidget(bar_item(self.flatten, self.background))

        self.side = self.combo(fl, tr("Tamaño máximo:"), SIDE_OPTS, "anim_max_side",
                               tr("Lado más largo. Las más grandes se reducen sin deformarse; las más pequeñas no "
                                  "se agrandan."))
        self.fps = self.combo(fl, tr("FPS máximo:"), FPS_OPTS, "anim_max_fps",
                              tr("Menos fotogramas por segundo: archivo más pequeño y movimiento menos fluido. "
                                 "Nunca se suben."))
        self.web = CheckBox(tr("Para web, como máximo"))
        self.web.setChecked(self.s["anim_web"])
        self.web.setToolTip(tr("Si no cabe, baja los fps y el tamaño hasta que quepa. Si ni a 128 px y 10 fps "
                               "cabe, la fila queda con error y no se crea nada."))
        self.web_mb = DoubleSpinBox()
        self.web_mb.setRange(0.05, 500)
        self.web_mb.setDecimals(2)
        self.web_mb.setSuffix(" MB")
        self.web_mb.setValue(self.s["anim_web_mb"])
        self.web_mb.setAccessibleName(tr("Tamaño máximo para web en megabytes"))
        self.web_mb.setEnabled(self.web.isChecked())
        self.web.toggled.connect(lambda v: (self.win.set_opt("anim_web", v), self.web_mb.setEnabled(v)))
        self.web_mb.valueChanged.connect(lambda v: self.win.set_opt("anim_web_mb", v))
        fl.addWidget(bar_item(self.web, self.web_mb))
        lay.addWidget(opts)
        self.update_background()

        self.table = TableWidget()
        self.table.setColumnCount(len(self.COLS))
        self.table.setHorizontalHeaderLabels(self.COLS)
        self.table.verticalHeader().hide()
        self.table.setWordWrap(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.Stretch)
        for c, w in [(1, 100), (2, 110), (3, 170), (4, 280)]:
            self.table.setColumnWidth(c, w)
        self.table.verticalHeader().setDefaultSectionSize(38)
        self.table.itemChanged.connect(self.on_item_changed)
        lay.addWidget(table_card(self.table), 1)

        bottom = SimpleCardWidget()
        b = QHBoxLayout(bottom)
        b.setContentsMargins(18, 12, 18, 12)
        self.summary = StrongBodyLabel(tr("Elige una carpeta o unas animaciones"))
        b.addWidget(self.summary, 1)
        self.stop_btn = PushButton(FIF.CLOSE, tr("Detener"))
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.stop)
        self.start_btn = PrimaryPushButton(FIF.PLAY, tr("Convertir marcadas"))
        self.start_btn.setMinimumWidth(190)
        self.start_btn.setEnabled(False)
        self.start_btn.clicked.connect(self.start)
        b.addWidget(self.stop_btn)
        b.addWidget(self.start_btn)
        lay.addWidget(bottom)
        if self.s["anim_folder"] and os.path.isdir(self.s["anim_folder"]):
            self.load()

    def combo(self, flow, label, options, key, tip):
        """Etiqueta + desplegable que guarda la opción elegida en el ajuste key."""
        box = QWidget()
        bh = QHBoxLayout(box)
        bh.setContentsMargins(0, 0, 0, 0)
        lbl = BodyLabel(label)
        cb = ComboBox()
        cb.addItems([t for _, t in options])
        values = [v for v, _ in options]
        cb.setCurrentIndex(values.index(self.s[key]) if self.s[key] in values else 0)
        cb.setToolTip(tip)
        cb.currentIndexChanged.connect(lambda i: self.win.set_opt(key, options[i][0]))
        lbl.setBuddy(cb)
        bh.addWidget(lbl)
        bh.addWidget(cb)
        flow.addWidget(box)
        return cb

    def update_background(self):
        # solo se ve cuando se usa: desactivado era un recuadro blanco vacío sobre la tarjeta
        self.background.setVisible(self.flatten.isChecked() or FORMAT_OPTS[self.fmt.currentIndex()][0] == "mp4")

    def pick_folder(self):
        d = QFileDialog.getExistingDirectory(self, tr("Carpeta de animaciones"), self.folder.text() or "")
        if d:
            self.folder.setText(os.path.normpath(d))
            self.load()

    def pick_files(self):
        exts = " ".join(f"*{e}" for e in AN.ANIMATION_EXTENSIONS)
        files, _ = QFileDialog.getOpenFileNames(self, tr("Animaciones"), self.folder.text() or "",
                                                tr("Animaciones ({exts})", exts=exts))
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
        self.win.set_opt("anim_folder", folder)
        if self.scan and self.scan.isRunning():
            self.scan.stop = True
            self.scan.wait()
        self.scan = AnimationScanThread(folder, self.rec.isChecked(), files=files, probe=anim_texts)
        self.scan.listed.connect(self.on_listed)
        self.scan.probed.connect(self.on_probed)
        self.scan.error.connect(lambda m: self.win.toast(m, warn=True))
        self.scan.start()

    def on_listed(self, files):
        self.rows = [{"path": p, "size": s, "res": "…", "length": "", "checked": True, "result": "", "row": i}
                     for i, (p, s) in enumerate(files)]
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.rows))
        for r in self.rows:
            for c in range(len(self.COLS)):
                self.table.setItem(r["row"], c, item("", Qt.AlignRight | Qt.AlignVCenter if c == 1 else
                                                     Qt.AlignLeft | Qt.AlignVCenter))
            self.table.item(r["row"], 0).setFlags(self.table.item(r["row"], 0).flags() | Qt.ItemIsUserCheckable)
            self.paint(r)
        self.table.blockSignals(False)
        self.update_summary()

    def on_probed(self, path, info):
        r = next((r for r in self.rows if r["path"] == path), None)
        if r:
            r.update(info)
            self.paint(r)

    def paint(self, r):
        was_blocked = self.table.blockSignals(True)
        name = self.table.item(r["row"], 0)
        name.setText(os.path.basename(r["path"]))
        name.setToolTip(r["path"])
        name.setCheckState(Qt.Checked if r["checked"] else Qt.Unchecked)
        self.table.item(r["row"], 1).setText(E.human_size(r["size"]))
        self.table.item(r["row"], 2).setText(r["res"])
        self.table.item(r["row"], 3).setText(r["length"])
        self.table.item(r["row"], 4).setText(r["result"])
        self.table.item(r["row"], 4).setToolTip(r["result"])
        self.table.blockSignals(was_blocked)

    def on_item_changed(self, it):
        if it.column() == 0:
            self.rows[it.row()]["checked"] = it.checkState() == Qt.Checked
            self.update_summary()

    def update_summary(self):
        marked = [r for r in self.rows if r["checked"]]
        self.summary.setText(tr("{n} de {total} marcadas · {size}", n=len(marked), total=len(self.rows),
                                size=E.human_size(sum(r["size"] for r in marked))))
        self.start_btn.setEnabled(bool(marked) and not (self.worker and self.worker.isRunning()))

    def start(self):
        marked = [r for r in self.rows if r["checked"]]
        if not marked:
            return
        options = {"fmt": FORMAT_OPTS[self.fmt.currentIndex()][0], "max_side": SIDE_OPTS[self.side.currentIndex()][0],
                   "max_fps": FPS_OPTS[self.fps.currentIndex()][0], "flatten": self.flatten.isChecked(),
                   "background": self.background.color.name(),
                   "web_mb": self.web_mb.value() if self.web.isChecked() else None}
        self.worker = AnimationThread([r["path"] for r in marked], options)
        self.worker.started_one.connect(lambda p: self.set_result(p, tr("Convirtiendo…")))
        self.worker.status.connect(self.set_result)
        self.worker.done.connect(self.on_done)
        self.worker.failed.connect(self.on_failed)
        self.worker.finished.connect(self.on_finished)
        self.created = self.errors = 0
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.worker.start()

    def set_result(self, path, text):
        r = next(r for r in self.rows if r["path"] == path)
        r["result"] = text
        self.paint(r)

    def on_failed(self, path, message):
        self.errors += 1
        self.set_result(path, tr("Error: {error}", error=message))

    def on_done(self, path, res):
        self.created += 1
        text = f"{os.path.basename(res['path'])} · {E.human_size(res['nuevo'])}"
        if self.worker.options["web_mb"]:
            text += f" · {res['w']}x{res['h']}, {res['fps']} fps"
        r = next(r for r in self.rows if r["path"] == path)
        r.update(result=text, checked=False)
        self.paint(r)

    def stop(self):
        if self.worker:
            self.worker.cancel()
        self.stop_btn.setEnabled(False)

    def on_finished(self):
        self.stop_btn.setEnabled(False)
        self.win.toast(tr("Animaciones terminadas: {n} creadas", n=self.created)
                       + (tr(", {n} con error", n=self.errors) if self.errors else ""), warn=bool(self.errors))
        self.update_summary()
