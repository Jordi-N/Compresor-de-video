import ctypes
import os
import subprocess
import sys

from PySide6.QtCore import Qt, QThread, Signal, QSize
from PySide6.QtGui import QIcon, QColor, QBrush
from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, QFileDialog, QHeaderView,
                               QTableWidgetItem, QAbstractItemView)
from qfluentwidgets import (FluentWindow, NavigationItemPosition, FluentIcon as FIF, TableWidget, PushButton,
                            PrimaryPushButton, LineEdit, SwitchButton, ComboBox, ProgressBar, InfoBar,
                            InfoBarPosition, TitleLabel, BodyLabel, CaptionLabel, StrongBodyLabel, CardWidget,
                            SpinBox, setTheme, setThemeColor, Theme, MessageBox, RoundMenu, Action, SegmentedWidget,
                            IndeterminateProgressRing, ScrollArea)

import engine as E

COLS = ["Película", "Tamaño", "Duración", "Vídeo", "Estado", "Progreso", "Resultado"]
ST_PEND, ST_QUEUE, ST_RUN, ST_DONE, ST_ERR = "Pendiente", "En cola", "Comprimiendo", "Comprimida", "Error"


_inhibitor = None


def keep_awake(on):
    """Evita que el equipo se suspenda mientras comprime."""
    global _inhibitor
    if os.name == "nt":
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | (0x00000001 if on else 0))
        return
    if on and _inhibitor is None:
        import shutil
        if shutil.which("systemd-inhibit"):
            try:
                _inhibitor = subprocess.Popen(["systemd-inhibit", "--what=idle:sleep", "--who=Compresor de películas",
                                               "--why=Comprimiendo películas", "sleep", "infinity"],
                                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError:
                _inhibitor = None
    elif not on and _inhibitor is not None:
        _inhibitor.terminate()
        _inhibitor = None


def show_in_folder(path):
    path = os.path.normpath(path)
    if os.name == "nt":
        subprocess.Popen(["explorer", "/select,", path])
    elif sys.platform == "darwin":
        subprocess.Popen(["open", "-R", path])
    else:
        subprocess.Popen(["xdg-open", os.path.dirname(path)])


# ======================================================================= hilos
class ScanThread(QThread):
    listed = Signal(list)            # [(path, size)]
    probed = Signal(str, dict)       # path, info
    error = Signal(str)

    def __init__(self, folder, recursive):
        super().__init__()
        self.folder, self.recursive, self.stop = folder, recursive, False

    def run(self):
        try:
            files = E.collect_videos(self.folder, self.recursive)
        except OSError as ex:
            self.error.emit(str(ex))
            return
        self.listed.emit([(p, os.path.getsize(p)) for p in files])
        for p in files:
            if self.stop:
                return
            self.probed.emit(p, E.probe(p))


class EncoderThread(QThread):
    done = Signal(list, str)

    def __init__(self, settings):
        super().__init__()
        self.s = settings

    def run(self):
        chain = E.detect_encoders(self.s["encoder"], self.s["codec"])
        self.done.emit(chain, E.gpu_name())


class CompressThread(QThread):
    progress = Signal(str, float, object)
    status = Signal(str, str)
    finished_ok = Signal(str, dict)
    failed = Signal(str, str)
    cancelled = Signal(str)

    def __init__(self, path, settings, chain, info):
        super().__init__()
        self.key = E.key_of(path)
        self.c = E.Compressor(path, settings, chain, info,
                              lambda p, eta: self.progress.emit(self.key, p, eta),
                              lambda t: self.status.emit(self.key, t))

    def cancel(self):
        self.c.cancel()

    def run(self):
        try:
            self.finished_ok.emit(self.key, self.c.run())
        except E.Cancelled:
            self.cancelled.emit(self.key)
        except Exception as ex:
            self.failed.emit(self.key, str(ex))


# ======================================================================= helpers UI
def page(name):
    w = QWidget()
    w.setObjectName(name)
    lay = QVBoxLayout(w)
    lay.setContentsMargins(36, 28, 36, 24)
    lay.setSpacing(14)
    return w, lay


def setting_row(icon, title, desc, widget):
    card = CardWidget()
    h = QHBoxLayout(card)
    h.setContentsMargins(18, 12, 18, 12)
    from qfluentwidgets import IconWidget
    ic = IconWidget(icon)
    ic.setFixedSize(18, 18)
    h.addWidget(ic)
    h.addSpacing(10)
    v = QVBoxLayout()
    v.setSpacing(2)
    v.addWidget(BodyLabel(title))
    d = CaptionLabel(desc)
    d.setTextColor(QColor(110, 110, 110), QColor(170, 170, 170))
    v.addWidget(d)
    h.addLayout(v, 1)
    h.addWidget(widget)
    return card


def item(text="", align=Qt.AlignLeft | Qt.AlignVCenter):
    it = QTableWidgetItem(text)
    it.setFlags(it.flags() & ~Qt.ItemIsEditable)
    it.setTextAlignment(align)
    return it


# ======================================================================= ventana
class MainWindow(FluentWindow):
    def __init__(self):
        super().__init__()
        saved = E.load_json(E.SETTINGS_FILE, {})
        if saved and saved.get("settings_version", 1) < 2:
            # pruebas VMAF: H.265 10 bits pesa ~33 % menos que el H.264 del script con igual o mejor calidad
            saved["codec"] = "hevc10"
        if saved and saved.get("settings_version", 1) < 3:
            # pruebas VMAF: CQ 26 mantiene VMAF >= 95.6 en todos los clips y pesa ~25-30 % menos que CQ 24
            if saved.get("gpu_cq", 24) == 24:
                saved["gpu_cq"], saved["cpu_crf"] = 26, 22
            saved["settings_version"] = 3
        self.settings = {**E.DEFAULT_SETTINGS, **saved}
        self.history = E.History()
        self.rows = []              # dicts: key, path, size, info, state, checked, msg, result
        self.by_key = {}
        self.scan = None
        self.worker = None
        self.chain = None
        self.chain_for = None
        self.running = False
        self.queue_total = 0
        self.queue_done = 0

        self.first_run_import()
        self.build_movies_page()
        self.build_history_page()
        self.build_settings_page()

        self.addSubInterface(self.movies_page, FIF.MOVIE, "Películas")
        self.addSubInterface(self.history_page, FIF.HISTORY, "Historial")
        self.addSubInterface(self.settings_page, FIF.SETTING, "Ajustes", NavigationItemPosition.BOTTOM)
        self.stackedWidget.currentChanged.connect(lambda _: self.refresh_history())

        self.setWindowTitle("Compresor de películas")
        self.setWindowIcon(QIcon(resource(os.path.join("assets", "icon.ico") if os.name == "nt" else os.path.join("assets", "icon.png"))))
        self.resize(1240, 780)
        self.setMinimumSize(QSize(900, 560))
        scr = QApplication.primaryScreen().availableGeometry()
        self.move((scr.width() - self.width()) // 2, (scr.height() - self.height()) // 2)

        if self.settings["folder"] and os.path.isdir(self.settings["folder"]):
            self.start_scan()

    # ------------------------------------------------------------------ primer uso
    def first_run_import(self):
        if os.path.exists(E.HISTORY_FILE):
            return
        legacy = os.path.join(os.path.expanduser("~"), "Desktop", "multimedia_utils.json")
        if os.path.exists(legacy):
            self.history.import_legacy(legacy)
            data = E.load_json(legacy, {})
            folders = [f.get("folder") for f in data.get("multimedia", []) if f.get("folder")]
            if folders and not self.settings["folder"]:
                self.settings["folder"] = folders[0]
        self.history.save()
        self.save_settings()

    def save_settings(self):
        E.save_json(E.SETTINGS_FILE, self.settings)

    # ------------------------------------------------------------------ página películas
    def build_movies_page(self):
        self.movies_page, lay = page("movies")
        lay.addWidget(TitleLabel("Películas"))

        # carpeta
        card = CardWidget()
        h = QHBoxLayout(card)
        h.setContentsMargins(16, 12, 16, 12)
        self.folder_edit = LineEdit()
        self.folder_edit.setPlaceholderText("Carpeta de películas, p. ej. F:\\Multimedia\\peliculas")
        self.folder_edit.setText(self.settings["folder"])
        self.folder_edit.setClearButtonEnabled(True)
        self.folder_edit.returnPressed.connect(self.start_scan)
        pick = PushButton(FIF.FOLDER, "Elegir…")
        pick.clicked.connect(self.pick_folder)
        self.rec_switch = SwitchButton()
        self.rec_switch.setOnText("Subcarpetas")
        self.rec_switch.setOffText("Subcarpetas")
        self.rec_switch.setChecked(self.settings["recursive"])
        self.rec_switch.checkedChanged.connect(self.on_recursive)
        self.scan_btn = PushButton(FIF.SYNC, "Volver a escanear")
        self.scan_btn.clicked.connect(self.start_scan)
        self.scan_ring = IndeterminateProgressRing()
        self.scan_ring.setFixedSize(22, 22)
        self.scan_ring.setStrokeWidth(3)
        self.scan_ring.hide()
        h.addWidget(self.folder_edit, 1)
        h.addWidget(pick)
        h.addSpacing(8)
        h.addWidget(self.rec_switch)
        h.addSpacing(8)
        h.addWidget(self.scan_ring)
        h.addWidget(self.scan_btn)
        lay.addWidget(card)

        # filtros
        f = QHBoxLayout()
        self.filter = SegmentedWidget()
        for k, t in [("all", "Todas"), ("pend", "Pendientes"), ("done", "Comprimidas"), ("err", "Con error")]:
            self.filter.addItem(k, t, lambda: self.apply_filter())
        self.filter.setCurrentItem("all")
        f.addWidget(self.filter)
        f.addSpacing(12)
        self.order = ComboBox()
        self.order.addItems(["Orden: nombre", "Orden: más grandes primero"])
        self.order.currentIndexChanged.connect(self.resort)
        f.addWidget(self.order)
        f.addStretch(1)
        b1 = PushButton(FIF.CHECKBOX, "Marcar pendientes")
        b1.clicked.connect(lambda: self.check_all(True))
        b2 = PushButton(FIF.CLEAR_SELECTION, "Desmarcar todo")
        b2.clicked.connect(lambda: self.check_all(False))
        f.addWidget(b1)
        f.addWidget(b2)
        lay.addLayout(f)

        # tabla
        self.table = TableWidget()
        self.table.setColumnCount(len(COLS))
        self.table.setHorizontalHeaderLabels(COLS)
        self.table.verticalHeader().hide()
        self.table.setBorderVisible(True)
        self.table.setBorderRadius(8)
        self.table.setWordWrap(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.Stretch)
        for c, w in [(1, 100), (2, 85), (3, 240), (4, 150), (5, 110), (6, 200)]:
            hh.setSectionResizeMode(c, QHeaderView.Fixed)
            self.table.setColumnWidth(c, w)
        self.table.verticalHeader().setDefaultSectionSize(40)
        self.table.itemChanged.connect(self.on_item_changed)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.row_menu)
        lay.addWidget(self.table, 1)

        # barra inferior
        bottom = CardWidget()
        b = QHBoxLayout(bottom)
        b.setContentsMargins(18, 12, 18, 12)
        v = QVBoxLayout()
        v.setSpacing(4)
        self.summary = StrongBodyLabel("Elige una carpeta para empezar")
        self.sub = CaptionLabel("")
        self.total_bar = ProgressBar()
        self.total_bar.setValue(0)
        v.addWidget(self.summary)
        v.addWidget(self.sub)
        v.addWidget(self.total_bar)
        b.addLayout(v, 1)
        b.addSpacing(20)
        self.stop_btn = PushButton(FIF.CLOSE, "Detener")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.stop_queue)
        self.start_btn = PrimaryPushButton(FIF.PLAY, "Comprimir marcadas")
        self.start_btn.setMinimumWidth(190)
        self.start_btn.clicked.connect(self.start_queue)
        b.addWidget(self.stop_btn)
        b.addWidget(self.start_btn)
        lay.addWidget(bottom)

    # ------------------------------------------------------------------ escaneo
    def pick_folder(self):
        d = QFileDialog.getExistingDirectory(self, "Carpeta de películas", self.folder_edit.text() or "")
        if d:
            self.folder_edit.setText(os.path.normpath(d))
            self.start_scan()

    def on_recursive(self, on):
        self.settings["recursive"] = on
        self.save_settings()
        if not self.running:
            self.start_scan()

    def start_scan(self):
        if self.running:
            self.toast("Espera a que termine la compresión para volver a escanear.", warn=True)
            return
        folder = self.folder_edit.text().strip().strip('"')
        if not folder or not os.path.isdir(folder):
            self.toast("Esa carpeta no existe o no está disponible.", warn=True)
            return
        self.settings["folder"] = folder
        self.save_settings()
        if self.scan and self.scan.isRunning():
            self.scan.stop = True
            self.scan.wait()
        self.scan = ScanThread(folder, self.rec_switch.isChecked())
        self.scan.listed.connect(self.on_listed)
        self.scan.probed.connect(self.on_probed)
        self.scan.error.connect(lambda m: self.toast(m, warn=True))
        self.scan.finished.connect(lambda: (self.scan_ring.hide(), self.scan_btn.setEnabled(True), self.update_summary()))
        self.scan_ring.show()
        self.scan_btn.setEnabled(False)
        self.scan.start()

    def on_listed(self, files):
        self.rows = []
        for p, size in files:
            done = self.history.has(p)
            self.rows.append({"key": E.key_of(p), "path": p, "size": size, "info": None,
                              "state": ST_DONE if done else ST_PEND, "checked": not done,
                              "msg": "", "result": self.result_text(self.history.items.get(E.key_of(p)))})
        self.resort()

    def on_probed(self, path, info):
        r = self.by_key.get(E.key_of(path))
        if not r:
            return
        r["info"] = info
        if r["state"] == ST_PEND and info.get("comment") == E.MARKER:
            # ya la comprimió el script antiguo / esta app aunque no esté en el historial
            self.history.add(path, origen="detectada por metadatos", nuevo=r["size"])
            r["state"], r["checked"], r["result"] = ST_DONE, False, "Ya comprimida"
        elif r["state"] == ST_PEND and info.get("dovi") and not r.get("dovi_seen") and not E.dolby_supported():
            # sin dovi_tool/mkvmerge se perderían los datos Dolby Vision: mejor no tocarla
            r["dovi_seen"] = True
            r["checked"] = False
            r["result"] = "Dolby Vision: faltan herramientas"
            self.update_summary()
        self.paint_row(r)

    # ------------------------------------------------------------------ tabla
    def resort(self, *_):
        if self.order.currentIndex() == 1:
            self.rows.sort(key=lambda r: -r["size"])
        else:
            self.rows.sort(key=lambda r: os.path.basename(r["path"]).lower())
        self.by_key = {r["key"]: r for r in self.rows}
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.rows))
        for i, r in enumerate(self.rows):
            r["row"] = i
            for c in range(len(COLS)):
                if c != 5:
                    self.table.setItem(i, c, item("", Qt.AlignRight | Qt.AlignVCenter if c in (1, 2) else Qt.AlignLeft | Qt.AlignVCenter))
            name = self.table.item(i, 0)
            name.setFlags(name.flags() | Qt.ItemIsUserCheckable)
            bar = ProgressBar()
            bar.setValue(0)
            wrap = QWidget()
            wl = QHBoxLayout(wrap)
            wl.setContentsMargins(8, 0, 12, 0)
            wl.addWidget(bar)
            self.table.setCellWidget(i, 5, wrap)
            r["bar"] = bar
        self.table.blockSignals(False)
        for r in self.rows:
            self.paint_row(r)
        self.apply_filter()
        self.update_summary()

    def paint_row(self, r):
        i = r["row"]
        self.table.blockSignals(True)
        info = r["info"] or {}
        name = self.table.item(i, 0)
        name.setText(os.path.splitext(os.path.basename(r["path"]))[0])
        name.setToolTip(r["path"])
        name.setCheckState(Qt.Checked if r["checked"] else Qt.Unchecked)
        self.table.item(i, 1).setText(E.human_size(r["size"]))
        self.table.item(i, 2).setText(E.human_time(info.get("duration")) if info else "…")
        tag = "DOLBY VISION" if info.get("dovi") else "HDR" if info.get("hdr") else ""
        vid = " · ".join(x for x in [info.get("res", ""), (info.get("codec") or "").upper(), tag] if x)
        vcell = self.table.item(i, 3)
        vcell.setText(vid if info else "…")
        if info.get("dovi"):
            from qfluentwidgets import isDarkTheme
            vcell.setForeground(QBrush(QColor(196, 160, 255) if isDarkTheme() else QColor(112, 48, 160)))
            vcell.setToolTip("Dolby Vision: se conserva al comprimir")
        else:
            vcell.setForeground(QBrush())
            vcell.setToolTip("")
        st = self.table.item(i, 4)
        st.setText(r["msg"] if r["state"] == ST_RUN and r["msg"] else r["state"])
        st.setToolTip(r["msg"] if r["state"] == ST_ERR else "")
        from qfluentwidgets import isDarkTheme
        if isDarkTheme():
            colors = {ST_DONE: QColor(108, 203, 95), ST_ERR: QColor(255, 153, 164), ST_RUN: QColor(96, 205, 255)}
        else:
            colors = {ST_DONE: QColor(16, 124, 16), ST_ERR: QColor(196, 43, 28), ST_RUN: QColor(0, 95, 184)}
        st.setForeground(QBrush(colors[r["state"]]) if r["state"] in colors else QBrush())
        self.table.item(i, 6).setText(r["result"])
        if r["state"] == ST_DONE:
            r["bar"].setValue(100)
        elif r["state"] != ST_RUN:
            r["bar"].setValue(0)
        r["bar"].setError(r["state"] == ST_ERR)
        r["bar"].parentWidget().setVisible(r["state"] in (ST_RUN, ST_DONE, ST_ERR))
        self.table.blockSignals(False)

    def apply_filter(self):
        f = self.filter.currentRouteKey() if hasattr(self.filter, "currentRouteKey") else "all"
        for r in self.rows:
            show = (f == "all" or (f == "pend" and r["state"] in (ST_PEND, ST_QUEUE, ST_RUN))
                    or (f == "done" and r["state"] == ST_DONE) or (f == "err" and r["state"] == ST_ERR))
            self.table.setRowHidden(r["row"], not show)

    def on_item_changed(self, it):
        if it.column() != 0:
            return
        r = self.rows[it.row()]
        r["checked"] = it.checkState() == Qt.Checked
        if self.running:
            if r["checked"] and r["state"] in (ST_PEND, ST_ERR):
                r["state"] = ST_QUEUE
                self.queue_total += 1
            elif not r["checked"] and r["state"] == ST_QUEUE:
                r["state"] = ST_PEND
                self.queue_total -= 1
            self.paint_row(r)
        self.update_summary()

    def check_all(self, on):
        for r in self.rows:
            if self.table.isRowHidden(r["row"]):
                continue
            if on and r["state"] == ST_DONE:
                continue
            if r["state"] == ST_RUN:
                continue
            self.table.item(r["row"], 0).setCheckState(Qt.Checked if on else Qt.Unchecked)

    def row_menu(self, pos):
        i = self.table.rowAt(pos.y())
        if i < 0:
            return
        r = self.rows[i]
        m = RoundMenu(parent=self)
        m.addAction(Action(FIF.FOLDER, "Abrir en el Explorador" if os.name == "nt" else "Abrir carpeta",
                           triggered=lambda: show_in_folder(r["path"])))
        if r["state"] != ST_RUN:
            if r["state"] == ST_DONE:
                m.addAction(Action(FIF.SYNC, "Marcar como pendiente (volver a comprimir)",
                                   triggered=lambda: self.set_pending(r)))
            else:
                m.addAction(Action(FIF.ACCEPT, "Marcar como ya comprimida (no tocar)",
                                   triggered=lambda: self.set_done(r)))
            sel = sorted({ix.row() for ix in self.table.selectionModel().selectedRows()})
            targets = [self.rows[k] for k in sel] if i in sel and len(sel) > 1 else [r]
            targets = [t for t in targets if t["state"] != ST_RUN and t["path"].lower().endswith(".mkv")]
            if targets and E.MKVPROPEDIT and not self.running:
                txt = "Arreglar título y audio (sin comprimir)"
                if len(targets) > 1:
                    txt += f" · {len(targets)} películas"
                m.addAction(Action(FIF.EDIT, txt, triggered=lambda: self.fix_tags(targets)))
        m.exec(self.table.viewport().mapToGlobal(pos))

    def fix_tags(self, targets):
        """Quita la publicidad de títulos/pistas y pone el castellano como audio predeterminado (MKV, en el sitio)."""
        ok_n, fails = 0, []
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            for r in targets:
                title = os.path.splitext(os.path.basename(r["path"]))[0].strip()
                plan = E.tag_plan(r["path"], title if self.settings["update_title"] else None,
                                  self.settings.get("clean_names", True), self.settings.get("default_castellano", True))
                ok, msg = E.apply_plan_mkv(r["path"], plan)
                if ok:
                    ok_n += 1
                    if r["info"]:
                        r["info"]["title"] = plan["title"] or r["info"].get("title", "")
                    self.paint_row(r)
                    self.table.item(r["row"], 4).setToolTip(
                        "Título y audio arreglados" + (f": {E.plan_describe(plan)}" if E.plan_describe(plan) else ""))
                else:
                    fails.append(os.path.basename(r["path"]))
                QApplication.processEvents()
        finally:
            QApplication.restoreOverrideCursor()
        if fails:
            self.toast(f"Arregladas {ok_n}; fallaron: {', '.join(fails[:3])}", warn=True)
        else:
            self.toast(f"Título y audio arreglados en {ok_n} película{'s' if ok_n != 1 else ''}")

    def set_pending(self, r):
        self.history.remove(r["key"])
        r.update(state=ST_PEND, result="", msg="")
        self.paint_row(r)
        self.apply_filter()
        self.update_summary()

    def set_done(self, r):
        self.history.add(r["path"], origen="marcada a mano", nuevo=r["size"])
        r.update(state=ST_DONE, checked=False, result="Marcada a mano", msg="")
        self.paint_row(r)
        self.apply_filter()
        self.update_summary()

    @staticmethod
    def result_text(h):
        if not h:
            return ""
        if h.get("resultado") == "sin_ganancia":
            return "Sin ganancia (original)"
        o, n = h.get("original"), h.get("nuevo")
        if o and n:
            return f"{E.human_size(n)}  (−{(1 - n / o) * 100:.0f}%)"
        return h.get("origen", "Ya comprimida").capitalize()

    def update_summary(self):
        if self.running:
            return
        pend = [r for r in self.rows if r["state"] != ST_DONE]
        marked = [r for r in self.rows if r["checked"] and r["state"] != ST_DONE]
        done = len(self.rows) - len(pend)
        self.summary.setText(f"{len(marked)} marcadas para comprimir · {E.human_size(sum(r['size'] for r in marked))}")
        self.sub.setText(f"{len(self.rows)} películas · {done} ya comprimidas · {len(pend)} pendientes")
        self.start_btn.setEnabled(bool(marked))

    # ------------------------------------------------------------------ cola
    def start_queue(self):
        queued = [r for r in self.rows if r["checked"] and r["state"] in (ST_PEND, ST_ERR)]
        if not queued:
            return
        missing = [n for n, p in [("ffmpeg", E.FFMPEG), ("ffprobe", E.FFPROBE)] if not p]
        if missing:
            self.toast(f"No encuentro {', '.join(missing)} en el equipo.", warn=True)
            return
        for r in queued:
            r.update(state=ST_QUEUE, msg="")
            self.paint_row(r)
        self.running = True
        self.queue_total, self.queue_done = len(queued), 0
        self.saved_bytes = 0
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.scan_btn.setEnabled(False)
        self.settings_page.setEnabled(False)
        keep_awake(True)
        want = (self.settings["encoder"], self.settings["codec"])
        if self.chain and self.chain_for == want:
            self.next_job()
        else:
            self.summary.setText("Detectando la tarjeta gráfica…")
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
        r.update(state=ST_RUN, msg="Preparando…")
        r["bar"].setValue(0)
        self.paint_row(r)
        self.table.scrollToItem(self.table.item(r["row"], 0))
        self.current = r
        info = r["info"] if r["info"] and r["info"].get("ok") else E.probe(r["path"])
        self.worker = CompressThread(r["path"], dict(self.settings), self.chain, info)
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
        self.summary.setText(f"Comprimiendo {n} de {self.queue_total}: {name}")
        extra = f" · quedan {E.human_time(eta)} en esta" if eta else ""
        saved = f" · ahorrado en esta sesión: {E.human_size(self.saved_bytes)}" if self.saved_bytes else ""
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
        info = {"original": res["original"], "nuevo": res["nuevo"], "encoder": res["encoder"],
                "resultado": res["result"], "antes": os.path.basename(r["path"]),
                "dolby": bool((r["info"] or {}).get("dovi")), "etiquetas": res.get("tags", "")}
        self.history.add(res["path"], **info)
        if E.key_of(res["path"]) != old_key:      # avi/mp4 -> mkv: recuerda también la ruta antigua
            self.history.add(r["path"], alias=True, **info)
            r["key"] = E.key_of(res["path"])
            self.by_key[r["key"]] = r
        r.update(path=res["path"], size=res["nuevo"], state=ST_DONE, checked=False, msg="",
                 result=self.result_text(info))
        self.saved_bytes += res["original"] - res["nuevo"]
        self.paint_row(r)
        self.queue_done += 1
        self.next_job()

    def on_failed(self, key, msg):
        r = self.by_key[key]
        r.update(state=ST_ERR, msg=msg, checked=False, result="Pasa el ratón por «Error»")
        self.paint_row(r)
        self.queue_done += 1
        self.next_job()

    def on_cancelled(self, key):
        r = self.by_key[key]
        r.update(state=ST_PEND, msg="", result="")
        self.paint_row(r)
        self.finish_queue(stopped=True)

    def stop_queue(self):
        self.stop_btn.setEnabled(False)
        self.summary.setText("Deteniendo… (se borra el archivo a medias, el original no se toca)")
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
        else:
            self.finish_queue(stopped=True)

    def finish_queue(self, stopped=False):
        for r in self.rows:
            if r["state"] == ST_QUEUE:
                r["state"] = ST_PEND
                self.paint_row(r)
        self.running = False
        keep_awake(False)
        self.stop_btn.setEnabled(False)
        self.scan_btn.setEnabled(True)
        self.settings_page.setEnabled(True)
        self.total_bar.setValue(0 if stopped else 100)
        errs = sum(1 for r in self.rows if r["state"] == ST_ERR)
        msg = f"{self.queue_done} comprimidas, {E.human_size(self.saved_bytes)} ahorrados"
        if errs:
            msg += f", {errs} con error"
        self.toast(("Detenido: " if stopped else "Terminado: ") + msg, warn=bool(errs) or stopped)
        self.apply_filter()
        self.update_summary()

    # ------------------------------------------------------------------ historial
    def build_history_page(self):
        self.history_page, lay = page("history")
        lay.addWidget(TitleLabel("Historial"))
        d = BodyLabel("Las películas de esta lista no se vuelven a comprimir, aunque escanees de nuevo. "
                      "Quita una para que vuelva a quedar pendiente.")
        d.setWordWrap(True)
        lay.addWidget(d)
        h = QHBoxLayout()
        self.hist_total = StrongBodyLabel("")
        h.addWidget(self.hist_total)
        h.addStretch(1)
        imp = PushButton(FIF.DOWNLOAD, "Importar del script antiguo…")
        imp.clicked.connect(self.import_legacy)
        rm = PushButton(FIF.DELETE, "Quitar seleccionadas")
        rm.clicked.connect(self.remove_history)
        h.addWidget(imp)
        h.addWidget(rm)
        lay.addLayout(h)
        self.hist = TableWidget()
        cols = ["Película", "Fecha", "Antes", "Después", "Ahorro", "Encoder / origen"]
        self.hist.setColumnCount(len(cols))
        self.hist.setHorizontalHeaderLabels(cols)
        self.hist.verticalHeader().hide()
        self.hist.setBorderVisible(True)
        self.hist.setBorderRadius(8)
        self.hist.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.hist.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.hist.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.hist.setWordWrap(False)
        for c, w in [(1, 150), (2, 95), (3, 95), (4, 80), (5, 190)]:
            self.hist.setColumnWidth(c, w)
        self.hist.verticalHeader().setDefaultSectionSize(38)
        lay.addWidget(self.hist, 1)
        self.refresh_history()

    def refresh_history(self):
        items = sorted(((k, h) for k, h in self.history.items.items() if not h.get("alias")),
                       key=lambda kv: kv[1].get("fecha", ""), reverse=True)
        self.hist.setRowCount(len(items))
        saved = 0
        R = Qt.AlignRight | Qt.AlignVCenter
        for i, (k, h) in enumerate(items):
            o, n = h.get("original"), h.get("nuevo")
            pct = f"−{(1 - n / o) * 100:.0f}%" if o and n and h.get("resultado") == "ok" else ""
            if o and n and h.get("resultado") == "ok":
                saved += o - n
            name = QTableWidgetItem(os.path.basename(h.get("ruta", k)))
            name.setData(Qt.UserRole, k)
            name.setToolTip(h.get("ruta", k))
            self.hist.setItem(i, 0, name)
            self.hist.setItem(i, 1, item(h.get("fecha", "").replace("T", "  ")[:17]))
            self.hist.setItem(i, 2, item(E.human_size(o) if o else "", R))
            self.hist.setItem(i, 3, item(E.human_size(n) if o else "", R))
            self.hist.setItem(i, 4, item(pct, R))
            enc = h.get("encoder") or h.get("origen", "")
            self.hist.setItem(i, 5, item(enc + (" · Dolby Vision" if h.get("dolby") else "")))
        self.hist_total.setText(f"{len(items)} películas · {E.human_size(saved)} ahorrados en total")

    def remove_history(self):
        keys = {self.hist.item(i.row(), 0).data(Qt.UserRole) for i in self.hist.selectedIndexes()}
        if not keys:
            self.toast("Selecciona primero alguna fila.", warn=True)
            return
        for k in keys:
            self.history.remove(k)
            r = self.by_key.get(k)
            if r and r["state"] == ST_DONE:
                r.update(state=ST_PEND, result="")
                self.paint_row(r)
        self.refresh_history()
        self.update_summary()

    def import_legacy(self):
        f, _ = QFileDialog.getOpenFileName(self, "multimedia_utils.json del script",
                                           os.path.join(os.path.expanduser("~"), "Desktop"), "JSON (*.json)")
        if f:
            n = self.history.import_legacy(f)
            self.refresh_history()
            self.toast(f"{n} películas importadas al historial.")
            if not self.running and self.rows:
                self.start_scan()

    # ------------------------------------------------------------------ ajustes
    def build_settings_page(self):
        inner, lay = page("settingsInner")
        lay.addWidget(TitleLabel("Ajustes"))
        s = self.settings

        enc = ComboBox()
        if os.name == "nt":
            enc_opts = [("auto", "Automático (NVIDIA → Intel → CPU)"), ("nvenc", "NVIDIA (NVENC)"),
                        ("qsv", "Intel (Quick Sync)"), ("cpu", "Solo CPU (lento)")]
        else:
            enc_opts = [("auto", "Automático (NVIDIA → VAAPI → Intel → CPU)"), ("nvenc", "NVIDIA (NVENC)"),
                        ("vaapi", "AMD / Intel (VAAPI)"), ("qsv", "Intel (Quick Sync)"), ("cpu", "Solo CPU (lento)")]
        enc.addItems([t for _, t in enc_opts])
        keys = [k for k, _ in enc_opts]
        enc.setCurrentIndex(keys.index(s["encoder"]) if s["encoder"] in keys else 0)
        enc.currentIndexChanged.connect(lambda i: self.set_opt("encoder", enc_opts[i][0]))
        lay.addWidget(setting_row(FIF.SPEED_HIGH, "Encoder", "Con qué se comprime. Si falla, prueba el siguiente.", enc))

        codec = ComboBox()
        codec_opts = [("hevc10", "H.265 10 bits (recomendado)"), ("hevc", "H.265 8 bits"),
                      ("h264", "H.264 (como el script antiguo)")]
        codec.addItems([t for _, t in codec_opts])
        codec.setCurrentIndex([k for k, _ in codec_opts].index(s["codec"]))
        codec.currentIndexChanged.connect(lambda i: self.set_opt("codec", codec_opts[i][0]))
        lay.addWidget(setting_row(FIF.VIDEO, "Formato de vídeo",
                                  "Probado con tus películas: H.265 10 bits pesa un 33 % menos que H.264 con igual calidad y conserva el HDR. "
                                  "Solo teles anteriores a ~2016 podrían no leerlo.", codec))

        cq = SpinBox()
        cq.setRange(16, 36)
        cq.setValue(s["gpu_cq"])
        cq.valueChanged.connect(lambda v: (self.set_opt("gpu_cq", v), self.set_opt("cpu_crf", v - 4)))
        lay.addWidget(setting_row(FIF.BRIGHTNESS, "Calidad",
                                  "Más bajo = más calidad y más peso. 26 (recomendado) es indistinguible del original en las pruebas; 24 da aún más margen.", cq))

        for key, icon, title, desc in [
            ("update_title", FIF.TAG, "Poner el nombre del archivo como título",
             "Así el reproductor muestra el nombre de la peli en vez de «www.…»."),
            ("clean_names", FIF.BROOM, "Quitar publicidad de las pistas",
             "Borra «[www.newpct1.com][toni32]» y similares de los nombres de audio y subtítulos."),
            ("default_castellano", FIF.MICROPHONE, "Audio en castellano por defecto",
             "Marca el castellano como pista predeterminada (no el latino). No se borra ninguna pista."),
            ("keep_extension", FIF.DOCUMENT, "Mantener la extensión original",
             "Si está apagado, AVI/MP4/… se guardan como MKV (como hacía el script)."),
            ("discard_if_bigger", FIF.CANCEL, "Descartar si no pesa menos",
             "Si la versión comprimida ocupa igual o más, se conserva la original."),
        ]:
            sw = SwitchButton()
            sw.setOnText("Sí")
            sw.setOffText("No")
            sw.setChecked(s[key])
            sw.checkedChanged.connect(lambda v, k=key: self.set_opt(k, v))
            lay.addWidget(setting_row(icon, title, desc, sw))

        tools = CaptionLabel(f"ffmpeg: {E.FFMPEG or 'no encontrado'}\n"
                             f"dovi_tool: {E.DOVI_TOOL or 'no encontrado'} · mkvmerge: {E.MKVMERGE or 'no encontrado'} · "
                             f"mkvpropedit: {E.MKVPROPEDIT or 'no encontrado'}\n"
                             f"Historial: {E.HISTORY_FILE}")
        tools.setWordWrap(True)
        tools.setTextColor(QColor(110, 110, 110), QColor(160, 160, 160))
        tools.setTextInteractionFlags(Qt.TextSelectableByMouse)
        lay.addSpacing(8)
        lay.addWidget(tools)
        lay.addStretch(1)

        self.settings_page = ScrollArea()
        self.settings_page.setObjectName("settings")
        self.settings_page.setWidget(inner)
        self.settings_page.setWidgetResizable(True)
        self.settings_page.enableTransparentBackground()

    def set_opt(self, k, v):
        self.settings[k] = v
        self.save_settings()

    # ------------------------------------------------------------------ varios
    def toast(self, text, warn=False):
        (InfoBar.warning if warn else InfoBar.success)(
            title="", content=text, orient=Qt.Horizontal, isClosable=True,
            position=InfoBarPosition.TOP_RIGHT, duration=6000, parent=self)

    def closeEvent(self, e):
        if self.running:
            box = MessageBox("¿Detener la compresión?",
                             "Se está comprimiendo una película. Si cierras, se borra el archivo a medias "
                             "y el original queda intacto.", self)
            box.yesButton.setText("Cerrar")
            box.cancelButton.setText("Seguir comprimiendo")
            if not box.exec():
                e.ignore()
                return
            self.running = False
            if self.worker:
                self.worker.cancel()
                self.worker.wait(10000)
        if self.scan and self.scan.isRunning():
            self.scan.stop = True
            self.scan.wait(3000)
        keep_awake(False)
        super().closeEvent(e)


