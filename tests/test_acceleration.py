import os
from dataclasses import replace

import numpy as np
import pytest

from sanctum_filter.acceleration import MODES, OpenCLProcessor, create_accelerator
from sanctum_filter.config import Config, parse_args
from sanctum_filter.filters import compose_filter
from sanctum_filter.tracking import HandTracker


def test_cpu_backend_and_validation():
    assert create_accelerator("cpu") == (None, "CPU")
    assert parse_args(["--processing-backend", "opencl", "--tracking-backend", "gpu"]) == {
        "processing_backend": "opencl",
        "tracking_backend": "gpu",
    }
    with pytest.raises(ValueError):
        replace(Config(), processing_backend="wrong").validate()


def test_auto_fallback_is_visible(monkeypatch):
    def fail():
        raise RuntimeError("GPU test error")

    monkeypatch.setattr("sanctum_filter.acceleration.OpenCLProcessor", fail)
    gpu, status = create_accelerator("auto")
    assert gpu is None and "GPU test error" in status
    with pytest.raises(RuntimeError, match="GPU açılamadı"):
        create_accelerator("opencl")


def test_raw_landmarks_do_not_inherit_visual_smoothing():
    tracker = HandTracker(alpha=0.1)
    hand = np.full((21, 2), 0.3, np.float32)
    tracker.update([(hand, "Left")])
    moved = hand.copy()
    moved[4] += 0.2
    visual = tracker.update([(moved, "Left")])
    assert visual[0][4, 0] == pytest.approx(0.32)
    assert tracker.raw[0][4, 0] == pytest.approx(0.5)
    tracker.update([])
    assert not tracker.raw


@pytest.mark.skipif(os.environ.get("SANCTUM_GPU_TESTS") != "1", reason="Gerçek GPU testi açıkça seçilmeli")
@pytest.mark.parametrize("name", tuple(MODES))
def test_actual_opencl_masks_and_cpu_comparison(name):
    gpu = OpenCLProcessor()
    try:
        source = np.random.default_rng(21).integers(0, 256, (80, 110, 3), dtype=np.uint8)
        mask = np.zeros(source.shape[:2], np.uint8)
        mask[20:60, 20:90] = 255
        output = gpu.compose(source, mask, name)
        expected = compose_filter(source, mask, name)
        assert np.array_equal(output[mask == 0], source[mask == 0])
        assert output.dtype == np.uint8 and output.shape == source.shape
        error = np.abs(output.astype(float) - expected.astype(float))
        assert error.mean() < 0.5
        assert error.max() <= 3
    finally:
        gpu.close()
    assert not gpu.buffers


@pytest.mark.skipif(os.environ.get("SANCTUM_GPU_TESTS") != "1", reason="Gerçek GPU testi açıkça seçilmeli")
def test_actual_gpu_glow_union_and_close():
    from sanctum_filter.effects.compositor import decorate
    from sanctum_filter.effects.portal import PortalEffect
    from sanctum_filter.geometry import polygon_mask

    config = Config(processing_backend="opencl")
    source = np.full((180, 320, 3), 80, np.uint8)
    polygon = np.array([[50, 30], [260, 30], [260, 140], [50, 140]], np.float32)
    effect = PortalEffect()
    for i in range(30):
        effect.update(polygon, i / 30, source.shape, config)
    gpu = OpenCLProcessor()
    try:
        mask = polygon_mask(source.shape, polygon)
        filtered = gpu.compose(source, mask, "purple")
        result, decoration = decorate(filtered, effect, config, accelerator=gpu)
        outside = (mask == 0) & (decoration == 0)
        assert np.array_equal(result[outside], source[outside])
        assert result.dtype == np.uint8
        assert len(gpu.buffers) <= 3
    finally:
        gpu.close()
