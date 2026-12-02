"""演示 5：误差预算。

各误差源相互独立时，总误差按平方和开根号（RSS）合成，而不是直接相加。
交互模式下每个误差源有一个滑块（倍率 0~3），可以看出总预算对哪一项最敏感。
部分数值取自演示 1~4 的仿真结果，其余为示意值。
"""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np

from .common import COLORS

OVERLAY_TARGET = 2.5   # nm，示意目标
FOCUS_TARGET = 45.0    # nm，示意目标


def build_items(stage_res=None, ov_dec=None, focus=None, align=None):
    from .common import mean3sigma
    ma = mean3sigma(stage_res["ma"]) if stage_res else 1.0
    hi = (max(mean3sigma(ov_dec["res"][0]), mean3sigma(ov_dec["res"][1]))
          if ov_dec else 1.5)
    al = float(np.max(np.hypot(align["ovx"], align["ovy"]))) if align else 1.2
    overlay = [
        ("扫描同步 MA", ma),
        ("掩模写入误差 (÷4)", 1.0),
        ("物镜畸变残余", 0.8),
        ("对准 / 标记", al),
        ("硅片高阶形变残余", hi),
        ("热效应 (镜头/硅片)", 0.7),
        ("量测噪声", 0.3),
    ]
    def s3(Z):
        z = Z[np.isfinite(Z)]
        return float(3 * z.std())
    focus_items = [
        ("硅片不平度残余", s3(focus["leveled"]) if focus else 15.0),
        ("调平测量误差", s3(focus["sensor"]) if focus else 8.0),
        ("物镜场曲", s3(focus["curv"]) if focus else 10.0),
        ("工件台 z 向 MA", 6.0),
        ("镜头发热焦漂", 8.0),
    ]
    return overlay, focus_items


def _draw(ax, items, scales, target, title, unit="nm"):
    ax.clear()
    names = [n for n, _ in items]
    vals = np.array([v for _, v in items]) * np.asarray(scales)
    rss = float(np.sqrt((vals ** 2).sum()))
    lin = float(vals.sum())
    share = vals ** 2 / max(rss ** 2, 1e-12) * 100
    ypos = np.arange(len(items))[::-1] + 2
    ax.barh(ypos, vals, color=COLORS["ma"], alpha=0.8)
    for y, v, s in zip(ypos, vals, share):
        ax.text(v + 0.02 * max(lin, target), y, f"{v:.2f}  (占方差 {s:.0f}%)", va="center", fontsize=9)
    ax.barh([1], [rss], color=COLORS["sync"])
    ax.barh([0], [lin], color=COLORS["gray"], alpha=0.6)
    ax.text(rss + 0.02 * max(lin, target), 1, f"{rss:.2f}", va="center", fontsize=10, weight="bold")
    ax.text(lin + 0.02 * max(lin, target), 0, f"{lin:.2f}", va="center", fontsize=9)
    ax.axvline(target, color=COLORS["msd"], ls="--", lw=1.2)
    ax.text(target, len(items) + 2.6, f"示意目标 {target:g} {unit}", color=COLORS["msd"],
            ha="center", fontsize=9)
    ax.set_yticks(list(ypos) + [1, 0])
    ax.set_yticklabels(names + ["总计 (RSS 合成)", "直接相加（对比）"])
    ax.set_xlim(0, max(lin, target) * 1.35)
    ax.set_ylim(-0.7, len(items) + 3.1)
    ax.set_xlabel(unit)
    ax.set_title(title, fontsize=11)


def plot(overlay_items, focus_items, interactive: bool = False):
    if not interactive:
        fig, axs = plt.subplots(1, 2, figsize=(15, 6.5))
        _draw(axs[0], overlay_items, np.ones(len(overlay_items)), OVERLAY_TARGET,
              "(a) 套刻误差预算（|mean|+3σ）")
        _draw(axs[1], focus_items, np.ones(len(focus_items)), FOCUS_TARGET,
              "(b) 焦面误差预算（3σ）")
        fig.suptitle("演示 5 · 误差预算：独立误差按平方和开根号合成（数值为示意）", fontsize=13)
        fig.tight_layout()
        return fig

    from matplotlib.widgets import Slider
    n1, n2 = len(overlay_items), len(focus_items)
    fig = plt.figure(figsize=(15, 9))
    ax1 = fig.add_axes([0.13, 0.42, 0.33, 0.5])
    ax2 = fig.add_axes([0.62, 0.42, 0.33, 0.5])
    s1 = np.ones(n1)
    s2 = np.ones(n2)
    sliders = []

    def redraw():
        _draw(ax1, overlay_items, s1, OVERLAY_TARGET, "套刻误差预算（拖动滑块调整各项倍率）")
        _draw(ax2, focus_items, s2, FOCUS_TARGET, "焦面误差预算")
        fig.canvas.draw_idle()

    for k, (name, _) in enumerate(overlay_items):
        a = fig.add_axes([0.13, 0.33 - k * 0.04, 0.3, 0.025])
        sl = Slider(a, name, 0, 3, valinit=1)
        sl.on_changed(lambda v, k=k: (s1.__setitem__(k, v), redraw()))
        sliders.append(sl)
    for k, (name, _) in enumerate(focus_items):
        a = fig.add_axes([0.62, 0.33 - k * 0.04, 0.3, 0.025])
        sl = Slider(a, name, 0, 3, valinit=1)
        sl.on_changed(lambda v, k=k: (s2.__setitem__(k, v), redraw()))
        sliders.append(sl)
    fig._sliders = sliders  # 保持引用，防止被回收
    redraw()
    return fig
