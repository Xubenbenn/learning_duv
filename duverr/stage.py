"""演示 1：工件台 / 掩模台扫描同步误差，及其 MA / MSD。

物理要点
- 扫描曝光时，硅片上某一点只在狭缝扫过它的这段时间 τ = slit / v 内被曝光。
- 这段时间内同步误差的平均值 MA 让图形整体放偏 → 套刻误差。
- 这段时间内同步误差的标准差 MSD 让图形被“抖糊” → 对比度下降、线宽变化。
- 掩模台误差要除以缩小倍率 M=4 才是硅片面的等效误差。
  这里 rs 已换算到硅片坐标方向（已包含像倒置带来的符号变化），因此同步误差 = ws − rs/4。
- 从频域看，MA 相当于一个 sinc 低通滤波器，MSD 则主要由高频振动贡献。

数值均为示意，量级参考公开资料中的纳米级水平，不代表任何具体机型。
"""
from __future__ import annotations

from dataclasses import dataclass

import matplotlib.pyplot as plt
import numpy as np

from .common import COLORS, M, colored_noise, ma_msd


@dataclass
class ScanParams:
    v_scan: float = 600.0     # 硅片台扫描速度 mm/s（示意）
    field_len: float = 33.0   # 场长度（扫描方向）mm
    slit: float = 8.0         # 狭缝在扫描方向的宽度 mm（硅片面，示意）
    fs: float = 50_000.0      # 采样率 Hz


def simulate(p: ScanParams = ScanParams(), seed: int = 1,
             ws_gain: float = 1.0, rs_gain: float = 1.0) -> dict:
    rng = np.random.default_rng(seed)
    T = (p.field_len + p.slit) / p.v_scan
    t = np.arange(0, T, 1 / p.fs)
    ph = rng.uniform(0, 2 * np.pi, 4)

    # 工件台误差（nm）：加速结束后的残余振荡 + 结构共振 + 噪声
    ws = (4.0 * np.exp(-t / 0.006) * np.sin(2 * np.pi * 150 * t)
          + 0.8 * np.sin(2 * np.pi * 420 * t + ph[0])
          + 0.35 * np.sin(2 * np.pi * 1300 * t + ph[1])
          + 0.3 * colored_noise(rng, t.size, p.fs, 2000))
    # 掩模台误差（nm，硅片坐标方向）：行程大、加速度大，误差也更大
    rs = (10.0 * np.exp(-t / 0.008) * np.sin(2 * np.pi * 110 * t + 0.7)
          + 3.0 * np.sin(2 * np.pi * 650 * t + ph[2])
          + 1.2 * colored_noise(rng, t.size, p.fs, 1500)
          + 3.0 * (t / T - 0.5))
    ws, rs = ws_gain * ws, rs_gain * rs
    sync = ws - rs / M

    n = int(round(p.slit / p.v_scan * p.fs))
    ma, msd = ma_msd(sync, n)
    y = t[: ma.size] * p.v_scan            # 场内 y 坐标：该点开始被曝光的时刻 × 速度
    keep = y <= p.field_len
    return dict(t=t, ws=ws, rs=rs, sync=sync, n=n, tau=n / p.fs,
                y=y[keep], ma=ma[keep], msd=msd[keep], p=p)


def spectrum(x: np.ndarray, fs: float):
    """单边幅值谱（nm），加汉宁窗。"""
    w = np.hanning(x.size)
    A = 2 * np.abs(np.fft.rfft((x - x.mean()) * w)) / w.sum()
    f = np.fft.rfftfreq(x.size, 1 / fs)
    return f, A


