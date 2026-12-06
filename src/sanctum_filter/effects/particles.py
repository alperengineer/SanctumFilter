from dataclasses import dataclass

import numpy as np

from ..geometry import perimeter_point

QUALITY = {"low": (80, 50, 0.15, 0.35), "medium": (180, 120, 0.20, 0.50), "high": (320, 220, 0.20, 0.65)}


@dataclass
class Particle:
    position: np.ndarray
    previous: np.ndarray
    velocity: np.ndarray
    age: float
    lifetime: float
    size: float
    color: tuple = (31, 138, 255)  # #FF8A1F RGB → BGR


class ParticlePool:
    def __init__(self, seed=42):
        self.rng = np.random.default_rng(seed)
        self.items = []
        self.accumulator = 0.0

    def clear(self):
        self.items.clear()
        self.accumulator = 0.0

    def update(self, dt, polygon, shape, quality, intensity, emit):
        dt = float(np.clip(dt, 0, 0.05)) if np.isfinite(dt) else 0.0
        h, w = shape[:2]
        maximum, rate, low, high = QUALITY[quality]
        scale = min(max(h / 720, 0.1), 3)
        alive = []
        for p in self.items:
            p.previous = p.position.copy()
            p.age += dt
            p.velocity[1] += 110 * scale * dt
            p.position += p.velocity * dt
            if p.age < p.lifetime and 0 <= p.position[0] < w and 0 <= p.position[1] < h:
                alive.append(p)
        self.items = alive[:maximum]
        if not emit or polygon is None:
            self.accumulator = 0
            return
        self.accumulator += rate * intensity * dt
        count = min(int(self.accumulator), maximum - len(self.items))
        self.accumulator -= int(self.accumulator)
        for _ in range(count):
            position, tangent = perimeter_point(polygon, self.rng.random())
            normal = np.array([tangent[1], -tangent[0]])
            velocity = (normal * self.rng.uniform(60, 200) + tangent * self.rng.uniform(-65, 65)) * scale
            self.items.append(
                Particle(
                    position.copy(),
                    position.copy(),
                    velocity,
                    0,
                    self.rng.uniform(low, high),
                    self.rng.uniform(1, 2.2) * scale,
                )
            )
