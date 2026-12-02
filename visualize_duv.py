"""DUV 光刻机 3D 示意模型入口。

示例：
    python visualize_duv.py                      # 打开可旋转的交互窗口
    python visualize_duv.py --view front         # 正视图
    python visualize_duv.py --save duv.png       # 保存图片（不弹窗）
    python visualize_duv.py --hide handling metrology   # 隐藏某些分组或组件
    python visualize_duv.py --list               # 打印组件清单和包围盒
"""
from __future__ import annotations

import argparse
import sys

from duv3d import GROUPS, build_scene
from duv3d.viewer import VIEWS


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="ASML DUV 浸没式光刻机 3D 示意模型")
    ap.add_argument("--view", choices=list(VIEWS), default="iso", help="预设视角")
    ap.add_argument("--elev", type=float, help="自定义仰角（度）")
    ap.add_argument("--azim", type=float, help="自定义方位角（度）")
    ap.add_argument("--lang", choices=["auto", "zh", "en"], default="auto", help="标签语言")
    ap.add_argument("--hide", nargs="*", default=[],
                    help=f"隐藏的分组或组件 key，分组有: {', '.join(GROUPS)}")
    ap.add_argument("--no-labels", action="store_true", help="不显示文字标签")
    ap.add_argument("--save", help="保存为图片文件，例如 duv.png")
    ap.add_argument("--dpi", type=int, default=150)
    ap.add_argument("--list", action="store_true", help="打印组件清单后退出")
    args = ap.parse_args(argv)

    scene = build_scene()

    if args.list:
        print(f"{'key':<16}{'分组':<10}{'名称':<28}{'x 范围':>16}{'z 范围':>16}")
        for p in scene.parts:
            lo, hi = p.bounds
            print(f"{p.key:<16}{GROUPS[p.group]['zh']:<10}{p.zh:<28}"
                  f"{lo[0]:>7.0f}~{hi[0]:<7.0f} {lo[2]:>7.0f}~{hi[2]:<7.0f}")
        return 0

    if args.save:
        import matplotlib
        matplotlib.use("Agg")

    from duv3d import render
    import matplotlib.pyplot as plt

    fig, _ = render(scene, lang=args.lang, view=args.view, elev=args.elev, azim=args.azim,
                    hide=tuple(args.hide), labels=not args.no_labels)
    if args.save:
        fig.savefig(args.save, dpi=args.dpi)
        print(f"已保存: {args.save}")
    else:
        plt.show()
    return 0


if __name__ == "__main__":
    sys.exit(main())
