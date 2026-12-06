import importlib.util
from pathlib import Path
from queue import Queue
from threading import Event

import numpy as np
import pytest

from sanctum_filter import camera
from sanctum_filter.app import prepare_qt
from sanctum_filter.config import Config
from sanctum_filter.tracking import MediaPipeDetector


class Messages(Queue):
    def cancel_join_thread(self):
        pass


def test_capture_fallback_eof_release(monkeypatch):
    captures = []

    class Capture:
        def __init__(self, source, backend):
            self.backend = backend
            self.closed = False
            self.frames = [(True, np.zeros((10, 10, 3), np.uint8)), (False, None)]
            captures.append(self)

        def isOpened(self):
            return self.backend == camera.cv2.CAP_ANY

        def read(self):
            return self.frames.pop(0)

        def getBackendName(self):
            return "FAKE"

        def set(self, *args):
            return True

        def get(self, *args):
            return 1

        def release(self):
            self.closed = True

    monkeypatch.setattr(camera.cv2, "VideoCapture", Capture)
    monkeypatch.setattr(camera.Path, "exists", lambda _: True)
    monkeypatch.setattr(camera.Path, "is_file", lambda _: True)
    monkeypatch.setattr(camera.os, "open", lambda *args: 123)
    monkeypatch.setattr(camera.os, "close", lambda *args: None)
    messages = Messages()
    camera._capture_process(Config(), messages, Event())
    assert len(captures) == 2
    assert all(c.closed for c in captures)
    assert messages.get()[0] == "ready"
    assert messages.get()[0] == "frame"
    kind, message = messages.get()
    assert kind == "error" and "kesildi" in message
    messages = Messages()
    camera._capture_process(Config(input="fake.mp4"), messages, Event())
    assert messages.get()[0] == "ready"
    assert messages.get()[0] == "frame"
    assert messages.get()[0] == "eof"


def test_permission_error(monkeypatch):
    monkeypatch.setattr(camera.Path, "exists", lambda self: True)
    monkeypatch.setattr(camera.os, "access", lambda *args: False)
    messages = Messages()
    camera._capture_process(Config(camera="/dev/video0"), messages, Event())
    kind, message = messages.get()
    assert kind == "error" and "izni yok" in message


def test_cv2_plugin_paths_only(monkeypatch):
    import cv2

    monkeypatch.setenv("QT_QPA_PLATFORM_PLUGIN_PATH", str(Path(cv2.__file__).parent / "qt/plugins"))
    monkeypatch.setenv("QT_QPA_FONTDIR", "/custom/fonts")
    prepare_qt()
    import os

    assert "QT_QPA_PLATFORM_PLUGIN_PATH" not in os.environ
    assert os.environ["QT_QPA_FONTDIR"] == "/custom/fonts"


def test_detector_rgb_and_monotonic_timestamp(monkeypatch):
    import sys
    from types import SimpleNamespace

    monkeypatch.setattr("sanctum_filter.tracking.verify_model", lambda path: path, raising=False)
    monkeypatch.setattr("sanctum_filter.model.verify_model", lambda path: path)

    class FakeLandmarker:
        def __init__(self):
            self.times = []
            self.rgb = None
            self.closed = False

        def detect_for_video(self, image, timestamp):
            self.times.append(timestamp)
            self.rgb = image.numpy_view().copy()

            class Result:
                hand_landmarks = []
                handedness = []

            return Result()

        def close(self):
            self.closed = True

    fake = FakeLandmarker()

    class Image:
        def __init__(self, image_format, data):
            self.data = data

        def numpy_view(self):
            return self.data

    mp = SimpleNamespace(
        Image=Image,
        ImageFormat=SimpleNamespace(SRGB="SRGB"),
        tasks=SimpleNamespace(
            BaseOptions=lambda **kwargs: SimpleNamespace(**kwargs),
            vision=SimpleNamespace(
                HandLandmarker=SimpleNamespace(create_from_options=lambda _: fake),
                HandLandmarkerOptions=lambda **kwargs: SimpleNamespace(**kwargs),
                RunningMode=SimpleNamespace(VIDEO="VIDEO"),
            ),
        ),
    )
    mp.tasks.BaseOptions.Delegate = SimpleNamespace(CPU="CPU", GPU="GPU")
    monkeypatch.setitem(sys.modules, "mediapipe", mp)
    monkeypatch.setattr("sanctum_filter.tracking.time.monotonic", lambda: 1)
    detector = MediaPipeDetector("fake.task")
    frame = np.zeros((8, 8, 3), np.uint8)
    frame[:, :, 0] = 200
    detector.detect(frame)
    detector.detect(frame)
    assert fake.times == [1000, 1001]
    assert (fake.rgb[:, :, 2] == 200).all() and not fake.rgb[:, :, 0].any()
    detector.close()
    assert fake.closed


def downloader_module():
    spec = importlib.util.spec_from_file_location(
        "download_model", Path(__file__).parents[1] / "scripts/download_model.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_download_verifies_before_replace(tmp_path, monkeypatch):
    import io

    module = downloader_module()
    path = tmp_path / "model.task"
    path.write_bytes(b"old")

    def verify(path):
        if Path(path).read_bytes() != b"valid":
            raise ValueError("bad digest")

    monkeypatch.setattr(module, "verify_model", verify)
    monkeypatch.setattr(module.urllib.request, "urlopen", lambda *a, **kw: io.BytesIO(b"bad"))
    with pytest.raises(ValueError):
        module.download(path)
    assert path.read_bytes() == b"old" and not list(tmp_path.glob("*.part"))
    monkeypatch.setattr(module.urllib.request, "urlopen", lambda *a, **kw: io.BytesIO(b"valid"))
    module.download(path)
    assert path.read_bytes() == b"valid" and not list(tmp_path.glob("*.part"))
    monkeypatch.setattr(
        module.urllib.request,
        "urlopen",
        lambda *a, **kw: pytest.fail("Zaten geçerli dosya yeniden indirilmemeli"),
    )
    module.download(path)


def test_real_capture_process_missing_device_and_cancel():
    cancel = Event()
    source = camera.CameraSource(Config(camera="/dev/sanctum_nonexistent_camera"), cancel)
    try:
        with pytest.raises(camera.CameraError, match="Kamera bulunamadı"):
            source.read()
    finally:
        source.close()
    assert not source.process.is_alive()
    cancel.set()
    source = camera.CameraSource(Config(camera="/dev/sanctum_nonexistent_camera"), cancel)
    try:
        assert source.read() is None
    finally:
        source.close()
    assert not source.process.is_alive()
