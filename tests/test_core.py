from dataclasses import replace
from itertools import permutations

import numpy as np
import pytest

from sanctum_filter.config import FILTERS, Config, merge_config, parse_args, read_settings
from sanctum_filter.filters import apply_filter, compose_filter
from sanctum_filter.geometry import order_quad, polygon_mask
from sanctum_filter.gestures import PinchGesture
from sanctum_filter.model import verify_model
from sanctum_filter.rendering import Processor
from sanctum_filter.tracking import HandTracker

QUAD = np.array([[20, 20], [150, 20], [150, 100], [20, 100]], np.float32)


def test_permutations_and_crossed_input():
    expected = polygon_mask((120, 180), QUAD)
    for points in permutations(QUAD):
        assert np.array_equal(polygon_mask((120, 180), order_quad(points, 180, 120)), expected)


@pytest.mark.parametrize(
    "points",
    [
        np.zeros((4, 2)),
        [[0, 0], [1, 0], [1, 1], [0, 1]],
        [[1, 1], [2, 2], [3, 3], [4, 4]],
        [[0, 0], [100, 0], [50, 10], [0, 100]],
        [[0, 0], [100, 0], [np.nan, 10], [0, 100]],
    ],
)
def test_invalid_geometry(points):
    assert order_quad(points, 180, 120) is None


def test_clamp():
    assert order_quad([[-100, -100], [300, -30], [300, 300], [-20, 300]], 180, 120) is not None


@pytest.mark.parametrize("name", FILTERS)
def test_filter_mask_and_no_mutation(name):
    source = np.random.default_rng(1).integers(0, 256, (120, 180, 3), dtype=np.uint8)
    original = source.copy()
    mask = polygon_mask(source.shape, QUAD)
    output = compose_filter(source, mask, name)
    assert np.array_equal(source, original)
    assert np.array_equal(output[mask == 0], source[mask == 0])
    assert np.array_equal(output[mask > 0], apply_filter(source, name)[mask > 0])


def test_gestures_single_simultaneous_cooldown_loss():
    g = PinchGesture()
    assert not g.update([0.1, 0.1], 0)  # Yeniden algılama: önce bırakma gerekir.
    assert not g.update([0.5, 0.5], 0.1)
    assert not g.update([0.1, 0.1], 0.2)
    assert not g.update([0.1, 0.1], 0.3)
    assert g.update([0.1, 0.1], 0.321)
    assert not g.update([0.1, 0.1], 0.9)
    assert not g.update([0.5, 0.5], 1.1)
    assert not g.update([0.1, 0.6], 1.2)
    assert g.update([0.1, 0.6], 1.321)
    assert not g.update([], 1.4)
    assert not g.update([0.1, 0.6], 2)
    assert g.state == "WAIT_RELEASE"


def test_hysteresis_and_release():
    g = PinchGesture()
    g.update([0.5, 0.5], 0)
    g.update([0.2, 0.6], 0.1)
    assert not g.update([0.3, 0.6], 0.3)
    assert g.update([0.2, 0.6], 0.4)
    g.update([0.3, 0.6], 2)
    assert g.state == "WAIT_RELEASE"
    g.update([0.41, 0.6], 2.1)
    assert g.state == "OPEN"


def hand(x):
    p = np.full((21, 2), x, np.float32)
    p[9] = [x, x + 0.2]
    p[4] = [x - 0.1, x + 0.1]
    p[8] = [x + 0.1, x - 0.1]
    return p


def test_identity_reorder_smoothing_and_loss():
    tracker = HandTracker(0.5)
    first = tracker.update([(hand(0.2), "Left"), (hand(0.7), "Right")])
    second = tracker.update([(hand(0.72), "Right"), (hand(0.22), "Left")])
    assert set(first) == set(second)
    assert second[0][0, 0] == pytest.approx(0.21)
    tracker.update([])
    assert not tracker.previous
    third = tracker.update([(hand(0.3), "Left")])
    assert 0 not in third


class FakeSource:
    def __init__(self, config):
        self.frames = [np.full((120, 180, 3), 80, np.uint8), None]
        self.closed = False

    def read(self):
        return self.frames.pop(0)

    def close(self):
        self.closed = True


