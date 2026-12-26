"""GUI ve headless için ortak, kare/geometri eşleşmesini koruyan çekirdek."""

import time
from dataclasses import dataclass

import cv2
import numpy as np

from .acceleration import MODES, create_accelerator
from .config import FILTERS
from .effects.compositor import decorate
from .effects.heart import draw_heart
from .effects.portal import PortalEffect
from .effects.vanish import VanishEffect, VanishStatus
from .filters import compose_filter
from .geometry import order_quad, polygon_mask
from .gestures import FingerHeartGesture, PinchGesture, pinch_ratio
from .heart_demo import heart_demo
from .scene import LiveBackground, PersonSegmenter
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
    heart_hint: str = ""
    vanish: VanishStatus = VanishStatus()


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
        self.heart = FingerHeartGesture()
        self.effect = PortalEffect(config.seed)
        self.vanish = VanishEffect()
        self.segmenter = None
        self.scene = LiveBackground()
        self.sampled_at = None
        self.background_token = config.background_token
        self.vanish_token = config.vanish_token
        self.snap_preview = None
        self.previous = None
        self.index = 0
        self.started = time.monotonic()
        self.last_config = config
        self.reset_token = config.reset_token
        self.grid = None
        self.demo_background = None
        self.demo_epoch = None
        self.heart_preview = None

    def open(self):
        self.configure_accelerator(self.config.processing_backend)
        if self.config.is_demo:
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
        self.heart.reset()
        self.effect.reset()
        self.vanish.reset()
        self.scene.reset()
        self.sampled_at = None
        self.previous = None
        self.demo_epoch = None

    def close_segmenter(self):
        if self.segmenter is not None:
            segmenter, self.segmenter = self.segmenter, None
            segmenter.close()

    def live_background(self, frame, hands, now):
        if self.segmenter is None:
            self.segmenter = PersonSegmenter()
        if self.scene.plate is not None and self.scene.plate.shape != frame.shape:
            self.scene.reset()
            self.vanish.reset()
            self.sampled_at = None
        # Görünürken aralıklı öğren, geçişte ve gizliyken her kareyi işle.
        if (
            self.sampled_at is None
            or now - self.sampled_at >= 0.12
            or self.vanish.hidden
            or self.vanish.transition is not None
        ):
            confidence = self.segmenter.detect(frame, now)
            self.scene.update(frame, confidence, hands, now)
            self.sampled_at = now
        return self.scene.plate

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
        if self.demo_epoch is None:
            self.demo_epoch = now
        t = now - self.demo_epoch
        # Demoda kısa takip kaybı, kapanışı ve yeniden açılışı da gösterir.
        if not self.config.reduced_motion and t % 5 >= 4.5:
            return frame, None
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
        if config.invisible != self.last_config.invisible:
            self.close_segmenter()
            self.reset()
        elif config.mirror != self.last_config.mirror:
            self.reset()
        elif config.gestures != self.last_config.gestures:
            self.gesture.reset()
        self.last_config = config
        realtime = now is None
        now = time.monotonic() if realtime else now
        if realtime and config.is_demo and config.headless:
            now = self.index / config.fps
        timings = {}
        start = time.perf_counter()
        debug_points = []
        heart_hand = None
        snap_hand = None
        live_mode = config.invisible and not config.is_demo
        toggle = config.vanish_token != self.vanish_token
        self.vanish_token = config.vanish_token
        if config.demo_snap:
            from .snap_demo import snap_demo

            if self.snap_preview is None:
                self.snap_preview = snap_demo(config.width, config.height, config.seed)
            frame, background = self.snap_preview
            hands, polygon = 0, None
            if self.demo_epoch is None:
                self.demo_epoch = now
                self.vanish.background = background
            phase = (now - self.demo_epoch) % 6
            toggle = self.vanish.hidden != (1.2 <= phase < 4.2)
        elif config.demo_heart:
            if self.heart_preview is None:
                self.heart_preview = heart_demo(config.width, config.height)
            frame, sample = self.heart_preview
            hands, polygon = 0, None
            heart_hand = (0, sample, sample, "Right")
        elif config.demo:
            frame, points = self.demo_frame(now)
            hands = 0
            polygon = (
                order_quad(points, frame.shape[1], frame.shape[0], self.previous)
                if points is not None
                else None
            )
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
            if config.background_token != self.background_token:
                self.background_token = config.background_token
                if not live_mode:
                    self.vanish.capture(now)
            if config.gestures and not (self.vanish.hidden or self.vanish.status.busy):
                if self.gesture.update(
                    [pinch_ratio(p * [frame.shape[1], frame.shape[0]]) for p in raw_points], now
                ):
                    config.filter = FILTERS[(FILTERS.index(config.filter) + 1) % len(FILTERS)]
            else:
                self.gesture.reset()
            size = np.array([frame.shape[1] - 1, frame.shape[0] - 1])
            debug_points = [np.clip(p, 0, 1) * size for p in normalized]
            if hands == 1:
                identity = next(iter(tracked))
                snap_hand = (identity, raw_points[0] * size)
                heart_hand = (
                    identity,
                    raw_points[0] * size,
                    debug_points[0],
                    self.tracker.handedness(identity),
                )
            points = np.array([p[i] for p in debug_points for i in (4, 8)])
            polygon = (
                order_quad(points, frame.shape[1], frame.shape[0], self.previous) if hands == 2 else None
            )
        if live_mode or self.vanish.deadline is not None or self.vanish.background is not None:
            background = self.live_background(frame, debug_points, now) if live_mode else None
            detected = time.perf_counter()
            replacement = self.vanish.update(
                frame, now, config, snap_hand, toggle=toggle, hands=hands, live_background=background
            )
            if replacement is not None:
                # Takip orijinal karede sürer. Gizliyken noktalar ve önceki efektler görünmez.
                self.heart.reset()
                self.gesture.reset()
                self.effect.reset()
                self.previous = None
                self.index += 1
                empty = np.zeros(frame.shape[:2], np.uint8)
                timings = {
                    "detection_ms": (detected - start) * 1000,
                    "filter_ms": 0.0,
                    "effects_ms": (time.perf_counter() - detected) * 1000,
                }
                return FrameResult(
                    replacement,
                    config.filter,
                    hands,
                    "Şıklatma",
                    timings,
                    empty,
                    empty,
                    [],
                    config.is_demo,
                    backend="CPU",
                    vanish=self.vanish.status,
                )
        heart_age = None
        if heart_hand is not None and config.heart_enabled:
            identity, raw, visual, handedness = heart_hand
            heart_age = self.heart.update(identity, raw, now, handedness=handedness)
        else:
            self.heart.reset()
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
        if heart_age is not None:
            draw_heart(output, decoration, visual, heart_age, config)
        timings["effects_ms"] = (time.perf_counter() - start) * 1000
        self.index += 1
        return FrameResult(
            output,
            config.filter,
            hands,
            "Kore kalbi" if self.heart.active else self.gesture.state,
            timings,
            mask,
            decoration,
            debug_points,
            config.is_demo,
            heart_hint=self.heart.hint,
            vanish=self.vanish.status,
            backend=(
                "CPU | GPU hazır"
                if self.accelerator and config.processing_backend == "auto" and not filter_on_gpu
                else self.backend
            )
            + (" | Filtre CPU" if self.accelerator and not filter_on_gpu else "")
            + (" | Takip " + config.tracking_backend.upper() if not config.is_demo else ""),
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
                    try:
                        self.close_segmenter()
                    finally:
                        self.reset()
