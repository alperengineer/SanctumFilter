"""Dört köşenin yüklenmesi, kenarların buluşması ve ışığın dağılması."""

import numpy as np

from .particles import ParticlePool

STABLE = 0.100
OPENING = 0.250
CLOSING = 0.150


def smooth(value):
    value = min(1.0, max(0.0, value))
    return value * value * (3 - 2 * value)


class PortalEffect:
    def __init__(self, seed=42):
        self.pool = ParticlePool(seed)
        self.reset()

    def reset(self):
        self.state = "HIDDEN"
        self.opacity = 0.0
        self.open_time = 0.0
        self.dissolve = 0.0
        self.phase = 0.0
        self.inner_phase = 0.0
        self.stable_since = None
        self.lost_at = None
        self.last_time = None
        self.polygon = None
        self.pool.clear()

    @property
    def edge_progress(self):
        # İlk 45 ms yalnızca parmak uçları ışır.
        return smooth((self.open_time - 0.045) / (OPENING - 0.045))

    def update(self, polygon, now, shape, config):
        if not config.effects or config.effect_intensity == 0:
            self.reset()
            return
        if self.lost_at is not None and now - self.lost_at >= CLOSING - 1e-9:
            self.reset()
        if polygon is not None and self.polygon is not None:
            jump = np.linalg.norm(polygon.mean(0) - self.polygon.mean(0))
            if jump > shape[0] * 0.25:
                self.reset()
        dt = 0 if self.last_time is None else max(0, min(0.05, now - self.last_time))
        self.last_time = now
        burst = False
        rotation_dt = 0
        if polygon is None:
            if self.opacity <= 0:
                self.reset()
                return
            if self.lost_at is None:
                self.lost_at = now
                self.closing_opacity = self.opacity
                self.closing_dissolve = self.dissolve
            self.state = "CLOSING"
            fade = (now - self.lost_at) / CLOSING
            self.opacity = self.closing_opacity * (1 - fade)
            self.dissolve = self.closing_dissolve + (1 - self.closing_dissolve) * fade
        else:
            self.polygon = polygon.copy()
            if self.stable_since is None:
                self.stable_since = now
            if self.lost_at is not None:
                # Kısa kayıpta kaldığı yerden sürdür. Eski kıvılcımları tekrar üretme.
                self.lost_at = None
                dt = 0
            elapsed = now - self.stable_since - STABLE
            if elapsed < 0:
                return
            step = min(dt, elapsed)
            remaining = OPENING - self.open_time
            self.open_time = min(OPENING, self.open_time + step)
            self.dissolve = max(0, self.dissolve - step / CLOSING)
            self.opacity = min(1, self.opacity + step / 0.075)
            self.state = "OPENING"
            if remaining <= step + 1e-9:
                self.open_time = OPENING
                burst = remaining > 0
                rotation_dt = max(0, step - remaining)
                if self.opacity >= 1 and not self.dissolve:
                    self.state = "ACTIVE"
        if config.reduced_motion:
            self.pool.clear()
            return
        self.phase = (self.phase + rotation_dt * config.rotation_speed) % 1
        self.inner_phase = (self.inner_phase - rotation_dt * config.rotation_speed * 2 / 3) % 1
        self.pool.update(
            dt,
            self.polygon,
            shape,
            config.quality,
            config.effect_intensity,
            self.state == "ACTIVE",
            burst=burst,
        )
