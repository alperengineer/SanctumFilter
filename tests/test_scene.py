from dataclasses import replace

import numpy as np
import pytest

from sanctum_filter.config import Config, parse_args
from sanctum_filter.model import verify_selfie
from sanctum_filter.rendering import Processor
from sanctum_filter.scene import LiveBackground


def person(left=80):
    mask = np.zeros((160, 256), np.float32)
    mask[30:, left : left + 64] = 1
    return mask


def test_unseen_fill_and_live_background_without_empty_frame():
    scene = LiveBackground()
    room = np.full((160, 256, 3), 60, np.uint8)
    room[80:90, 90:110] = 130
    for i, left in enumerate((80, 170, 170, 80, 80)):
        mask = person(left)
        frame = room.copy()
        frame[:10] = i
        frame[mask > 0] = 230
        bg = scene.update(frame, mask, [], i * 0.4)
        assert np.all(bg[:10] == i)
        assert bg.max() < 150
        if not i:
            assert np.allclose(bg[80:90, 90:110], 60, atol=2)
        assert np.all(frame[mask > 0] == 230)
    # Sağ tarafa geçince ilk başta gizli kalan gerçek desen öğrenildi.
    assert np.array_equal(bg[10:], room[10:])


def test_tracking_loss_and_hand_outside_body():
    scene = LiveBackground()
    frame = np.full((160, 256, 3), 50, np.uint8)
    mask = person()
    assert scene.update(frame, mask * 0, [], 0) is None
    assert scene.update(frame, np.ones_like(mask), [], 0) is None
    frame[40:60, 10:30] = 254
    hand = np.array([[10, 40], [30, 40], [30, 60], [10, 60]])
    bg = scene.update(frame, mask, [hand], 1).copy()
    assert bg.max() < 60
    assert np.array_equal(scene.update(frame + 1, mask * 0, [], 2), bg)
    assert scene.update(frame[:60], mask * 0, [], 3) is None


def test_holes_in_clothing_do_not_contaminate_the_fill():
    mask = person()
    frame = np.full((*mask.shape, 3), 40, np.uint8)
    frame[mask > 0] = 240
    mask[50:90, 90:130] = 0
    mask[115:, 90:130] = 0
    plate = LiveBackground().update(frame, mask, [], 0)
    assert plate.max() < 50


def test_missing_or_damaged_selfie_model(tmp_path):
    path = tmp_path / "selfie_segmenter.tflite"
    with pytest.raises(ValueError, match="download_model.py --selfie"):
        verify_selfie(path)
    path.write_bytes(b"invalid")
    with pytest.raises(ValueError, match="bozuk"):
        verify_selfie(path)


def test_invisible_pipeline_snap_return_and_cleanup(monkeypatch):
    mask = person()
    frame = np.full((*mask.shape, 3), 50, np.uint8)
    frame[mask > 0] = 220
    closed = []
    released = False

    class Segmenter:
        def detect(self, image, now):
            assert image is frame
            return mask

        def close(self):
            closed.append(True)

    class Camera:
        def read(self):
            return frame

        def close(self):
            pass

    class Detector:
        def detect(self, image):
            hand = np.full((21, 2), (108, 70), dtype=float)
            hand[0], hand[9] = (108, 96), (108, 56)
            hand[4], hand[8] = (94, 36), (118, 20)
            hand[12] = (110, 64) if released else (97, 35)
            return [(hand / [255, 159], "Right")]

        def close(self):
            pass

    monkeypatch.setattr("sanctum_filter.rendering.PersonSegmenter", Segmenter)
    c = Config(mirror=False, **parse_args(["--invisible"]))
    p = Processor(c, lambda _: Camera(), lambda _: Detector())
    p.open()
    try:
        assert p.step(now=0).vanish.ready
        assert "şıklatın" in p.step(now=0.1).vanish.message
        released = True
        assert p.step(now=0.16).vanish.busy
        first = p.step(now=2)
        assert first.vanish.hidden and first.frame.max() < 60
        frame[:10] = 107
        second = p.step(now=3)
        assert np.all(second.frame[:10] == 107)
        assert first.frame.max() < 60
        assert not second.debug_points and second.hands == 1
        released = False
        p.step(now=3.2)
        p.step(now=3.3)
        released = True
        assert p.step(now=3.36).vanish.busy
        assert np.array_equal(p.step(now=5).frame, frame)
        mask.fill(0)
        assert not p.step(replace(c, reset_token=1), now=6).vanish.ready
        assert p.scene.plate is None
        p.step(replace(c, invisible=False), now=7)
        assert closed == [True]
        p.step(c, now=8)
    finally:
        p.close()
    assert closed == [True, True]


def test_demo_skips_selfie(monkeypatch):
    monkeypatch.setattr("sanctum_filter.rendering.PersonSegmenter", lambda: pytest.fail("model"))
    p = Processor(Config(demo_snap=True, invisible=True, width=320, height=180))
    p.open()
    try:
        assert p.step(now=1).demo
        assert p.step(now=2.3).vanish.busy
    finally:
        p.close()
