import time
from dataclasses import replace
from threading import Event, Lock

from PyQt5.QtCore import QObject, pyqtSignal, pyqtSlot

from ..rendering import Processor


class SharedState:
    """Tek son kare ve atomik ayar snapshot'ı; kare sinyali kuyruğu yok."""

    def __init__(self, config):
        self.lock = Lock()
        self.config = replace(config)
        self.frame = None
        self.revision = 0

    def configure(self, **changes):
        with self.lock:
            self.config = replace(self.config, **changes)
            self.revision += 1

    def snapshot(self):
        with self.lock:
            return replace(self.config), self.revision

    def publish(self, result, revision):
        with self.lock:
            if revision != self.revision:
                return
            self.config.filter = result.filter
            result.revision = revision
            self.frame = result

    def take(self):
        with self.lock:
            result, self.frame = self.frame, None
            return result


class VideoWorker(QObject):
    state_changed = pyqtSignal(str, str)
    finished = pyqtSignal()

    def __init__(self, shared, processor_factory=Processor):
        super().__init__()
        self.shared = shared
        self.cancel = Event()
        self.processor_factory = processor_factory

    @pyqtSlot()
    def run(self):
        processor = None
        try:
            config, _ = self.shared.snapshot()
            processor = self.processor_factory(config, cancel=self.cancel)
            processor.open()
            self.state_changed.emit("RUNNING", "Kaynak çalışıyor")
            count = 0
            while not self.cancel.is_set():
                started = time.monotonic()
                config, revision = self.shared.snapshot()
                result = processor.step(config)
                if result is None:
                    break
                self.shared.publish(result, revision)
                count += 1
                if config.max_frames and count >= config.max_frames:
                    break
                self.cancel.wait(max(0, 1 / config.fps - (time.monotonic() - started)))
        except Exception as exc:
            self.state_changed.emit("ERROR", str(exc))
        finally:
            try:
                if processor is not None:
                    processor.close()
            except Exception as exc:
                self.state_changed.emit("ERROR", str(exc))
            self.finished.emit()
