from dataclasses import replace
from functools import partial

import numpy as np
import pytest

from sanctum_filter.config import Config, parse_args
from sanctum_filter.effects.heart import draw_heart, heart_axes
from sanctum_filter.gestures import FingerHeartGesture, finger_heart_pose
from sanctum_filter.heart_demo import HAND
from sanctum_filter.rendering import Processor

# Demodan bağımsız, asimetrik çaprazlama ve kıvrık parmak örneği.
POSE = np.array(
    [
        [130, 222],
        [100, 199],
        [84, 156],
        [95, 113],
        [122, 93],
        [141, 153],
        [137, 117],
        [119, 104],
        [105, 87],
        [155, 149],
        [163, 125],
        [166, 146],
        [159, 160],
        [170, 165],
        [177, 143],
        [169, 162],
        [163, 172],
        [183, 184],
        [192, 165],
        [186, 185],
        [173, 190],
    ],
    dtype=float,
)


@pytest.mark.parametrize("angle", [0, 0.7, 1.57, 3.14])
@pytest.mark.parametrize("scale", [-1.3, 0.4])
def test_back_of_hand_and_palm_with_rotation_and_mirroring(angle, scale):
    c, s = np.cos(angle), np.sin(angle)
    points = POSE * [scale, abs(scale)] @ [[c, -s], [s, c]] + [50, 120]
    back, palm = ("Right", "Left") if scale > 0 else ("Left", "Right")
    assert finger_heart_pose(points, back)
    assert not finger_heart_pose(points, palm)
    assert not finger_heart_pose(points, palm, relaxed=True)
    root, up, palm = heart_axes(points)
    assert np.linalg.norm(root - points[[4, 8]].mean(0)) < 0.3 * palm
    assert np.linalg.norm(up) == pytest.approx(1)


def test_reject_ambiguous_direction_and_handle_hidden_thumb_joint():
    edge = POSE.copy()
    edge[17] = edge[5] + [1, 0]
    assert not finger_heart_pose(edge, "Right", relaxed=True)
    assert not finger_heart_pose(POSE, None)
    assert not finger_heart_pose(POSE, "Unknown")
    crossed = POSE.copy()
    crossed[3] = crossed[6]
    assert finger_heart_pose(crossed, "Right")
    assert not finger_heart_pose(crossed, "Left")


def test_reject_open_hand_fist_pinch_and_invalid_points():
    for tips in (
        [[112, 90], [112, 90]],
        [[99, 90], [127, 88]],
        [[130, 160], [131, 170]],
        [[0, 90], [180, 99]],
    ):
        p = POSE.copy()
        p[[4, 8]] = tips
        assert not finger_heart_pose(p, "Right")
    for tip in (12, 16, 20):
        p = POSE.copy()
        p[tip, 1] = 60
        assert not finger_heart_pose(p, "Right")
    for invalid in (np.zeros_like(POSE), np.full_like(POSE, np.nan), POSE[:10]):
        assert not finger_heart_pose(invalid, "Right")


def test_stability_hysteresis_and_hand_identity():
    g = FingerHeartGesture()
    update = partial(g.update, handedness="Right")
    assert update(1, POSE, 0) is None
    assert update(1, POSE, 0.119) is None
    assert update(1, POSE, 0.13) == pytest.approx(0.01)
    overlap = POSE.copy()
    overlap[4] = overlap[8]
    assert update(1, overlap, 0.20) is not None
    assert update(2, POSE, 0.21) is None
    assert not g.active
    assert update(2, overlap, 0.40) is None
    assert update(2, POSE, 0.50) is None


