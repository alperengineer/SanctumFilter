"""Kare kaydetmeden gerçek kamera çözünürlüğü ve okuma hızını raporlar."""

import argparse
import json
import time
from pathlib import Path

from sanctum_filter.camera import CameraSource
from sanctum_filter.config import Config


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera")
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--frames", type=int, default=30)
    args = parser.parse_args()
    camera = args.camera
    if camera is None:
        for path in Path("/sys/class/video4linux").glob("video*"):
            if "droidcam" in (path / "name").read_text().lower():
                camera = "/dev/" + path.name
                break
    if camera is None:
        parser.error("DroidCam aygıtı bulunamadı; --camera /dev/videoN belirtin.")
    if args.frames <= 0:
        parser.error("--frames pozitif olmalı")
    config = Config(camera=camera, width=args.width, height=args.height).validate()
    source = CameraSource(config)
    count = 0
    resolution = None
    start = None
    try:
        for _ in range(args.frames):
            frame = source.read()
            if frame is None:
                break
            count += 1
            resolution = [frame.shape[1], frame.shape[0]]
            if start is None:
                start = time.perf_counter()
        elapsed = time.perf_counter() - start if start is not None else 0
        print(
            json.dumps(
                {
                    "camera": camera,
                    "requested": [args.width, args.height],
                    "actual": resolution,
                    "frames": count,
                    "read_fps": (count - 1) / elapsed if elapsed > 0 else 0,
                    "backend": source.backend,
                    "saved_frames": 0,
                },
                ensure_ascii=False,
            )
        )
    finally:
        source.close()


if __name__ == "__main__":
    main()
