"""GUI ve headless için ortak, kare/geometri eşleşmesini koruyan çekirdek."""

import time
from dataclasses import dataclass

import cv2
import numpy as np

from .acceleration import MODES, create_accelerator
from .config import FILTERS
from .effects.compositor import decorate
from .effects.portal import PortalEffect
from .filters import compose_filter
from .geometry import order_quad, polygon_mask
from .gestures import PinchGesture, pinch_ratio
from .tracking import HandTracker


@dataclass
class FrameResult:
    frame: np.ndarray
    filter: str
    hands: int
    gesture: str
    timings: dict
    filter_mask: np.ndarray
    decoration_mask: np.ndarray
    debug_points: list
    demo: bool
    revision: int = 0
    backend: str = "CPU"


class Processor:
    def __init__(self, config, source_factory=None, detector_factory=None, cancel=None):
        self.config = config
        self.source = None
        self.accelerator = None
        self.backend = "CPU"
        self.backend_mode = "cpu"
        self.detector = None
        self.source_factory = source_factory
        self.detector_factory = detector_factory
        self.cancel = cancel
        self.tracker = HandTracker(config.smoothing)
        self.gesture = PinchGesture()
        self.effect = PortalEffect(config.seed)
        self.previous = None
        self.index = 0
        self.started = time.monotonic()
        self.last_config = config
        self.reset_token = config.reset_token
        self.grid = None
        self.demo_background = None

    def open(self):
        self.configure_accelerator(self.config.processing_backend)
        if self.config.demo:
            return
        from .camera import CameraSource
        from .tracking import MediaPipeDetector

        try:
            self.detector = (
                self.detector_factory(self.config.model)
                if self.detector_factory
                else MediaPipeDetector(self.config.model, backend=self.config.tracking_backend)
            )
            self.source = (
                self.source_factory(self.config)
                if self.source_factory
                else CameraSource(self.config, self.cancel)
            )
        except Exception:
            self.close()
            raise

    def configure_accelerator(self, mode):
        if self.accelerator is not None:
            self.accelerator.close()
            self.accelerator = None
        self.accelerator, self.backend = create_accelerator(mode)
        self.backend_mode = mode

    def reset(self):
        self.tracker.reset()
        self.gesture.reset()
        self.effect.reset()
        self.previous = None

    def demo_frame(self, now):
        w, h = self.config.width, self.config.height
        if self.grid is None or self.grid[0].shape != (h, w):
            self.grid = np.meshgrid(np.arange(w), np.arange(h))
        if self.demo_background is None or self.demo_background.shape[:2] != (h, w):
            x, y = self.grid
            frame = np.stack(
                [
                    35 + (x * 100 // w + y * 30 // h) % 140,
                    25 + (y * 130 // h) % 150,
                    30 + (x * 70 // w) % 100,
                ],
                axis=-1,
            ).astype(np.uint8)
            for i in range(1, 8):
                cv2.line(frame, (w * i // 8, 0), (w * i // 8, h), (65, 60, 58), 1)
                cv2.line(frame, (0, h * i // 8), (w, h * i // 8), (65, 60, 58), 1)
            cv2.circle(frame, (w // 2, h // 2), h // 4, (115, 155, 180), -1, cv2.LINE_AA)
            self.demo_background = frame
        frame = self.demo_background.copy()
        t = now - self.started
        base = np.array([[-0.24, -0.23], [0.22, -0.19], [0.26, 0.23], [-0.25, 0.20]])
        angle = 0.12 * np.sin(t)
        rotation = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
        points = (base @ rotation.T * (1 + 0.1 * np.sin(t * 0.8)) + 0.5) * [w, h]
        return frame, points.astype(np.float32)

    def step(self, config=None, now=None):
        config = config or self.config
        self.config = config
        if config.processing_backend != self.backend_mode:
            self.configure_accelerator(config.processing_backend)
        if config.reset_token != self.reset_token:
            self.reset()
            self.reset_token = config.reset_token
        if config.mirror != self.last_config.mirror or config.gestures != self.last_config.gestures:
            self.reset()
        self.last_config = config
        realtime = now is None
        now = time.monotonic() if realtime else now
        timings = {}
        start = time.perf_counter()
        debug_points = []
        if config.demo:
            frame, points = self.demo_frame(now)
            hands = 0
            polygon = order_quad(points, frame.shape[1], frame.shape[0], self.previous)
        else:
            frame = self.source.read()
            if frame is None:
                return None
            if config.mirror:
                frame = cv2.flip(frame, 1)
            self.tracker.alpha = config.smoothing
            tracked = self.tracker.update(self.detector.detect(frame))
            hands = len(tracked)
            normalized = list(tracked.values())
            raw_points = list(self.tracker.raw.values())
            if realtime:
                now = time.monotonic()
            if config.gestures:
                if self.gesture.update(
                    [pinch_ratio(p * [frame.shape[1], frame.shape[0]]) for p in raw_points], now
                ):
                    config.filter = FILTERS[(FILTERS.index(config.filter) + 1) % len(FILTERS)]
            else:
                self.gesture.reset()
            size = np.array([frame.shape[1] - 1, frame.shape[0] - 1])
            debug_points = [np.clip(p, 0, 1) * size for p in normalized]
            points = np.array([p[i] for p in debug_points for i in (4, 8)])
            polygon = (
                order_quad(points, frame.shape[1], frame.shape[0], self.previous) if hands == 2 else None
            )
        timings["detection_ms"] = (time.perf_counter() - start) * 1000
        self.previous = polygon
        start = time.perf_counter()
        mask = polygon_mask(frame.shape, polygon)
        filter_on_gpu = (
            self.accelerator is not None
            and config.filter in MODES
            and (
                config.processing_backend != "auto"
                or config.filter in ("purple", "sepia", "blur", "grayscale")
            )
        )
        output = (
            self.accelerator.compose(frame, mask, config.filter)
            if filter_on_gpu and mask.any()
            else compose_filter(frame, mask, config.filter)
        )
        timings["filter_ms"] = (time.perf_counter() - start) * 1000
        start = time.perf_counter()
        self.effect.update(polygon, now, frame.shape, config)
        output, decoration = decorate(
            output,
            self.effect,
            config,
            accelerator=self.accelerator if config.processing_backend == "opencl" else None,
        )
        timings["effects_ms"] = (time.perf_counter() - start) * 1000
        self.index += 1
        return FrameResult(
            output,
            config.filter,
            hands,
            self.gesture.state,
            timings,
            mask,
            decoration,
            debug_points,
            config.demo,
            backend=(
                "CPU | GPU hazır"
                if self.accelerator and config.processing_backend == "auto" and not filter_on_gpu
                else self.backend
            )
            + (" | Filtre CPU" if self.accelerator and not filter_on_gpu else "")
            + (" | Takip " + config.tracking_backend.upper() if not config.demo else ""),
        )

    def close(self):
        try:
            if self.source is not None:
                self.source.close()
                self.source = None
        finally:
            try:
                if self.detector is not None:
                    try:
                        self.detector.close()
                    finally:
                        self.detector = None
            finally:
                try:
                    if self.accelerator is not None:
                        self.accelerator.close()
                        self.accelerator = None
                finally:
                    self.reset()
