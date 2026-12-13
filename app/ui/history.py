"""Página Historial."""
import os
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QFileDialog, QHeaderView, QTableWidgetItem, QAbstractItemView
from qfluentwidgets import (FluentIcon as FIF, TableWidget, PushButton, TitleLabel, BodyLabel, StrongBodyLabel)

from app import core as E
from app.i18n import tr
from .common import ORIGIN_LABEL, ST_DONE, ST_PEND
from .common import item, page, table_card


class HistoryMixin:
    # ------------------------------------------------------------------ historial
    def build_history_page(self):
        self.history_page, lay = page("history")
        lay.addWidget(TitleLabel(tr("Historial")))
        d = BodyLabel(tr("Los vídeos de esta lista no se vuelven a comprimir, aunque escanees de nuevo. "
                         "Quita una para que vuelva a quedar pendiente."))
        d.setWordWrap(True)
        lay.addWidget(d)
        h = QHBoxLayout()
        self.hist_total = StrongBodyLabel("")
        h.addWidget(self.hist_total)
        h.addStretch(1)
        imp = PushButton(FIF.DOWNLOAD, tr("Importar del script antiguo…"))
        imp.clicked.connect(self.import_legacy)
        rm = PushButton(FIF.DELETE, tr("Quitar seleccionadas"))
        rm.clicked.connect(self.remove_history)
        h.addWidget(imp)
        h.addWidget(rm)
        lay.addLayout(h)
        self.hist = TableWidget()
        cols = [tr("Título"), tr("Fecha"), tr("Antes"), tr("Después"), tr("Ahorro"), tr("Encoder / origen")]
        self.hist.setColumnCount(len(cols))
        self.hist.setHorizontalHeaderLabels(cols)
        self.hist.verticalHeader().hide()
        self.hist.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.hist.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.hist.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.hist.setWordWrap(False)
        for c, w in [(1, 150), (2, 95), (3, 95), (4, 80), (5, 190)]:
            self.hist.setColumnWidth(c, w)
        self.hist.verticalHeader().setDefaultSectionSize(38)
        lay.addWidget(table_card(self.hist), 1)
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
            enc = h.get("encoder") or ORIGIN_LABEL.get(h.get("origen", ""), h.get("origen", ""))
            self.hist.setItem(i, 5, item(enc + (" · Dolby Vision" if h.get("dolby") else "")))
        self.hist_total.setText(tr("{n} vídeos · {size} ahorrados en total", n=len(items), size=E.human_size(saved)))

    def remove_history(self):
        keys = {self.hist.item(i.row(), 0).data(Qt.UserRole) for i in self.hist.selectedIndexes()}
        if not keys:
            self.toast(tr("Selecciona primero alguna fila."), warn=True)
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
        f, _ = QFileDialog.getOpenFileName(self, tr("JSON del script antiguo (multimediaUtils.json, comprimir.json…)"),
                                           os.path.join(os.path.expanduser("~"), "Desktop"), "JSON (*.json)")
        if f:
            n = self.history.import_legacy(f)
            self.refresh_history()
            self.toast(tr("{n} vídeos importados al historial.", n=n))
            if not self.running and self.rows:
                self.start_scan()
