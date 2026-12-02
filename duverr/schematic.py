"""演示 6：放大形变的侧视示意图（理想位置 vs 实际位置）。

用来建立直觉：纳米级误差放大 10⁵~10⁶ 倍后画在部件上。
要点：DUV 投影物镜成倒像且缩小 4 倍，所以掩模移动 +8 nm，像点在硅片上移动 −2 nm；
这也是掩模台和工件台要反向扫描的原因。
    套刻误差 = 像点位移 − 硅片位移 = (−rs/4 + 物镜像移) − ws
数值均为示意。
"""
from __future__ import annotations

import matplotlib.patches as mp
import matplotlib.pyplot as plt

from .common import COLORS, M

ERR = dict(rs_dx=8.0, lens_dx=0.5, ws_dx=1.0, ws_dz=20.0)   # nm
GX = 6.0     # 横向放大：1 nm → 6 绘图单位
GZ = 1.5     # 纵向放大：1 nm → 1.5 绘图单位

LABEL_X = -290   # 左侧部件名称的 x


def plot(err: dict = ERR):
    fig, ax = plt.subplots(figsize=(13, 9))

    def part(x0, z0, w, h, color, dx=0.0, dz=0.0, poly=None):
        if poly is None:
            ideal = mp.Rectangle((x0, z0), w, h, fill=False, ls="--", lw=1, color=COLORS["gray"])
            actual = mp.Rectangle((x0 + dx, z0 + dz), w, h, color=color, alpha=0.55)
        else:
            ideal = mp.Polygon(poly, closed=True, fill=False, ls="--", lw=1, color=COLORS["gray"])
            actual = mp.Polygon([(x + dx, z + dz) for x, z in poly], closed=True,
                                color=color, alpha=0.35)
        ax.add_patch(ideal)
        ax.add_patch(actual)

    def label(z, text):
        ax.text(LABEL_X, z, text, ha="right", va="center", fontsize=10)

    rs, ws, wz, ld = err["rs_dx"], err["ws_dx"], err["ws_dz"], err["lens_dx"]
    plane_z = 156.0                     # 理想像面 = 理想硅片表面
    # 掩模台与掩模
    part(-220, 620, 440, 34, COLORS["rs"], dx=rs * GX)
    part(-70, 654, 140, 8, "#085041", dx=rs * GX)
    label(637, "掩模台")
    label(676, "掩模")
    # 投影物镜
    lens_poly = [(-110, 560), (110, 560), (110, 300), (40, 230), (-40, 230), (-110, 300)]
    part(0, 0, 0, 0, COLORS["ma"], dx=ld * GX, poly=lens_poly)
    label(400, "投影物镜")
    # 工件台与硅片
    part(-240, 110, 480, 40, COLORS["ws"], dx=ws * GX, dz=wz * GZ)
    part(-160, 150, 320, 6, "#444441", dx=ws * GX, dz=wz * GZ)
    label(130 + wz * GZ, "工件台")
    label(172 + wz * GZ, "硅片")
    # 理想像面
    ax.plot([-200, 240], [plane_z, plane_z], color=COLORS["sync"], lw=0.9, ls=":")
    ax.text(248, plane_z, "理想像面（最佳焦面）", va="center", fontsize=9, color=COLORS["sync"])

    # 光轴、成像光线与像点
    img_dx = -rs / M + ld
    ax.plot([0, 0], [662, plane_z], color=COLORS["gray"], lw=0.6, ls="-.")
    ax.plot([rs * GX, img_dx * GX], [662, plane_z], color=COLORS["sync"], lw=1.2)
    ax.plot(img_dx * GX, plane_z, "o", color=COLORS["sync"], zorder=5)

    # 标注
    ax.annotate("", xy=(rs * GX, 700), xytext=(0, 700),
                arrowprops=dict(arrowstyle="->", color=COLORS["rs"], lw=1.8))
    ax.text(rs * GX / 2, 712, f"掩模台 Δx = +{rs:g} nm（掩模坐标）", ha="center",
            fontsize=9, color=COLORS["rs"])
    ax.annotate("", xy=(img_dx * GX, 92), xytext=(0, 92),
                arrowprops=dict(arrowstyle="->", color=COLORS["sync"], lw=1.8))
    ax.text(0, 70, f"像点 Δx = −rs/4 + 物镜像移 = {img_dx:+.2f} nm", ha="center",
            fontsize=9, color=COLORS["sync"])
    ax.annotate("", xy=(200, plane_z + wz * GZ), xytext=(200, plane_z),
                arrowprops=dict(arrowstyle="->", color=COLORS["ws"], lw=1.8))
    ax.text(212, plane_z + wz * GZ + 4, f"Δz = +{wz:g} nm → 离焦", fontsize=9,
            color=COLORS["ws"])
    ax.text(250, 118, f"工件台 Δx = +{ws:g} nm", fontsize=9, color=COLORS["ws"])

    ov = img_dx - ws
    box = (f"硅片面合成\n"
           f"  像点位移 = −{rs:g}/4 + {ld:g} = {img_dx:+.2f} nm\n"
           f"  硅片位移 = {ws:+.2f} nm\n"
           f"  套刻误差 = 像点 − 硅片 = {ov:+.2f} nm\n"
           f"  离焦 = {wz:+.0f} nm\n\n"
           f"放大倍数：横向 1 nm → {GX:g} 单位，纵向 1 nm → {GZ:g} 单位")
    ax.text(330, 540, box, fontsize=10, va="top",
            bbox=dict(boxstyle="round", fc="white", ec=COLORS["gray"]))
    ax.text(330, 360, "虚线框 = 理想位置\n彩色块 = 实际位置（误差已放大）\n"
            "物镜成倒像：掩模右移 → 像点左移\n（所以掩模台与工件台反向扫描）",
            fontsize=9, va="top", color=COLORS["dark"])

    ax.set_xlim(-400, 720)
    ax.set_ylim(50, 740)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("演示 6 · 放大形变侧视图：误差如何在硅片面合成（数值为示意）", fontsize=13)
    fig.tight_layout()
    return fig
