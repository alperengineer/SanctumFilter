#!/usr/bin/env python3
"""Resmi model dosyasını doğruladıktan sonra atomik olarak yerleştir."""

import argparse
import os
import sys
import tempfile
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from sanctum_filter.model import (
    MODEL_SHA256,
    MODEL_URL,
    MODEL_VERSION,
    SELFIE_SHA256,
    SELFIE_URL,
    verify_model,
    verify_selfie,
)


def download(destination, *, selfie=False):
    url, digest, verify = (
        (SELFIE_URL, SELFIE_SHA256, verify_selfie) if selfie else (MODEL_URL, MODEL_SHA256, verify_model)
    )
    destination = Path(destination)
    if destination.exists():
        try:
            verify(destination)
            print(f"Model zaten doğrulandı: {destination}")
            return
        except ValueError:
            print("Mevcut dosya doğrulanamadı; doğrulanmış yeni kopya indirilecek.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=destination.parent, suffix=".part", delete=False) as handle:
            temporary = Path(handle.name)
            with urllib.request.urlopen(url, timeout=60) as response:
                while chunk := response.read(1024 * 128):
                    handle.write(chunk)
            handle.flush()
            os.fsync(handle.fileno())
        verify(temporary)
        temporary.replace(destination)
        print(f"Model hazır: {destination}\nSürüm: {MODEL_VERSION}\nSHA-256: {digest}")
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selfie", action="store_true", help="Canlı görünmezlik için kişi ayırma modeli")
    parser.add_argument("--output")
    args = parser.parse_args()
    filename = "selfie_segmenter.tflite" if args.selfie else "hand_landmarker.task"
    try:
        download(args.output or Path(__file__).resolve().parents[1] / "models" / filename, selfie=args.selfie)
    except (OSError, ValueError) as exc:
        print(f"Model kurulamadı: {exc}", file=sys.stderr)
        raise SystemExit(1)