def plot(res: dict, lang: str = "zh"):
    p = res["p"]
    t_ms = res["t"] * 1e3
    fig, axs = plt.subplots(2, 2, figsize=(14, 9))

    # (a) 时域
    ax = axs[0, 0]
    ax.plot(t_ms, res["ws"], color=COLORS["ws"], lw=1, label="工件台误差 ws")
    ax.plot(t_ms, res["rs"] / M, color=COLORS["rs"], lw=1, label="掩模台误差 rs / 4")
    ax.plot(t_ms, res["sync"], color=COLORS["sync"], lw=1.6, label="同步误差 = ws − rs/4")
    y_pt = p.field_len / 2
    t0 = y_pt / p.v_scan * 1e3
    ax.axvspan(t0, t0 + res["tau"] * 1e3, color=COLORS["sync"], alpha=0.12)
    ax.text(t0 + res["tau"] * 500, ax.get_ylim()[1] * 0.85,
            f"场中心点的曝光窗口\nτ = slit / v = {res['tau']*1e3:.1f} ms",
            ha="center", fontsize=9, color=COLORS["sync"])
    ax.axhline(0, color=COLORS["gray"], lw=0.5)
    ax.set_xlabel("时间 (ms)")
    ax.set_ylabel("误差 (nm，硅片面)")
    ax.set_title("(a) 扫描过程中的伺服误差")
    ax.legend(fontsize=9, loc="lower right")

    # (b) MA
    ax = axs[0, 1]
    ax.plot(res["y"], res["ma"], color=COLORS["ma"], lw=2)
    ax.axhline(0, color=COLORS["gray"], lw=0.5)
    ax.set_xlabel("场内 y 位置 (mm，扫描方向)")
    ax.set_ylabel("MA (nm)")
    ax.set_title(f"(b) MA = 窗口内均值 → 图形位置偏移（套刻）\n"
                 f"|mean|+3σ = {abs(res['ma'].mean()) + 3*res['ma'].std():.2f} nm")

    # (c) MSD
    ax = axs[1, 0]
    ax.plot(res["y"], res["msd"], color=COLORS["msd"], lw=2)
    ax.set_xlabel("场内 y 位置 (mm，扫描方向)")
    ax.set_ylabel("MSD (nm)")
    ax.set_ylim(bottom=0)
    ax.set_title(f"(c) MSD = 窗口内标准差 → 图像模糊（对比度 / 线宽）\n"
                 f"最大值 = {res['msd'].max():.2f} nm")
    ax.text(0.02, 0.05, "场的开头 MSD 较大：加速后的残余振荡还没衰减完",
            transform=ax.transAxes, fontsize=9, color=COLORS["dark"])

    # (d) 频谱 + 滤波特性
    ax = axs[1, 1]
    f, A = spectrum(res["sync"], p.fs)
    sel = (f > 5) & (f < 5000)
    ax.semilogx(f[sel], A[sel], color=COLORS["sync"], lw=1.2, label="同步误差幅值谱")
    ax.set_xlabel("频率 (Hz)")
    ax.set_ylabel("幅值 (nm)")
    ax2 = ax.twinx()
    ff = np.logspace(np.log10(f[sel][0]), np.log10(5000), 600)   # 滤波曲线用细网格
    H_ma = np.abs(np.sinc(ff * res["tau"]))
    H_msd = np.sqrt(np.clip(1 - np.sinc(ff * res["tau"]) ** 2, 0, None))
    ax2.semilogx(ff, H_ma, "--", color=COLORS["ma"], label="MA 传递函数 |sinc(fτ)|")
    ax2.semilogx(ff, H_msd, "--", color=COLORS["msd"], label="MSD 传递函数")
    ax2.set_ylim(0, 1.15)
    ax2.set_ylabel("滤波增益")
    ax.axvline(1 / res["tau"], color=COLORS["gray"], lw=0.6, ls=":")
    ax.text(1 / res["tau"] * 1.08, ax.get_ylim()[1] * 0.9, "1/τ", fontsize=9)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, fontsize=8, loc="upper right")
    ax.set_title("(d) 频域：低频误差进入 MA，高频振动进入 MSD")

    fig.suptitle("演示 1 · 工件台 / 掩模台同步误差与 MA、MSD（数值为示意）", fontsize=13)
    fig.tight_layout()
    return fig
