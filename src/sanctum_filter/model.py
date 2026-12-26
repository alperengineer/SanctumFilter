"""MediaPipe modellerinin sürüm ve bütünlük kontrolü."""

import hashlib
from pathlib import Path

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/1/hand_landmarker.task"
)
MODEL_VERSION = "float16/1"
MODEL_SHA256 = "fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1"
SELFIE_URL = (
    "https://storage.googleapis.com/mediapipe-models/image_segmenter/"
    "selfie_segmenter/float16/1/selfie_segmenter.tflite"
)
SELFIE_SHA256 = "191ac9529ae506ee0beefa6b2c945a172dab9d07d1e802a290a4e4038226658b"


def verify_model(path):
    hint = "Kurulum: python scripts/download_model.py; çevrimdışı: --model /yol/hand_landmarker.task"
    return _verify(path, MODEL_SHA256, hint)


def verify_selfie(path):
    return _verify(path, SELFIE_SHA256, "Kurulum için python scripts/download_model.py --selfie çalıştırın.")


def _verify(path, expected, hint):
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"Model bulunamadı: {path}. {hint}")
    with path.open("rb") as handle:
        digest = hashlib.file_digest(handle, "sha256").hexdigest()
    if digest != expected:
        raise ValueError(f"Model bozuk veya desteklenen float16/1 sürümü değil: {path}. {hint}")
    return path
