"""Monotonik zamanla çalışan iki elli pinch ve tek elli Kore kalbi tanıma."""

import numpy as np


class PinchGesture:
    def __init__(self, close=0.25, release=0.40, stable=0.120, cooldown=0.700):
        self.close, self.release = close, release
        self.stable, self.cooldown = stable, cooldown
        self.reset()

    def reset(self):
        self.state = "WAIT_RELEASE"
        self.since = None
        self.last_trigger = float("-inf")

    def update(self, ratios, now):
        if len(ratios) != 2 or not np.isfinite(ratios).all():
            self.reset()
            return False
        released = all(r >= self.release for r in ratios)
        if self.state == "WAIT_RELEASE":
            if released and now - self.last_trigger >= self.cooldown:
                self.state = "OPEN"
            return False
        if self.state == "OPEN":
            if min(ratios) <= self.close:
                self.state, self.since = "PINCHED", now
            return False
        if released:
            self.state, self.since = "OPEN", None
        elif min(ratios) <= self.close and now - self.since >= self.stable:
            self.last_trigger, self.state = now, "WAIT_RELEASE"
            return True
        return False


def pinch_ratio(landmarks):
    palm = np.linalg.norm(landmarks[0] - landmarks[9])
    return float(np.linalg.norm(landmarks[4] - landmarks[8]) / max(palm, 1e-6))


def _heart_hint(points, handedness, relaxed):
    """Boş metin uygun poz, diğer sonuçlar kameradaki kullanıcıya yönlendirmedir."""
    p = np.asarray(points, dtype=float)
    if p.shape != (21, 2) or not np.isfinite(p).all():
        return "Elinizi kadraja alın"
    palm = np.linalg.norm(p[9] - p[0])
    if palm < 1:
        return "Bileğinizi de gösterin"
    p = (p - p[0]) / palm
    # Aynalamada hem yönlü alan hem Tasks etiketi tersine döner.
    direction = {"Right": 1, "Left": -1}.get(handedness, 0)
    area = direction * (p[5, 0] * p[17, 1] - p[5, 1] * p[17, 0])
    if area < 0.025:
        return "Elinizin sırtını kameraya çevirin"

    tips = (p[4] + p[8]) / 2
    reach = np.linalg.norm(tips)
    margin = 0.08 if relaxed else 0
    if reach < 1.12 - margin:
        return "Başparmak ve işaret uçlarını kaldırın"
    up = tips / reach
    heights = p @ up
    folded = heights[[12, 16, 20]]
    if np.any(folded > heights[[10, 14, 18]] + 0.17 + margin):
        return "Diğer üç parmağınızı kıvırın"
    if min(heights[4], heights[8]) < max(heights[5] + 0.12, folded.max() + 0.15) - margin:
        return "İki parmak ucunu da gösterin"

    # Uçlar çaprazlamanın iki farklı yönünde görünebilir. İşaret parmağı
    # öndeyken uçlar açılır, temas uçlarda değil başparmak eklemindedir.
    x = direction * (p @ [-up[1], up[0]])
    gap = np.linalg.norm(p[4] - p[8])
    spread = x[4] - x[8]
    if area >= 0.07 and spread > 0.025 - margin and gap <= 0.56 + margin:
        return ""
    if gap <= 0.82 + margin and x[8] - x[5] > 0.26 - margin and x[8] - x[6] > 0.10 - margin:
        # Başparmak IP ekleminin işaret parmağına en yakın izdüşümü.
        segment = p[8] - p[6]
        t = np.clip((p[3] - p[6]) @ segment / max(segment @ segment, 1e-6), 0, 1)
        separation = np.linalg.norm(p[3] - (p[6] + t * segment))
        if separation <= 0.32 + margin and abs(heights[8] - heights[4]) < 0.47 + margin:
            return ""
    return "İşaret ve başparmağınızı çaprazlayın"


def finger_heart_pose(points, handedness, *, relaxed=False):
    return not _heart_hint(points, handedness, relaxed)


class FingerHeartGesture:
    """Aynı elde kısa süre kararlı kalan pozu kabul et, kayıpta hemen temizle."""

    def __init__(self, stable=0.12):
        self.stable = stable
        self.reset()

    def reset(self):
        self.identity = None
        self.since = None
        self.active = False
        self.hint = ""

    def update(self, identity, points, now, *, handedness):
        if identity != self.identity:
            self.reset()
        hint = _heart_hint(points, handedness, self.active)
        if hint:
            self.reset()
            self.hint = hint
            return None
        if self.since is None:
            self.identity = identity
            self.since = now
        self.hint = "Kısa süre sabit tutun"
        elapsed = now - self.since
        self.active = elapsed >= self.stable
        return elapsed - self.stable if self.active else None


class SnapGesture:
    """Tek elde başparmak–orta parmak teması ve hemen ardından hızlı ayrılma."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.identity = None
        self.since = None
        self.armed = False
        self.last_touch = None
        self.touch_gap = 0.0
        self.middle_reach = 0.0

    def update(self, identity, points, now):
        if identity != self.identity:
            self.reset()
        if points is None or points.shape != (21, 2) or not np.isfinite(points).all():
            self.reset()
            return False
        palm = np.linalg.norm(points[9] - points[0])
        if palm < 5:
            self.reset()
            return False
        gap = np.linalg.norm(points[4] - points[12]) / palm
        reach = np.linalg.norm(points[12] - points[0]) / palm
        if gap < 0.32 and reach > 0.85:
            if self.since is None or now - self.last_touch > 0.20:
                self.identity = identity
                self.since = now
                self.armed = False
            self.last_touch = now
            self.touch_gap = gap
            self.middle_reach = reach
            self.armed = now - self.since >= 0.06
            return False
        if self.since is None:
            return False
        elapsed = now - self.last_touch
        if not self.armed or not 0 < elapsed <= 0.24:
            self.reset()
            return False
        # Orta parmak avuca inerken başparmak yukarıda kalır. Yalnız elin
        # kameraya yaklaşması ya da temasın yavaş bırakılması yeterli değildir.
        separation = gap - self.touch_gap
        if gap >= 0.48 and separation / elapsed >= 2.2 and self.middle_reach - reach >= 0.13:
            self.reset()
            return True
        return False