def resource(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


def system_theme():
    """Modo claro/oscuro del sistema. Windows: registro (Configuración > Personalización > Colores).
    Linux/macOS: lo que diga Qt (GNOME, KDE…)."""
    if os.name == "nt":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
                light, _ = winreg.QueryValueEx(k, "AppsUseLightTheme")
            return Theme.LIGHT if light else Theme.DARK
        except OSError:
            return Theme.LIGHT  # valor por defecto de Windows si no existe la clave
    app = QApplication.instance()
    if app is not None:
        scheme = app.styleHints().colorScheme()
        if scheme == Qt.ColorScheme.Dark:
            return Theme.DARK
        if scheme == Qt.ColorScheme.Light:
            return Theme.LIGHT
    try:
        import darkdetect
        return Theme.DARK if darkdetect.isDark() else Theme.LIGHT
    except Exception:
        return Theme.LIGHT


windows_theme = system_theme  # nombre antiguo


class ThemeFollower:
    """Aplica el tema del sistema al arrancar y lo sigue si cambia con la app abierta."""

    def __init__(self, window):
        from PySide6.QtCore import QTimer
        self.window = window
        self.current = None
        self.apply()
        self.timer = QTimer()
        self.timer.timeout.connect(self.apply)
        self.timer.start(2000)

    def apply(self):
        theme = system_theme()
        if theme == self.current:
            return
        self.current = theme
        setTheme(theme, save=False, lazy=False)
        setThemeColor("#0078D4")  # la ventana vuelve a aplicar Mica sola al cambiar el tema
        for r in getattr(self.window, "rows", []):
            if "row" in r:
                self.window.paint_row(r)  # colores de estado adaptados al tema


if __name__ == "__main__":
    if os.name == "nt":
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("compresor.peliculas")
    app = QApplication(sys.argv)
    app.setApplicationName("Compresor de películas")
    app.setDesktopFileName("compresor-peliculas")
    setTheme(system_theme())
    setThemeColor("#0078D4")
    w = MainWindow()
    follower = ThemeFollower(w)
    w.show()
    sys.exit(app.exec())
