"""Boş kadraja geçiş ve geri dönüş. Kamera verileri yalnız bellekte kalır."""

import math
from dataclasses import dataclass

import cv2
import numpy as np

from ..gestures import SnapGesture

COUNTDOWN = 5
DURATION = 1.25


@dataclass(frozen=True)
class VanishStatus:
    message: str = ""
    ready: bool = False
    hidden: bool = False
    busy: bool = False


class Dissolve:
    """Değişen bölgelerden kopan parçaları geçiş süresince aynı yörüngelerde tut."""

    def __init__(self, live, background, config):
        rng = np.random.default_rng(config.seed)
        h, w = live.shape[:2]
        scale = min(1, 640 / max(w, h))
        width, height = max(1, round(w * scale)), max(1, round(h * scale))
        size = (width, height)
        small = cv2.resize(live, size, interpolation=cv2.INTER_AREA)
        plate = cv2.resize(background, size, interpolation=cv2.INTER_AREA)
        difference = cv2.absdiff(small, plate).max(axis=2)
        self.foreground = cv2.GaussianBlur(difference, (5, 5), 0)
        # Ortam ışığındaki küçük değişimlerin tüm kadrajı parlatmasını önle.
        self.foreground = np.clip((self.foreground.astype(np.float32) - 18) / 46, 0, 1)
        rows, cols = np.nonzero(self.foreground > 0.35)
        y, x = np.ogrid[:height, :width]
        slope = 0.7 * y / height + 0.3 * (1 - x / width)
        # Geçişi boş alanlara harcamadan değişen bölgenin tamamına yay.
        low, high = np.percentile(slope[rows, cols], [2, 98]) if len(rows) else (0, 1)
        field = 0.10 + 0.68 * (slope - low) / max(high - low, 0.2)
        for spacing, weight in ((46, 0.20), (12, 0.12), (3, 0.075), (1, 0.06)):
            noise = rng.random((1 + height // spacing, 1 + width // spacing), dtype=np.float32)
            field += weight * (cv2.resize(noise, size, interpolation=cv2.INTER_CUBIC) - 0.5)
        self.field = np.clip(field, 0.045, 0.85).astype(np.float32)
        count = min(len(rows), {"low": 600, "medium": 1500, "high": 2800}[config.quality])
        choice = rng.choice(len(rows), count, replace=False)
        rows, cols = rows[choice], cols[choice]
        self.start = self.field[rows, cols]
        self.base = np.column_stack((cols * w / width, rows * h / height))
        self.speed = rng.uniform([0.08, -0.30], [0.43, -0.04], (count, 2)) * h
        self.twist = rng.uniform(0, 2 * np.pi, count)
        self.life = np.minimum(rng.uniform(0.13, 0.36, count), 1 - self.start)
        self.color = small[rows, cols].astype(np.float32)
        self.color[::4] = (78, 176, 255)

    def render(self, live, background, amount, intensity):
        h, w = live.shape[:2]
        delta = self.field - amount
        alpha = np.clip(0.5 + delta * 13, 0, 1)
        alpha = cv2.resize(alpha, (w, h))
        output = cv2.blendLinear(live, background, alpha, 1 - alpha)
        heat = np.maximum(0, 1 - np.abs(delta) * 30) * self.foreground * intensity
        glow = (heat[:, :, None] * np.array([48, 147, 255], np.float32)).astype(np.uint8)
        cv2.add(output, cv2.resize(glow, (w, h)), dst=output)

        age = amount - self.start
        active = (age > 0) & (age < self.life)
        age = age[active]
        phase = self.twist[active]
        pos = self.base[active] + self.speed[active] * age[:, None]
        pos[:, 0] += np.sin(phase + age * 24) * age * h * 0.047
        pos[:, 1] += (0.2 * age**2 + np.cos(phase + age * 20) * age * 0.06) * h
        fade = (1 - age / self.life[active]) * intensity
        # Birkaç piksel genişliğindeki korları tek dizi işlemiyle çiz.
        span = min(4, max(1, round(h / 380)))
        dx, dy = np.meshgrid(np.arange(span), np.arange(span))
        coords = pos.astype(int)[:, None, :] + np.column_stack((dx.ravel(), dy.ravel()))
        x, y = coords.reshape(-1, 2).T
        valid = (x >= 0) & (x < w) & (y >= 0) & (y < h)
        x, y = x[valid], y[valid]
        colors = self.color[active].repeat(span**2, axis=0)[valid]
        opacity = fade.repeat(span**2)[valid, None]
        output[y, x] = colors * opacity + output[y, x] * (1 - opacity)
        return output


class VanishEffect:
    """Sabit veya canlı arka plan üzerinde şıklatmayla görünürlüğü değiştir."""

    def __init__(self):
        self.snap = SnapGesture()
        self.reset()

    def reset(self):
        self.snap.reset()
        self.deadline = None
        self.background = None
        self.transition = None
        self.dust = None
        self.hidden = False
        self.status = VanishStatus()

    def capture(self, now):
        self.reset()
        self.deadline = now + COUNTDOWN

    def update(self, frame, now, config, hand=None, *, toggle=False, hands=0, live_background=None):
        """Normal işlemeye devam etmek için None, efekt etkinse son görüntüyü döndür."""
        if self.background is not None and self.background.shape != frame.shape:
            self.reset()
        if self.deadline is not None:
            remaining = math.ceil(self.deadline - now)
            if remaining > 0 or hands:
                message = (
                    f"Kadrajdan çıkın • {remaining} sn" if remaining > 0 else "Ellerinizi kadrajdan çıkarın"
                )
                self.status = VanishStatus(message, busy=True)
                return frame
            self.background = frame.copy()
            self.deadline = None
        target = live_background if live_background is not None else self.background
        if target is None:
            if config.invisible and not config.is_demo:
                self.status = VanishStatus("Yüzünüz ve arka planın bir bölümü görünsün.")
            return None

        if self.transition is None:
            if hand is None:
                self.snap.reset()
            elif self.snap.update(*hand, now):
                toggle = True
            if toggle:
                self.snap.reset()
                self.transition = now
                self.duration = 0.18 if config.reduced_motion else DURATION
                if not config.reduced_motion and config.effects and config.effect_intensity:
                    self.dust = Dissolve(frame, target, config)

        if self.transition is not None:
            progress = max(0, (now - self.transition) / self.duration)
            if progress < 1:
                self.status = VanishStatus(
                    "Geri dönüyorsunuz" if self.hidden else "Kayboluyorsunuz", busy=True
                )
                amount = 1 - progress if self.hidden else progress
                if (
                    self.dust is not None
                    and config.effects
                    and not config.reduced_motion
                    and config.effect_intensity
                ):
                    return self.dust.render(frame, target, amount, config.effect_intensity)
                return cv2.addWeighted(frame, 1 - amount, target, amount, 0)
            self.hidden = not self.hidden
            self.transition = None
            self.dust = None

        if self.hidden:
            self.status = VanishStatus(
                "Arka plan gösteriliyor. Takip açık. Dönmek için şıklatın veya V tuşuna basın.",
                ready=True,
                hidden=True,
            )
            # Canlı arka plan tamponu bir sonraki karede güncellenir.
            return target.copy() if live_background is not None else target
        hint = "Şimdi şıklatın" if self.snap.armed else "Hazır • Başparmak ve orta parmağı birleştirin"
        self.status = VanishStatus(hint, ready=True)
        return None
