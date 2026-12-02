"""DUV 浸没式光刻机（参考 ASML TWINSCAN NXT 系列）的组件布局。

说明：
- 这是用于学习的示意模型，只表达组件的相对位置和大致形状，尺寸不按真实比例。
- 只有掩模 (152 mm) 和硅片 (300 mm) 用的是真实尺寸，其余均为示意。
- 单位 mm；z 轴竖直向上，光从顶部照明系统向下经过掩模、投影物镜到达硅片。
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from . import geometry as g

# ---------------------------------------------------------------------------
# 子系统分组：决定颜色和图例
# ---------------------------------------------------------------------------
GROUPS = {
    "source":     {"zh": "光源",       "en": "Light source",    "color": "#EF9F27"},
    "illum":      {"zh": "照明系统",   "en": "Illumination",    "color": "#7F77DD"},
    "reticle":    {"zh": "掩模侧",     "en": "Reticle side",    "color": "#1D9E75"},
    "projection": {"zh": "投影物镜",   "en": "Projection lens", "color": "#378ADD"},
    "wafer":      {"zh": "硅片侧",     "en": "Wafer side",      "color": "#D85A30"},
    "metrology":  {"zh": "测量/结构",  "en": "Metrology/frame", "color": "#888780"},
    "handling":   {"zh": "传输系统",   "en": "Handling",        "color": "#B4B2A9"},
}

# ---------------------------------------------------------------------------
# 关键位置参数（改这里即可整体调整布局）
# ---------------------------------------------------------------------------
LENS_X = 0.0          # 投影物镜（曝光位）光轴所在 x
MEAS_X = 900.0        # 测量位 x（TWINSCAN 双工件台的另一个台子）
BASE_TOP = 150.0      # 基座顶面高度
CHUCK_H = 80.0        # 工件台（卡盘）厚度
WAFER_R = 150.0       # 300 mm 硅片
WAFER_T = 6.0         # 硅片厚度（真实 0.775 mm，放大以便看见）
LENS_BOTTOM = 266.0   # 物镜最后一片镜片底部高度
LENS_TOP = 1244.0     # 物镜顶部高度
RETICLE_Z = 1375.0    # 掩模底面高度
ILLUM_Z = 1880.0      # 照明系统水平段中心高度
LASER_X = -2300.0     # 激光器 x

WAFER_TOP = BASE_TOP + CHUCK_H + WAFER_T


@dataclass
class Part:
    key: str
    zh: str
    en: str
    group: str
    faces: list
    alpha: float = 0.85
    label_at: tuple | None = None   # 标签位置；None 表示不标注
    color: str | None = None        # 不填则用分组颜色

    def name(self, lang: str) -> str:
        return self.zh if lang == "zh" else self.en

    @property
    def rgb(self) -> str:
        return self.color or GROUPS[self.group]["color"]

    @property
    def bounds(self):
        pts = np.vstack(self.faces)
        return pts.min(axis=0), pts.max(axis=0)


@dataclass
class Beam:
    """光路或光束示意线。"""
    points: list
    color: str = "#7F77DD"
    width: float = 2.0
    style: str = "--"


@dataclass
class Arrow:
    """运动方向示意（例如扫描方向）。"""
    origin: tuple
    vector: tuple
    color: str
    zh: str = ""
    en: str = ""
    label_at: tuple | None = None


@dataclass
class Scene:
    parts: list[Part] = field(default_factory=list)
    beams: list[Beam] = field(default_factory=list)
    arrows: list[Arrow] = field(default_factory=list)


def _lens_elements() -> list:
    """投影物镜内部的镜片组：一串厚度不同、半径起伏的圆盘。"""
    faces = []
    zs = np.linspace(LENS_BOTTOM + 130, LENS_TOP - 90, 13)
    for k, z in enumerate(zs):
        r = 150 + 45 * np.sin(k / (len(zs) - 1) * np.pi * 1.6 + 0.4)
        faces += g.cylinder((LENS_X, 0, z), 16, r, n=32)
    return faces


def build_scene() -> Scene:
    s = Scene()
    P = s.parts.append

    # ---------------- 结构与基座 ----------------
    P(Part("base", "基座 / 平衡质量块", "Base frame / balance mass", "metrology",
           g.box_from_bounds(-650, 1450, -650, 650, 0, BASE_TOP), alpha=0.35,
           label_at=(-1250, 0, 40)))

    # 计量框架：一块中间开孔的板，吊挂物镜与测量传感器
    fz0, fz1 = 700.0, 740.0
    hole = 280.0
    frame = (g.box_from_bounds(-500, -hole, -450, 450, fz0, fz1)
             + g.box_from_bounds(hole, 1250, -450, 450, fz0, fz1)
             + g.box_from_bounds(-hole, hole, -450, -hole, fz0, fz1)
             + g.box_from_bounds(-hole, hole, hole, 450, fz0, fz1))
    P(Part("metro_frame", "计量框架", "Metrology frame", "metrology",
           frame, alpha=0.30, label_at=(1450, 0, fz1 + 40)))

    # ---------------- 光源 ----------------
    P(Part("laser", "ArF 准分子激光器 (193 nm)", "ArF excimer laser (193 nm)", "source",
           g.box_from_bounds(LASER_X - 450, LASER_X + 450, -350, 350, 0, 1500), alpha=0.55,
           label_at=(LASER_X, -350, 1560)))
    tube_r = 45
    P(Part("beam_delivery", "光束传输管路", "Beam delivery", "source",
           g.cylinder((LASER_X, 0, 1500), ILLUM_Z - 1500, tube_r)
           + g.box_from_bounds(LASER_X, -1500, -tube_r, tube_r,
                               ILLUM_Z - tube_r, ILLUM_Z + tube_r),
           alpha=0.35, label_at=(LASER_X + 300, 0, ILLUM_Z + 160)))

    # ---------------- 照明系统 ----------------
    P(Part("illum_body", "照明系统", "Illuminator", "illum",
           g.box_from_bounds(-1500, 210, -210, 210, ILLUM_Z - 110, ILLUM_Z + 110)
           + g.box_from_bounds(-210, 210, -210, 210, 1470, ILLUM_Z - 110),
           alpha=0.18, label_at=(-50, 0, ILLUM_Z + 210)))
    P(Part("flexray", "光瞳整形 (FlexRay)", "Pupil shaper (FlexRay)", "illum",
           g.box((-1150, 0, ILLUM_Z), (180, 260, 160)), alpha=0.9, color="#534AB7",
           label_at=(-1250, 0, ILLUM_Z - 260)))
    P(Part("integrator", "积分器 / 匀光", "Integrator", "illum",
           g.box((-650, 0, ILLUM_Z), (320, 160, 100)), alpha=0.9, color="#AFA9EC",
           label_at=(-750, 0, ILLUM_Z + 210)))
    P(Part("condenser", "聚光镜组", "Condenser", "illum",
           g.cylinder((0, 0, 1560), 20, 150) + g.cylinder((0, 0, 1640), 20, 165),
           alpha=0.8, color="#AFA9EC", label_at=(560, 0, 1700)))
    P(Part("rema", "视场遮光叶片 (ReMa)", "ReMa blades", "illum",
           g.box((-95, 0, 1490), (110, 260, 8)) + g.box((95, 0, 1490), (110, 260, 8)),
           alpha=0.95, color="#3C3489", label_at=(560, 0, 1560)))

    # ---------------- 掩模侧 ----------------
    P(Part("reticle_stage", "掩模台 (沿 y 扫描)", "Reticle stage (scans in y)", "reticle",
           g.box_from_bounds(-500, -110, -300, 300, RETICLE_Z - 70, RETICLE_Z)
           + g.box_from_bounds(110, 500, -300, 300, RETICLE_Z - 70, RETICLE_Z)
           + g.box_from_bounds(-110, 110, -300, -110, RETICLE_Z - 70, RETICLE_Z)
           + g.box_from_bounds(-110, 110, 110, 300, RETICLE_Z - 70, RETICLE_Z),
           alpha=0.45, label_at=(-850, 0, RETICLE_Z - 60)))
    P(Part("reticle", "掩模 (6 英寸石英+铬)", "Reticle (6\" quartz + Cr)", "reticle",
           g.box((0, 0, RETICLE_Z + 4), (152, 152, 8)), alpha=0.95, color="#085041",
           label_at=(-700, 0, RETICLE_Z + 110)))
    P(Part("reticle_handler", "掩模传输/掩模库", "Reticle handler", "handling",
           g.box_from_bounds(620, 1050, -260, 260, RETICLE_Z - 160, RETICLE_Z + 120),
           alpha=0.4, label_at=(835, 0, RETICLE_Z - 230)))

    # ---------------- 投影物镜 ----------------
    P(Part("lens_barrel", "投影物镜 (4× 缩小, NA 1.35)", "Projection lens (4x, NA 1.35)",
           "projection",
           g.frustum((LENS_X, 0, LENS_BOTTOM), 110, 75, 230)
           + g.cylinder((LENS_X, 0, LENS_BOTTOM + 110), LENS_TOP - LENS_BOTTOM - 170, 230)
           + g.cylinder((LENS_X, 0, LENS_TOP - 60), 60, 265),
           alpha=0.15, label_at=(-700, 0, 1000)))
    P(Part("lens_elements", "镜片组", "Lens elements", "projection",
           _lens_elements(), alpha=0.55, color="#85B7EB", label_at=None))

    # ---------------- 硅片侧（TWINSCAN 双工件台） ----------------
    hood_z = WAFER_TOP + 2
    P(Part("immersion_hood", "浸没头 (超纯水)", "Immersion hood (water)", "wafer",
           g.ring((LENS_X, 0, hood_z), 22, 70, 135), alpha=0.8, color="#5DCAA5",
           label_at=(-650, 0, 420)))
    for key, x, zh, en in [("chuck_expose", LENS_X, "工件台 · 曝光位", "Wafer stage · expose"),
                           ("chuck_measure", MEAS_X, "工件台 · 测量位", "Wafer stage · measure")]:
        P(Part(key, zh, en, "wafer",
               g.box_from_bounds(x - 220, x + 220, -220, 220, BASE_TOP, BASE_TOP + CHUCK_H),
               alpha=0.6, label_at=(x - 430, 0, 130) if x == LENS_X else (x + 480, 0, 120)))
        P(Part(key.replace("chuck", "wafer"), "硅片 (300 mm)", "Wafer (300 mm)", "wafer",
               g.cylinder((x, 0, BASE_TOP + CHUCK_H), WAFER_T, WAFER_R, n=48),
               alpha=0.95, color="#444441",
               label_at=(x + 480, 0, 260) if x == MEAS_X else None))

    # 测量位上方的传感器（吊挂在计量框架下）
    P(Part("align_sensor", "对准传感器", "Alignment sensor", "metrology",
           g.box_from_bounds(MEAS_X - 60, MEAS_X + 60, -60, 60, 430, fz0), alpha=0.8,
           color="#5F5E5A", label_at=(MEAS_X + 480, 0, 600)))
    P(Part("level_sensor", "调平传感器 (发射/接收)", "Level sensor (Tx/Rx)", "metrology",
           g.box_from_bounds(MEAS_X - 45, MEAS_X + 45, -280, -190, 360, fz0)
           + g.box_from_bounds(MEAS_X - 45, MEAS_X + 45, 190, 280, 360, fz0),
           alpha=0.8, color="#5F5E5A", label_at=(MEAS_X + 480, 0, 440)))

    P(Part("wafer_handler", "硅片传输", "Wafer handler", "handling",
           g.box_from_bounds(1550, 1950, -260, 260, 0, 550), alpha=0.4,
           label_at=(1750, 0, 640)))

    # ---------------- 光路与运动示意 ----------------
    s.beams.append(Beam([(LASER_X, 0, 1500), (LASER_X, 0, ILLUM_Z),
                         (LENS_X, 0, ILLUM_Z), (LENS_X, 0, WAFER_TOP)],
                        color="#7F77DD", width=2.0))
    # 调平传感器的斜入射光
    s.beams.append(Beam([(MEAS_X, -235, 360), (MEAS_X, 0, WAFER_TOP), (MEAS_X, 235, 360)],
                        color="#E24B4A", width=1.2, style=":"))

    s.arrows.append(Arrow((560, -250, RETICLE_Z - 35), (0, 500, 0), "#0F6E56",
                          "掩模扫描", "Reticle scan", label_at=(560, 0, RETICLE_Z + 30)))
    s.arrows.append(Arrow((-300, 300, BASE_TOP + CHUCK_H / 2), (0, -500 / 4, 0), "#993C1D",
                          "硅片扫描(反向, 1/4 速度)", "Wafer scan (opposite, 1/4 speed)",
                          label_at=(-560, 0, 230)))
    s.arrows.append(Arrow((MEAS_X - 300, -250, BASE_TOP + 40), (-250, 0, 0),
                          "#5F5E5A", "双台交换", "Stage swap", label_at=(475, 0, 330)))
    return s
