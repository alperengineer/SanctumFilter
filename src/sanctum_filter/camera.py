"""Sınırlı kamera okuması: sürücü çağrıları ayrı süreçte izole edilir.

OpenCV sürücüsü read() içinde kilitlense bile ana uygulama ve QThread durabilir.
VideoCapture yalnız onu oluşturan süreçte kapatılır. Normal yolda finally çalışır;
cevapsız sürücüde süreç sonlandırılır ve çekirdek aygıt tanıtıcısını geri alır.
"""

import logging
import multiprocessing as mp
import os
import queue
import time
from pathlib import Path

import cv2


class CameraError(RuntimeError):
    pass


def _capture_process(config, messages, stop):
    capture = None
    try:
        source = config.input or (int(config.camera) if config.camera.isdigit() else config.camera)
        if not config.input and isinstance(source, str) and source.startswith("/dev/"):
            if not Path(source).exists():
                raise CameraError(f"Kamera bulunamadı: {source}")
            if not os.access(source, os.R_OK):
                raise CameraError(f"Kamera okuma izni yok: {source}")
        if config.input and not Path(config.input).is_file():
            raise CameraError(f"Video dosyası bulunamadı: {config.input}")
        if not config.input:
            device = Path(f"/dev/video{source}") if isinstance(source, int) else Path(source)
            if str(device).startswith("/dev/"):
                if not device.exists():
                    raise CameraError(f"Kamera bulunamadı: {device}")
                try:
                    descriptor = os.open(device, os.O_RDONLY | os.O_NONBLOCK)
                except PermissionError as exc:
                    raise CameraError(f"Kamera izni yetersiz: {device}") from exc
                except OSError as exc:
                    if exc.errno == 16:
                        raise CameraError(
                            f"Kamera meşgul: {device}; diğer kamera uygulamalarını kapatın."
                        ) from exc
                    raise CameraError(f"Kamera aygıtı açılamadı: {device}: {exc}") from exc
                else:
                    os.close(descriptor)
        backends = [cv2.CAP_ANY] if config.input else [cv2.CAP_V4L2, cv2.CAP_ANY]
        for backend in backends:
            capture = cv2.VideoCapture(source, backend)
            if capture.isOpened():
                break
            capture.release()
        if not capture.isOpened():
            raise CameraError(
                "Kaynak açılamadı. Kamera bulunamıyor, meşgul veya izin yetersiz olabilir. "
                "Diğer kamera uygulamalarını ve aygıt izinlerini kontrol edin."
            )
        if not config.input:
            capture.set(cv2.CAP_PROP_FRAME_WIDTH, config.width)
            capture.set(cv2.CAP_PROP_FRAME_HEIGHT, config.height)
            capture.set(cv2.CAP_PROP_FPS, config.fps)
            capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        messages.put(("ready", capture.getBackendName()))
        while not stop.is_set():
            ok, frame = capture.read()
            if not ok:
                if config.input:
                    count = capture.get(cv2.CAP_PROP_FRAME_COUNT)
                    pos = capture.get(cv2.CAP_PROP_POS_FRAMES)
                    if count <= 0 or pos >= count - 1:
                        messages.put(("eof", None))
                    else:
                        messages.put(("error", "Video dosyası okunamadı (EOF öncesi çözme hatası)."))
                else:
                    messages.put(("error", "Kamera bağlantısı kesildi veya kare okunamadı."))
                break
            # Video dosyasında sırayı koru; canlı kamerada eski kareyi düşür.
            while not stop.is_set():
                try:
                    messages.put(("frame", frame), timeout=0.05)
                    break
                except queue.Full:
                    if not config.input:
                        try:
                            messages.get(timeout=0.02)
                        except queue.Empty:
                            pass
                    continue
    except Exception as exc:
        try:
            messages.put(("error", str(exc)), timeout=0.2)
        except queue.Full:
            pass
    finally:
        if capture is not None:
            capture.release()


class CameraSource:
    def __init__(self, config, cancel=None):
        context = mp.get_context("spawn")
        self.messages = context.Queue(maxsize=2)
        self.stop = context.Event()
        self.cancel = cancel
        self.process = context.Process(
            target=_capture_process, args=(config, self.messages, self.stop), daemon=True
        )
        self.process.start()
        self.closed = False
        self.backend = ""

    def read(self):
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if self.cancel is not None and self.cancel.is_set():
                return None
            try:
                kind, value = self.messages.get(timeout=0.05)
            except queue.Empty:
                if not self.process.is_alive():
                    raise CameraError("Kamera süreci beklenmedik şekilde kapandı.")
                continue
            if kind == "ready":
                self.backend = value
                logging.info("Kamera backend: %s", value)
            elif kind == "frame":
                return value
            elif kind == "eof":
                return None
            else:
                raise CameraError(value)
        raise CameraError("Kamera okuma zaman aşımı (5 saniye). Kaynağı yeniden başlatabilirsiniz.")

    def close(self):
        if self.closed:
            return
        self.closed = True
        self.stop.set()
        self.process.join(0.3)
        if self.process.is_alive():
            self.process.terminate()  # QThread değil; cevap vermeyen sürücünün izole süreci.
            self.process.join(0.3)
        self.messages.close()
