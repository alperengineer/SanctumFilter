import os
import tempfile

# Yalnız bu test sürecini etkiler; kullanıcının QSettings dosyalarını korur.
_isolated = tempfile.TemporaryDirectory(prefix="sanctum-tests-")
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["XDG_CONFIG_HOME"] = _isolated.name
os.environ["MPLCONFIGDIR"] = _isolated.name
from sanctum_filter.app import prepare_qt  # noqa: E402

prepare_qt()
