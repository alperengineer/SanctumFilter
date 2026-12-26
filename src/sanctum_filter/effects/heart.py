"""Çapraz parmaklardan başlayıp üstte birleşen, yerel ışıklı Kore kalbi."""

import cv2
import numpy as np


def heart_axes(hand):
    """Başparmak IP–uç ve işaret PIP–uç doğrularının kesişiminden kalbi yönlendir."""
    mid = (hand[4] + hand[8]) / 2
    up = mid - hand[0]
    up /= max(np.linalg.norm(up), 1e-6)
    palm = np.linalg.norm(hand[9] - hand[0])
    thumb = hand[4] - hand[3]
    index = hand[8] - hand[6]
    normal = np.array([-index[1], index[0]])
    determinant = thumb @ normal
    # Örtüşme nedeniyle neredeyse paralel izdüşümlerde uçların hemen altını kullan.
    root = mid - up * min(palm * 0.40, np.linalg.norm(hand[4] - hand[8]) * 0.6)
    if abs(determinant) > 0.01 * palm**2:
        t = ((hand[6] - hand[3]) @ normal) / determinant
        candidate = hand[3] + t * thumb
        if -0.12 <= t <= 1 and np.linalg.norm(candidate - mid) < palm * 0.58:
            root = candidate
    # Geniş X pozunda kesişim bilek ekseninden yana kayar.
    mid_axis = mid - root
    if np.linalg.norm(mid_axis) > 0.18 * palm:
        up = mid_axis / np.linalg.norm(mid_axis)
    return root, up, palm


def _half_heart():
    # Alt uçtan tepe çentiğine iki kübik Bézier eğrisi.
    t = np.linspace(0, 1, 40)[:, None]
    basis = np.hstack(((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * (1 - t) * t**2, t**3))
    side = basis @ [[0, 0], [0.24, 0.25], [0.57, 0.43], [0.57, 0.69]]
    lobe = basis @ [[0.57, 0.69], [0.57, 1.02], [0.19, 1.12], [0, 0.83]]
    return np.vstack((side, lobe[1:]))


HALF = _half_heart()


def draw_heart(output, mask, hand, age, config):
    """Yalnız kalbin çevresinde çiz. Mevcut dekorasyon maskesine katkıyı ekle."""
    root, up, palm = heart_axes(hand)
    h, w = output.shape[:2]
    scale = min(palm * 1.12, min(h, w) * 0.55)
    if scale < 3:
        return
    progress = 1 if config.reduced_motion else min(1, max(0, age / 0.32))
    if not progress:
        return
    progress = progress * progress * (3 - 2 * progress)
    pulse = 0 if config.reduced_motion else np.sin(2 * np.pi * age / 1.15)
    scale *= 1 + 0.025 * pulse
    right = np.array([-up[1], up[0]])
    center = root + up * scale * 0.5
    radius = scale * 0.97 + 5
    x, y = np.maximum(0, np.floor(center - radius).astype(int))
    end_x, end_y = np.minimum([w, h], np.ceil(center + radius).astype(int))
    if end_x <= x or end_y <= y:
        return
    origin = root - (x, y)
    roi = np.s_[y:end_y, x:end_x]
    stroke = np.zeros(mask[roi].shape, np.uint8)
    width = max(1, round(scale / 58))
    count = max(2, round(len(HALF) * progress))
    curves = []
    for sign in (-1, 1):
        path = origin + scale * (HALF @ np.array([sign * right, up]))
        curve = np.rint(path * 16).astype(np.int32)
        curves.append(curve)
        cv2.polylines(stroke, [curve[:count]], False, 255, width, cv2.LINE_AA, shift=4)
        cv2.circle(stroke, tuple(curve[count - 1]), width * 16, 255, -1, cv2.LINE_AA, shift=4)

    # İki küçük ışık, üst kıvrımlar birleşirken belirir.
    finish = max(0, (progress - 0.8) * 5)
    for sx, sy, size in ((-0.63, 0.98, 0.075), (0.68, 0.56, 0.05)):
        center = origin + (right * sx + up * sy) * scale
        star = np.array(
            [[0, -1.4], [0.18, -0.2], [1, 0], [0.18, 0.2], [0, 1.4], [-0.18, 0.2], [-1, 0], [-0.18, -0.2]]
        )
        if finish:
            shape = center + star * scale * size * finish * (1 + pulse * 0.15)
            cv2.fillPoly(stroke, [np.rint(shape).astype(np.int32)], 255, cv2.LINE_AA)

    # Geniş hale, pembe kenar ve açık renkli merkez. Açık fonda da hat seçilsin.
    small = cv2.resize(stroke, (max(1, stroke.shape[1] // 3), max(1, stroke.shape[0] // 3)))
    halo = cv2.GaussianBlur(small, (0, 0), max(0.7, scale / 60))
    halo = cv2.resize(halo, stroke.shape[::-1])
    rim = cv2.GaussianBlur(stroke, (0, 0), max(0.7, width * 0.9))
    fill = np.zeros_like(stroke)
    if finish:
        cv2.fillPoly(
            fill, [np.vstack((curves[0], curves[1][::-1]))], round(42 * finish), cv2.LINE_AA, shift=4
        )

    alpha = cv2.add(cv2.addWeighted(halo, 2, rim, 1.5, 0), fill)
    strength = config.effect_intensity * min(1, progress * 6) / 255
    # Çıktı, filtre adımında kaynaktan ayrılmıştır. Yalnızca ROI'yi değiştir.
    pixels = output[roi]
    layer = np.empty_like(pixels)
    for opacity, color, power in (
        (alpha, (123, 12, 255), 0.65 if config.reduced_motion else 1),
        (stroke, (247, 224, 255), 1),
    ):
        layer[:] = color
        weight = opacity.astype(np.float32) * (strength * power)
        cv2.blendLinear(pixels, layer, 1 - weight, weight, dst=pixels)
    mask[roi][(alpha > 0) | (stroke > 0)] = 255
