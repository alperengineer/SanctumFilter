"""Kişiyi maskeleyerek sabit kameranın gördüğü arka planı bellekte birleştir."""

import cv2
import numpy as np

from .config import ROOT
from .model import verify_selfie


class PersonSegmenter:
    def __init__(self):
        path = verify_selfie(ROOT / "models/selfie_segmenter.tflite")
        import mediapipe as mp

        self.mp = mp
        vision = mp.tasks.vision
        options = vision.ImageSegmenterOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=str(path)),
            running_mode=vision.RunningMode.VIDEO,
            output_category_mask=False,
            output_confidence_masks=True,
        )
        self.task = vision.ImageSegmenter.create_from_options(options)
        self.timestamp = -1

    def detect(self, frame, now):
        # Model 256×256 kullanır. Tam çözünürlükte yalnız arka planı tut.
        small = cv2.resize(frame, (256, 256), interpolation=cv2.INTER_AREA)
        image = self.mp.Image(
            image_format=self.mp.ImageFormat.SRGB, data=cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
        )
        self.timestamp = max(self.timestamp + 1, int(now * 1000))
        result = self.task.segment_for_video(image, self.timestamp)
        return result.confidence_masks[0].numpy_view().reshape(256, 256).copy()

    def close(self):
        self.task.close()


class LiveBackground:
    """Gerçek pikselleri koru, sadece hâlâ kapalı kalan alanı tahmin et."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.plate = None
        self.previous = None
        self.known = None
        self.last_fill = None
        self.dirty = False

    def update(self, frame, confidence, hands, now):
        h, w = frame.shape[:2]
        if self.plate is not None and self.plate.shape != frame.shape:
            self.reset()
        # Tespit kaybolduğunda kişiyi yanlışlıkla arka plana yazma.
        if np.count_nonzero(confidence > 0.5) < confidence.size * 0.003:
            return self.plate

        person = np.uint8(confidence > 0.1) * 255
        mh, mw = person.shape
        # Hızla hareket eden parmakları el takibinden de maskele.
        for points in hands:
            coords = np.rint(points * [mw / w, mh / h]).astype(np.int32)
            cv2.fillConvexPoly(person, cv2.convexHull(coords), 255)
        person = cv2.morphologyEx(person, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        person = cv2.dilate(person, np.ones((13, 13), np.uint8))
        # Gövdenin içinde veya alt kenarla gövde arasında kalan boşluklar
        # kıyafet olabilir. Yalnız üstten veya yanlardan erişilen zemini öğren.
        exterior = cv2.copyMakeBorder(person, 1, 0, 1, 1, cv2.BORDER_CONSTANT, value=0)
        cv2.floodFill(exterior, None, (0, 0), 128)
        person[exterior[1:, 1:-1] != 128] = 255
        if self.plate is None:
            if cv2.countNonZero(person) == person.size:
                return None
            self.plate = np.zeros_like(frame)
            self.previous = person
            self.known = np.zeros_like(person)

        # Bir piksel ancak art arda iki ölçümde açıktaysa öğrenilir.
        clear = cv2.bitwise_not(cv2.bitwise_or(person, self.previous))
        self.previous = person
        uncovered = cv2.bitwise_and(clear, cv2.bitwise_not(self.known))
        self.dirty |= bool(cv2.countNonZero(uncovered))
        cv2.bitwise_or(self.known, clear, dst=self.known)
        visible = cv2.resize(clear, (w, h), interpolation=cv2.INTER_NEAREST)
        cv2.copyTo(frame, visible, self.plate)

        if self.dirty and (self.last_fill is None or now - self.last_fill >= 0.25):
            self._fill_unknown(w, h)
            self.last_fill = now
            self.dirty = False
        return self.plate

    def _fill_unknown(self, w, h):
        missing = cv2.bitwise_not(self.known)
        if not cv2.countNonZero(missing):
            return
        # Doldurma maliyetini ve ince doku titreşimini düşük çözünürlükle sınırla.
        scale = min(1, 160 / max(w, h))
        size = max(1, round(w * scale)), max(1, round(h * scale))
        mask = cv2.resize(missing, (w, h), interpolation=cv2.INTER_NEAREST)
        holes = cv2.resize(mask, size, interpolation=cv2.INTER_AREA)
        holes = np.uint8(holes > 0) * 255
        if cv2.countNonZero(holes) == holes.size:
            self.plate[mask != 0] = cv2.mean(self.plate, mask=cv2.bitwise_not(mask))[:3]
            return
        small = cv2.resize(self.plate, size, interpolation=cv2.INTER_AREA)
        fill = cv2.inpaint(small, holes, 3, cv2.INPAINT_NS)
        cv2.copyTo(cv2.resize(fill, (w, h)), mask, self.plate)
