# Manimations

Manim Community 动画合集。仓库在根目录统一管理 Python 依赖与版本控制；各子目录保留自己的说明与源文件，渲染产出（`media/`）不纳入版本控制。

## 子项目

| 目录 | 场景类 | 说明 |
| --- | --- | --- |
| `Fourier_Transform/` | `FourierTransformDemo` | 傅里叶变换：时域方波逼近与频域变换的动画演示 |
| `Reidemeister_moves/` | `DirectedCircleDeformation` | 有向圆环的交错与逐环折叠（含拓扑原理说明） |

各子项目的数学原理与符号说明见其内部 `principal.md`。

## 环境

- Python `>=3.13`（见根目录 `.python-version`）
- 依赖统一在根目录 `pyproject.toml` 声明（`manim>=0.20.1`），锁定于根目录 `uv.lock`
- 依赖也可直接安装在全局 Python 3.13（`D:\Program Files\Python\Python313\python.exe`），无需虚拟环境

用 uv 同步依赖（在仓库根目录运行）：

```powershell
uv sync
```

## 渲染

依赖全局 Python 3.13 时，在各子项目目录运行：

```powershell
# 傅里叶变换演示
cd Fourier_Transform
python -m manim -qh --fps 30 main.py FourierTransformDemo

# 有向圆环交错与折叠
cd ..\Reidemeister_moves
python -m manim -qh --fps 30 reidemeister_animation.py DirectedCircleDeformation
```

渲染结果输出到各自目录的 `media/`，已被 `.gitignore` 忽略。
