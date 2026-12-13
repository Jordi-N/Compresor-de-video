"""Piezas de interfaz compartidas: tarjetas, celdas, tema y funciones del sistema."""
import os
import subprocess
import sys
import ctypes
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QTableWidgetItem
from qfluentwidgets import (BodyLabel, CaptionLabel, StrongBodyLabel, SimpleCardWidget, setTheme, setThemeColor, Theme,
                            IconWidget, TitleLabel, FluentIcon as FIF)

from app import core as E
from app.i18n import tr


COLS = [tr("Título"), tr("Tamaño"), tr("Duración"), tr("Vídeo"), tr("Estado"), tr("Progreso"), tr("Resultado")]
ST_PEND, ST_QUEUE, ST_RUN, ST_DONE, ST_ERR = (tr("Pendiente"), tr("En cola"), tr("Comprimiendo"), tr("Comprimida"),
                                              tr("Error"))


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
                _inhibitor = subprocess.Popen(["systemd-inhibit", "--what=idle:sleep", "--who=Gestor multimedia",
                                               "--why=" + tr("Comprimiendo vídeos"), "sleep", "infinity"],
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



# ======================================================================= helpers UI
def page(name):
    w = QWidget()
    w.setObjectName(name)
    lay = QVBoxLayout(w)
    lay.setContentsMargins(36, 28, 36, 24)
    lay.setSpacing(14)
    return w, lay


class SavingsBadge(QWidget):
    """Espacio ahorrado en total, a la derecha del título de la página. La ventana pone el texto."""

    def __init__(self):
        super().__init__()
        h = QHBoxLayout(self)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(8)
        icon = IconWidget(FIF.SAVE)
        icon.setFixedSize(16, 16)
        self.label = StrongBodyLabel()
        h.addWidget(icon)
        h.addWidget(self.label)


def title_row(text, badges):
    """Título de página con el ahorro total a su altura, a la derecha. Añade la etiqueta a badges."""
    h = QHBoxLayout()
    h.addWidget(TitleLabel(text))
    h.addStretch(1)
    badge = SavingsBadge()
    badges.append(badge)
    h.addWidget(badge, 0, Qt.AlignVCenter)
    return h


def bar_item(*widgets):
    """Grupo de la barra de acciones con la altura de un ComboBox (32 px). FlowLayout alinea arriba;
    así las casillas quedan centradas con los desplegables de su fila."""
    w = QWidget()
    w.setMinimumHeight(32)
    h = QHBoxLayout(w)
    h.setContentsMargins(0, 0, 0, 0)
    for x in widgets:
        h.addWidget(x)
    return w


def table_card(table):
    """Pone la tabla en una tarjeta, como las listas de Windows 11, para que no se vea el Mica a través."""
    table.setBorderVisible(False)
    card = SimpleCardWidget()
    card.setBorderRadius(8)
    lay = QVBoxLayout(card)
    lay.setContentsMargins(1, 1, 1, 1)
    lay.addWidget(table)
    return card


def setting_row(icon, title, desc, widget):
    card = SimpleCardWidget()
    h = QHBoxLayout(card)
    h.setContentsMargins(18, 12, 18, 12)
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


def section(text):
    lbl = StrongBodyLabel(text)
    lbl.setContentsMargins(2, 10, 0, 0)
    return lbl


def item(text="", align=Qt.AlignLeft | Qt.AlignVCenter):
    it = QTableWidgetItem(text)
    it.setFlags(it.flags() & ~Qt.ItemIsEditable)
    it.setTextAlignment(align)
    return it


VARIANT_LABEL = {"castellano": tr("Castellano"), "latino": tr("Latino"),
                 "español": tr("Español (¿castellano o latino?)")}
# «origen» se guarda en español en el historial; aquí solo se traduce para mostrarlo
ORIGIN_LABEL = {"script antiguo": tr("script antiguo"), "detectada por metadatos": tr("detectada por metadatos"),
                "marcada a mano": tr("marcada a mano")}


CHANNELS = {1: tr("mono"), 2: tr("estéreo"), 6: "5.1", 8: "7.1"}


def track_text(st, first_audio=False):
    """Idioma, nombre (ya sin publicidad), formato y variante de español de una pista."""
    ch = st.get("channels")
    tech = " ".join(x for x in [(st.get("codec") or "").upper(), CHANNELS.get(ch, tr("{n} canales", n=ch) if ch else "")] if x)
    bits = [(st["lang"] or tr("sin idioma")).upper(), E.clean_name(st["name"]) or tr("(sin nombre)"), tech,
            VARIANT_LABEL.get(st["variant"], "")]
    return (tr("Predeterminada — ") if first_audio else "") + " · ".join(b for b in bits if b)



def resource(name):
    base = getattr(sys, "_MEIPASS", E.ROOT)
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
        choice = self.window.settings.get("theme", "system")
        theme = {"light": Theme.LIGHT, "dark": Theme.DARK}.get(choice) or system_theme()
        if theme == self.current:
            return
        self.current = theme
        setTheme(theme, save=False, lazy=False)
        setThemeColor("#0078D4")  # la ventana vuelve a aplicar Mica sola al cambiar el tema
        for r in getattr(self.window, "rows", []):
            if "row" in r:
                self.window.paint_row(r)  # colores de estado adaptados al tema
