"""Resmi Hand Landmarker float16 sürüm 1 dosyasının bütünlüğü."""

import hashlib
from pathlib import Path

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/1/hand_landmarker.task"
)
MODEL_VERSION = "float16/1"
MODEL_SHA256 = "fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1"


def verify_model(path):
    path = Path(path)
    hint = "Kurulum: python scripts/download_model.py; çevrimdışı: --model /yol/hand_landmarker.task"
    if not path.is_file():
        raise ValueError(f"Model bulunamadı: {path}. {hint}")
    with path.open("rb") as handle:
        digest = hashlib.file_digest(handle, "sha256").hexdigest()
    if digest != MODEL_SHA256:
        raise ValueError(f"Model bozuk veya desteklenen float16/1 sürümü değil: {path}. {hint}")
    return path
