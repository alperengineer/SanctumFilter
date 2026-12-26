from dataclasses import dataclass

import numpy as np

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

    def update(self, dt, polygon, shape, quality, intensity, emit, *, burst=False):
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
        continuous = int(self.accumulator)
        self.accumulator -= continuous
        # Tek seferlik enerji, kare hızından bağımsız ve aynı canlı havuzuyla sınırlı.
        extra = round(rate * intensity * 0.50) if burst else 0
        count = min(continuous + extra, maximum - len(self.items))
        if count <= 0:
            return
        edges = np.roll(polygon, -1, axis=0) - polygon
        lengths = np.linalg.norm(edges, axis=1)
        if lengths.min() < 1e-6:
            return
        # Kenarları uzunluklarına göre örnekle. Buluşma anında her orta noktaya
        # küçük bir kıvılcım kümesi düşmesi için tabakalı örnekleme kullan.
        u = (np.arange(count) + self.rng.random(count)) / count
        indices = np.searchsorted(np.cumsum(lengths / lengths.sum()), u).clip(0, 3)
        fractions = self.rng.random(count)
        if extra:
            # Normal kıvılcımlar bütün çevreyi kullanmaya devam eder.
            self.rng.shuffle(indices)
            fractions[:extra] = self.rng.uniform(0.46, 0.54, min(extra, count))
        positions = polygon[indices] + edges[indices] * fractions[:, None]
        tangents = edges[indices] / lengths[indices, None]
        normals = tangents[:, ::-1] * [1, -1]
        speeds = self.rng.uniform(60, 200, (count, 1))
        drift = self.rng.uniform(-65, 65, (count, 1))
        speeds[:extra] *= 1.75
        drift[:extra] *= 2.55
        velocities = (normals * speeds + tangents * drift) * scale
        for i, (position, velocity) in enumerate(zip(positions, velocities)):
            if not (0 <= position[0] < w and 0 <= position[1] < h):
                continue
            spark = i < extra
            self.items.append(
                Particle(
                    position,
                    position.copy(),
                    velocity,
                    0,
                    self.rng.uniform(low, min(high, 0.32) if spark else high),
                    self.rng.uniform(1, 2.2) * scale,
                    (110, 220, 255) if spark else (31, 138, 255),
                )
            )
