"""用 matplotlib 绘制场景。"""
from __future__ import annotations

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.patches import Patch
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

from .layout import GROUPS, Scene

CJK_FONTS = ["Noto Sans CJK SC", "Microsoft YaHei", "SimHei", "PingFang SC",
             "Heiti SC", "WenQuanYi Zen Hei", "Source Han Sans SC", "Arial Unicode MS"]

VIEWS = {
    "iso":   (22, -58),   # 斜视图
    "front": (0, -90),    # 正视图（看 x-z 平面）
    "side":  (0, 0),      # 侧视图（看 y-z 平面）
    "top":   (89, -90),   # 俯视图
}


def pick_language(lang: str) -> str:
    """lang='auto' 时，有中文字体就用中文，否则退回英文。"""
    available = {f.name for f in font_manager.fontManager.ttflist}
    cjk = [f for f in CJK_FONTS if f in available]
    if cjk:
        matplotlib.rcParams["font.sans-serif"] = cjk + matplotlib.rcParams["font.sans-serif"]
        matplotlib.rcParams["axes.unicode_minus"] = False
    if lang == "auto":
        return "zh" if cjk else "en"
    return lang


def _nearest_point(lo, hi, p):
    """包围盒上离标签最近的点，作为引线终点。"""
    return np.clip(p, lo, hi)


def render(scene: Scene, lang: str = "auto", view: str = "iso",
           elev: float | None = None, azim: float | None = None,
           hide: tuple[str, ...] = (), labels: bool = True,
           figsize=(14, 9)):
    lang = pick_language(lang)
    fig = plt.figure(figsize=figsize)
    ax = fig.add_subplot(projection="3d")

    parts = [p for p in scene.parts if p.group not in hide and p.key not in hide]
    for p in parts:
        coll = Poly3DCollection(p.faces, facecolors=p.rgb, edgecolors=p.rgb,
                                linewidths=0.2, alpha=p.alpha)
        ax.add_collection3d(coll)
        if labels and p.label_at is not None:
            lo, hi = p.bounds
            target = _nearest_point(lo, hi, np.array(p.label_at))
            ax.plot(*zip(p.label_at, target), color="#888780", linewidth=0.6, zorder=8)
            ax.text(*p.label_at, p.name(lang), fontsize=8, color="#2C2C2A",
                    ha="center", va="center", zorder=10,
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.7))

    for b in scene.beams:
        pts = np.array(b.points)
        ax.plot(pts[:, 0], pts[:, 1], pts[:, 2], b.style, color=b.color,
                linewidth=b.width, zorder=9)

    for a in scene.arrows:
        ax.quiver(*a.origin, *a.vector, color=a.color, linewidth=2,
                  arrow_length_ratio=0.25)
        if labels:
            pos = a.label_at or tuple(np.array(a.origin) + np.array(a.vector) / 2 + [0, 0, 45])
            ax.text(*pos, a.zh if lang == "zh" else a.en, fontsize=7, color=a.color,
                    ha="center", va="center")

    # 坐标范围与等比例显示
    pts = np.vstack([np.vstack(p.faces) for p in parts])
    lo, hi = pts.min(axis=0) - 100, pts.max(axis=0) + 200
    ax.set_xlim(lo[0], hi[0]); ax.set_ylim(lo[1], hi[1]); ax.set_zlim(0, hi[2])
    ax.set_box_aspect(hi - np.array([lo[0], lo[1], 0]))
    ax.set_xlabel("x (mm)"); ax.set_ylabel("y (mm)  ← 扫描方向 →" if lang == "zh" else "y (mm, scan)")
    ax.set_zlabel("z (mm)")

    if view == "front":      # 正视图里 y 轴退化成一个点，隐藏其刻度
        ax.set_yticks([]); ax.set_ylabel("")
    elif view == "side":
        ax.set_xticks([]); ax.set_xlabel("")

    e, az = VIEWS.get(view, VIEWS["iso"])
    ax.view_init(elev=elev if elev is not None else e, azim=azim if azim is not None else az)

    used = [k for k in GROUPS if any(p.group == k for p in parts)]
    handles = [Patch(color=GROUPS[k]["color"], label=GROUPS[k][lang]) for k in used]
    ax.legend(handles=handles, loc="upper left", fontsize=9, frameon=False)
    title = ("ASML DUV 浸没式光刻机 · 组件相对位置示意（非真实比例）" if lang == "zh"
             else "ASML DUV immersion scanner - component layout (not to scale)")
    ax.set_title(title, fontsize=12)
    fig.tight_layout()
    return fig, ax
