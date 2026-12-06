import numpy as np

from .particles import ParticlePool


class PortalEffect:
    def __init__(self, seed=42):
        self.pool = ParticlePool(seed)
        self.reset()

    def reset(self):
        self.state = "HIDDEN"
        self.opacity = 0.0
        self.phase = 0.0
        self.inner_phase = 0.0
        self.stable_since = None
        self.lost_at = None
        self.last_time = None
        self.polygon = None
        self.pool.clear()

    def update(self, polygon, now, shape, config):
        if not config.effects or config.effect_intensity == 0:
            self.reset()
            return
        dt = 0 if self.last_time is None else max(0, min(0.05, now - self.last_time))
        self.last_time = now
        if polygon is not None:
            if (
                self.polygon is not None
                and np.linalg.norm(polygon.mean(0) - self.polygon.mean(0)) > shape[0] * 0.25
            ):
                self.reset()
                self.last_time = now
            self.polygon = polygon.copy()
            self.lost_at = None
            if self.stable_since is None:
                self.stable_since = now
            if now - self.stable_since >= 0.1:
                self.state = "OPENING" if self.opacity < 1 else "ACTIVE"
                self.opacity = min(1, self.opacity + dt / 0.25)
                if self.opacity >= 1:
                    self.state = "ACTIVE"
        else:
            self.stable_since = None
            if self.lost_at is None:
                self.lost_at = now
                self.closing_opacity = self.opacity
            self.state = "CLOSING"
            self.opacity = self.closing_opacity * max(0, 1 - (now - self.lost_at) / 0.15)
            if now - self.lost_at >= 0.15:
                self.reset()
                return
        if not config.reduced_motion:
            self.phase = (self.phase + dt * config.rotation_speed) % 1
            self.inner_phase = (self.inner_phase - dt * config.rotation_speed * 2 / 3) % 1
        else:
            self.pool.clear()
        self.pool.update(
            dt,
            self.polygon,
            shape,
            config.quality,
            config.effect_intensity,
            polygon is not None and self.opacity > 0 and not config.reduced_motion,
        )
