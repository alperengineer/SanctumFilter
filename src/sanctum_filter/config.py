"""CLI ve kullanıcı ayarlarından bağımsız doğrulanmış yapılandırma."""

import argparse
from dataclasses import asdict, dataclass, fields
from pathlib import Path

FILTER_LABELS = {
    "thermal": "Termal",
    "purple": "Mor",
    "grayscale": "Gri ton",
    "original": "Doğal",
    "blur": "Bulanıklaştırma",
    "pixelate": "Mozaik / pikselleştirme",
    "sepia": "Sepya / eski fotoğraf",
    "negative": "Negatif renkler",
    "edges": "Kenar çizgileri",
    "sketch": "Karakalem",
    "cartoon": "Çizgi film",
    "sharpen": "Keskinleştirme",
    "emboss": "Kabartma",
    "rainbow": "Gökkuşağı renk haritası",
}
FILTERS = tuple(FILTER_LABELS)
QUALITIES = ("low", "medium", "high")
ROOT = Path(__file__).resolve().parents[2]


@dataclass
class Config:
    camera: str = "0"
    input: str | None = None
    demo: bool = False
    demo_heart: bool = False
    demo_snap: bool = False
    model: str = str(ROOT / "models/hand_landmarker.task")
    width: int = 1280
    height: int = 720
    fps: float = 30.0
    filter: str = "thermal"
    mirror: bool = True
    gestures: bool = True
    finger_heart: bool = True
    invisible: bool = False
    debug: bool = False
    headless: bool = False
    max_frames: int = 0
    quality: str = "medium"
    effects: bool = True
    reduced_motion: bool = False
    effect_intensity: float = 0.7
    rotation_speed: float = 0.18
    processing_backend: str = "cpu"
    tracking_backend: str = "cpu"
    smoothing: float = 0.45
    seed: int = 42
    reset_token: int = 0
    background_token: int = 0
    vanish_token: int = 0

    @property
    def is_demo(self):
        return self.demo or self.demo_heart or self.demo_snap

    @property
    def heart_enabled(self):
        return self.finger_heart and self.effects and self.effect_intensity > 0

    def validate(self):
        for name in ("width", "height", "fps"):
            if not 0 < getattr(self, name) <= 8192:
                raise ValueError(f"{name}: pozitif ve en fazla 8192 olmalı")
        if self.filter not in FILTERS or self.quality not in QUALITIES:
            raise ValueError("Geçersiz filtre/kalite")
        for name in ("effect_intensity", "rotation_speed", "smoothing"):
            if not 0 <= getattr(self, name) <= 1:
                raise ValueError(f"{name}: 0–1 aralığında olmalı")
        if self.tracking_backend not in ("cpu", "gpu"):
            raise ValueError("Geçersiz takip backend seçimi")
        if self.processing_backend not in ("cpu", "opencl", "auto"):
            raise ValueError("Geçersiz işleme backend seçimi")
        if self.max_frames < 0:
            raise ValueError("max-frames negatif olamaz")
        return self


SAVED = (
    "filter",
    "quality",
    "effect_intensity",
    "rotation_speed",
    "reduced_motion",
    "mirror",
    "finger_heart",
    "invisible",
    "processing_backend",
    "tracking_backend",
)


def read_settings(settings):
    defaults = Config()
    result = {}
    for name in SAVED:
        value = settings.value(name, getattr(defaults, name))
        try:
            default = getattr(defaults, name)
            if isinstance(default, bool):
                if str(value).lower() not in ("true", "false", "1", "0"):
                    raise ValueError("bool")
                value = str(value).lower() in ("true", "1")
            else:
                value = type(default)(value)
            candidate = Config(**{name: value})
            candidate.validate()
            result[name] = value
        except (ValueError, TypeError):
            result[name] = getattr(defaults, name)
    return result


def parse_args(argv=None):
    parser = argparse.ArgumentParser(prog="SanctumFilter", description="Ellerinle başka bir görünüm aç.")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--camera")
    source.add_argument("--input")
    source.add_argument("--demo", action="store_true", default=None)
    source.add_argument("--demo-heart", action="store_true", default=None, help="Kamerasız Kore kalbi demosu")
    source.add_argument("--demo-snap", action="store_true", default=None, help="Kamerasız kaybolma demosu")
    parser.add_argument("--finger-heart", action=argparse.BooleanOptionalAction, help="Tek elle Kore kalbi")
    parser.add_argument(
        "--invisible", action=argparse.BooleanOptionalAction, help="Kadrajdan çıkmadan kaybol"
    )
    for name, kind in [
        ("model", str),
        ("width", int),
        ("height", int),
        ("fps", float),
        ("max-frames", int),
        ("seed", int),
        ("effect-intensity", float),
        ("rotation-speed", float),
        ("smoothing", float),
    ]:
        parser.add_argument("--" + name, type=kind, default=None)
    parser.add_argument("--filter", choices=FILTERS)
    parser.add_argument("--quality", choices=QUALITIES)
    parser.add_argument("--tracking-backend", choices=("cpu", "gpu"))
    parser.add_argument("--processing-backend", choices=("cpu", "opencl", "auto"))
    for option, dest in [("no-mirror", "mirror"), ("no-gestures", "gestures"), ("no-effects", "effects")]:
        parser.add_argument("--" + option, dest=dest, action="store_false", default=None)
    for name in ("headless", "debug", "reduced-motion"):
        parser.add_argument("--" + name, action="store_true", default=None)
    explicit = {k: v for k, v in vars(parser.parse_args(argv)).items() if v is not None}
    try:
        Config(**explicit).validate()
    except ValueError as exc:
        parser.error(str(exc))
    return explicit


def merge_config(explicit, saved=None):
    valid = {f.name for f in fields(Config)}
    return Config(
        **{k: v for k, v in {**asdict(Config()), **(saved or {}), **explicit}.items() if k in valid}
    ).validate()
