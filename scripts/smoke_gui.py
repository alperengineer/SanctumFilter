"""Seçili Qt platformunda gerçek pencere/demo/stop/restart/kapanış kontrolü.

Ayarları geçici dizine yazar. İsteğe bağlı --screenshot yalnız sentetik demoyu kaydeder.
"""

import argparse
import sys
import tempfile

from sanctum_filter.app import prepare_qt

prepare_qt()
from PyQt5.QtCore import QSettings, QTimer  # noqa: E402
from PyQt5.QtWidgets import QApplication  # noqa: E402

from sanctum_filter.ui.main_window import MainWindow  # noqa: E402

args = argparse.ArgumentParser()
args.add_argument("--screenshot")
args.add_argument("--processing-backend", choices=("cpu", "opencl", "auto"), default="cpu")
options = args.parse_args()
with tempfile.TemporaryDirectory(prefix="sanctum-gui-") as directory:
    application = QApplication([])
    settings = QSettings(directory + "/settings.ini", QSettings.IniFormat)
    window = MainWindow(
        {"demo": True, "width": 1920, "height": 1080, "processing_backend": options.processing_backend},
        settings=settings,
    )
    window.show()
    phases = []
    errors = []
    timer = QTimer()

    def progress():
        if window.state == "ERROR":
            errors.append(window.statusBar().currentMessage())
            window.close()
        elif not phases and window.state == "STOPPED":
            phases.append("start")
            window.start()
        elif phases == ["start"] and window.video.result is not None:
            phases.append("render")
            window.filter_combo.setCurrentText("purple")
            window.quality_combo.setCurrentText("high")
        elif phases[-1:] == ["render"] and window.video.result and window.video.result.filter == "purple":
            phases.append("stop")
            if options.screenshot:
                window.grab().save(options.screenshot)
            window.stop()
        elif phases[-1:] == ["stop"] and window.thread is None:
            phases.append("restart")
            window.start()
        elif phases[-1:] == ["restart"] and window.video.result is not None:
            phases.append("close")
            window.close()

    timer.timeout.connect(progress)
    timer.start(150)
    QTimer.singleShot(10000, window.close)
    application.exec_()
    print("Platform:", application.platformName(), "Adımlar:", phases, "Hatalar:", errors, flush=True)
    sys.exit(0 if phases[-1:] == ["close"] and not errors and window.thread is None else 1)
