"""Aynı sentetik 720p akışında efekt açık/kapalı CPU süreleri; FPS garantisi değildir."""

import json
import platform
import time
from dataclasses import replace

from sanctum_filter.config import Config
from sanctum_filter.rendering import Processor

results = []
for effects in (False, True):
    for quality in ("low", "medium", "high") if effects else ("medium",):
        config = Config(demo=True, effects=effects, quality=quality)
        processor = Processor(config)
        processor.open()
        totals = {}
        started = time.perf_counter()
        maximum = 0
        try:
            for i in range(100):
                result = processor.step(replace(config), now=processor.started + i / 30)
                maximum = max(maximum, len(processor.effect.pool.items))
                if i >= 10:
                    for key, value in result.timings.items():
                        totals[key] = totals.get(key, 0) + value
        finally:
            processor.close()
        results.append(
            {
                "effects": effects,
                "quality": quality,
                "resolution": "1280x720",
                "frames": 100,
                "mean_ms_after_10_warmup": {k: round(v / 90, 3) for k, v in totals.items()},
                "max_live_particles": maximum,
                "wall_s": round(time.perf_counter() - started, 3),
            }
        )
print(
    json.dumps(
        {"platform": platform.platform(), "python": platform.python_version(), "results": results}, indent=2
    )
)
