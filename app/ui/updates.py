"""Actualizaciones: aviso al abrir, botón «Buscar ahora», descarga verificada e instalación. También reiniciar."""
import os
import sys

from PySide6.QtCore import Qt, QThread, Signal, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QApplication
from qfluentwidgets import InfoBar, InfoBarPosition, PushButton

from app import __version__
from app.core import updates as U
from app.i18n import tr


class CheckThread(QThread):
    found = Signal(object)          # dict de la release, o None sin red

    def run(self):
        self.found.emit(U.latest())


class DownloadThread(QThread):
    progress = Signal(float)
    done = Signal(str)
    failed = Signal(str)

    def __init__(self, asset):
        super().__init__()
        self.asset = asset

    def run(self):
        try:
            self.done.emit(U.download(self.asset, self.progress.emit))
        except Exception as ex:
            self.failed.emit(str(ex))


class UpdatesMixin:
    def check_updates(self, manual=False):
        self.update_manual = manual
        self.check_thread = CheckThread()
        self.check_thread.found.connect(self.on_release)
        self.check_thread.start()

    def bar(self, kind, text, button=None, action=None, duration=10000):
        b = getattr(InfoBar, kind)(title="", content=text, orient=Qt.Horizontal, isClosable=True,
                                   position=InfoBarPosition.TOP_RIGHT, duration=duration, parent=self)
        if button:
            btn = PushButton(button)
            btn.clicked.connect(lambda: (b.close(), action()))
            b.addWidget(btn)
        return b

    def on_release(self, rel):
        if rel is None:
            if self.update_manual:
                self.bar("warning", tr("No se pudo consultar GitHub. Revisa la conexión."))
            return
        if not U.is_newer(rel["tag"]):
            if self.update_manual:
                self.bar("success", tr("Tienes la última versión ({version}).", version=__version__))
            return
        kind = U.install_kind()
        asset = U.pick_asset(rel["assets"], kind)
        text = tr("Hay una versión nueva: {new} (tienes {version}).", new=rel["tag"].lstrip("v"), version=__version__)
        if asset:
            self.bar("info", text, tr("Actualizar"), lambda: self.start_update(asset, kind), duration=-1)
        else:      # portable o desde el código: se descarga a mano
            self.bar("info", text, tr("Ver descarga"), lambda: QDesktopServices.openUrl(QUrl(rel["url"])), duration=-1)

    def start_update(self, asset, kind):
        if self.running:
            self.bar("warning", tr("Espera a que termine la compresión para actualizar."))
            return
        self.update_bar = self.bar("info", tr("Descargando la actualización…"), duration=-1)
        self.dl = DownloadThread(asset)
        self.dl.progress.connect(lambda p: self.update_bar.contentLabel.setText(tr("Descargando la actualización… {pct:.0f} %", pct=p)))
        self.dl.done.connect(lambda path: (U.apply(path, kind), QApplication.quit()))
        self.dl.failed.connect(lambda m: (self.update_bar.close(), self.bar("error", m, duration=-1)))
        self.dl.start()

    def restart(self):
        from PySide6.QtCore import QProcess
        args = [] if getattr(sys, "frozen", False) else [os.path.abspath(sys.argv[0])]
        if self.close():           # pregunta si hay una compresión en marcha
            QProcess.startDetached(sys.executable, args)
