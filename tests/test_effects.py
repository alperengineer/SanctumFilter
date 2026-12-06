from dataclasses import replace

import numpy as np
import pytest

from sanctum_filter.config import Config
from sanctum_filter.effects.compositor import decorate
from sanctum_filter.effects.particles import QUALITY, ParticlePool
from sanctum_filter.effects.portal import PortalEffect
from sanctum_filter.filters import compose_filter
from sanctum_filter.geometry import polygon_mask

QUAD = np.array([[30, 30], [190, 30], [190, 140], [30, 140]], np.float32)
SHAPE = (180, 240, 3)


def advance(effect, config, dt=0.02, count=50):
    for i in range(count):
        effect.update(QUAD, i * dt, SHAPE, config)


def test_deterministic_particles_bounds_and_dt():
    pools = [ParticlePool(12), ParticlePool(12)]
    for p in pools:
        for _ in range(200):
            p.update(0.02, QUAD, SHAPE, "low", 1, True)
        assert len(p.items) <= QUALITY["low"][0]
    assert len(pools[0].items) > 0
    for a, b in zip(pools[0].items, pools[1].items):
        assert np.allclose(a.position, b.position)
    before = [p.age for p in pools[0].items]
    pools[0].update(-20, None, SHAPE, "low", 1, False)
    assert before == [p.age for p in pools[0].items]
    pools[0].update(1000, None, SHAPE, "low", 1, False)
    assert all(p.age < 0.4 for p in pools[0].items)


def test_phase_time_independence():
    c = Config()
    a, b = PortalEffect(), PortalEffect()
    advance(a, c, 0.02, 51)
    advance(b, c, 0.025, 41)
    assert a.phase == pytest.approx(b.phase, abs=0.001)
    assert a.opacity == b.opacity == 1


def test_lifecycle_closing_no_spawn_and_cleanup():
    c = Config()
    effect = PortalEffect()
    effect.update(QUAD, 0, SHAPE, c)
    assert effect.opacity == 0
    advance(effect, c)
    assert effect.state == "ACTIVE"
    count = len(effect.pool.items)
    effect.update(None, 1, SHAPE, c)
    assert effect.state == "CLOSING"
    assert len(effect.pool.items) <= count
    effect.update(None, 1.151, SHAPE, c)
    assert effect.state == "HIDDEN" and not effect.pool.items and effect.polygon is None


def test_resume_and_large_jump():
    effect = PortalEffect()
    c = Config()
    advance(effect, c)
    effect.update(None, 1, SHAPE, c)
    effect.update(None, 1.05, SHAPE, c)
    opacity = effect.opacity
    effect.update(QUAD, 1.06, SHAPE, c)
    assert effect.opacity == pytest.approx(opacity)
    effect.update(QUAD + 1000, 1.07, SHAPE, c)
    assert not effect.pool.items and effect.opacity == 0


def test_union_masks_and_saturation():
    c = Config(effect_intensity=1)
    effect = PortalEffect()
    advance(effect, c)
    source = np.full(SHAPE, 250, np.uint8)
    mask = polygon_mask(SHAPE, QUAD)
    filtered = compose_filter(source, mask, "purple")
    output, decoration = decorate(filtered, effect, c)
    assert np.array_equal(source[(mask == 0) & (decoration == 0)], output[(mask == 0) & (decoration == 0)])
    assert output.max() <= 255
    assert np.all(output.astype(int) >= filtered.astype(int))


def test_reduced_motion_disabled_zero_and_empty_roi():
    effect = PortalEffect()
    c = Config(reduced_motion=True)
    advance(effect, c)
    assert effect.phase == 0 and not effect.pool.items
    for changed in [replace(c, effects=False), replace(c, effect_intensity=0)]:
        effect.update(QUAD, 2, SHAPE, changed)
        assert effect.state == "HIDDEN"
        source = np.ones(SHAPE, np.uint8)
        output, mask = decorate(source, effect, changed)
        assert np.array_equal(output, source) and not mask.any()
    effect.polygon = QUAD
    effect.opacity = 1
    output, mask = decorate(np.zeros((0, 0, 3), np.uint8), effect, c)
    assert output.size == mask.size == 0


def test_screen_edges_and_filter_with_effect_off():
    c = Config(effects=False)
    source = np.full(SHAPE, 80, np.uint8)
    mask = polygon_mask(SHAPE, QUAD)
    filtered = compose_filter(source, mask, "thermal")
    effect = PortalEffect()
    effect.update(QUAD, 0, SHAPE, c)
    output, _ = decorate(filtered, effect, c)
    assert np.array_equal(output, filtered)
    effect = PortalEffect()
    advance(effect, replace(c, effects=True))
    effect.polygon = QUAD - 100
    output, _ = decorate(source, effect, replace(c, effects=True))
    assert output.shape == source.shape