class FakeDetector:
    def __init__(self, model):
        self.closed = False

    def detect(self, frame):
        return [(hand(0.2), "Left"), (hand(0.7), "Right")]

    def close(self):
        self.closed = True


def test_pipeline_eof_and_cleanup():
    p = Processor(Config(effects=False), FakeSource, FakeDetector)
    p.open()
    source, detector = p.source, p.detector
    assert p.step().hands == 2
    assert p.step() is None
    p.close()
    assert source.closed and detector.closed
    assert not p.tracker.previous


def test_read_error_cleanup():
    class Broken(FakeSource):
        def read(self):
            raise RuntimeError("Kamera koptu")

    p = Processor(Config(), Broken, FakeDetector)
    p.open()
    source, detector = p.source, p.detector
    try:
        with pytest.raises(RuntimeError, match="koptu"):
            p.step()
    finally:
        p.close()
    assert source.closed and detector.closed


def test_loss_removes_filter_immediately():
    p = Processor(Config(effects=False), FakeSource, FakeDetector)
    p.open()
    p.source.frames = [np.full((120, 180, 3), 80, np.uint8)] * 2
    assert p.step().filter_mask.any()
    p.detector.detect = lambda _: []
    result = p.step()
    assert not result.filter_mask.any()
    assert not p.tracker.previous
    p.close()


def test_settings_priority_corruption(tmp_path):
    from PyQt5.QtCore import QSettings

    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    settings.setValue("filter", "purple")
    settings.setValue("effect_intensity", 10)
    settings.setValue("mirror", "broken")
    saved = read_settings(settings)
    assert saved["filter"] == "purple"
    assert saved["effect_intensity"] == Config().effect_intensity
    assert saved["mirror"] is True
    assert merge_config({"filter": "original"}, saved).filter == "original"
    assert merge_config({}, saved).filter == "purple"
    assert str(settings.fileName()).startswith(str(tmp_path))


def test_cli_sources_validation():
    assert parse_args(["--demo", "--no-mirror"]) == {"demo": True, "mirror": False}
    with pytest.raises(SystemExit):
        parse_args(["--demo", "--camera", "0"])
    with pytest.raises(SystemExit):
        parse_args(["--effect-intensity", "nan"])


def test_model_missing_corrupt(tmp_path):
    with pytest.raises(ValueError, match="Model bulunamadı"):
        verify_model(tmp_path / "missing")
    path = tmp_path / "bad.task"
    path.write_bytes(b"broken")
    with pytest.raises(ValueError, match="Model bozuk"):
        verify_model(path)


def test_demo_no_detector_or_camera():
    def forbidden(*args):
        raise AssertionError("Demo kamera/model açmamalı")

    p = Processor(Config(demo=True, width=320, height=180), forbidden, forbidden)
    p.open()
    frame = p.step(now=p.started + 1)
    assert frame.demo and frame.hands == 0 and frame.filter_mask.any()
    p.step(replace(p.config, quality="low"), now=p.started + 1.1)
    p.close()


def test_blur_softens_detail_and_negative_inverts():
    source = np.zeros((64, 64, 3), np.uint8)
    source[::2, ::2] = 255
    source[1::2, 1::2] = 255
    blurred = apply_filter(source, "blur")
    assert blurred.var() < source.var() * 0.1
    assert np.array_equal(apply_filter(source, "negative"), 255 - source)


@pytest.mark.parametrize("name", FILTERS)
def test_filters_support_tiny_frames(name):
    source = np.full((1, 1, 3), 80, np.uint8)
    output = apply_filter(source, name)
    assert output.shape == source.shape and output.dtype == np.uint8


def test_new_filter_cli_and_saved_setting(tmp_path):
    from PyQt5.QtCore import QSettings

    assert parse_args(["--filter", "blur"])["filter"] == "blur"
    settings = QSettings(str(tmp_path / "blur.ini"), QSettings.IniFormat)
    settings.setValue("filter", "blur")
    assert read_settings(settings)["filter"] == "blur"
