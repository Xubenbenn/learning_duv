"""误差演示的公共工具：字体、配色、滑动窗口统计、晶圆/曝光场布局。

单位约定：位置 mm，误差 nm。1 ppm × 1 mm = 1 nm。
"""
from __future__ import annotations

import numpy as np

from duv3d.viewer import pick_language

M = 4.0                     # 投影缩小倍率（掩模 → 硅片）
WAFER_R = 150.0             # 300 mm 硅片半径
FIELD_W, FIELD_H = 26.0, 33.0   # 曝光场尺寸：x 为狭缝方向，y 为扫描方向

COLORS = {
    "ws": "#D85A30",     # 工件台
    "rs": "#1D9E75",     # 掩模台
    "sync": "#534AB7",   # 同步误差
    "ma": "#185FA5",
    "msd": "#993556",
    "gray": "#888780",
    "dark": "#2C2C2A",
}


def setup_fonts() -> str:
    """启用中文字体（若可用），返回标签语言。"""
    return pick_language("auto")


def ma_msd(x: np.ndarray, n: int):
    """长度为 n 的滑动窗口均值 (MA) 与标准差 (MSD)，只返回窗口完整的部分。"""
    c1 = np.cumsum(np.insert(x, 0, 0.0))
    c2 = np.cumsum(np.insert(x * x, 0, 0.0))
    m = (c1[n:] - c1[:-n]) / n
    v = (c2[n:] - c2[:-n]) / n - m * m
    return m, np.sqrt(np.clip(v, 0, None))


def colored_noise(rng, n: int, fs: float, fc: float) -> np.ndarray:
    """单位标准差的低通噪声（用矩形窗平滑白噪声，截止频率约 fc）。"""
    w = rng.normal(size=n)
    k = max(1, int(fs / fc))
    y = np.convolve(w, np.ones(k), mode="same")
    return y / y.std()


def field_centers(r_max: float = 135.0) -> np.ndarray:
    """中心落在 r_max 以内的曝光场中心坐标 (N, 2)。"""
    xs = FIELD_W * np.arange(-6, 7)
    ys = FIELD_H * np.arange(-5, 6)
    X, Y = np.meshgrid(xs, ys)
    c = np.column_stack([X.ravel(), Y.ravel()])
    return c[np.hypot(c[:, 0], c[:, 1]) < r_max]


def intrafield_points(nx: int = 4, ny: int = 5) -> np.ndarray:
    """场内测量点（场坐标），(K, 2)。"""
    x = np.linspace(-11, 11, nx)
    y = np.linspace(-14.5, 14.5, ny)
    X, Y = np.meshgrid(x, y)
    return np.column_stack([X.ravel(), Y.ravel()])


def mean3sigma(v: np.ndarray) -> float:
    """套刻常用指标 |mean| + 3σ。"""
    return float(abs(np.mean(v)) + 3 * np.std(v))


def draw_wafer(ax, centers=None, field_alpha=0.25):
    """画硅片外圆和曝光场网格。"""
    import matplotlib.patches as mp
    ax.add_patch(mp.Circle((0, 0), WAFER_R, fill=False, lw=1.0, color=COLORS["dark"]))
    if centers is not None:
        for cx, cy in centers:
            ax.add_patch(mp.Rectangle((cx - FIELD_W / 2, cy - FIELD_H / 2), FIELD_W, FIELD_H,
                                      fill=False, lw=0.5, color=COLORS["gray"], alpha=field_alpha))
    ax.set_xlim(-160, 160)
    ax.set_ylim(-160, 160)
    ax.set_aspect("equal")
    ax.set_xlabel("x (mm)")
    ax.set_ylabel("y (mm)")