def test_heart_single_hand_only_filter_and_pinch_preserved():
    source = np.random.default_rng(3).integers(0, 256, (240, 320, 3), dtype=np.uint8)
    original = source.copy()
    first = POSE / [319, 239]
    second = first + [0.31, 0.02]
    detections = [(first, "Right")]

    class Camera:
        def read(self):
            return source

        def close(self):
            pass

    class Detector:
        def detect(self, frame):
            return detections

        def close(self):
            pass

    p = Processor(Config(mirror=False, smoothing=1), lambda _: Camera(), lambda _: Detector())
    p.open()
    assert not p.step(now=0).decoration_mask.any()
    result = p.step(now=0.6)
    outside = result.decoration_mask == 0
    assert result.gesture == "Kore kalbi" and result.hands == 1
    assert not result.filter_mask.any() and result.filter == "thermal"
    assert not np.array_equal(result.frame, original)
    assert np.array_equal(result.frame[outside], original[outside])
    assert np.array_equal(source, original)
    # Aynı kimlikte bile ters yöne dönen el kalbi hemen kapatmalı.
    detections[:] = [(first, "Left")]
    assert np.array_equal(p.step(now=0.62).frame, original)
    assert not p.heart.active
    detections[:] = [(first, "Right")]
    assert not p.step(now=0.65).decoration_mask.any()
    assert p.step(now=0.95).decoration_mask.any()
    detections.clear()
    assert np.array_equal(p.step(now=0.99).frame, original)
    assert not p.heart.active
    detections.append((first, "Right"))
    assert not p.step(now=1).decoration_mask.any()
    assert p.step(now=1.6).decoration_mask.any()
    detections.append((second, "Left"))
    assert p.step(now=1.7).gesture == "WAIT_RELEASE"
    assert not p.heart.active
    opened = first.copy()
    opened[[4, 8], 1] = [0.3, 0.6]
    detections[:] = [(opened, "Right"), (opened + [0.31, 0.02], "Left")]
    portal = p.step(now=1.8)
    assert portal.filter_mask.any() and portal.gesture == "OPEN"
    detections[0] = (first, "Right")
    assert p.step(now=2).gesture == "PINCHED"
    assert p.step(now=2.15).filter == "purple"
    assert p.step(now=3).filter == "purple"
    p.close()


@pytest.mark.parametrize(
    "option", [dict(finger_heart=False), dict(effects=False), dict(effect_intensity=0), dict(reset_token=1)]
)
def test_disable_reset_and_replay_without_camera_or_model(option):
    def forbidden(*args):
        pytest.fail("Kore kalbi demosu cihaz açmamalı")

    config = Config(demo_heart=True, width=320, height=180, gestures=False)
    p = Processor(config, forbidden, forbidden)
    p.open()
    p.step(now=0)
    partial = p.step(now=0.22)
    full = p.step(now=0.55)
    assert 0 < partial.decoration_mask.sum() < full.decoration_mask.sum()
    assert full.demo and full.hands == 0 and not full.filter_mask.any()
    assert not p.step(replace(config, **option), now=0.6).decoration_mask.any()
    p.close()


def test_reduced_motion_boundaries_and_stationary_pose():
    settings = Config(reduced_motion=True)
    for root in ((0, 0), (78, 68), (159, 90), (-120, -120)):
        hand = HAND * 70 + root
        results = []
        for age in (0, 1.5):
            frame = np.full((90, 160, 3), 253, dtype=np.uint8)
            mask = np.zeros(frame.shape[:2], dtype=np.uint8)
            draw_heart(frame, mask, hand, age, settings)
            assert np.all(frame[mask == 0] == 253)
            if root == (78, 68):
                assert mask.any()
            results.append(frame)
        assert np.array_equal(*results)


def test_cli_demo_exclusive():
    assert parse_args(["--demo-heart"]) == {"demo_heart": True}
    assert parse_args(["--no-finger-heart"]) == {"finger_heart": False}
    with pytest.raises(SystemExit):
        parse_args(["--demo-heart", "--camera", "0"])


@pytest.mark.parametrize("mirror", [False, True])
def test_index_in_front_of_thumb_with_wide_tips(mirror):
    # İşaret çapraz uzanır. IP ve PIP yakın, uçlar avucun yarısından daha açık.
    points = POSE.copy()
    points[[0, 9, 17]] = [[140, 240], [100, 160], [162, 190]]
    points[[2, 3, 4]] = [[116, 136], [118, 83], [114, 45]]
    points[[5, 6, 7, 8]] = [[73, 150], [115, 90], [144, 64], [166, 44]]
    if mirror:
        points[:, 0] = 320 - points[:, 0]
    label = "Left" if mirror else "Right"
    gesture = FingerHeartGesture()
    for i in range(16):
        age = gesture.update(0, points, i / 30, handedness=label)
    assert age is not None and gesture.active
    assert not finger_heart_pose(points, "Right" if mirror else "Left")
    points[3, 1] += 50
    assert not finger_heart_pose(points, label)


def test_heart_hints_follow_pose_without_changing_pinch():
    gesture = FingerHeartGesture()
    gesture.update(0, POSE, 0, handedness="Left")
    assert "sırtını" in gesture.hint
    open_hand = POSE.copy()
    open_hand[12, 1] = 40
    gesture.update(0, open_hand, 0.1, handedness="Right")
    assert "kıvırın" in gesture.hint
    gesture.reset()
    assert not gesture.hint
