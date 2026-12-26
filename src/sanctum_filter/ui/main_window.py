import time
from dataclasses import asdict
from pathlib import Path

from PyQt5.QtCore import QSettings, Qt, QThread, QTimer
from PyQt5.QtGui import QKeySequence
from PyQt5.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QShortcut,
    QVBoxLayout,
    QWidget,
)

from ..config import FILTER_LABELS, FILTERS, QUALITIES, SAVED, Config, merge_config, read_settings
from ..workers.video_worker import SharedState, VideoWorker
from .theme import QSS
from .video_widget import VideoWidget

HELP = (
    "1–4: filtre • Space: sonraki • G: jest • D: noktalar • H: yardım\n"
    "R: takibi sıfırla • E: efekt • M: hareketi azalt • Q/Esc: çıkış\n"
    "K: Kore kalbi. Avuç içiniz size dönükken başparmak ve işaret uçlarını çaprazlayın. "
    "Diğer üç parmağınızı kıvırın.\n"
    "I ile canlı görünmezliği açın. Kamera sabitken hafifçe sağa sola eğilin. "
    "Başparmakla orta parmağı birleştirip şıklatın veya V ile kaybolup geri dönün. "
    "Canlı mod kapalıyken B ile boş kadraj alabilirsiniz.\n"
    "İki elin başparmak ve işaret uçları portalı belirler. Pinch filtreyi değiştirir.\n"
    "Termal renkler bir görselleştirmedir; sıcaklık veya derinlik ölçülmez."
)


