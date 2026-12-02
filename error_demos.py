"""DUV 误差可视化演示入口。

    python error_demos.py                     # 生成全部演示图到 docs/errors/
    python error_demos.py --only stage overlay
    python error_demos.py --show              # 弹出交互窗口（误差预算带滑块）
"""
from __future__ import annotations

import argparse
import os
import sys

DEMOS = ["stage", "overlay", "focus", "alignment", "budget", "schematic"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="DUV 误差可视化演示")
    ap.add_argument("--only", nargs="*", choices=DEMOS, help="只生成指定的演示")
    ap.add_argument("--out", default="docs/errors", help="图片输出目录")
    ap.add_argument("--show", action="store_true", help="弹出交互窗口而不是保存图片")
    ap.add_argument("--dpi", type=int, default=130)
    args = ap.parse_args(argv)

    import matplotlib
    if not args.show:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from duverr import alignment, budget, focus, overlay, schematic, stage
    from duverr.common import setup_fonts

    lang = setup_fonts()
    todo = args.only or DEMOS

    # 仿真（后面的演示会复用前面的结果）
    st = stage.simulate(seed=1)
    st_x = stage.simulate(seed=7, ws_gain=0.6, rs_gain=0.6)   # x 方向同步误差，量级小一些
    ov = overlay.simulate(ma_y=(st["y"], st["ma"]), ma_x=(st_x["y"], st_x["ma"]))
    dec = overlay.decompose(ov)
    fo = focus.simulate()
    al = alignment.simulate()

    figs = {}
    if "stage" in todo:
        figs["1_stage_sync"] = stage.plot(st, lang)
    if "overlay" in todo:
        figs["2_overlay_map"] = overlay.plot(ov, dec, lang)
    if "focus" in todo:
        figs["3_focus_leveling"] = focus.plot(fo, lang)
    if "alignment" in todo:
        figs["4_alignment_mark"] = alignment.plot(al, lang)
    if "budget" in todo:
        items = budget.build_items(st, dec, fo, al)
        figs["5_error_budget"] = budget.plot(*items, interactive=args.show)
    if "schematic" in todo:
        figs["6_exaggerated_schematic"] = schematic.plot()

    if args.show:
        plt.show()
        return 0
    os.makedirs(args.out, exist_ok=True)
    for name, fig in figs.items():
        path = os.path.join(args.out, f"{name}.png")
        fig.savefig(path, dpi=args.dpi)
        print("已保存:", path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
