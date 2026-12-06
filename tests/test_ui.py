import subprocess
import sys

from PyQt5.QtCore import QSettings

from sanctum_filter.config import Config
from sanctum_filter.rendering import Processor
from sanctum_filter.ui.main_window import MainWindow
from sanctum_filter.workers.video_worker import SharedState, VideoWorker


def window(qtbot, tmp_path, **kwargs):
    settings = QSettings(str(tmp_path / "ui.ini"), QSettings.IniFormat)
    w = MainWindow({"demo": True, "width": 320, "height": 180}, settings=settings, **kwargs)
    qtbot.addWidget(w)
    w.show()
    return w


def test_start_stop_restart_and_close_running(qtbot, tmp_path):
    w = window(qtbot, tmp_path)
    assert w.state == "STOPPED" and w.thread is None
    w.start()
    qtbot.waitUntil(lambda: w.state == "RUNNING", timeout=4000)
    w.start()  # çift başlat koruması
    w.filter_combo.setCurrentText("purple")
    w.quality_combo.setCurrentText("low")
    qtbot.waitUntil(lambda: w.video.result is not None and w.video.result.filter == "purple", timeout=4000)
    assert w.shared.snapshot()[0].quality == "low"
    w.stop()
    qtbot.waitUntil(lambda: w.thread is None, timeout=4000)
    assert w.state == "STOPPED"
    w.start()
    qtbot.waitUntil(lambda: w.state == "RUNNING", timeout=4000)
    w.close()
    qtbot.waitUntil(lambda: w.thread is None and not w.isVisible(), timeout=4000)


def test_error_retry(qtbot, tmp_path):
    class BrokenProcessor(Processor):
        def open(self):
            raise RuntimeError("Sahte kaynak hatası")

    w = window(qtbot, tmp_path, worker_factory=lambda shared: VideoWorker(shared, BrokenProcessor))
    w.start()
    qtbot.waitUntil(lambda: w.thread is None, timeout=4000)
    assert w.state == "ERROR" and w.start_button.isEnabled()
    assert "Sahte kaynak" in w.statusBar().currentMessage()
    w.worker_factory = VideoWorker
    w.start()
    qtbot.waitUntil(lambda: w.state == "RUNNING", timeout=4000)
    w.stop()
    qtbot.waitUntil(lambda: w.thread is None, timeout=4000)


def test_gesture_filter_sync_and_stale_frame(qtbot, tmp_path):
    w = window(qtbot, tmp_path)
    p = Processor(Config(demo=True, width=320, height=180))
    result = p.step()
    result.filter = "grayscale"
    _, revision = w.shared.snapshot()
    w.shared.publish(result, revision)
    w.poll()
    assert w.filter_combo.currentText() == "grayscale"
    assert w.shared.snapshot()[0].filter == "grayscale"
    w.change(filter="purple")
    w.shared.publish(result, revision)
    assert w.shared.take() is None
    p.close()


def test_bounded_mailbox():
    shared = SharedState(Config(demo=True))
    p = Processor(Config(demo=True, width=160, height=90))
    for _ in range(10):
        shared.publish(p.step(), 0)
    assert shared.take() is not None
    assert shared.take() is None
    p.close()


def test_headless_no_qt_import():
    code = """
import sys
from sanctum_filter.app import main
assert main(['--demo','--headless','--max-frames','3','--width','160','--height','90'])==0
assert not any(k.startswith('PyQt5') for k in sys.modules)
assert 'mediapipe' not in sys.modules
"""
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=20)
    assert result.returncode == 0, result.stderr
    assert '"frames": 3' in result.stdout


def test_text_field_shortcuts_do_not_eat_typing(qtbot, tmp_path):
    from PyQt5.QtCore import Qt

    w = window(qtbot, tmp_path)
    w.file_path.setFocus()
    qtbot.waitUntil(lambda: w.file_path.hasFocus())
    qtbot.keyClicks(w.file_path, "demo1234qg")
    assert w.file_path.text() == "demo1234qg"
    assert w.filter_combo.currentText() == "thermal"
    assert w.isVisible()
    qtbot.keyClick(w.file_path, Qt.Key_Escape)
    assert not w.isVisible()


def test_worker_owns_resources_and_stop_event(qtbot, tmp_path):
    import threading

    thread_ids = []

    class ProbeProcessor(Processor):
        def open(self):
            thread_ids.append(threading.get_ident())
            super().open()

        def close(self):
            thread_ids.append(threading.get_ident())
            super().close()

    w = window(qtbot, tmp_path, worker_factory=lambda shared: VideoWorker(shared, ProbeProcessor))
    w.start()
    qtbot.waitUntil(lambda: w.state == "RUNNING")
    w.stop()
    qtbot.waitUntil(lambda: w.thread is None)
    assert len(thread_ids) == 2 and thread_ids[0] == thread_ids[1]
    assert thread_ids[0] != threading.get_ident()


def test_all_filters_available_and_cycle(qtbot, tmp_path):
    from sanctum_filter.config import FILTER_LABELS, FILTERS

    w = window(qtbot, tmp_path)
    assert w.filter_combo.count() == len(FILTERS)
    for name in FILTERS:
        w.filter_combo.setCurrentText(name)
        assert w.shared.snapshot()[0].filter == name
        assert w.filter_description.text() == FILTER_LABELS[name]
    w.next_filter()
    assert w.filter_combo.currentText() == FILTERS[0]
    w.filter_combo.setCurrentText("original")
    w.next_filter()
    assert w.filter_combo.currentText() == "blur"


def test_resolution_gpu_controls_and_settings(qtbot, tmp_path):
    w = window(qtbot, tmp_path)
    w.resolution_combo.setCurrentText("1920×1080")
    w.backend_combo.setCurrentText("opencl")
    w.tracking_backend_combo.setCurrentText("cpu")
    config, _ = w.shared.snapshot()
    assert (config.width, config.height) == (1920, 1080)
    assert config.processing_backend == "opencl"
    w.close()
    assert w.settings.value("processing_backend") == "opencl"
