"""演示 2：套刻矢量图及其分解（片间线性模型 / 场内指纹 / 残差）。

正向模型：硅片上每个测量点的 (Δx, Δy) =
    片间线性项（平移、硅片放大、旋转）            ← 对准、硅片热膨胀、工件台标定
  + 片间高阶项（硅片工艺形变、吸附形变）
  + 场内线性项（场放大、场旋转）                  ← 掩模、物镜倍率
  + 物镜畸变（三阶、弯曲）
  + 扫描同步 MA（y 方向，来自演示 1）
  + 逐场随机定位误差 + 量测噪声

分解方法与实际套刻分析一致：
  1) 用场中心坐标做 6 参数线性拟合 → 片间线性分量
  2) 剩余部分在所有场的相同场内位置上取平均 → 场内指纹
  3) 再剩下的就是残差（高阶形变 + 随机误差）
"""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np

from .common import (COLORS, FIELD_H, FIELD_W, draw_wafer, field_centers,
                     intrafield_points, mean3sigma)


def simulate(seed: int = 2, ma_y=None, ma_x=None, gains: dict | None = None) -> dict:
    """ma_y / ma_x: (y_field_mm, ma_nm) 元组，来自演示 1；None 则不计扫描误差。"""
    g = {"inter_linear": 1.0, "inter_high": 1.0, "intra_linear": 1.0,
         "lens": 1.0, "scan": 1.0, "random": 1.0}
    g.update(gains or {})
    rng = np.random.default_rng(seed)
    C = field_centers()
    P = intrafield_points(3, 4)
    nf, nk = len(C), len(P)
    Xc, Yc = np.repeat(C[:, 0], nk), np.repeat(C[:, 1], nk)
    x, y = np.tile(P[:, 0], nf), np.tile(P[:, 1], nf)
    Xw, Yw = Xc + x, Yc + y
    dx = np.zeros_like(Xw)
    dy = np.zeros_like(Xw)

    # 片间线性：平移 + 硅片放大 (ppm) + 旋转 (µrad)，单位 nm
    dx += g["inter_linear"] * (0.8 + 0.008 * Xw - 0.005 * Yw)
    dy += g["inter_linear"] * (-0.6 - 0.006 * Yw + 0.005 * Xw)
    # 片间高阶：工艺 / 吸附导致的非线性形变
    u, v = Xw / 150, Yw / 150
    dx += g["inter_high"] * (2.0 * u ** 3 - 1.2 * u * v ** 2)
    dy += g["inter_high"] * (1.5 * v ** 3 + 1.0 * u ** 2 * v)
    # 场内线性：场放大 + 场旋转
    dx += g["intra_linear"] * (0.06 * x - 0.03 * y)
    dy += g["intra_linear"] * (0.04 * y + 0.03 * x)
    # 物镜畸变：沿狭缝方向的三阶项与弯曲（banana）
    xn = x / 13
    dx += g["lens"] * (0.9 * xn ** 3 - 0.4 * xn)
    dy += g["lens"] * (0.6 * xn ** 2 - 0.3)
    # 扫描同步 MA：随场内 y 位置变化，每个场都一样
    if ma_y is not None:
        dy += g["scan"] * np.interp(y + FIELD_H / 2, *ma_y)
    if ma_x is not None:
        dx += g["scan"] * np.interp(y + FIELD_H / 2, *ma_x)
    # 逐场随机定位误差 + 量测噪声
    fe = rng.normal(0, 0.4, (nf, 2))
    dx += g["random"] * (np.repeat(fe[:, 0], nk) + rng.normal(0, 0.3, Xw.size))
    dy += g["random"] * (np.repeat(fe[:, 1], nk) + rng.normal(0, 0.3, Xw.size))

    return dict(C=C, P=P, Xc=Xc, Yc=Yc, x=x, y=y, Xw=Xw, Yw=Yw, dx=dx, dy=dy, nf=nf, nk=nk)


