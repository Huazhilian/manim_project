from manim import *
import numpy as np
import os
from pathlib import Path

# 所有渲染产出统一输出到仓库根目录的 media（而非脚本所在子目录）
config.media_dir = str(Path(__file__).resolve().parent.parent / "media")
# 保留分段缓存，避免渲染结束时批量删除临时文件
config.max_files_cached = -1


class FourierTransformDemo(Scene):
    def construct(self):
        # 1. 场景布局与标题
        title = Text("傅里叶变换：时域与频域", font_size=48).to_edge(UP)
        self.play(Write(title))
        
        # 左右两侧的标签
        time_label = Text("时域 (Time Domain)", font_size=32).shift(UP * 2 + LEFT * 3.5)
        freq_label = Text("频域 (Frequency Domain)", font_size=32).shift(UP * 2 + RIGHT * 3.5)
        self.play(FadeIn(time_label, freq_label))

        # 2. 创建坐标系
        # 左侧：时域坐标系
        time_axes = Axes(
            x_range=[0, 4 * PI, PI],
            y_range=[-2, 2, 1],
            x_length=6,
            y_length=3,
            axis_config={"include_tip": False, "include_numbers": False}
        ).shift(LEFT * 3.5)
        
        # 右侧：频域坐标系
        freq_axes = Axes(
            x_range=[0, 8, 1],
            y_range=[0, 2, 1],
            x_length=6,
            y_length=3,
            axis_config={"include_tip": False, "include_numbers": False}
        ).shift(RIGHT * 3.5)

        self.play(Create(time_axes), Create(freq_axes))
        self.wait(0.5)

        # 3. 定义傅里叶级数叠加的函数（方波逼近）
        def fourier_wave(t, n_terms):
            result = 0
            for n in range(1, n_terms * 2, 2): # 取奇数次谐波
                result += (4 / (n * PI)) * np.sin(n * t)
            return result

        # 4. 创建初始波形和空的频域柱子组
        wave_graph = time_axes.plot(lambda t: fourier_wave(t, 0), color=YELLOW)
        freq_bars = VGroup() # 用来存放右边的蓝色柱子
        
        self.play(Create(wave_graph))
        self.wait(1)

        # 5. 动画演示：逐步增加谐波次数
        max_terms = 4  # 叠加到第4个奇次谐波
        
        for i in range(1, max_terms + 1):
            # 获取当前谐波次数对应的频率 (1, 3, 5, 7...) 和振幅
            n = 2 * i - 1
            frequency = n
            amplitude = 4 / (n * PI)
            
            # 【核心修改】不再使用容易报错的 get_bar_graph
            # 改用 Rectangle 手动绘制一根柱子，绝对稳定！
            bar_width = 0.4
            # 获取柱子底部的坐标和顶部的坐标
            bottom_point = freq_axes.c2p(frequency, 0)
            top_point = freq_axes.c2p(frequency, amplitude)
            
            new_bar = Rectangle(
                width=bar_width,
                height=top_point[1] - bottom_point[1], # 高度 = 顶部y - 底部y
                fill_color=BLUE,
                fill_opacity=0.8,
                stroke_width=1
            )
            # 将柱子移动到对应的 x 轴位置，底部对齐 y=0
            new_bar.move_to(bottom_point, aligned_edge=DOWN)
            
            freq_bars.add(new_bar)
            
            # 更新左侧时域的波形
            new_wave = time_axes.plot(lambda t, i=i: fourier_wave(t, i), color=YELLOW)
            
            # 播放变换动画
            self.play(
                Transform(wave_graph, new_wave),
                Create(new_bar),
                run_time=1.5
            )
            self.wait(0.5)

        # 6. 总结与收尾
        summary = Text("复杂波形 = 简单正弦波的叠加", font_size=36).to_edge(DOWN)
        self.play(Write(summary))
        self.wait(2)
        
        # 淡出所有元素
        self.play(
            FadeOut(title, time_label, freq_label, time_axes, freq_axes, wave_graph, freq_bars, summary)
        )

if __name__ == "__main__":
    # Manim 官方推荐的命令行调用方式，比直接实例化 Scene 渲染更稳定
    import sys
    sys.exit(os.system("manim -pql " + __file__ + " FourierTransformDemo"))