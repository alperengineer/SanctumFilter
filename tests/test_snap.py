from dataclasses import replace

import numpy as np
import pytest

from sanctum_filter.config import Config, parse_args
from sanctum_filter.effects.vanish import COUNTDOWN, DURATION, Dissolve, VanishEffect
from sanctum_filter.gestures import SnapGesture
from sanctum_filter.rendering import Processor


def hand(released=False):
    p = np.full((21, 2), (80, 50), dtype=float)
    p[0] = (80, 96)
    p[9] = (80, 56)
    p[4] = (66, 36)
    p[8] = (90, 20)
    p[12] = (82, 64) if released else (69, 35)
    return p


@pytest.mark.parametrize("scale", [1, -0.7, 1.6])
def test_snap_visual_contact_and_fast_release_only_once(scale):
    gesture = SnapGesture()
    touch = hand() * [scale, abs(scale)]
    release = hand(True) * [scale, abs(scale)]
    assert not gesture.update(1, touch, 0)
    assert not gesture.update(1, touch, 0.1) and gesture.armed
    assert gesture.update(1, release, 0.16)
    assert not gesture.update(1, release, 0.20)
    assert not gesture.update(1, touch, 0.5)
    assert not gesture.update(1, touch, 0.6)
    assert not gesture.update(1, release, 1.1)


def test_snap_loss_switch_and_index_pinch_are_not_snaps():
    gesture = SnapGesture()
    for t in (0, 0.1):
        assert not gesture.update(1, hand(), t)
    assert not gesture.update(2, hand(True), 0.15)
    assert not gesture.update(2, hand(), 0.2)
    assert not gesture.update(2, hand(), 0.3)
    assert not gesture.update(2, None, 0.32)
    assert not gesture.update(2, hand(True), 0.36)
    pinch = hand()
    pinch[8] = pinch[4]
    pinch[12] = (84, 17)
    assert not gesture.update(1, pinch, 0.5)
    assert not gesture.update(1, pinch, 0.6)
    assert not gesture.armed
    assert not gesture.update(1, np.full((21, 2), np.nan), 1)


@pytest.mark.parametrize("reduced", [True, False])
def test_capture_waits_for_clear_frame_and_is_fully_reversible(reduced):
    c = Config(reduced_motion=reduced)
    live = np.full((90, 160, 3), 206, np.uint8)
    empty = np.full_like(live, 40)
    fx = VanishEffect()
    assert fx.update(live, 0, c, toggle=True) is None
    fx.capture(1)
    assert fx.update(live, 2, c) is live
    assert fx.update(live, 1 + COUNTDOWN, c, hands=1) is live
    assert not fx.status.ready
    assert fx.update(empty, 7, c) is None
    assert fx.status.ready
    empty[:] = 130
    assert np.array_equal(fx.update(live, 8, c, toggle=True), live)
    assert (fx.dust is None) == reduced
    midway = fx.update(live, 8.08, c)
    assert midway.dtype == np.uint8 and fx.status.busy
    assert np.all(fx.update(live, 8 + DURATION, c) == 40)
    assert fx.status.hidden
    assert np.all(fx.update(live, 10, c, toggle=True) == 40)
    assert fx.update(live, 12, c) is None and not fx.status.hidden
    assert fx.update(live[:30], 13, c) is None and fx.background is None


def test_pipeline_stays_hidden_during_tracking_and_returns_on_second_snap():
    empty = np.full((120, 160, 3), 50, np.uint8)
    live = np.full_like(empty, 250)
    source = empty
    hands = []

    class Camera:
        def read(self):
            return source

        def close(self):
            pass

    class Detector:
        def detect(self, frame):
            assert np.array_equal(frame, source)
            return [(p / [159, 119], "Right") for p in hands]

        def close(self):
            pass

    c = Config(debug=True, smoothing=0.1)
    p = Processor(c, lambda _: Camera(), lambda _: Detector())
    p.open()
    try:
        c = replace(c, background_token=1)
        assert p.step(c, now=0).vanish.busy
        assert p.step(c, now=5).vanish.ready
        source = live
        hands = [hand()]
        p.step(c, now=6)
        assert "şıklatın" in p.step(c, now=6.10).vanish.message
        hands = [hand(True)]
        assert p.step(c, now=6.16).vanish.busy
        hands = []
        assert p.step(c, now=8).vanish.hidden
        hands = [hand(), hand() + [20, 0]]
        invisible = p.step(c, now=9)
        assert invisible.hands == 2 and not invisible.debug_points
        assert not invisible.filter_mask.any() and not invisible.decoration_mask.any()
        assert np.array_equal(invisible.frame, empty)
        hands = [hand()]
        p.step(c, now=10)
        p.step(c, now=10.1)
        hands = [hand(True)]
        assert p.step(c, now=10.15).vanish.busy
        hands = []
        restored = p.step(c, now=12)
        assert np.array_equal(restored.frame, live)
        assert restored.filter == "thermal" and not restored.vanish.hidden
        assert p.step(replace(c, vanish_token=1), now=13).vanish.busy
        assert p.step(replace(c, vanish_token=1, reset_token=1), now=14).vanish.ready is False
        assert p.vanish.background is None
    finally:
        p.close()


@pytest.mark.parametrize("shape", [(1, 1, 3), (30, 50, 3), (180, 320, 3)])
def test_dissolve_is_bounded_and_deterministic(shape):
    c = Config(quality="low", seed=19)
    bg = np.zeros(shape, np.uint8)
    frame = np.full(shape, 250, np.uint8)
    a, b = Dissolve(frame, bg, c), Dissolve(frame, bg, c)
    assert len(a.start) <= 600
    assert np.array_equal(a.render(frame, bg, 0.5, 1), b.render(frame, bg, 0.5, 1))
    assert not a.render(frame, bg, 1, 1).any()
    blank = Dissolve(bg, bg, c)
    assert not blank.render(bg, bg, 0.5, 1).any()


def test_snap_demo_does_not_open_camera_or_model():
    def forbidden(*args):
        pytest.fail("Demo kamera ve model kullanmamalı")

    assert parse_args(["--demo-snap"]) == {"demo_snap": True}
    with pytest.raises(SystemExit):
        parse_args(["--demo-snap", "--demo-heart"])
    c = Config(demo_snap=True, width=320, height=180)
    p = Processor(c, forbidden, forbidden)
    p.open()
    try:
        visible = p.step(now=0)
        assert visible.demo and not visible.hands
        assert p.step(now=1.3).vanish.busy
        invisible = p.step(now=3)
        assert invisible.vanish.hidden
        assert not np.array_equal(visible.frame, invisible.frame)
        assert p.step(now=4.3).vanish.busy
        assert np.array_equal(p.step(now=5.9).frame, visible.frame)
    finally:
        p.close()
