"""Qt testlerini geçici ayar dizininde, yalnız bu alt süreçte offscreen çalıştır."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory(prefix="sanctum-test-") as directory:
    env = {
        **os.environ,
        "QT_QPA_PLATFORM": "offscreen",
        "XDG_CONFIG_HOME": directory,
        "MPLCONFIGDIR": directory,
    }
    raise SystemExit(
        subprocess.call(
            [sys.executable, "-m", "pytest", *sys.argv[1:]], env=env, cwd=Path(__file__).resolve().parents[1]
        )
    )