class MainWindow(QMainWindow):
    def __init__(self, explicit=None, settings=None, worker_factory=VideoWorker):
        super().__init__()
        self.settings = settings if settings is not None else QSettings("SanctumFilter", "SanctumFilter")
        self.config = merge_config(explicit or {}, read_settings(self.settings))
        self.shared = SharedState(self.config)
        self.worker_factory = worker_factory
        self.thread = None
        self.worker = None
        self.state = "STOPPED"
        self.closing = False
        self.stop_started = None
        self.last_presented = None
        self.setWindowTitle("SanctumFilter")
        self.resize(1280, 800)
        geometry = self.settings.value("geometry")
        if geometry is not None:
            try:
                self.restoreGeometry(geometry)
            except TypeError:
                pass
        self.setStyleSheet(QSS)
        self.build_ui()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(16)
        self.setup_shortcuts()
        QApplication.instance().focusChanged.connect(self.update_shortcuts)
        self.set_state("STOPPED", "Hazır — Başlat ile kaynağı açın")

    def build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        horizontal = QHBoxLayout(root)
        left = QVBoxLayout()
        # brand = QLabel("SanctumFilter")
        # brand.setObjectName("brand")
        # left.addWidget(brand)
        # left.addWidget(QLabel("Ellerinle başka bir görünüm aç."))
        self.video = VideoWidget()
        left.addWidget(self.video, 1)
        self.help_label = QLabel(HELP)
        self.help_label.setWordWrap(True)
        self.help_label.hide()
        left.addWidget(self.help_label)
        horizontal.addLayout(left, 1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setMinimumWidth(290)
        scroll.setMaximumWidth(370)
        panel = QWidget()
        controls = QVBoxLayout(panel)
        scroll.setWidget(panel)
        horizontal.addWidget(scroll)
        group = QGroupBox("Görüntü kaynağı")
        form = QFormLayout(group)
        self.source_mode = QComboBox()
        self.source_mode.addItems(["Kamera", "Video dosyası", "Demo", "Kalp demosu", "Kaybolma demosu"])
        sources = [
            True,
            bool(self.config.input),
            self.config.demo,
            self.config.demo_heart,
            self.config.demo_snap,
        ]
        self.source_mode.setCurrentIndex(max(i for i, selected in enumerate(sources) if selected))
        self.camera = QComboBox()
        self.camera.setEditable(True)
        self.camera.addItems(["0"] + sorted(str(p) for p in Path("/dev").glob("video*")))
        self.camera.setCurrentText(self.config.camera)
        self.file_path = QLineEdit(self.config.input or "")
        self.open_file = QPushButton("Video dosyası aç…")
        self.open_file.clicked.connect(self.choose_file)
        form.addRow("Kaynak", self.source_mode)
        form.addRow("Kamera", self.camera)
        form.addRow("Video", self.file_path)
        form.addRow(self.open_file)
        self.resolution_combo = QComboBox()
        self.resolution_combo.addItems(["640×480", "1280×720", "1920×1080"])
        requested = f"{self.config.width}×{self.config.height}"
        if self.resolution_combo.findText(requested) < 0:
            self.resolution_combo.addItem(requested)
        self.resolution_combo.setCurrentText(requested)
        self.resolution_combo.currentTextChanged.connect(self.set_resolution)
        form.addRow("Çözünürlük isteği", self.resolution_combo)
        self.backend_combo = QComboBox()
        self.backend_combo.addItems(["cpu", "opencl", "auto"])
        self.backend_combo.setCurrentText(self.config.processing_backend)
        self.backend_combo.currentTextChanged.connect(lambda value: self.change(processing_backend=value))
        form.addRow("İşleme CPU / GPU", self.backend_combo)
        self.tracking_backend_combo = QComboBox()
        self.tracking_backend_combo.addItems(["cpu", "gpu"])
        self.tracking_backend_combo.setItemData(
            1, "Deneysel; bu makinede ilk karede LiteRT tampon hatası görüldü. CPU önerilir.", Qt.ToolTipRole
        )
        self.tracking_backend_combo.setItemData(
            1, "Deneysel: bu sistemde ilk karede LiteRT hatası gözlendi; CPU önerilir.", Qt.ToolTipRole
        )
        self.tracking_backend_combo.setCurrentText(self.config.tracking_backend)
        self.tracking_backend_combo.currentTextChanged.connect(
            lambda value: self.change(tracking_backend=value)
        )
        form.addRow("El takibi CPU / GPU", self.tracking_backend_combo)
        self.source_group = group
        controls.addWidget(group)
        buttons = QHBoxLayout()
        self.start_button = QPushButton("Başlat")
        self.stop_button = QPushButton("Durdur")
        self.start_button.clicked.connect(self.start)
        self.stop_button.clicked.connect(self.stop)
        buttons.addWidget(self.start_button)
        buttons.addWidget(self.stop_button)
        controls.addLayout(buttons)
        group = QGroupBox("Şıklat ve kaybol")
        layout = QVBoxLayout(group)
        self.snap_status = QLabel()
        self.snap_status.setWordWrap(True)
        invisible = QCheckBox("Canlı görünmezlik (I)")
        invisible.setToolTip(
            "Kadrajda kalın. Kamera sabitken sağa sola eğilerek arka planı gösterin. "
            "Görünmeyen alanlar tahmin edilir. Algılanan tüm kişiler gizlenebilir."
        )
        invisible.setChecked(self.config.invisible)
        invisible.toggled.connect(lambda checked: self.change(invisible=checked))
        self.checks = {"invisible": invisible}
        self.background_button = QPushButton("Boş arka planı al (B)")
        self.background_button.setToolTip(
            "Kamera sabitken 5 saniye içinde kadrajdan çıkın. R ile temizleyin."
        )
        self.background_button.clicked.connect(self.capture_background)
        self.vanish_button = QPushButton("Kaybol (V)")
        self.vanish_button.clicked.connect(self.toggle_vanish)
        layout.addWidget(invisible)
        layout.addWidget(self.snap_status)
        layout.addWidget(self.background_button)
        layout.addWidget(self.vanish_button)
        controls.addWidget(group)
        group = QGroupBox("Görünüm ve takip")
        form = QFormLayout(group)
        self.filter_combo = QComboBox()
        self.filter_combo.addItems(FILTERS)
        for index, name in enumerate(FILTERS):
            self.filter_combo.setItemData(index, FILTER_LABELS[name], Qt.ToolTipRole)
        self.filter_description = QLabel(FILTER_LABELS[self.config.filter])
        self.filter_description.setWordWrap(True)
        self.filter_combo.setCurrentText(self.config.filter)
        self.filter_combo.currentTextChanged.connect(self.select_filter)
        form.addRow("Filtre", self.filter_combo)
        form.addRow(self.filter_description)
        for key, label in [
            ("mirror", "Aynala"),
            ("gestures", "Pinch ile filtre değiştir"),
            ("finger_heart", "Kore kalbi (K)"),
            ("debug", "El noktaları / süreler"),
            ("effects", "Portal, kalp ve toz efektleri"),
            ("reduced_motion", "Hareketi azalt"),
        ]:
            check = QCheckBox(label)
            check.setChecked(getattr(self.config, key))
            check.toggled.connect(lambda value, name=key: self.change(**{name: value}))
            self.checks[key] = check
            form.addRow(check)
        self.checks["finger_heart"].setToolTip(
            "Tek elinizin sırtını kameraya çevirin. Başparmak ve işaret uçlarını çaprazlayıp "
            "diğer parmakları kıvırın. "
            "Efektler açık ve yoğunluk sıfırdan büyük olmalı."
        )
        self.smoothing = self.spin(self.config.smoothing, lambda v: self.change(smoothing=v))
        form.addRow("Yumuşatma (EMA α)", self.smoothing)
        controls.addWidget(group)
        group = QGroupBox("Sanctum portal")
        form = QFormLayout(group)
        self.quality_combo = QComboBox()
        self.quality_combo.addItems(QUALITIES)
        self.quality_combo.setCurrentText(self.config.quality)
        self.quality_combo.currentTextChanged.connect(lambda value: self.change(quality=value))
        self.intensity = self.spin(self.config.effect_intensity, lambda v: self.change(effect_intensity=v))
        self.speed = self.spin(self.config.rotation_speed, lambda v: self.change(rotation_speed=v))
        form.addRow("Kalite", self.quality_combo)
        form.addRow("Yoğunluk", self.intensity)
        form.addRow("Dönüş (çevrim/sn)", self.speed)
        controls.addWidget(group)
        reset = QPushButton("Varsayılanlara dön")
        reset.clicked.connect(self.defaults)
        controls.addWidget(reset)
        help_button = QPushButton("Yardım (H)")
        help_button.clicked.connect(lambda: self.help_label.setVisible(not self.help_label.isVisible()))
        controls.addWidget(help_button)
        controls.addStretch()

    def set_resolution(self, value):
        width, height = value.split("×")
        self.change(width=int(width), height=int(height))

    def spin(self, value, callback):
        widget = QDoubleSpinBox()
        widget.setRange(0, 1)
        widget.setSingleStep(0.05)
        widget.setDecimals(2)
        widget.setValue(value)
        widget.valueChanged.connect(callback)
        return widget

    def choose_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Video dosyası aç", "", "Video (*.mp4 *.mkv *.avi *.mov);;Tümü (*)"
        )
        if path:
            self.file_path.setText(path)
            self.source_mode.setCurrentIndex(1)

    def change(self, **changes):
        self.shared.configure(**changes)

    def capture_background(self):
        config, _ = self.shared.snapshot()
        if self.state == "RUNNING" and not config.is_demo:
            # Geri sayımda düğme kapanınca odak filtre kutusuna kayıp V'yi yutmasın.
            self.video.setFocus(Qt.ShortcutFocusReason)
            self.change(background_token=config.background_token + 1)

    def toggle_vanish(self):
        config, _ = self.shared.snapshot()
        if self.state == "RUNNING" and self.vanish_button.isEnabled():
            self.video.setFocus(Qt.ShortcutFocusReason)
            self.change(vanish_token=config.vanish_token + 1)

    def update_vanish_controls(self, result=None):
        live = self.state == "RUNNING" and result is not None and not result.demo
        self.background_button.setEnabled(
            live
            and not self.checks["invisible"].isChecked()
            and not result.vanish.busy
            and not result.vanish.hidden
        )
        self.vanish_button.setEnabled(live and result.vanish.ready)
        self.vanish_button.setText("Geri dön (V)" if live and result.vanish.hidden else "Kaybol (V)")
        if live:
            text = result.vanish.message or "Kadrajda kalmak için I, boş arka plan almak için B."
        elif result is not None and result.demo:
            text = "Demo • Kamera kullanılmıyor"
        else:
            text = "Önce kamerayı veya videoyu başlatın."
        self.snap_status.setText(text)

    def set_state(self, state, message):
        self.state = state
        self.update_vanish_controls()
        if state in ("STOPPING", "ERROR", "STOPPED"):
            self.video.image = None
            self.video.result = None
            self.video.update()
        self.start_button.setEnabled(state in ("STOPPED", "ERROR") and self.thread is None)
        self.stop_button.setEnabled(state in ("STARTING", "RUNNING"))
        self.source_group.setEnabled(state in ("STOPPED", "ERROR") and self.thread is None)
        self.statusBar().showMessage(f"{state} — {message}")

    def start(self):
        if self.thread is not None:
            return
        self.shared.take()
        mode = self.source_mode.currentIndex()
        if mode == 1 and not self.file_path.text().strip():
            self.set_state("ERROR", "Önce bir video dosyası seçin.")
            return
        self.change(
            camera=self.camera.currentText(),
            input=self.file_path.text() if mode == 1 else None,
            demo=mode == 2,
            demo_heart=mode == 3,
            demo_snap=mode == 4,
        )
        self.thread = QThread(self)
        self.worker = self.worker_factory(self.shared)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.state_changed.connect(self.worker_state)
        self.worker.finished.connect(self.thread.quit, Qt.DirectConnection)
        self.worker.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.thread_finished)
        self.last_presented = None
        self.set_state("STARTING", "Kaynak hazırlanıyor…")
        self.video.setFocus(Qt.OtherFocusReason)
        self.thread.start()

    def worker_state(self, state, message):
        if self.state == "STOPPING" and state != "ERROR":
            return
        self.set_state(state, message)

    def stop(self):
        if self.worker is not None and self.thread is not None:
            self.worker.cancel.set()
            self.stop_started = time.monotonic()
            self.set_state("STOPPING", "Kaynaklar kapatılıyor…")

    def thread_finished(self):
        self.thread.deleteLater()
        self.thread = None
        self.worker = None
        self.shared.take()
        self.stop_started = None
        if self.state == "ERROR":
            self.set_state("ERROR", self.statusBar().currentMessage().split(" — ", 1)[-1])
        else:
            self.set_state("STOPPED", "Kaynak kapandı; yeniden başlatabilirsiniz")
        if self.closing:
            self.close()

    def poll(self):
        if self.stop_started is not None and time.monotonic() - self.stop_started > 3:
            self.statusBar().showMessage(
                "STOPPING — İşçi yanıtı bekleniyor; arayüz açık. Kamera sürücüsü izole süreçte kapatılıyor."
            )
        result = self.shared.take()
        if result is not None and self.state not in ("STOPPING", "ERROR"):
            _, revision = self.shared.snapshot()
            if result.revision == revision:
                config, _ = self.shared.snapshot()
                self.filter_combo.blockSignals(True)
                self.filter_combo.setCurrentText(result.filter)
                self.filter_description.setText(FILTER_LABELS[result.filter])
                self.filter_combo.blockSignals(False)
                self.video.present(result, config.debug, config.heart_enabled)
                self.update_vanish_controls(result)
                now = time.monotonic()
                fps = 0 if self.last_presented is None else 1 / max(now - self.last_presented, 1e-6)
                self.last_presented = now
                h, w = result.frame.shape[:2]
                message = (
                    f"{result.filter} | {w}×{h} | {fps:.1f} FPS | El: {result.hands} | Jest: {result.gesture}"
                )
                message += f" | {result.backend}"
                if config.debug:
                    message += " | " + " ".join(f"{k}: {v:.1f}" for k, v in result.timings.items())
                    message += f" Qt hazırlama: {self.video.presentation_ms:.1f} ms"
                self.statusBar().showMessage(message)
        if self.stop_started is not None and time.monotonic() - self.stop_started > 3:
            self.statusBar().showMessage(
                "STOPPING — İşçi yanıtı bekleniyor; pencere yanıt vermeye devam ediyor."
            )

    def defaults(self):
        defaults = Config()
        for name, widget in [("filter", self.filter_combo), ("quality", self.quality_combo)]:
            widget.setCurrentText(getattr(defaults, name))
        for name, widget in self.checks.items():
            widget.setChecked(getattr(defaults, name))
        self.intensity.setValue(defaults.effect_intensity)
        self.speed.setValue(defaults.rotation_speed)
        self.smoothing.setValue(defaults.smoothing)
        self.backend_combo.setCurrentText(defaults.processing_backend)
        self.tracking_backend_combo.setCurrentText(defaults.tracking_backend)
        self.reset_tracking()

    def reset_tracking(self):
        config, _ = self.shared.snapshot()
        self.change(reset_token=config.reset_token + 1)

    def select_filter(self, name):
        self.change(filter=name)
        self.filter_description.setText(FILTER_LABELS[name])

    def next_filter(self):
        self.filter_combo.setCurrentIndex((self.filter_combo.currentIndex() + 1) % len(FILTERS))

    def setup_shortcuts(self):
        self.shortcuts = []
        actions = {str(i + 1): (lambda index=i: self.filter_combo.setCurrentIndex(index)) for i in range(4)}
        actions.update(
            {
                "Space": self.next_filter,
                "G": self.checks["gestures"].toggle,
                "K": self.checks["finger_heart"].toggle,
                "I": self.checks["invisible"].toggle,
                "B": self.background_button.click,
                "V": self.vanish_button.click,
                "D": self.checks["debug"].toggle,
                "E": self.checks["effects"].toggle,
                "M": self.checks["reduced_motion"].toggle,
                "R": self.reset_tracking,
                "H": lambda: self.help_label.setVisible(not self.help_label.isVisible()),
                "Q": self.close,
                "Esc": self.close,
            }
        )
        for key, callback in actions.items():
            shortcut = QShortcut(QKeySequence(key), self)
            if key in ("B", "V", "I"):
                shortcut.setAutoRepeat(False)
            shortcut.activated.connect(lambda cb=callback, k=key: self.invoke_shortcut(k, cb))
            shortcut.setProperty("key", key)
            self.shortcuts.append(shortcut)

    def update_shortcuts(self, old=None, current=None):
        focus = QApplication.focusWidget()
        editing = isinstance(focus, (QLineEdit, QDoubleSpinBox, QComboBox))
        for shortcut in self.shortcuts:
            shortcut.setEnabled(not editing or shortcut.property("key") == "Esc")

    def invoke_shortcut(self, key, callback):
        focus = QApplication.focusWidget()
        if key != "Esc" and isinstance(focus, (QLineEdit, QDoubleSpinBox, QComboBox)):
            return
        callback()

    def closeEvent(self, event):
        if self.thread is not None:
            self.closing = True
            self.stop()
            event.ignore()
            return
        config, _ = self.shared.snapshot()
        for name in SAVED:
            self.settings.setValue(name, asdict(config)[name])
        self.settings.setValue("geometry", self.saveGeometry())
        self.settings.sync()
        event.accept()
