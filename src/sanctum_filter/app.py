"""GUI modüllerini yalnız GUI yolunda yükleyen giriş noktası."""

import json
import logging
import os
import signal
import subprocess
import sys
import time

from .config import merge_config, parse_args


def prepare_qt():
    # OpenCV wheel import'u kendi Qt eklenti/font yolunu enjekte edebilir.
    # Yalnız cv2 paketinin eklediği yollar kaldırılır; kullanıcının yolları korunur.
    from pathlib import Path

    import cv2

    root = Path(cv2.__file__).resolve().parent
    for name in ("QT_QPA_PLATFORM_PLUGIN_PATH", "QT_QPA_FONTDIR"):
        value = os.environ.get(name)
        if value and Path(value).resolve().is_relative_to(root):
            os.environ.pop(name, None)


def check_qt_platform():
    """Qt'nin fatal plugin hatasını ana uygulama dışında yakala."""
    code = (
        "from sanctum_filter.app import prepare_qt; prepare_qt(); "
        "from PyQt5.QtWidgets import QApplication; "
        "a=QApplication([]); print(a.platformName())"
    )
    try:
        result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=10)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Qt grafik oturumuna bağlantı zaman aşımı.") from exc
    if result.returncode:
        raise RuntimeError(
            "PyQt5 grafik oturumu/platform eklentisi açılamadı. "
            "README sorun giderme bölümüne bakın. Ayrıntı: " + result.stderr[-2200:]
        )
    logging.info("Qt platform doğrulaması: %s", result.stdout.strip())


def run_headless(config):
    from .rendering import Processor

    processor = Processor(config)
    count = 0
    resolution = None
    actual_backend = None
    totals = {}
    started = time.monotonic()
    try:
        processor.open()
        while not config.max_frames or count < config.max_frames:
            frame = processor.step(config)
            if frame is None:
                break
            count += 1
            resolution = [frame.frame.shape[1], frame.frame.shape[0]]
            actual_backend = frame.backend
            for key, value in frame.timings.items():
                totals[key] = totals.get(key, 0) + value
        print(
            json.dumps(
                {
                    "frames": count,
                    "resolution": resolution,
                    "tracking_backend": config.tracking_backend,
                    "backend": actual_backend,
                    "elapsed_s": time.monotonic() - started,
                    "mean_ms": {k: v / max(count, 1) for k, v in totals.items()},
                },
                ensure_ascii=False,
            )
        )
        return 0
    finally:
        processor.close()


def main(argv=None):
    explicit = parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if explicit.get("debug") else logging.INFO)
    try:
        config = merge_config(explicit)
        if config.headless:
            return run_headless(config)
        if not (
            os.environ.get("DISPLAY")
            or os.environ.get("WAYLAND_DISPLAY")
            or os.environ.get("QT_QPA_PLATFORM") in ("offscreen", "minimal")
        ):
            raise RuntimeError(
                "Grafik oturumu bulunamadı. Sonlu doğrulama: --demo --headless --max-frames 60"
            )
        prepare_qt()
        check_qt_platform()
        from PyQt5.QtCore import QTimer
        from PyQt5.QtWidgets import QApplication

        from .ui.main_window import MainWindow

        application = QApplication.instance() or QApplication(sys.argv[:1])
        application.setApplicationName("SanctumFilter")
        application.setOrganizationName("SanctumFilter")
        window = MainWindow(explicit)
        old_handler = signal.signal(signal.SIGINT, lambda *_: window.close())
        timer = QTimer()
        timer.timeout.connect(lambda: None)
        timer.start(200)
        window.show()
        try:
            return application.exec_()
        finally:
            signal.signal(signal.SIGINT, old_handler)
    except KeyboardInterrupt:
        return 130
    except (ImportError, ValueError, RuntimeError, OSError) as exc:
        print(f"SanctumFilter: {exc}", file=sys.stderr)
        return 1
