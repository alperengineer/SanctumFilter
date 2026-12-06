"""1080p sentetik karelerde aktarım dahil GPU/CPU filtre ve tam portal karşılaştırması."""

import json
import statistics
import time
from dataclasses import replace

import numpy as np

from sanctum_filter.acceleration import MODES, OpenCLProcessor
from sanctum_filter.config import Config
from sanctum_filter.filters import compose_filter
from sanctum_filter.rendering import Processor


def measure(operation, count=30):
    values = []
    for i in range(count + 5):
        started = time.perf_counter()
        operation()
        elapsed = (time.perf_counter() - started) * 1000
        if i >= 5:
            values.append(elapsed)
    return round(statistics.median(values), 3)


def main():
    gpu = OpenCLProcessor()
    source = np.random.default_rng(1).integers(0, 256, (1080, 1920, 3), dtype=np.uint8)
    mask = np.zeros(source.shape[:2], np.uint8)
    mask[200:880, 300:1620] = 255
    results = []
    try:
        for name in MODES:
            results.append(
                {
                    "filter": name,
                    "cpu_ms": measure(lambda: compose_filter(source, mask, name)),
                    "gpu_ms": measure(lambda: gpu.compose(source, mask, name)),
                }
            )
        pipelines = []
        for backend in ("cpu", "opencl", "auto"):
            config = Config(demo=True, width=1920, height=1080, processing_backend=backend)
            processor = Processor(config)
            processor.open()
            totals = []
            try:
                for i in range(45):
                    start = time.perf_counter()
                    processor.step(replace(config), now=processor.started + i / 30)
                    if i >= 10:
                        totals.append((time.perf_counter() - start) * 1000)
            finally:
                processor.close()
            pipelines.append({"backend": backend, "median_frame_ms": round(statistics.median(totals), 3)})
        print(
            json.dumps(
                {
                    "device": gpu.name,
                    "resolution": "1920x1080",
                    "filter_medians": results,
                    "full_demo_pipeline": pipelines,
                },
                indent=2,
            )
        )
    finally:
        gpu.close()


if __name__ == "__main__":
    main()
