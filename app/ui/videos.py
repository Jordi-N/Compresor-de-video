"""Página Vídeos: carpeta, acciones, tabla y menú de cada vídeo."""
import os
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QBrush
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QFileDialog, QHeaderView, QAbstractItemView
from qfluentwidgets import (CheckBox, FluentIcon as FIF, TableWidget, PushButton, PrimaryPushButton, LineEdit, SwitchButton,
                            ComboBox, ProgressBar, BodyLabel, CaptionLabel, StrongBodyLabel, SimpleCardWidget,
                            RoundMenu, Action, SegmentedWidget, IndeterminateProgressRing, FlowLayout,
                            isDarkTheme)

from app import core as E
from app.i18n import tr
from .common import ST_DONE, ST_ERR, ST_PEND, ST_QUEUE, ST_RUN
from .common import COLS, ORIGIN_LABEL, bar_item, item, page, show_in_folder, table_card, title_row
from .dialogs import SizeDialog, TracksDialog
from .threads import ScanThread


class VideosMixin:
    def build_movies_page(self):
        self.movies_page, lay = page("movies")
        lay.addLayout(title_row(tr("Vídeos"), self.saved_badges))

        # carpeta
        card = SimpleCardWidget()
        h = QHBoxLayout(card)
        h.setContentsMargins(16, 12, 16, 12)
        self.folder_edit = LineEdit()
        self.folder_edit.setAcceptDrops(False)   # lo arrastrado lo trata la ventana (dropEvent)
        self.folder_edit.setPlaceholderText(tr("Carpeta de películas o series, p. ej. D:\\Películas"))
        self.folder_edit.setText(self.settings["folder"])
        self.folder_edit.setClearButtonEnabled(True)
        self.folder_edit.returnPressed.connect(self.start_scan)
        pick = PushButton(FIF.FOLDER, tr("Elegir…"))
        pick.clicked.connect(self.pick_folder)
        self.rec_switch = SwitchButton()
        self.rec_switch.setOnText(tr("Subcarpetas"))
        self.rec_switch.setOffText(tr("Subcarpetas"))
        self.rec_switch.setChecked(self.settings["recursive"])
        self.rec_switch.checkedChanged.connect(self.on_recursive)
        self.scan_btn = PushButton(FIF.SYNC, tr("Volver a escanear"))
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
        for k, t in [("all", tr("Todas")), ("pend", tr("Pendientes")), ("done", tr("Comprimidas")), ("err", tr("Con error"))]:
            self.filter.addItem(k, t, lambda: self.apply_filter())
        self.filter.setCurrentItem("all")
        f.addWidget(self.filter)
        f.addSpacing(12)
        self.order = ComboBox()
        self.order.addItems([tr("Orden: nombre"), tr("Orden: más grandes primero")])
        self.order.currentIndexChanged.connect(self.resort)
        f.addWidget(self.order)
        f.addStretch(1)
        b1 = PushButton(FIF.CHECKBOX, tr("Marcar pendientes"))
        b1.clicked.connect(lambda: self.check_all(True))
        b2 = PushButton(FIF.CLEAR_SELECTION, tr("Desmarcar todo"))
        b2.clicked.connect(lambda: self.check_all(False))
        f.addWidget(b1)
        f.addWidget(b2)
        lay.addLayout(f)
        lay.addWidget(self.build_actions())

        # tabla
        self.table = TableWidget()
        self.table.setColumnCount(len(COLS))
        self.table.setHorizontalHeaderLabels(COLS)
        self.table.verticalHeader().hide()
        self.table.setWordWrap(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        hh = self.table.horizontalHeader()
        # Título y Resultado se reparten el ancho que sobra; así el título no se queda en «Seri…» en ventanas estrechas.
        hh.setSectionResizeMode(0, QHeaderView.Stretch)
        hh.setSectionResizeMode(6, QHeaderView.Stretch)
        for c, w in [(1, 100), (2, 85), (3, 230), (4, 140), (5, 110)]:
            hh.setSectionResizeMode(c, QHeaderView.Fixed)
            self.table.setColumnWidth(c, w)
        self.table.verticalHeader().setDefaultSectionSize(40)
        self.table.itemChanged.connect(self.on_item_changed)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.row_menu)
        lay.addWidget(table_card(self.table), 1)

        # barra inferior
        bottom = SimpleCardWidget()
        b = QHBoxLayout(bottom)
        b.setContentsMargins(18, 12, 18, 12)
        v = QVBoxLayout()
        v.setSpacing(4)
        self.summary = StrongBodyLabel(tr("Elige una carpeta para empezar"))
        self.sub = CaptionLabel("")
        self.total_bar = ProgressBar()
        self.total_bar.setValue(0)
        v.addWidget(self.summary)
        v.addWidget(self.sub)
        v.addWidget(self.total_bar)
        b.addLayout(v, 1)
        b.addSpacing(20)
        self.stop_btn = PushButton(FIF.CLOSE, tr("Detener"))
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.stop_queue)
        self.start_btn = PrimaryPushButton(FIF.PLAY, tr("Comprimir marcadas"))
        self.start_btn.setMinimumWidth(190)
        self.start_btn.clicked.connect(lambda: self.start_queue())
        b.addWidget(self.stop_btn)
        b.addWidget(self.start_btn)
        lay.addWidget(bottom)

    AUDIO_KEEP = [("all", tr("Todos")), ("spanish", tr("Solo español")), ("castellano", tr("Solo castellano"))]
    SUBS_KEEP = [("all", tr("Todos")), ("spanish", tr("Solo español")), ("none", tr("Ninguno"))]

    def build_actions(self):
        """Qué se hace a los vídeos marcados. Se recuerda entre sesiones."""
        self.actions_card = SimpleCardWidget()
        fl = FlowLayout(self.actions_card)
        fl.setContentsMargins(16, 10, 16, 10)
        fl.setHorizontalSpacing(20)
        fl.setVerticalSpacing(8)
        s = self.settings
        for key, text, tip, value in [
            ("compress", tr("Comprimir vídeo"), tr("Recomprime a H.265. Apágalo para solo convertir, limpiar o quitar "
                                                 "pistas (rápido, sin tocar la imagen)."), s["compress"]),
            ("to_mkv", tr("Convertir a MKV"), tr("AVI, MP4, MOV… pasan a MKV."), not s["keep_extension"]),
            ("update_title", tr("Título = nombre del archivo"),
             tr("El reproductor muestra el nombre del archivo en vez de «www.…»."), s["update_title"]),
            ("clean_names", tr("Quitar publicidad de pistas"),
             tr("Borra «[www.newpct1.com][toni32]» y similares de los nombres."), s["clean_names"]),
            ("default_castellano", tr("Castellano predeterminado"),
             tr("Marca el audio en castellano (no el latino) como predeterminado."), s["default_castellano"]),
        ]:
            cb = CheckBox(text)
            cb.setToolTip(tip)
            cb.setChecked(value)
            cb.toggled.connect(lambda v, k=key: self.set_action(k, v))
            fl.addWidget(bar_item(cb))
        # Audio y subtítulos en un solo bloque: si no caben, bajan juntos a la línea siguiente.
        tracks = QWidget()
        h = QHBoxLayout(tracks)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(20)
        for key, label, opts, tip in [
            ("audio_keep", tr("Audio:"), self.AUDIO_KEEP, tr("Qué audios se quedan. «Solo castellano» conserva también "
                                                           "los «Español» sin precisar. Nunca se deja un vídeo sin audio.")),
            ("subs_keep", tr("Subtítulos:"), self.SUBS_KEEP, tr("Qué subtítulos se quedan; el resto se borra del archivo.")),
        ]:
            lbl = BodyLabel(label)
            combo = ComboBox()
            combo.addItems([t for _, t in opts])
            combo.setCurrentIndex([k for k, _ in opts].index(s[key]))
            combo.setToolTip(tip)
            combo.setAccessibleName(label.rstrip(":"))
            combo.currentIndexChanged.connect(lambda i, k=key, o=opts: self.set_action(k, o[i][0]))
            lbl.setBuddy(combo)
            pair = QHBoxLayout()
            pair.setSpacing(8)
            pair.addWidget(lbl)
            pair.addWidget(combo)
            h.addLayout(pair)
        fl.addWidget(tracks)
        return self.actions_card

    def set_action(self, key, value):
        if key == "to_mkv":
            key, value = "keep_extension", not value
        self.set_opt(key, value)
        if key == "compress":
            self.update_summary()

    # ------------------------------------------------------------------ escaneo
    def pick_folder(self):
        d = QFileDialog.getExistingDirectory(self, tr("Carpeta de vídeos"), self.folder_edit.text() or "")
        if d:
            self.folder_edit.setText(os.path.normpath(d))
            self.start_scan()

    def on_recursive(self, on):
        self.settings["recursive"] = on
        self.save_settings()
        if not self.running:
            self.start_scan()

    def start_scan(self, files=None):
        """Escanea la carpeta, o lista solo files (archivos arrastrados a la ventana)."""
        if self.running:
            self.toast(tr("Espera a que termine la compresión para volver a escanear."), warn=True)
            return
        folder = self.folder_edit.text().strip().strip('"')
        if not files and (not folder or not os.path.isdir(folder)):
            self.toast(tr("Esa carpeta no existe o no está disponible."), warn=True)
            return
        self.settings["folder"] = folder
        self.save_settings()
        if self.scan and self.scan.isRunning():
            self.scan.stop = True
            self.scan.wait()
        self.scan = ScanThread(folder, self.rec_switch.isChecked(), files=files)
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
            r["state"], r["checked"], r["result"] = ST_DONE, False, tr("Ya comprimida")
        elif r["state"] == ST_PEND and info.get("dovi") and not r.get("dovi_seen") and not E.dolby_supported():
            # sin dovi_tool/mkvmerge se perderían los datos Dolby Vision: mejor no tocarla
            r["dovi_seen"] = True
            r["checked"] = False
            r["result"] = tr("Dolby Vision: faltan herramientas")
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
        was_blocked = self.table.blockSignals(True)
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
            vcell.setForeground(QBrush(QColor(196, 160, 255) if isDarkTheme() else QColor(112, 48, 160)))
            vcell.setToolTip(tr("Dolby Vision: se conserva al comprimir"))
        else:
            vcell.setForeground(QBrush())
            vcell.setToolTip("")
        st = self.table.item(i, 4)
        st.setText(r["msg"] if r["state"] == ST_RUN and r["msg"] else r["state"])
        st.setToolTip(r["msg"] if r["state"] == ST_ERR else "")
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
        self.table.blockSignals(was_blocked)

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
            if on and r["state"] == ST_DONE and self.settings["compress"]:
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
        m.addAction(Action(FIF.FOLDER, tr("Abrir en el Explorador") if os.name == "nt" else tr("Abrir carpeta"),
                           triggered=lambda: show_in_folder(r["path"])))
        if r["state"] != ST_RUN:
            if r["state"] == ST_DONE:
                m.addAction(Action(FIF.SYNC, tr("Marcar como pendiente (volver a comprimir)"),
                                   triggered=lambda: self.set_pending(r)))
            else:
                m.addAction(Action(FIF.ACCEPT, tr("Marcar como ya comprimida (no tocar)"),
                                   triggered=lambda: self.set_done(r)))
            sel = sorted({ix.row() for ix in self.table.selectionModel().selectedRows()})
            targets = [self.rows[k] for k in sel] if i in sel and len(sel) > 1 else [r]
            targets = [t for t in targets if t["state"] != ST_RUN]
            many = " · " + tr("{n} vídeos", n=len(targets)) if len(targets) > 1 else ""
            if not self.running:
                m.addAction(Action(FIF.MUSIC, tr("Elegir pistas…") + many, triggered=lambda: self.choose_tracks(r, targets)))
                if any(t.get("tracks") for t in targets):
                    m.addAction(Action(FIF.CANCEL, tr("Quitar la elección de pistas"),
                                       triggered=lambda: self.set_tracks(targets, None)))
                m.addAction(Action(FIF.EDIT, tr("Aplicar título y pistas sin comprimir") + many,
                                   triggered=lambda: self.start_queue(targets, compress=False)))
                m.addSeparator()
                m.addAction(Action(FIF.GLOBE, tr("Copia para web…") + many, triggered=lambda: self.ask_web(targets)))
                if len(targets) > 1:
                    m.addAction(Action(FIF.ALBUM, tr("Unir {n} vídeos en uno…", n=len(targets)),
                                       triggered=lambda: self.ask_join(targets)))
        m.exec(self.table.viewport().mapToGlobal(pos))

    def choose_tracks(self, r, targets):
        """Diálogo de pistas para un vídeo; se aplica también a los seleccionados con las mismas pistas."""
        streams = E.probe_streams(r["path"])
        if not any(s["t"] in "as" for s in streams):
            self.toast(tr("Este vídeo no tiene pistas de audio ni subtítulos."), warn=True)
            return
        order = r.get("tracks")
        if order is None:
            s = self.settings
            plan = E.build_plan(streams, None, False, s["default_castellano"], s["audio_keep"], s["subs_keep"])
            kept = {t: [st for st, _ in plan["streams"] if st["t"] == t] for t in "as"}
            default = next((st for st, ch in plan["streams"] if st["t"] == "a" and ch.get("default", st["default"])), None)
            if default in kept["a"]:
                kept["a"].remove(default)
                kept["a"].insert(0, default)
            order = {t: [st["ff"] for st in kept[t]] for t in "as"}
        dlg = TracksDialog(self, os.path.splitext(os.path.basename(r["path"]))[0], streams, order)
        if not dlg.exec():
            return
        sig = E.track_signature(streams)
        same = [t for t in targets if t is r or E.track_signature(E.probe_streams(t["path"])) == sig]
        self.set_tracks(same, dlg.order())
        if len(same) < len(targets):
            self.toast(tr("Aplicado a {n} de {total}: el resto tiene otras pistas.", n=len(same), total=len(targets)),
                       warn=True)

    def ask_web(self, targets):
        dlg = SizeDialog(self, tr("Copia para web"),
                         tr("Crea «nombre_web.mp4» (H.264, lo que acepta cualquier web) junto al original, sin tocarlo "
                            "y sin metadatos. Si hace falta, baja la resolución."), self.settings["video_web_mb"])
        if dlg.exec():
            self.set_opt("video_web_mb", dlg.value())
            self.start_queue(targets, web_mb=dlg.value())

    def ask_join(self, targets):
        files = sorted((t["path"] for t in targets), key=E.natural_key)
        folder = os.path.dirname(files[0])
        out, _ = QFileDialog.getSaveFileName(self, tr("Guardar el vídeo unido"), folder + ".mp4", "MP4 (*.mp4)")
        if out:
            self.start_queue(sorted(targets, key=lambda t: E.natural_key(t["path"])), join=os.path.normpath(out))

    def set_tracks(self, targets, order):
        for t in targets:
            t["tracks"] = order
            if t["state"] != ST_RUN:
                t["result"] = tr("Pistas elegidas a mano") if order else self.result_text(self.history.items.get(t["key"]))
                self.paint_row(t)

    def set_pending(self, r):
        self.history.remove(r["key"])
        r.update(state=ST_PEND, result="", msg="")
        self.paint_row(r)
        self.apply_filter()
        self.update_summary()

    def set_done(self, r):
        self.history.add(r["path"], origen="marcada a mano", nuevo=r["size"])
        r.update(state=ST_DONE, checked=False, result=tr("Marcada a mano"), msg="")
        self.paint_row(r)
        self.apply_filter()
        self.update_summary()

    @staticmethod
    def result_text(h):
        if not h:
            return ""
        if h.get("resultado") == "sin_ganancia":
            return tr("Sin ganancia (original)")
        o, n = h.get("original"), h.get("nuevo")
        if o and n:
            return f"{E.human_size(n)}  (−{(1 - n / o) * 100:.0f}%)"
        origin = h.get("origen", tr("Ya comprimida"))
        return ORIGIN_LABEL.get(origin, origin).capitalize()

    def update_summary(self):
        if self.running:
            return
        compress = self.settings["compress"]
        pend = [r for r in self.rows if r["state"] != ST_DONE]
        marked = [r for r in self.rows if r["checked"] and (r["state"] != ST_DONE or not compress)]
        done = len(self.rows) - len(pend)
        verb = tr("comprimir") if compress else tr("procesar sin comprimir")
        self.summary.setText(tr("{n} marcadas para {verb} · {size}", n=len(marked), verb=verb,
                                size=E.human_size(sum(r["size"] for r in marked))))
        self.sub.setText(tr("{n} vídeos · {done} ya comprimidos · {pend} pendientes", n=len(self.rows), done=done,
                            pend=len(pend)))
        self.start_btn.setText(tr("Comprimir marcadas") if compress else tr("Aplicar a marcadas"))
        self.start_btn.setEnabled(bool(marked))
