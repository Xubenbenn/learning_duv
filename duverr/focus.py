"""演示 3：焦面 / 调平。

离焦 = 调平之后剩下的硅片表面起伏 + 调平传感器测量误差 + 物镜场曲。
- 硅片表面形貌：整体碗形 + 边缘塌边 + 局部起伏（几十 nm 量级）。
- 调平：工件台根据测量结果调整高度和倾斜。这里简化为每个场拟合一个平面
  （真实机台沿扫描方向是动态调整的，修正能力更强）。
- 场曲：物镜像面不是理想平面，沿狭缝方向呈二次型。
数值均为示意。
"""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np

from .common import COLORS, FIELD_H, FIELD_W, WAFER_R, draw_wafer, field_centers

DOF_BUDGET = 45.0  # nm，示意的可用焦深（±）


def simulate(seed: int = 3, res: float = 1.0, gains: dict | None = None) -> dict:
    g = {"topo": 1.0, "sensor": 1.0, "curv": 1.0}
    g.update(gains or {})
    rng = np.random.default_rng(seed)
    xs = np.arange(-WAFER_R, WAFER_R + res, res)
    X, Y = np.meshgrid(xs, xs)
    R = np.hypot(X, Y)

    topo = 30 * (R / WAFER_R) ** 2 - 15
    topo -= 80 * np.clip((R - 130) / 17, 0, None) ** 2
    for _ in range(6):  # 局部起伏：随机方向的长波正弦
        k = 2 * np.pi / rng.uniform(25, 70)
        a = rng.uniform(0, np.pi)
        topo += rng.uniform(2, 6) * np.sin(k * (X * np.cos(a) + Y * np.sin(a)) + rng.uniform(0, 6))
    topo *= g["topo"]

    C = field_centers()
    owner = np.full(X.shape, -1)
    for i, (cx, cy) in enumerate(C):
        inside = (np.abs(X - cx) <= FIELD_W / 2) & (np.abs(Y - cy) <= FIELD_H / 2) & (R <= 147)
        owner[inside] = i

    leveled = np.full(X.shape, np.nan)
    plane = np.full(X.shape, np.nan)
    curv = np.full(X.shape, np.nan)
    for i, (cx, cy) in enumerate(C):
        m = owner == i
        if m.sum() < 10:
            continue
        A = np.column_stack([np.ones(m.sum()), X[m] - cx, Y[m] - cy])
        coef, *_ = np.linalg.lstsq(A, topo[m], rcond=None)
        plane[m] = A @ coef
        leveled[m] = topo[m] - plane[m]
        xn = (X[m] - cx) / (FIELD_W / 2)
        curv[m] = g["curv"] * 12 * (xn ** 2 - 1 / 3)       # 场曲，去均值

    sensor = 3 * (np.sin(X / 23 + 1) * np.cos(Y / 31) ) + 10 * np.clip((R - 135) / 12, 0, None) ** 2
    sensor = g["sensor"] * np.where(owner >= 0, sensor, np.nan)
    defocus = leveled + sensor + curv
    topo = np.where(R <= 147, topo, np.nan)
    return dict(X=X, Y=Y, C=C, topo=topo, plane=plane, leveled=leveled,
                sensor=sensor, curv=curv, defocus=defocus)


def plot(d: dict, lang: str = "zh"):
    fig, axs = plt.subplots(2, 2, figsize=(13, 11.5))
    ext = [d["X"].min(), d["X"].max(), d["Y"].min(), d["Y"].max()]

    def show(ax, Z, title, vmax):
        im = ax.imshow(Z, origin="lower", extent=ext, cmap="RdBu_r", vmin=-vmax, vmax=vmax)
        draw_wafer(ax, d["C"], field_alpha=0.5)
        fig.colorbar(im, ax=ax, shrink=0.8, label="nm")
        ax.set_title(title, fontsize=11)

    show(axs[0, 0], d["topo"], "(a) 硅片表面形貌：碗形 + 边缘塌边 + 局部起伏", 80)
    show(axs[0, 1], d["leveled"], "(b) 调平后剩余（每场扣除高度和倾斜）", 25)
    dz = d["defocus"][np.isfinite(d["defocus"])]
    show(axs[1, 0], d["defocus"],
         f"(c) 总离焦 = 剩余 + 调平测量误差 + 物镜场曲\n3σ = {3*dz.std():.1f} nm", 25)

    ax = axs[1, 1]
    parts = [("调平后剩余", d["leveled"], COLORS["ma"]),
             ("调平测量误差", d["sensor"], COLORS["rs"]),
             ("物镜场曲", d["curv"], COLORS["ws"])]
    bins = np.linspace(-60, 60, 121)
    for name, Z, c in parts:
        z = Z[np.isfinite(Z)]
        ax.hist(z, bins=bins, histtype="step", lw=1.2, color=c, density=True,
                label=f"{name}  3σ={3*z.std():.1f} nm")
    ax.hist(dz, bins=bins, color=COLORS["sync"], alpha=0.35, density=True,
            label=f"总离焦  3σ={3*dz.std():.1f} nm")
    for s in (-DOF_BUDGET, DOF_BUDGET):
        ax.axvline(s, color=COLORS["msd"], ls="--", lw=1)
    ax.text(DOF_BUDGET + 1, ax.get_ylim()[1] * 0.9, f"示意焦深预算\n±{DOF_BUDGET:.0f} nm",
            fontsize=9, color=COLORS["msd"])
    frac = np.mean(np.abs(dz) > DOF_BUDGET) * 100
    ax.set_title(f"(d) 离焦分布：超出焦深预算的面积 {frac:.2f}%", fontsize=11)
    ax.set_xlabel("离焦 (nm)")
    ax.set_ylabel("概率密度")
    ax.legend(fontsize=8, loc="upper left")

    fig.suptitle("演示 3 · 焦面与调平（数值为示意）", fontsize=13)
    fig.tight_layout()
    return fig
