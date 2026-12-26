"""Kamerasız kaybolma demosu için alacakaranlık manzarası ve gezgin."""

import cv2
import numpy as np


def snap_demo(width, height, seed):
    rng = np.random.default_rng(seed)
    x = np.arange(width) / width
    y = np.arange(height) / height
    # BGR. Gökyüzü ve suda ters yönde ilerleyen gün batımı renkleri.
    palette = np.array(
        [[67, 33, 28], [129, 77, 111], [123, 135, 247], [129, 214, 255], [96, 68, 75], [41, 22, 24]]
    )
    colors = np.stack([np.interp(y, [0, 0.23, 0.43, 0.58, 0.78, 1], c) for c in palette.T], axis=1)
    sky = np.broadcast_to(colors[:, None, :], (height, width, 3)).copy()
    focus = np.exp(-(((x - 0.685) * width / height) ** 2) * 10)
    sky += np.outer(np.exp(-(((y - 0.43) * 6) ** 2)), focus)[..., None] * [2, 55, 53]
    sky += rng.normal(0, 1.5, (height, width, 1))
    scene = sky.clip(0, 255).astype(np.uint8)
    sun = (int(width * 0.685), int(height * 0.43))
    cv2.circle(scene, sun, round(height * 0.092), (180, 241, 255), -1, cv2.LINE_AA)
    for _ in range(65):
        cx, cy = (rng.random(2) * [width, height * 0.26]).astype(int)
        cv2.circle(scene, (cx, cy), 1, (137, 135, 161), -1, cv2.LINE_AA)

    def ridge(level, detail):
        z = np.interp(x, np.linspace(0, 1, len(level)), level)
        for spacing, amplitude in ((37, 1), (9, 0.45), (2, 0.13)):
            z += (
                np.interp(x, np.linspace(0, 1, spacing * 3), rng.uniform(-detail, detail, spacing * 3))
                * amplitude
            )
        return z * height

    def band(top, bottom, color):
        path = np.column_stack((np.arange(width), top))
        points = np.vstack([path, [width, bottom], [0, bottom]])
        cv2.fillPoly(scene, [points.astype(np.int32)], color, cv2.LINE_AA)

    band(
        ridge([0.38, 0.49, 0.39, 0.49, 0.43, 0.55, 0.47, 0.52, 0.42, 0.49, 0.33], 0.012),
        0.59 * height,
        (113, 106, 188),
    )
    band(
        ridge([0.42, 0.51, 0.48, 0.55, 0.52, 0.58, 0.55, 0.48, 0.53, 0.42], 0.009),
        0.60 * height,
        (100, 78, 137),
    )
    band(ridge([0.45, 0.55, 0.59, 0.58, 0.61, 0.58, 0.54, 0.49], 0.005), 0.62 * height, (85, 58, 85))
    # Suyun üzerindeki yatay ışık kırılmaları.
    for _ in range(260):
        v = rng.uniform(0.625, 0.91)
        cx = int(width * 0.685 + rng.normal(0, 0.09) * height)
        cy = int(height * v)
        length = int(height * rng.uniform(0.003, 0.038))
        cv2.line(scene, (cx - length, cy), (cx + length, cy), (106, 159, 246), 1, cv2.LINE_AA)

    def pine(cx, base, size):
        for i in range(6):
            top = base - size * (1 - i * 0.14)
            r = size * (0.055 + 0.017 * i)
            vertices = np.array(
                [[cx, top], [cx - r, top + size * 0.28], [cx + r, top + size * 0.28]], np.int32
            )
            cv2.fillPoly(scene, [vertices], (54, 34, 44), cv2.LINE_AA)

    edge = ridge([0.66, 0.75, 0.78, 0.82, 0.82, 0.82, 0.90, 1.04, 1, 0.89, 0.79], 0.011)
    for cx in rng.uniform(0, width, 160).astype(int):
        if x[cx] < 0.31 or x[cx] > 0.77:
            pine(cx, edge[cx] + 0.01 * height, rng.uniform(0.06, 0.28) * height)
    band(edge, height, (38, 23, 29))
    band(ridge([0.77, 0.86, 0.83, 0.89, 0.85, 0.88, 1.05, 1.10, 1, 0.96, 0.84], 0.013), height, (26, 16, 20))

    # Formlar kamera demosunda aynı arka planın önüne çizilir.
    live = scene.copy()
    foot = np.array([width * 0.445, edge[int(width * 0.445)] + height * 0.014])
    scale = min(height / 900, width / 570)
    dark, cloth, trim = (26, 16, 21), (46, 27, 33), (57, 76, 183)

    def shape(points, color):
        cv2.fillPoly(live, [np.rint(foot + np.array(points) * scale).astype(np.int32)], color, cv2.LINE_AA)

    shape(
        [
            [-40, -232],
            [36, -232],
            [41, -163],
            [48, -28],
            [66, -14],
            [67, -3],
            [22, -3],
            [2, -155],
            [-8, -160],
            [-26, -23],
            [-24, 0],
            [-72, 0],
            [-70, -10],
            [-53, -21],
            [-48, -133],
        ],
        dark,
    )
    shape(
        [
            [-54, -207],
            [-52, -306],
            [-69, -243],
            [-82, -245],
            [-77, -316],
            [-59, -375],
            [-25, -392],
            [20, -392],
            [58, -370],
            [71, -317],
            [76, -265],
            [67, -230],
            [53, -232],
            [46, -309],
            [54, -204],
        ],
        cloth,
    )
    shape([[-57, -370], [-33, -299], [-36, -249], [25, -234], [45, -275], [55, -205], [-57, -205]], dark)
    shape(
        [
            [-22, -399],
            [-37, -430],
            [-33, -458],
            [-18, -476],
            [13, -477],
            [35, -460],
            [41, -433],
            [32, -403],
            [20, -386],
            [-19, -385],
        ],
        dark,
    )
    shape([[-39, -390], [-3, -404], [30, -396], [46, -378], [26, -360], [-22, -363]], trim)
    shape(
        [
            [32, -395],
            [74, -376],
            [109, -388],
            [156, -382],
            [122, -375],
            [137, -365],
            [108, -370],
            [73, -353],
            [25, -373],
        ],
        trim,
    )
    shape([[-36, -349], [-15, -362], [13, -357], [27, -331], [21, -275], [4, -263], [-39, -279]], dark)
    return live, scene
