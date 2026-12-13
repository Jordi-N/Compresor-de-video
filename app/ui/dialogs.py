"""Diálogos: elegir pistas y pedir un tamaño en MB."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QKeySequence, QShortcut
from PySide6.QtWidgets import QVBoxLayout, QHBoxLayout, QAbstractItemView, QListWidgetItem
from qfluentwidgets import (FluentIcon as FIF, PushButton, BodyLabel, CaptionLabel, StrongBodyLabel, MessageBoxBase,
                            SubtitleLabel, ListWidget, ToolButton, DoubleSpinBox)

from app import core as E
from app.i18n import tr
from .common import track_text


class SizeDialog(MessageBoxBase):
    """Pide un tamaño máximo en MB."""

    def __init__(self, parent, title, text, value):
        super().__init__(parent)
        self.viewLayout.addWidget(SubtitleLabel(title))
        hint = CaptionLabel(text)
        hint.setWordWrap(True)
        self.viewLayout.addWidget(hint)
        row = QHBoxLayout()
        lbl = BodyLabel(tr("Tamaño máximo (MB):"))
        self.spin = DoubleSpinBox()
        self.spin.setRange(0.1, 4000)
        self.spin.setDecimals(1)
        self.spin.setValue(value)
        self.spin.setAccessibleName(tr("Tamaño máximo en megabytes"))
        lbl.setBuddy(self.spin)
        row.addWidget(lbl)
        row.addWidget(self.spin)
        row.addStretch(1)
        self.viewLayout.addLayout(row)
        self.yesButton.setText(tr("Crear copia"))
        self.cancelButton.setText(tr("Cancelar"))
        self.widget.setMinimumWidth(460)

    def value(self):
        return self.spin.value()


class TracksDialog(MessageBoxBase):
    """Elige qué pistas se quedan y en qué orden. El primer audio marcado será el predeterminado."""

    def __init__(self, parent, name, streams, order):
        super().__init__(parent)
        self.streams = streams
        self.viewLayout.addWidget(SubtitleLabel(tr("Pistas de «{name}»", name=name)))
        hint = CaptionLabel(tr("Marca las pistas que se quedan; las desmarcadas se borran del archivo. Ordénalas "
                               "arrastrando o con Alt+↑ / Alt+↓: el primer audio será el predeterminado."))
        hint.setWordWrap(True)
        self.viewLayout.addWidget(hint)
        self.lists = {}
        for t, title in (("a", tr("Audio")), ("s", tr("Subtítulos"))):
            own = [s for s in streams if s["t"] == t]
            if not own:
                continue
            self.viewLayout.addWidget(StrongBodyLabel(title))
            lw = ListWidget()
            lw.setAccessibleName(title)
            lw.setDragDropMode(QAbstractItemView.InternalMove)
            lw.setFixedHeight(min(5, max(2, len(own))) * 40 + 8)
            lw.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            row = QHBoxLayout()
            row.addWidget(lw, 1)
            col = QVBoxLayout()
            for icon, step, tip, keys in ((FIF.UP, -1, tr("Subir"), "Alt+Up"), (FIF.DOWN, 1, tr("Bajar"), "Alt+Down")):
                b = ToolButton(icon)
                b.setToolTip(f"{tip} ({keys.replace('Up', '↑').replace('Down', '↓')})")
                b.setAccessibleName(tr("{action} pista de {kind}", action=tip, kind=title.lower()))
                b.clicked.connect(lambda _=False, w=lw, d=step: self.move(w, d))
                QShortcut(QKeySequence(keys), lw, context=Qt.WidgetShortcut,
                          activated=lambda w=lw, d=step: self.move(w, d))
                col.addWidget(b)
            col.addStretch(1)
            row.addLayout(col)
            self.viewLayout.addLayout(row)
            self.lists[t] = lw
            lw.itemChanged.connect(lambda *_: self.refresh())
            lw.model().rowsMoved.connect(lambda *_: self.refresh())
        quick = QHBoxLayout()
        for text, fn, tip in ((tr("Solo español"), self.only_spanish,
                               tr("Deja marcadas solo las pistas en español (castellano y latino).")),
                              (tr("Castellano primero"), self.castellano_first,
                               tr("Sube el audio en castellano al primer puesto.")),
                              (tr("Restablecer"), self.reset, tr("Todas marcadas y en el orden original."))):
            b = PushButton(text)
            b.setToolTip(tip)
            b.clicked.connect(fn)
            quick.addWidget(b)
        quick.addStretch(1)
        self.viewLayout.addLayout(quick)
        self.warning = CaptionLabel("")
        self.warning.setTextColor(QColor(196, 43, 28), QColor(255, 153, 164))
        self.viewLayout.addWidget(self.warning)
        self.yesButton.setText(tr("Aplicar"))
        self.cancelButton.setText(tr("Cancelar"))
        self.widget.setMinimumWidth(720)
        self.fill(order)

    def fill(self, order):
        for t, lw in self.lists.items():
            lw.blockSignals(True)
            lw.clear()
            own = {s["ff"]: s for s in self.streams if s["t"] == t}
            chosen = [i for i in order.get(t, []) if i in own]
            for ff in chosen + [i for i in own if i not in chosen]:
                it = QListWidgetItem()
                it.setData(Qt.UserRole, ff)
                it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
                it.setCheckState(Qt.Checked if ff in chosen else Qt.Unchecked)
                lw.addItem(it)
            lw.blockSignals(False)
        self.refresh()

    def stream(self, t, ff):
        return next(s for s in self.streams if s["t"] == t and s["ff"] == ff)

    def refresh(self):
        first = None
        for t, lw in self.lists.items():
            lw.blockSignals(True)
            for i in range(lw.count()):
                it = lw.item(i)
                st = self.stream(t, it.data(Qt.UserRole))
                is_first = t == "a" and first is None and it.checkState() == Qt.Checked
                if is_first:
                    first = st
                it.setText(track_text(st, is_first))
                it.setToolTip(tr("Se queda") if it.checkState() == Qt.Checked else tr("Se borrará del archivo"))
            lw.blockSignals(False)
        no_audio = "a" in self.lists and first is None
        self.warning.setText(tr("Deja al menos una pista de audio marcada.") if no_audio else "")
        self.yesButton.setEnabled(not no_audio)

    def move(self, lw, step):
        i = lw.currentRow()
        j = i + step
        if i < 0 or not 0 <= j < lw.count():
            return
        lw.insertItem(j, lw.takeItem(i))
        lw.setCurrentRow(j)
        self.refresh()

    def order(self):
        return {t: [lw.item(i).data(Qt.UserRole) for i in range(lw.count()) if lw.item(i).checkState() == Qt.Checked]
                for t, lw in self.lists.items()} | {t: [] for t in "as" if t not in self.lists}

    def current(self):
        return {t: [lw.item(i).data(Qt.UserRole) for i in range(lw.count())] for t, lw in self.lists.items()}

    def only_spanish(self):
        cur, chosen = self.current(), self.order()
        spanish = {t: [i for i in cur.get(t, []) if self.stream(t, i)["variant"]] for t in self.lists}
        if "a" in spanish and not spanish["a"]:
            self.warning.setText(tr("No hay audio en español: el audio se deja como estaba."))
            spanish["a"] = chosen.get("a", [])
        self.fill(spanish)

    def castellano_first(self):
        order = self.order()
        audios = [s for s in self.streams if s["t"] == "a"]
        best = max(audios, key=lambda s: E.castellano_score(s["lang"], s["name"]), default=None)
        if not best or E.castellano_score(best["lang"], best["name"]) == 0:
            self.warning.setText(tr("No encuentro ningún audio en castellano."))
            return
        rest = [i for i in self.current()["a"] if i != best["ff"]]
        order["a"] = [best["ff"]] + [i for i in rest if i in order["a"]]
        self.fill(order)
        self.lists["a"].setCurrentRow(0)

    def reset(self):
        self.fill({t: [s["ff"] for s in self.streams if s["t"] == t] for t in "as"})
