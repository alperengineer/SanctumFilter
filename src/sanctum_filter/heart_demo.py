"""Kamerasız Kore kalbi önizlemesi için el çizimi ve 21 sentetik nokta."""

import cv2
import numpy as np

# Kesişim orijinde. Parmakların sırası MediaPipe Hand Landmarker ile aynıdır.
HAND = np.array(
    [
        [0, 1.63],
        [-0.34, 0.98],
        [-0.40, 0.47],
        [-0.15, 0.15],
        [0.15, -0.15],
        [0.16, 0.61],
        [0.24, 0.24],
        [0.04, 0.04],
        [-0.15, -0.15],
        [0.21, 0.65],
        [0.37, 0.41],
        [0.36, 0.69],
        [0.22, 0.83],
        [0.32, 0.84],
        [0.52, 0.62],
        [0.45, 0.86],
        [0.31, 0.96],
        [0.43, 1.02],
        [0.61, 0.83],
        [0.55, 1.04],
        [0.43, 1.10],
    ]
)


def heart_demo(width, height):
    """Düz renkli bir el silueti üzerine parmakların örtüşme sırasını çiz."""
    scale = min(width / 2.1, height / 2.84)
    root = np.array([width * 0.5, height * 0.48])
    y, x = np.ogrid[:height, :width]
    radius = ((x - root[0]) ** 2 + (y - root[1]) ** 2) / scale**2
    glow = np.exp(-radius)
    frame = np.empty((height, width, 3), np.uint8)
    for channel, (base, intensity) in enumerate(((30, 52), (12, 12), (18, 41))):
        frame[:, :, channel] = base + glow * intensity

    def contour(start, *segments, filled=True):
        path = [np.array(start)]
        for a, b, c, d, e, f in segments:
            t = np.linspace(0, 1, 20)[1:, None]
            path.extend(
                (1 - t) ** 3 * path[-1]
                + 3 * (1 - t) ** 2 * t * [a, b]
                + 3 * (1 - t) * t**2 * [c, d]
                + t**3 * [e, f]
            )
        curve = np.rint(16 * (root + scale * np.array(path))).astype(np.int32)
        if filled:
            cv2.fillPoly(frame, [curve], (72, 32, 56), cv2.LINE_AA, shift=4)
        cv2.polylines(frame, [curve], False, (212, 144, 211), max(1, round(scale / 95)), cv2.LINE_AA, shift=4)

    # Sağ elin sırtı kameraya dönük. Başparmak işaretin arkasında kalır.
    contour(
        (-0.52, 0.67),
        (-0.55, 0.41, -0.35, 0.23, 0.06, -0.19),
        (0.20, -0.33, 0.34, -0.14, 0.21, 0.01),
        (0.14, 0.10, -0.04, 0.29, -0.09, 0.40),
        (-0.10, 0.64, -0.25, 0.80, -0.47, 0.87),
    )
    contour(
        (-0.29, 1.82),
        (-0.26, 1.41, -0.57, 1.18, -0.52, 0.65),
        (-0.48, 0.42, -0.12, 0.35, -0.03, 0.22),
        (-0.07, 0.12, -0.25, -0.03, -0.25, -0.14),
        (-0.25, -0.24, -0.15, -0.30, -0.04, -0.19),
        (0.15, -0.01, 0.32, 0.12, 0.36, 0.32),
        (0.50, 0.30, 0.56, 0.41, 0.54, 0.54),
        (0.66, 0.55, 0.69, 0.67, 0.65, 0.76),
        (0.80, 0.86, 0.65, 1.09, 0.46, 1.28),
        (0.31, 1.43, 0.30, 1.56, 0.31, 1.82),
    )
    # İşaret tırnağı ve içe kıvrılmış parmakların eklem çizgileri.
    contour(
        (-0.20, -0.13),
        (-0.23, -0.19, -0.16, -0.23, -0.12, -0.19),
        (-0.06, -0.14, -0.04, -0.11, -0.06, -0.08),
        (-0.12, -0.02, -0.15, -0.06, -0.20, -0.13),
        filled=False,
    )
    for x, y in ((0.36, 0.32), (0.54, 0.54), (0.65, 0.76)):
        contour((x, y), (x - 0.07, y + 0.01, x - 0.15, y + 0.13, x - 0.21, y + 0.23), filled=False)
    return frame, root + HAND * scale
