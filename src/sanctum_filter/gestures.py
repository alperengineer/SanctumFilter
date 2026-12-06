"""Uyku gerektirmeyen, monotonik zamanla çalışan pinch durum makinesi."""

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
