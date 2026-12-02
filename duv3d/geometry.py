"""基础几何体：返回多边形面列表（每个面是 (N, 3) 的 numpy 数组），
供 matplotlib 的 Poly3DCollection 绘制。

单位统一为毫米 (mm)，坐标系：x 水平（激光器 → 测量位方向），y 水平（扫描方向），z 竖直向上。
"""
from __future__ import annotations

import numpy as np

Face = np.ndarray
Faces = list[Face]


def box(center, size) -> Faces:
    """轴对齐长方体。center=(cx, cy, cz)，size=(dx, dy, dz)。"""
    cx, cy, cz = center
    hx, hy, hz = np.asarray(size, dtype=float) / 2
    v = np.array([
        [cx - hx, cy - hy, cz - hz], [cx + hx, cy - hy, cz - hz],
        [cx + hx, cy + hy, cz - hz], [cx - hx, cy + hy, cz - hz],
        [cx - hx, cy - hy, cz + hz], [cx + hx, cy - hy, cz + hz],
        [cx + hx, cy + hy, cz + hz], [cx - hx, cy + hy, cz + hz],
    ])
    idx = [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4],
           [2, 3, 7, 6], [1, 2, 6, 5], [0, 3, 7, 4]]
    return [v[i] for i in idx]


def box_from_bounds(x0, x1, y0, y1, z0, z1) -> Faces:
    """用坐标范围定义长方体，便于按尺寸边界摆放组件。"""
    return box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2),
               (x1 - x0, y1 - y0, z1 - z0))


def _circle(cx, cy, z, r, n):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.column_stack([cx + r * np.cos(t), cy + r * np.sin(t), np.full(n, z)])


def frustum(bottom_center, height, r_bottom, r_top, n: int = 36) -> Faces:
    """竖直圆台（r_bottom == r_top 时为圆柱，任一半径为 0 时为圆锥）。"""
    x0, y0, z0 = bottom_center
    bot = _circle(x0, y0, z0, r_bottom, n)
    top = _circle(x0, y0, z0 + height, r_top, n)
    faces: Faces = []
    if r_bottom > 0:
        faces.append(bot)
    if r_top > 0:
        faces.append(top)
    for i in range(n):
        j = (i + 1) % n
        faces.append(np.array([bot[i], bot[j], top[j], top[i]]))
    return faces


def cylinder(bottom_center, height, radius, n: int = 36) -> Faces:
    return frustum(bottom_center, height, radius, radius, n)


def ring(bottom_center, height, r_inner, r_outer, n: int = 36) -> Faces:
    """竖直圆环（空心圆柱），例如浸没头。"""
    x0, y0, z0 = bottom_center
    z1 = z0 + height
    ob, ot = _circle(x0, y0, z0, r_outer, n), _circle(x0, y0, z1, r_outer, n)
    ib, it = _circle(x0, y0, z0, r_inner, n), _circle(x0, y0, z1, r_inner, n)
    faces: Faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.append(np.array([ob[i], ob[j], ot[j], ot[i]]))  # 外侧面
        faces.append(np.array([ib[i], ib[j], it[j], it[i]]))  # 内侧面
        faces.append(np.array([ot[i], ot[j], it[j], it[i]]))  # 顶面
        faces.append(np.array([ob[i], ob[j], ib[j], ib[i]]))  # 底面
    return faces
