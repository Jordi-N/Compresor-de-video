"""Página Ajustes."""
import os
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QHBoxLayout, QWidget
from qfluentwidgets import (FluentIcon as FIF, SwitchButton, ComboBox, PushButton, CaptionLabel, SpinBox,
                            ScrollArea)

from app import __version__
from app import core as E
from app.i18n import tr
from .common import page, section, setting_row, title_row


class SettingsMixin:
    # ------------------------------------------------------------------ ajustes
    def build_settings_page(self):
        inner, lay = page("settingsInner")
        lay.addLayout(title_row(tr("Ajustes"), self.saved_badges))
        s = self.settings
        lay.addWidget(section(tr("Vídeo")))

        enc = ComboBox()
        if os.name == "nt":
            enc_opts = [("auto", tr("Automático (NVIDIA → Intel → CPU)")), ("nvenc", "NVIDIA (NVENC)"),
                        ("qsv", "Intel (Quick Sync)"), ("cpu", tr("Solo CPU (lento)"))]
        else:
            enc_opts = [("auto", tr("Automático (NVIDIA → VAAPI → Intel → CPU)")), ("nvenc", "NVIDIA (NVENC)"),
                        ("vaapi", "AMD / Intel (VAAPI)"), ("qsv", "Intel (Quick Sync)"), ("cpu", tr("Solo CPU (lento)"))]
        enc.addItems([t for _, t in enc_opts])
        keys = [k for k, _ in enc_opts]
        enc.setCurrentIndex(keys.index(s["encoder"]) if s["encoder"] in keys else 0)
        enc.currentIndexChanged.connect(lambda i: self.set_opt("encoder", enc_opts[i][0]))
        lay.addWidget(setting_row(FIF.SPEED_HIGH, tr("Encoder"), tr("Con qué se comprime. Si falla, prueba el siguiente."), enc))

        codec = ComboBox()
        codec_opts = [("hevc10", tr("H.265 10 bits (recomendado)")), ("hevc", tr("H.265 8 bits")),
                      ("h264", tr("H.264 (como el script antiguo)"))]
        codec.addItems([t for _, t in codec_opts])
        codec.setCurrentIndex([k for k, _ in codec_opts].index(s["codec"]))
        codec.currentIndexChanged.connect(lambda i: self.set_opt("codec", codec_opts[i][0]))
        lay.addWidget(setting_row(FIF.VIDEO, tr("Formato de vídeo"),
                                  tr("Medido con películas reales: H.265 10 bits pesa un tercio menos que H.264 con la misma "
                                     "calidad y conserva el HDR. Solo teles anteriores a ~2016 podrían no leerlo."), codec))

        cq = SpinBox()
        cq.setRange(16, 36)
        cq.setValue(s["gpu_cq"])
        cq.valueChanged.connect(lambda v: (self.set_opt("gpu_cq", v), self.set_opt("cpu_crf", v - 4)))
        lay.addWidget(setting_row(FIF.BRIGHTNESS, tr("Calidad"),
                                  tr("Más bajo = más calidad y más peso. 26 (recomendado) es indistinguible del "
                                     "original en las pruebas; 24 da aún más margen."), cq))

        for key, icon, title, desc in [
            ("discard_if_bigger", FIF.CANCEL, tr("Descartar si no pesa menos"),
             tr("Si la versión comprimida ocupa igual o más, se conserva el vídeo original "
                "(sí se aplican título, pistas y MKV).")),
        ]:
            sw = SwitchButton()
            sw.setOnText(tr("Sí"))
            sw.setOffText(tr("No"))
            sw.setChecked(s[key])
            sw.checkedChanged.connect(lambda v, k=key: self.set_opt(k, v))
            lay.addWidget(setting_row(icon, title, desc, sw))

        lay.addWidget(section(tr("Imágenes")))
        q = SpinBox()
        q.setRange(50, 100)
        q.setValue(s["image_quality"])
        q.valueChanged.connect(lambda v: self.set_opt("image_quality", v))
        lay.addWidget(setting_row(FIF.PHOTO, tr("Calidad de JPEG"),
                                  tr("Más alto = más calidad y más peso. 85 (recomendado) viene del script antiguo; "
                                     "WebP usa 5 menos."), q))
        gain = SpinBox()
        gain.setRange(0, 50)
        gain.setSuffix(" %")
        gain.setValue(s["image_min_gain"])
        gain.valueChanged.connect(lambda v: self.set_opt("image_min_gain", v))
        lay.addWidget(setting_row(FIF.CANCEL, tr("Ahorro mínimo para reemplazar"),
                                  tr("Si la imagen comprimida no ahorra al menos esto, se deja la original. Evita "
                                     "degradar fotos que ya estaban comprimidas (10 %, recomendado)."), gain))

        lay.addWidget(section(tr("General")))
        for key, icon, title, desc, opts in [
            ("theme", FIF.BRUSH, tr("Tema"), tr("Claro, oscuro o el que tenga el sistema."),
             [("system", tr("Como el sistema")), ("light", tr("Claro")), ("dark", tr("Oscuro"))]),
            ("language", FIF.LANGUAGE, tr("Idioma"), tr("Se aplica al reiniciar la app."),
             [("", tr("Como el sistema")), ("es", "Español"), ("en", "English")]),
        ]:
            combo = ComboBox()
            combo.addItems([t for _, t in opts])
            combo.setCurrentIndex([k for k, _ in opts].index(s[key]))
            combo.setAccessibleName(title)
            combo.currentIndexChanged.connect(lambda i, k=key, o=opts: self.set_general(k, o[i][0]))
            lay.addWidget(setting_row(icon, title, desc, combo))

        upd = QWidget()
        uh = QHBoxLayout(upd)
        uh.setContentsMargins(0, 0, 0, 0)
        auto = SwitchButton()
        auto.setOnText(tr("Al abrir"))
        auto.setOffText(tr("Al abrir"))
        auto.setChecked(s["check_updates"])
        auto.checkedChanged.connect(lambda v: self.set_opt("check_updates", v))
        now = PushButton(FIF.SYNC, tr("Buscar ahora"))
        now.clicked.connect(lambda: self.check_updates(manual=True))
        uh.addWidget(auto)
        uh.addSpacing(12)
        uh.addWidget(now)
        lay.addWidget(setting_row(FIF.UPDATE, tr("Actualizaciones"), tr(
            "Versión {version}. Busca en GitHub si hay una nueva; la versión instalada se actualiza sola, la portable "
            "te lleva a la descarga.", version=__version__), upd))

        missing = tr("no encontrado")
        tools = CaptionLabel(f"ffmpeg: {E.FFMPEG or missing}\n"
                             f"dovi_tool: {E.DOVI_TOOL or missing} · mkvmerge: {E.MKVMERGE or missing} · "
                             f"mkvpropedit: {E.MKVPROPEDIT or missing}\n"
                             + tr("Historial: {path}", path=E.HISTORY_FILE))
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

    def set_general(self, k, v):
        self.set_opt(k, v)
        if k == "theme":
            self.theme_follower.apply()
        else:
            self.bar("info", tr("El idioma cambia al reiniciar la app."), tr("Reiniciar ahora"), self.restart)
