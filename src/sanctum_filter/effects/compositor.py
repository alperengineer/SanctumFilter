"""Dar ROI üzerinde BGR ışık katmanı ve taşmasız additive bileştirme."""

import cv2
import numpy as np

from ..geometry import perimeter_point


def decorate(frame, effect, config, accelerator=None):
    mask = np.zeros(frame.shape[:2], np.uint8)
    if effect.polygon is None or effect.opacity <= 0 or not frame.size:
        return frame, mask
    h, w = frame.shape[:2]
    scale = min(max(h / 720, 0.2), 3)
    points = [effect.polygon]
    if effect.pool.items:
        points.append(np.array([p.position for p in effect.pool.items]))
    all_points = np.concatenate(points)
    pad = int(22 * scale)
    x0, y0 = np.maximum(np.floor(all_points.min(0)).astype(int) - pad, 0)
    x1, y1 = np.minimum(np.ceil(all_points.max(0)).astype(int) + pad + 1, [w, h])
    if x1 <= x0 or y1 <= y0:
        return frame, mask
    light = np.zeros((y1 - y0, x1 - x0, 3), np.uint8)
    offset = np.array([x0, y0])
    poly = np.rint(effect.polygon - offset).astype(np.int32)
    thickness = max(1, round(2 * scale))
    # BGR: altın #FFC857, çekirdek #FFF0C2.
    cv2.polylines(light, [poly], True, (31, 138, 255), thickness + 2, cv2.LINE_AA)
    cv2.polylines(light, [poly], True, (87, 200, 255), thickness, cv2.LINE_AA)
    cv2.polylines(light, [poly], True, (194, 240, 255), 1, cv2.LINE_AA)
    if not config.reduced_motion:
        for phase, count, expansion in [(effect.phase, 12, 1.025), (effect.inner_phase, 17, 0.975)]:
            path_polygon = (effect.polygon - effect.polygon.mean(0)) * expansion + effect.polygon.mean(0)
            for i in range(count):
                fractions = np.linspace(i / count + phase, i / count + phase + 0.023, 5)
                path = [perimeter_point(path_polygon, f)[0] - offset for f in fractions]
                cv2.polylines(
                    light, [np.rint(path).astype(np.int32)], False, (120, 220, 255), thickness, cv2.LINE_AA
                )
    center = poly.mean(0)
    for point in poly:
        direction = point - center
        direction /= max(np.linalg.norm(direction), 1)
        a, b = (
            np.rint(point + direction * 5 * scale).astype(int),
            np.rint(point + direction * 12 * scale).astype(int),
        )
        cv2.line(light, tuple(a), tuple(b), (87, 200, 255), 1, cv2.LINE_AA)
    for p in effect.pool.items:
        fade = max(0, 1 - p.age / p.lifetime)
        delta = p.position - p.previous
        length = np.linalg.norm(delta)
        tail = p.position - delta * min(1, 18 * scale / max(length, 1e-6))
        color = tuple(int(c * fade) for c in p.color)
        cv2.line(
            light,
            tuple(np.rint(tail - offset).astype(int)),
            tuple(np.rint(p.position - offset).astype(int)),
            color,
            max(1, round(p.size * fade)),
            cv2.LINE_AA,
        )
    # Blur yalnızca kapsayıcı ROI'de; düşük kalitede küçültülmüş tek katman.
    ratio = 0.75 if config.quality == "high" else 0.5
    small = cv2.resize(light, None, fx=ratio, fy=ratio) if min(light.shape[:2]) > 2 else light
    gaussian = (
        accelerator.gaussian if accelerator else lambda image, sigma: cv2.GaussianBlur(image, (0, 0), sigma)
    )
    glow = gaussian(small, max(1, 3 * scale))
    glow = cv2.resize(glow, (light.shape[1], light.shape[0]))
    strength = 0.3 if config.reduced_motion else 0.7
    illumination = light.astype(np.float32) + glow.astype(np.float32) * strength
    if config.quality != "low" and not config.reduced_motion:
        illumination += gaussian(light, max(1, scale)) * 0.25
    illumination *= config.effect_intensity * effect.opacity
    output = frame.copy()
    roi = output[y0:y1, x0:x1]
    # Pozitif ışığı önce tamsayıya indirgemek, uint8 kamera + float ışık
    # toplamının trunc davranışını korur; pahalı kanal max/float kamera kopyası yok.
    contribution = np.clip(illumination, 0, 255).astype(np.uint8)
    cv2.add(roi, contribution, dst=roi)
    mask[y0:y1, x0:x1] = cv2.bitwise_not(cv2.inRange(contribution, (0, 0, 0), (0, 0, 0)))
    return output, mask
