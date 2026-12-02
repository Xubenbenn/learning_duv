"""演示 4：对准标记误差如何变成整片的套刻误差。

1) 单个标记：刻蚀 / CMP 让标记沟槽的侧壁变得不对称，传感器测得的“中心”偏离几何中心。
   真实对准传感器测的是衍射光的相位，这里用截面深度的重心来近似，只为说明原理。
2) 整片：只有十几个标记参与对准。若标记偏移沿半径方向系统性变化（CMP 常见），
   线性对准模型会把它误判为“硅片放大”，并把这个错误的修正施加到所有曝光场上。
数值均为示意。
"""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np

from .common import COLORS, WAFER_R, draw_wafer, field_centers


def mark_profile(wl: float, wr: float, depth: float = 0.1, tilt: float = 0.0):
    """沟槽截面：开口 [-1, 1] µm，左右侧壁水平宽度 wl / wr，底面可倾斜。"""
    x = np.linspace(-1.6, 1.6, 3201)
    z = np.zeros_like(x)
    left = (x >= -1) & (x < -1 + wl)
    z[left] = -depth * (x[left] + 1) / wl
    floor = (x >= -1 + wl) & (x <= 1 - wr)
    z[floor] = -depth + tilt * (x[floor] - (wl - wr) / 2)
    right = (x > 1 - wr) & (x <= 1)
    z[right] = -depth * (1 - x[right]) / wr
    return x, z


def centroid(x, z):
    w = -z
    return float((x * w).sum() / w.sum())


def simulate(seed: int = 4, mark_gain: float = 1.0) -> dict:
    rng = np.random.default_rng(seed)
    ang1 = np.deg2rad(np.arange(0, 360, 90) + 45)
    ang2 = np.deg2rad(np.arange(0, 360, 30))
    marks = np.vstack([np.column_stack([60 * np.cos(ang1), 60 * np.sin(ang1)]),
                       np.column_stack([125 * np.cos(ang2), 125 * np.sin(ang2)])])
    r = np.hypot(marks[:, 0], marks[:, 1])
    # 标记表观偏移：沿半径向外，越靠边缘越大（CMP 造成的不对称）+ 随机
    amp = mark_gain * 4.0 * (r / WAFER_R) ** 2
    mdx = amp * marks[:, 0] / r + rng.normal(0, 0.3, len(r))
    mdy = amp * marks[:, 1] / r + rng.normal(0, 0.3, len(r))

    # 6 参数线性对准模型：dx = a0 + a1 X + a2 Y，dy = b0 + b1 X + b2 Y
    A = np.column_stack([np.ones(len(r)), marks[:, 0], marks[:, 1]])
    ca, *_ = np.linalg.lstsq(A, mdx, rcond=None)
    cb, *_ = np.linalg.lstsq(A, mdy, rcond=None)

    C = field_centers()
    Af = np.column_stack([np.ones(len(C)), C[:, 0], C[:, 1]])
    # 对准把“测得的偏移”当成硅片真实位置去补偿 → 套刻误差与之等大反向
    ovx, ovy = -(Af @ ca), -(Af @ cb)
    return dict(marks=marks, mdx=mdx, mdy=mdy, C=C, ovx=ovx, ovy=ovy,
                mag=(ca[1], cb[2]))


def plot(d: dict, lang: str = "zh"):
    fig, axs = plt.subplots(1, 2, figsize=(15, 6.8), gridspec_kw={"width_ratios": [1.1, 1]})

    ax = axs[0]
    cases = [("对称标记", mark_profile(0.12, 0.12), COLORS["rs"], 0.0),
             ("不对称标记（右侧壁变缓）", mark_profile(0.12, 0.16),
              COLORS["ws"], -0.17)]
    for name, (x, z), c, off in cases:
        ax.fill_between(x, z + off, off, color=c, alpha=0.25)
        ax.plot(x, z + off, color=c, lw=1.5)
        cg = centroid(x, z)
        ax.axvline(0, ymin=0, ymax=1, color=COLORS["gray"], lw=0.5, ls=":")
        ax.plot([cg * 20, cg * 20], [off - 0.115, off + 0.015], color=c, lw=2)
        ax.text(1.05, off - 0.05, f"{name}\n测得中心偏移 {cg*1000:+.1f} nm",
                fontsize=9, color=c, va="center")
    ax.set_xlim(-1.6, 2.9)
    ax.set_ylim(-0.33, 0.06)
    ax.set_xlabel("x (µm)")
    ax.set_ylabel("深度 (µm)")
    ax.set_title("(a) 单个对准标记截面：侧壁不对称 → 测得中心偏移\n"
                 "（竖线 = 测得中心，偏移量放大 20 倍显示；虚线 = 几何中心）", fontsize=11)

    ax = axs[1]
    draw_wafer(ax, d["C"])
    g = 6.0
    q1 = ax.quiver(d["C"][:, 0], d["C"][:, 1], d["ovx"], d["ovy"], angles="xy",
                   scale_units="xy", scale=1 / g, width=0.003, color=COLORS["ma"],
                   label="由此产生的各场套刻误差")
    ax.quiver(d["marks"][:, 0], d["marks"][:, 1], d["mdx"], d["mdy"], angles="xy",
              scale_units="xy", scale=1 / g, width=0.005, color=COLORS["ws"],
              label="对准标记的表观偏移")
    ax.scatter(d["marks"][:, 0], d["marks"][:, 1], s=14, color=COLORS["ws"], zorder=5)
    ax.quiverkey(q1, 0.88, 0.04, 2, "2 nm", labelpos="E", coordinates="axes")
    ax.legend(loc="lower left", fontsize=9)
    ax.set_title(f"(b) 16 个标记的偏移被线性模型解读为硅片放大\n"
                 f"拟合放大 x={d['mag'][0]:.3f} ppm, y={d['mag'][1]:.3f} ppm"
                 f" → 施加到所有场", fontsize=11)

    fig.suptitle("演示 4 · 对准标记误差的传递（数值为示意）", fontsize=13)
    fig.tight_layout()
    return fig
