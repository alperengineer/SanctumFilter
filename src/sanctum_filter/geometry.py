"""Kamera koordinatlarında dışbükey dörtgen ve maske."""

import cv2
import numpy as np


def order_quad(points, width, height, previous=None):
    p = np.asarray(points, dtype=np.float32)
    if p.shape != (4, 2) or not np.isfinite(p).all() or width < 2 or height < 2:
        return None
    p = np.clip(p, [0, 0], [width - 1, height - 1]).astype(np.float32)
    center = p.mean(axis=0)
    p = p[np.argsort(np.arctan2(p[:, 1] - center[1], p[:, 0] - center[0]))]
    edges = np.roll(p, -1, axis=0) - p
    cross = edges[:, 0] * np.roll(edges[:, 1], -1) - edges[:, 1] * np.roll(edges[:, 0], -1)
    if (cross <= 0).any() or np.linalg.norm(edges, axis=1).min() < 4:
        return None
    if cv2.contourArea(p) < 64:
        return None
    # Sabit winding ve zamansal başlangıç köşesi, animasyonun yönünü korur.
    if previous is not None:
        shift = min(range(4), key=lambda k: np.sum((np.roll(p, k, axis=0) - previous) ** 2))
        p = np.roll(p, shift, axis=0)
    else:
        p = np.roll(p, -int(np.argmin(p.sum(axis=1))), axis=0)
    return p


def polygon_mask(shape, polygon):
    mask = np.zeros(shape[:2], np.uint8)
    if polygon is not None and mask.size:
        cv2.fillConvexPoly(mask, np.rint(polygon).astype(np.int32), 255)
    return mask


def perimeter_point(polygon, fraction):
    edges = np.roll(polygon, -1, axis=0) - polygon
    lengths = np.linalg.norm(edges, axis=1)
    distance = (fraction % 1) * lengths.sum()
    i = min(int(np.searchsorted(np.cumsum(lengths), distance, side="right")), 3)
    start = lengths[:i].sum()
    tangent = edges[i] / max(lengths[i], 1e-6)
    return polygon[i] + tangent * (distance - start), tangent
