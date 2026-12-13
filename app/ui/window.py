"""Ventana principal: une las páginas."""
import ctypes
import os
import sys
from functools import partial
from PySide6.QtCore import QLocale, Qt, QSize
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication
from qfluentwidgets import (FluentTranslator, FluentWindow, NavigationItemPosition, FluentIcon as FIF, InfoBar, InfoBarPosition,
                            MessageBox, setThemeColor)

from app import core as E
from app.i18n import LANG, tr
from .common import ThemeFollower, keep_awake, resource
from .history import HistoryMixin
from .animations_page import AnimationsPage
from .audio_page import AudioPage
from .images_page import ImagesPage
from .queue import QueueMixin
from .settings import SettingsMixin
from .updates import UpdatesMixin
from .videos import VideosMixin


class MainWindow(VideosMixin, QueueMixin, HistoryMixin, SettingsMixin, UpdatesMixin, FluentWindow):
    def __init__(self):
        super().__init__()
        if sys.platform == "win32":
            # Mica Alt en vez de Mica: tiñe el fondo con el color del escritorio, como las apps de Windows 11
            # (el Mica normal sale casi blanco en modo claro). La ventana lo vuelve a aplicar al cambiar de tema.
            self.windowEffect.setMicaEffect = partial(self.windowEffect.setMicaEffect, isAlt=True)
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
        self.savings = E.Savings(self.history.items)
        self.saved_badges = []      # una por página, junto al título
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
        self.images_page = ImagesPage(self)
        self.audio_page = AudioPage(self)
        self.animations_page = AnimationsPage(self)

        self.addSubInterface(self.movies_page, FIF.VIDEO, tr("Vídeos"), isTransparent=True)
        self.addSubInterface(self.images_page, FIF.PHOTO, tr("Imágenes"), isTransparent=True)
        self.addSubInterface(self.audio_page, FIF.MUSIC, tr("Audio"), isTransparent=True)
        self.addSubInterface(self.animations_page, FIF.MOVIE, tr("Animaciones"), isTransparent=True)
        self.addSubInterface(self.history_page, FIF.HISTORY, tr("Historial"), isTransparent=True)
        self.addSubInterface(self.settings_page, FIF.SETTING, tr("Ajustes"), NavigationItemPosition.BOTTOM, isTransparent=True)
        self.stackedWidget.currentChanged.connect(lambda _: self.refresh_history())

        self.setWindowTitle(tr("Gestor multimedia"))
        self.refresh_savings()
        self.setAcceptDrops(True)
        self.setWindowIcon(QIcon(resource(os.path.join("assets", "icon.ico") if os.name == "nt" else os.path.join("assets", "icon.png"))))
        self.resize(1240, 780)
        self.setMinimumSize(QSize(900, 560))
        scr = QApplication.primaryScreen().availableGeometry()
        self.move((scr.width() - self.width()) // 2, (scr.height() - self.height()) // 2)

        if self.settings["folder"] and os.path.isdir(self.settings["folder"]):
            self.start_scan()
        if self.settings["check_updates"]:
            self.check_updates()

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

    def record_saving(self, kind, original, new):
        self.savings.add(kind, original, new)
        self.refresh_savings()

    def refresh_savings(self):
        b = {k: E.human_size(v) for k, v in self.savings.bytes.items()}
        text = tr("{size} ahorrados", size=E.human_size(self.savings.total()))
        tip = tr("Espacio ahorrado desde que usas la app\nVídeos: {videos}\nImágenes: {images}\nAudio: {audio}",
                 videos=b["videos"], images=b["images"], audio=b["audio"])
        for badge in self.saved_badges:
            badge.label.setText(text)
            badge.setToolTip(tip)
            badge.setVisible(self.savings.total() > 0)

    def save_settings(self):
        E.save_json(E.SETTINGS_FILE, self.settings)

    # ------------------------------------------------------------------ página vídeos
    # ------------------------------------------------------------------ varios
    # ------------------------------------------------------------------ arrastrar y soltar
    def media_pages(self):
        return {"videos": self.movies_page, "images": self.images_page, "audio": self.audio_page,
                "animations": self.animations_page}

    def dragEnterEvent(self, e):
        if any(u.isLocalFile() for u in e.mimeData().urls()):
            e.acceptProposedAction()

    def dropEvent(self, e):
        """Una carpeta se abre en la página actual (Vídeos si no es de archivos). Los archivos van a la página
        que los trata y se listan solos, sin el resto de su carpeta."""
        paths = [os.path.normpath(u.toLocalFile()) for u in e.mimeData().urls() if u.isLocalFile()]
        pages = self.media_pages()
        current = next((k for k, w in pages.items() if w is self.stackedWidget.currentWidget()), "videos")
        if len(paths) == 1 and os.path.isdir(paths[0]):
            self.open_dropped(current, paths[0], None)
            return
        page, files, skipped = E.route_drop(paths, current, recursive=True)
        if not page:
            self.toast(tr("Ninguno de esos archivos se puede tratar aquí."), warn=True)
            return
        self.open_dropped(page, os.path.dirname(files[0]), files)
        if skipped:
            self.toast(tr("{n} archivos son de otro tipo y se han dejado fuera.", n=skipped), warn=True)

    def open_dropped(self, key, folder, files):
        page = self.media_pages()[key]
        self.switchTo(page)
        if key == "videos":
            self.folder_edit.setText(folder)
            self.start_scan(files)
            return
        if page.worker and page.worker.isRunning():
            self.toast(tr("Espera a que termine el trabajo en curso."), warn=True)
            return
        page.folder.setText(folder)
        page.load(files)

    def toast(self, text, warn=False):
        (InfoBar.warning if warn else InfoBar.success)(
            title="", content=text, orient=Qt.Horizontal, isClosable=True,
            position=InfoBarPosition.TOP_RIGHT, duration=6000, parent=self)

    def closeEvent(self, e):
        pages = [p for p in (self.images_page, self.audio_page, self.animations_page)
                 if p.worker and p.worker.isRunning()]
        if self.running or pages:
            box = MessageBox(tr("¿Detener el trabajo en curso?"),
                             tr("Hay archivos procesándose. Si cierras, se borra el archivo a medias "
                                "y el original queda intacto."), self)
            box.yesButton.setText(tr("Cerrar"))
            box.cancelButton.setText(tr("Seguir trabajando"))
            if not box.exec():
                e.ignore()
                return
            self.running = False
            if self.worker:
                self.worker.cancel()
                self.worker.wait(10000)
            for p in pages:
                p.stop()
                p.worker.wait(10000)
        if self.scan and self.scan.isRunning():
            self.scan.stop = True
            self.scan.wait(3000)
        keep_awake(False)
        super().closeEvent(e)




def run():
    if os.name == "nt":
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("gestor.multimedia")
    qapp = QApplication(sys.argv)
    qapp.setApplicationName(tr("Gestor multimedia"))
    qapp.setDesktopFileName("gestor-multimedia")
    # textos propios de qfluentwidgets (selector de color, diálogos) en el idioma de la app
    translator = FluentTranslator(QLocale(QLocale.Spanish, QLocale.Spain) if LANG == "es" else QLocale(QLocale.English))
    qapp.installTranslator(translator)
    setThemeColor("#0078D4")
    w = MainWindow()
    w.theme_follower = ThemeFollower(w)
    w.show()
    return qapp.exec()
