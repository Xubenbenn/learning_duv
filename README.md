# learning_duv

学习 ASML DUV（193 nm ArF 浸没式）光刻机的笔记和代码。

## DUV 整机 3D 示意模型（初版）

用 Python + matplotlib 把光刻机的主要组件搭成简化几何体，用来理解**各组件的相对位置和大致形状**。

> 这是示意模型，尺寸**不按真实比例**。只有掩模（152 mm）和硅片（300 mm 直径）用的是真实尺寸。

![斜视图](docs/duv_iso.png)
![正视图](docs/duv_front.png)

### 运行

```bash
pip install -r requirements.txt

python visualize_duv.py                          # 交互窗口，鼠标拖动旋转
python visualize_duv.py --view front             # 预设视角：iso / front / side / top
python visualize_duv.py --elev 30 --azim -40     # 自定义视角
python visualize_duv.py --save duv.png           # 只保存图片
python visualize_duv.py --hide handling metrology  # 隐藏某些分组或组件 key
python visualize_duv.py --lang en                # 英文标签
python visualize_duv.py --list                   # 打印组件清单和坐标范围
```

如果系统里有中文字体（如微软雅黑、黑体、PingFang、Noto Sans CJK），标签会自动显示中文，否则退回英文。

### 模型里有什么

坐标系：z 竖直向上；光沿 激光器 → 照明系统 → 掩模 → 投影物镜 → 硅片 自上而下传播；y 是扫描方向。

| 分组 | 组件 | 说明 |
|---|---|---|
| 光源 | ArF 准分子激光器、光束传输管路 | 激光器独立放在地面上，光束经管路送到机台顶部 |
| 照明系统 | 光瞳整形 (FlexRay)、积分器、聚光镜、ReMa 遮光叶片 | 整形入射角分布并匀光，叶片限定曝光视场 |
| 掩模侧 | 掩模台、掩模、掩模传输 | 掩模台沿 y 方向扫描 |
| 投影物镜 | 镜筒、镜片组 | 4× 缩小，NA 1.35 |
| 硅片侧 | 浸没头、双工件台（曝光位 / 测量位）、硅片 | TWINSCAN：一个台子曝光的同时，另一个台子做测量 |
| 测量/结构 | 计量框架、对准传感器、调平传感器、基座 | 测量传感器吊挂在计量框架下方 |
| 传输系统 | 硅片传输 | |

图中的箭头表示运动：掩模台与硅片台**反向同步扫描**，速度比为 4:1；两个工件台在测量位与曝光位之间交换。

### 代码结构

```
duv3d/
  geometry.py   # 基础几何体：长方体、圆柱、圆台、圆环 → 多边形面
  layout.py     # 组件定义与布局参数（改顶部常量即可调整位置）
  viewer.py     # matplotlib 3D 渲染：着色、标签引线、图例、视角
visualize_duv.py  # 命令行入口
```

新增组件：在 `layout.py` 的 `build_scene()` 里追加一个 `Part(...)`，用 `geometry` 里的形状函数生成面，并选一个分组即可。

## 曝光与量测误差可视化（演示）

只关注掩模台、物镜、工件台、硅片这一段光路，把各类误差统一换算到硅片面，再用最合适的视图分别观察。数据来自一个简化的正向仿真模型，**数值仅作示意**。

```bash
python error_demos.py                  # 生成全部演示图到 docs/errors/
python error_demos.py --only stage     # 只生成某一个
python error_demos.py --show           # 交互窗口；误差预算图带滑块
```

| 演示 | 视图 | 用来看什么 |
|---|---|---|
| 1 `stage` | 时域曲线 + 频谱 | 工件台/掩模台伺服误差、同步误差 `ws − rs/4`，及其 MA（→套刻）与 MSD（→模糊） |
| 2 `overlay` | 套刻矢量图 + 分解 | 片间线性分量、场内指纹（物镜畸变、扫描 MA）、残差 |
| 3 `focus` | 高度图 + 直方图 | 硅片形貌、调平后剩余、调平测量误差、场曲合成的离焦 |
| 4 `alignment` | 标记截面 + 矢量图 | 标记不对称 → 对准偏移 → 被模型误判为硅片放大 |
| 5 `budget` | 误差预算条形图 | 各误差源占比，RSS 合成与直接相加的差别 |
| 6 `schematic` | 放大形变侧视图 | 倒像 + 4 倍缩小下，掩模/物镜/工件台误差如何合成为套刻与离焦 |

![MA/MSD](docs/errors/1_stage_sync.png)
![套刻分解](docs/errors/2_overlay_map.png)

代码在 `duverr/`，每个演示一个文件，`simulate()` 生成数据、`plot()` 画图；`simulate()` 支持传入 `gains` 等参数来调整各误差源的大小。

### 后续可以做

- 换用 plotly / pyvista，获得更流畅的交互和更好的遮挡效果
- 加入扫描动画（掩模台与工件台同步运动、双台交换）
- 投影物镜内部按真实光路画出镜片截面，以及照明光瞳的形状切换
