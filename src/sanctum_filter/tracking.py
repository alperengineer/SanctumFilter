"""MediaPipe Tasks adaptörü ve konuma göre kararlı el eşleme."""

import time
from itertools import permutations
from pathlib import Path

import cv2
import numpy as np


class HandTracker:
    def __init__(self, alpha=0.45):
        self.alpha = alpha
        self.previous = {}
        self.raw = {}
        self.next_id = 0

    def reset(self):
        self.previous.clear()
        self.raw.clear()

    def handedness(self, identity):
        """Son karede bu kimlikle eşleşen MediaPipe etiketi."""
        return self.previous[identity][1]

    def update(self, detections):
        valid = [
            (np.asarray(p, dtype=np.float32), label)
            for p, label in detections
            if np.asarray(p).shape == (21, 2) and np.isfinite(p).all()
        ][:2]
        if not valid:
            self.reset()
            return {}
        old_ids = list(self.previous)
        matches = {}
        # İki ele kadar tüm atamaları değerlendir; liste sırasına güvenme.
        if old_ids:
            count = min(len(old_ids), len(valid))
            options = []
            for ids in permutations(old_ids, count):
                for indices in permutations(range(len(valid)), count):
                    cost = sum(
                        np.linalg.norm(self.previous[i][0][0] - valid[j][0][0])
                        + (0.02 if self.previous[i][1] != valid[j][1] else 0)
                        for i, j in zip(ids, indices)
                    )
                    options.append((cost, list(zip(ids, indices))))
            for identity, index in min(options, key=lambda x: x[0])[1]:
                if np.linalg.norm(self.previous[identity][0][0] - valid[index][0][0]) < 0.30:
                    matches[index] = identity
        result = {}
        raw = {}
        for index, (points, label) in enumerate(valid):
            identity = matches.get(index)
            if identity is None:
                identity = self.next_id
                self.next_id += 1
            else:
                points = self.alpha * points + (1 - self.alpha) * self.previous[identity][0]
            raw[identity] = valid[index][0].copy()
            result[identity] = (points.copy(), label)
        self.previous = result
        self.raw = raw
        return {identity: p for identity, (p, _) in result.items()}


class MediaPipeDetector:
    def __init__(self, model, backend="cpu"):
        from .model import verify_model

        verify_model(Path(model))
        import mediapipe as mp

        self.mp = mp
        self.backend = backend
        options = mp.tasks.vision.HandLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(
                model_asset_path=str(model),
                delegate=mp.tasks.BaseOptions.Delegate.GPU
                if backend == "gpu"
                else mp.tasks.BaseOptions.Delegate.CPU,
            ),
            running_mode=mp.tasks.vision.RunningMode.VIDEO,
            num_hands=2,
        )
        self.landmarker = mp.tasks.vision.HandLandmarker.create_from_options(options)
        self.timestamp = -1

    def detect(self, frame):
        self.timestamp = max(self.timestamp + 1, int(time.monotonic() * 1000))
        image = self.mp.Image(
            image_format=self.mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        )
        try:
            result = self.landmarker.detect_for_video(image, self.timestamp)
        except Exception as exc:
            if self.backend == "gpu":
                raise RuntimeError(
                    "MediaPipe GPU kareyi işleyemedi. Bu sistemde takip için CPU seçin "
                    "(--tracking-backend cpu); OpenCL görüntü hızlandırması kullanılabilir."
                ) from exc
            raise
        return [
            (np.array([(p.x, p.y) for p in hand], np.float32), result.handedness[i][0].category_name)
            for i, hand in enumerate(result.hand_landmarks)
        ]

    def close(self):
        self.landmarker.close()
