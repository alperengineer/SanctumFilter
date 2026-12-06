import cv2
import numpy as np


def apply_filter(frame, name):
    if name == "original":
        return frame.copy()
    if name == "blur":
        return cv2.GaussianBlur(frame, (0, 0), max(1.0, frame.shape[0] / 80))
    if name == "pixelate":
        height, width = frame.shape[:2]
        block = max(2, round(height / 45))
        small = cv2.resize(
            frame, (max(1, width // block), max(1, height // block)), interpolation=cv2.INTER_AREA
        )
        return cv2.resize(small, (width, height), interpolation=cv2.INTER_NEAREST)
    if name == "negative":
        return cv2.bitwise_not(frame)
    if name == "sepia":
        # OpenCV BGR sırası: klasik sepya RGB matrisinin dönüştürülmüş hali.
        matrix = np.array([[0.131, 0.534, 0.272], [0.168, 0.686, 0.349], [0.189, 0.769, 0.393]], np.float32)
        return np.clip(cv2.transform(frame.astype(np.float32), matrix), 0, 255).astype(np.uint8)
    if name == "sharpen":
        softened = cv2.GaussianBlur(frame, (0, 0), 1.5)
        return cv2.addWeighted(frame, 1.8, softened, -0.8, 0)
    if name == "emboss":
        kernel = np.array([[-2, -1, 0], [-1, 1, 1], [0, 1, 2]], np.float32)
        relief = cv2.filter2D(frame, cv2.CV_32F, kernel) + 128
        return np.clip(relief, 0, 255).astype(np.uint8)
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    if name == "edges":
        return cv2.cvtColor(cv2.Canny(gray, 70, 150), cv2.COLOR_GRAY2BGR)
    if name == "sketch":
        inverse_blur = cv2.GaussianBlur(255 - gray, (0, 0), max(1.0, frame.shape[0] / 100))
        sketch = cv2.divide(gray, 255 - inverse_blur, scale=256)
        return cv2.cvtColor(sketch, cv2.COLOR_GRAY2BGR)
    if name == "cartoon":
        edges = cv2.adaptiveThreshold(
            cv2.medianBlur(gray, 5), 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 9, 7
        )
        color = cv2.bilateralFilter(frame, 7, 70, 70)
        return cv2.bitwise_and(color, color, mask=edges)
    if name == "rainbow":
        return cv2.applyColorMap(gray, cv2.COLORMAP_TURBO)
    if name == "thermal":
        return cv2.applyColorMap(gray, cv2.COLORMAP_INFERNO)
    if name == "grayscale":
        return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    if name == "purple":
        tint = np.stack([gray * 0.95 + 30, gray * 0.40, gray * 0.8 + 20], axis=-1)
        return np.clip(0.25 * frame + 0.75 * tint, 0, 255).astype(np.uint8)
    raise ValueError(f"Bilinmeyen filtre: {name}")


def compose_filter(frame, mask, name):
    output = frame.copy()
    if mask.any():
        filtered = apply_filter(frame, name)
        cv2.copyTo(filtered, mask, output)
    return output
