"""Página Imágenes."""
import os
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QFileDialog, QHeaderView, QAbstractItemView
from qfluentwidgets import (CheckBox, FluentIcon as FIF, TableWidget, PushButton, PrimaryPushButton, LineEdit, SwitchButton,
                            ComboBox, BodyLabel, StrongBodyLabel, SimpleCardWidget, FlowLayout,
                            DoubleSpinBox)

from app import core as E
from app.i18n import tr
from .common import bar_item, item, table_card, title_row
from .threads import ImageThread, ScanThread, image_info


RES_OPTS = [("720p", "720p"), ("1080p", "1080p (Full HD)"), ("1440p", tr("1440p (recomendado)")), ("4k", "4K"),
            ("8k", "8K"), ("original", tr("Original (no reducir)"))]


class ImagesPage(QWidget):
    """Comprime fotos (JPEG, PNG, WebP, TIFF) o crea copias pequeñas para subir a una web."""
    COLS = [tr("Nombre"), tr("Tamaño"), tr("Resolución"), tr("Resultado")]

    def __init__(self, win):
        super().__init__()
        self.setObjectName("images")
        self.win, self.s = win, win.settings
        self.rows, self.scan, self.worker = [], None, None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(36, 28, 36, 24)
        lay.setSpacing(14)
        lay.addLayout(title_row(tr("Imágenes"), win.saved_badges))

        card = SimpleCardWidget()
        h = QHBoxLayout(card)
        h.setContentsMargins(16, 12, 16, 12)
        self.folder = LineEdit()
        self.folder.setAcceptDrops(False)   # lo arrastrado lo trata la ventana (dropEvent)
        self.folder.setPlaceholderText(tr("Carpeta de fotos, o elige imágenes sueltas"))
        self.folder.setText(self.s["image_folder"])
        self.folder.setClearButtonEnabled(True)
        self.folder.returnPressed.connect(lambda: self.load())
        pick_dir = PushButton(FIF.FOLDER, tr("Carpeta…"))
        pick_dir.clicked.connect(self.pick_folder)
        pick_files = PushButton(FIF.PHOTO, tr("Imágenes…"))
        pick_files.clicked.connect(self.pick_files)
        self.rec = SwitchButton()
        self.rec.setOnText(tr("Subcarpetas"))
        self.rec.setOffText(tr("Subcarpetas"))
        self.rec.setChecked(self.s["image_recursive"])
        self.rec.checkedChanged.connect(lambda v: (self.win.set_opt("image_recursive", v), self.load()))
        for w in (self.folder, pick_dir, pick_files, self.rec):
            h.addWidget(w, 1 if w is self.folder else 0)
        lay.addWidget(card)

        opts = SimpleCardWidget()
        fl = FlowLayout(opts)
        fl.setContentsMargins(16, 10, 16, 10)
        fl.setHorizontalSpacing(20)
        box = QWidget()
        bh = QHBoxLayout(box)
        bh.setContentsMargins(0, 0, 0, 0)
        lbl = BodyLabel(tr("Resolución máxima:"))
        self.res = ComboBox()
        self.res.addItems([t for _, t in RES_OPTS])
        self.res.setCurrentIndex([k for k, _ in RES_OPTS].index(self.s["image_max_res"]))
        self.res.setToolTip(tr("Las fotos más grandes se reducen sin deformarse; las más pequeñas no se tocan."))
        self.res.currentIndexChanged.connect(lambda i: self.win.set_opt("image_max_res", RES_OPTS[i][0]))
        lbl.setBuddy(self.res)
        bh.addWidget(lbl)
        bh.addWidget(self.res)
        fl.addWidget(box)
        self.web = CheckBox(tr("Para web, como máximo"))
        self.web.setChecked(self.s["image_web"])
        self.web.setToolTip(tr("Para formularios que piden «máximo 2 MB»: crea «nombre_web.jpg» junto a la original, "
                               "sin tocarla y sin datos EXIF (que pueden llevar la ubicación)."))
        self.web_mb = DoubleSpinBox()
        self.web_mb.setRange(0.05, 500)
        self.web_mb.setDecimals(2)
        self.web_mb.setSuffix(" MB")
        self.web_mb.setValue(self.s["image_web_mb"])
        self.web_mb.setAccessibleName(tr("Tamaño máximo para web en megabytes"))
        self.web_mb.setEnabled(self.web.isChecked())
        self.web.toggled.connect(lambda v: (self.win.set_opt("image_web", v), self.web_mb.setEnabled(v),
                                            self.update_summary()))
        self.web_mb.valueChanged.connect(lambda v: self.win.set_opt("image_web_mb", v))
        fl.addWidget(bar_item(self.web, self.web_mb))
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
        for c, w in [(1, 100), (2, 130), (3, 260)]:
            self.table.setColumnWidth(c, w)
        self.table.verticalHeader().setDefaultSectionSize(38)
        self.table.itemChanged.connect(self.on_item_changed)
        lay.addWidget(table_card(self.table), 1)

        bottom = SimpleCardWidget()
        b = QHBoxLayout(bottom)
        b.setContentsMargins(18, 12, 18, 12)
        self.summary = StrongBodyLabel(tr("Elige una carpeta o unas imágenes"))
        b.addWidget(self.summary, 1)
        self.stop_btn = PushButton(FIF.CLOSE, tr("Detener"))
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.stop)
        self.start_btn = PrimaryPushButton(FIF.PLAY, tr("Comprimir marcadas"))
        self.start_btn.setMinimumWidth(190)
        self.start_btn.clicked.connect(self.start)
        b.addWidget(self.stop_btn)
        b.addWidget(self.start_btn)
        lay.addWidget(bottom)
        if self.s["image_folder"] and os.path.isdir(self.s["image_folder"]):
            self.load()

    def pick_folder(self):
        d = QFileDialog.getExistingDirectory(self, tr("Carpeta de imágenes"), self.folder.text() or "")
        if d:
            self.folder.setText(os.path.normpath(d))
            self.load()

    def pick_files(self):
        exts = " ".join(f"*{e}" for e in E.IMAGE_EXTENSIONS)
        files, _ = QFileDialog.getOpenFileNames(self, tr("Imágenes"), self.folder.text() or "",
                                                tr("Imágenes ({exts})", exts=exts))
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
        self.win.set_opt("image_folder", folder)
        if self.scan and self.scan.isRunning():
            self.scan.stop = True
            self.scan.wait()
        self.scan = ScanThread(folder, self.rec.isChecked(), E.IMAGE_EXTENSIONS, files, image_info)
        self.scan.listed.connect(self.on_listed)
        self.scan.probed.connect(self.on_probed)
        self.scan.error.connect(lambda m: self.win.toast(m, warn=True))
        self.scan.start()

    def on_listed(self, files):
        self.rows = [{"path": p, "size": s, "res": "…", "checked": True, "result": "", "row": i}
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
            r["res"] = info["res"]
            self.paint(r)

    def paint(self, r):
        was_blocked = self.table.blockSignals(True)
        name = self.table.item(r["row"], 0)
        name.setText(os.path.basename(r["path"]))
        name.setToolTip(r["path"])
        name.setCheckState(Qt.Checked if r["checked"] else Qt.Unchecked)
        self.table.item(r["row"], 1).setText(E.human_size(r["size"]))
        self.table.item(r["row"], 2).setText(r["res"])
        self.table.item(r["row"], 3).setText(r["result"])
        self.table.blockSignals(was_blocked)

    def on_item_changed(self, it):
        if it.column() == 0:
            self.rows[it.row()]["checked"] = it.checkState() == Qt.Checked
            self.update_summary()

    def update_summary(self):
        marked = [r for r in self.rows if r["checked"]]
        verb = tr("crear copia web") if self.web.isChecked() else tr("comprimir")
        self.summary.setText(tr("{n} de {total} marcadas para {verb} · {size}", n=len(marked), total=len(self.rows),
                                verb=verb, size=E.human_size(sum(r["size"] for r in marked))))
        self.start_btn.setText(tr("Crear copias web") if self.web.isChecked() else tr("Comprimir marcadas"))
        self.start_btn.setEnabled(bool(marked) and not (self.worker and self.worker.isRunning()))

    def start(self):
        marked = [r for r in self.rows if r["checked"]]
        if not marked:
            return
        web = self.web_mb.value() if self.web.isChecked() else None
        self.worker = ImageThread([r["path"] for r in marked], RES_OPTS[self.res.currentIndex()][0], web,
                                  self.s["image_quality"], self.s["image_min_gain"])
        self.worker.started_one.connect(lambda p: self.set_result(p, tr("Comprimiendo…")))
        self.worker.done.connect(self.on_done)
        self.worker.failed.connect(self.on_failed)
        self.worker.finished.connect(self.on_finished)
        self.saved = self.errors = 0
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
        r = next(r for r in self.rows if r["path"] == path)
        pct = f"(−{(1 - res['nuevo'] / res['original']) * 100:.0f}%)"
        if res["result"] == "web":
            text = tr("Copia web: {size} {pct}", size=E.human_size(res["nuevo"]), pct=pct)
        elif res["result"] == "ok":
            text = f"{E.human_size(res['nuevo'])}  {pct}"
            self.saved += res["original"] - res["nuevo"]
            self.win.record_saving("images", res["original"], res["nuevo"])
            r["size"] = res["nuevo"]
            r["res"] = image_info(path)["res"]
        else:
            text = tr("Ya estaba optimizada (sin cambios)")
        r.update(result=text, checked=False)
        self.paint(r)

    def stop(self):
        if self.worker:
            self.worker.stop = True
        self.stop_btn.setEnabled(False)

    def on_finished(self):
        self.stop_btn.setEnabled(False)
        self.win.toast(tr("Imágenes terminadas: {size} ahorrados", size=E.human_size(self.saved))
                       + (tr(", {n} con error", n=self.errors) if self.errors else ""), warn=bool(self.errors))
        self.update_summary()
