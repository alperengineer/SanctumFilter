"""Dar ROI üzerinde BGR ışık katmanı ve taşmasız additive bileştirme."""

import cv2
import numpy as np

# OpenCV BGR: turuncu, altın, sarı-beyaz.
AMBER = (31, 138, 255)
GOLD = (87, 200, 255)
CORE = (194, 240, 255)


def _nodes(light, points, radius):
    for point in np.rint(points).astype(np.int32):
        center = tuple(point)
        for ratio, color in ((1.0, AMBER), (0.68, GOLD), (0.42, CORE)):
            cv2.circle(light, center, max(1, round(radius * ratio)), color, -1, cv2.LINE_AA)


def _paths(light, poly, effect, thickness):
    # Çevre boyunca eşit mesafeli kesikler. Her katman kendi yönünde ilerler.
    center = poly.mean(0)
    closed = np.vstack((poly, poly[0]))
    distance = np.r_[0, np.linalg.norm(np.diff(closed, axis=0), axis=1).cumsum()]
    distance /= distance[-1]
    for phase, count, expansion in [(effect.phase, 12, 1.035), (effect.inner_phase, 17, 0.965)]:
        fractions = (np.arange(count)[:, None] / count + phase + np.linspace(0, 0.023, 6)) % 1
        path = np.stack([np.interp(fractions, distance, axis) for axis in closed.T], axis=-1)
        path = center + (path - center) * expansion
        paths = np.rint(path * 16).astype(np.int32)
        color = tuple(round(c * (1 - effect.dissolve)) for c in (120, 220, 255))
        cv2.polylines(light, list(paths), False, color, thickness, cv2.LINE_AA, shift=4)


def _fragments(lines, dissolve, scale):
    # Kapandığında mevcut çizgileri kısa parçalara ayır. Yeni parçacık üretilmez.
    origins = lines[:, 0]
    vectors = lines[:, 1] - origins
    normal = vectors[:, ::-1] * [1, -1] / np.maximum(np.linalg.norm(vectors, axis=1, keepdims=True), 1)
    count = 12
    indices = np.arange(count)
    centers = origins[:, None] + vectors[:, None] * ((indices + 0.5) / count)[None, :, None]
    # Sabit dağılım kapanış kareleri arasında titreme oluşturmaz.
    travel = 5 + (indices * 17 % 23)
    centers += normal[:, None] * (travel * scale * dissolve)[None, :, None]
    half = vectors[:, None] * ((1 - dissolve) ** 1.6 / (2 * count))
    return np.stack([centers - half, centers + half], axis=2).reshape(-1, 2, 2)


def _border(light, poly, effect, scale, reduced):
    thickness = max(1, round(2 * scale))
    if reduced:
        cv2.polylines(light, [np.rint(poly).astype(np.int32)], True, GOLD, thickness, cv2.LINE_AA)
        return
    progress = effect.edge_progress
    if progress > 0:
        # Kenarın iki ucundan orta noktaya gelen ışıklar. Çizgiler hep aynı
        # yönde sıralanır, böylece dağılma normali dört kenarda da dışarı bakar.
        ends = np.roll(poly, -1, axis=0)
        advance = (ends - poly) * (progress * 0.5)
        lines = np.concatenate((np.stack([poly, poly + advance], 1), np.stack([ends - advance, ends], 1)))
        if effect.dissolve:
            lines = _fragments(lines, effect.dissolve, scale)
        paths = list(np.rint(lines * 16).astype(np.int32))
        for color, width in ((AMBER, thickness + 2), (GOLD, thickness), (CORE, 1)):
            cv2.polylines(light, paths, False, color, width, cv2.LINE_AA, shift=4)
        if progress < 1 and not effect.dissolve:
            _nodes(light, np.vstack([poly + advance, ends - advance]), 4 * scale)
        if progress == 1:
            _paths(light, poly, effect, thickness)

    if effect.dissolve:
        return
    radius = (3 + 4 * (1 - progress)) * scale
    _nodes(light, poly, radius)
    for point in poly:
        direction = point - poly.mean(0)
        direction /= max(np.linalg.norm(direction), 1)
        a = np.rint(point + direction * (radius + 2 * scale)).astype(int)
        b = np.rint(point + direction * (radius + 10 * scale)).astype(int)
        cv2.line(light, tuple(a), tuple(b), GOLD, 1, cv2.LINE_AA)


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
    pad = max(6, round(32 * scale))
    x0, y0 = np.maximum(np.floor(all_points.min(0)).astype(int) - pad, 0)
    x1, y1 = np.minimum(np.ceil(all_points.max(0)).astype(int) + pad + 1, [w, h])
    if x1 <= x0 or y1 <= y0:
        return frame, mask
    light = np.zeros((y1 - y0, x1 - x0, 3), np.uint8)
    offset = np.array([x0, y0])
    _border(light, effect.polygon - offset, effect, scale, config.reduced_motion)
    for p in effect.pool.items:
        fade = max(0, 1 - p.age / p.lifetime)
        # İzin boyu yüksek kare hızında da görünür kalsın. İlk karede
        # parçacığı kenarın gerisine uzatma.
        delta = p.velocity * min(p.age, 0.045)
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
    glow = gaussian(small, max(1, (3 + 2 * effect.dissolve) * scale))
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