def decompose(d: dict) -> dict:
    A = np.column_stack([np.ones_like(d["Xc"]), d["Xc"], d["Yc"]])
    cx, *_ = np.linalg.lstsq(A, d["dx"], rcond=None)
    cy, *_ = np.linalg.lstsq(A, d["dy"], rcond=None)
    ix, iy = A @ cx, A @ cy
    rx = (d["dx"] - ix).reshape(d["nf"], d["nk"])
    ry = (d["dy"] - iy).reshape(d["nf"], d["nk"])
    fpx, fpy = rx.mean(axis=0), ry.mean(axis=0)
    resx = (rx - fpx).ravel()
    resy = (ry - fpy).ravel()
    model = {"Tx": cx[0], "Ty": cy[0], "Mx(ppm)": cx[1], "My(ppm)": cy[2],
             "Rx(µrad)": -cx[2], "Ry(µrad)": cy[1]}
    return dict(inter=(ix, iy), fp=(fpx, fpy), res=(resx, resy), model=model)


def _stat(u, v):
    return f"x: {mean3sigma(u):.2f} nm   y: {mean3sigma(v):.2f} nm  (|m|+3σ)"


def plot(d: dict, dec: dict, lang: str = "zh"):
    fig, axs = plt.subplots(2, 2, figsize=(13, 12.5))
    gain = 6.0   # 1 nm 画成 6 mm

    def wafer_quiver(ax, u, v, title, color):
        draw_wafer(ax, d["C"])
        q = ax.quiver(d["Xw"], d["Yw"], u, v, angles="xy", scale_units="xy",
                      scale=1 / gain, width=0.0025, color=color)
        ax.quiverkey(q, 0.86, 1.015, 2, "2 nm", labelpos="E", coordinates="axes")
        ax.set_title(title + "\n" + _stat(u, v), fontsize=11)

    wafer_quiver(axs[0, 0], d["dx"], d["dy"], "(a) 实测总套刻误差", COLORS["dark"])
    m = dec["model"]
    wafer_quiver(axs[0, 1], *dec["inter"],
                 f"(b) 片间线性分量  平移 ({m['Tx']:.1f}, {m['Ty']:.1f}) nm，"
                 f"放大 ({m['Mx(ppm)']:.3f}, {m['My(ppm)']:.3f}) ppm", COLORS["ma"])
    wafer_quiver(axs[1, 1], *dec["res"], "(d) 残差：高阶形变 + 随机误差", COLORS["msd"])

    # (c) 场内指纹：放大单个曝光场
    ax = axs[1, 0]
    import matplotlib.patches as mp
    ax.add_patch(mp.Rectangle((-FIELD_W / 2, -FIELD_H / 2), FIELD_W, FIELD_H,
                              fill=False, lw=1, color=COLORS["dark"]))
    fpx, fpy = dec["fp"]
    fg = 2.0  # 1 nm 画成 2 mm（场坐标）
    q = ax.quiver(d["P"][:, 0], d["P"][:, 1], fpx, fpy, angles="xy", scale_units="xy",
                  scale=1 / fg, width=0.006, color=COLORS["rs"])
    ax.quiverkey(q, 0.86, 1.015, 1, "1 nm", labelpos="E", coordinates="axes")
    ax.annotate("", xy=(17, 12), xytext=(17, -12),
                arrowprops=dict(arrowstyle="->", color=COLORS["gray"]))
    ax.text(18, 0, "扫描方向", rotation=90, va="center", fontsize=9, color=COLORS["gray"])
    ax.text(0, -20.5, "← 狭缝方向 →", ha="center", fontsize=9, color=COLORS["gray"])
    ax.set_xlim(-20, 22)
    ax.set_ylim(-22, 21)
    ax.set_aspect("equal")
    ax.set_xlabel("场内 x (mm)")
    ax.set_ylabel("场内 y (mm)")
    ax.set_title("(c) 场内指纹（所有场平均，放大显示一个场）\n"
                 "含：场放大/旋转、物镜畸变、扫描 MA\n" + _stat(fpx, fpy), fontsize=11)

    fig.suptitle("演示 2 · 套刻矢量图与误差分解（箭头已放大，数值为示意）", fontsize=13)
    fig.tight_layout()
    return fig
