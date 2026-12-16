from __future__ import annotations

import numpy as np
from manim import *
from pathlib import Path

# 所有渲染产出统一输出到仓库根目录的 media（而非脚本所在子目录）
config.media_dir = str(Path(__file__).resolve().parent.parent / "media")


N_LOOPS = 5
SAMPLES = 420
TAU = 2 * np.pi
RING_RADIUS = 1.62
PITCH = 0.34
COIL_END = 0.86
OVER_COLOR = "#FF765F"
UNDER_COLOR = "#36C9F0"
ELECTRON_COLOR = "#C9FF62"
ARROW_COLOR = "#F3F7FC"
MUTED = "#AFC3D9"
INK = "#08111F"


def smoothstep(x: float) -> float:
    x = float(np.clip(x, 0.0, 1.0))
    return x * x * (3.0 - 2.0 * x)


def lobe_point(s: float, stage: float) -> np.ndarray:
    """A circle that grows one alternating projected overlap at each stage."""
    angle = TAU * s
    x = 2.6 * np.cos(angle)

    lower = min(int(np.floor(stage)), N_LOOPS)
    blend = smoothstep(stage - lower)
    upper = min(lower + 1, N_LOOPS)

    if lower == 1:
        y0 = 2.6 * np.sin(angle)
        z0 = 0.0
        y1 = 1.40 * np.sin(2 * angle)
        z1 = 0.42 * np.sin(angle)
    else:
        y0 = 1.40 * np.sin(lower * angle)
        y1 = 1.40 * np.sin(upper * angle)
        z0 = z1 = 0.42 * np.sin(angle)

    y = (1.0 - blend) * y0 + blend * y1
    z = (1.0 - blend) * z0 + blend * z1
    return np.array([x, y, z])


def staircase_point(s: float) -> np.ndarray:
    """A closed helix with a smooth, inward spiral return path."""
    radius = RING_RADIUS
    core_radius = 0.24
    top = N_LOOPS * PITCH

    if s <= COIL_END:
        u = s / COIL_END
        angle = TAU * N_LOOPS * u
        # The height rises most between turns and has zero slope at each ring.
        z = PITCH * (N_LOOPS * u - np.sin(TAU * N_LOOPS * u) / TAU)
        return np.array([radius * np.cos(angle), radius * np.sin(angle), z])

    u = (s - COIL_END) / (1.0 - COIL_END)
    # A shallow inward-and-back twist keeps the return path rounded and compact.
    angle = TAU * N_LOOPS + 0.55 * np.sin(TAU * u)
    radial_blend = 0.5 * (1.0 + np.cos(TAU * u))
    r = core_radius + (radius - core_radius) * radial_blend
    z = top * (1.0 - smoothstep(u))
    return np.array([r * np.cos(angle), r * np.sin(angle), z])


def fold_coordinate(s: float) -> float:
    """A closed, periodic coordinate for the fold front to travel along."""
    if s <= COIL_END:
        return N_LOOPS * s / COIL_END
    return N_LOOPS * (1.0 - (s - COIL_END) / (1.0 - COIL_END))


def curve_point(s: float, stage: float, fold_progress: float) -> np.ndarray:
    s = float(s % 1.0)
    lobed = lobe_point(s, stage)
    coil = staircase_point(s)
    amount = smoothstep(fold_progress - fold_coordinate(s))
    return (1.0 - amount) * lobed + amount * coil


def curve_samples(stage: float, fold_progress: float) -> np.ndarray:
    params = np.linspace(0.0, 1.0, SAMPLES + 1)
    return np.array([curve_point(s, stage, fold_progress) for s in params])


def curve_segment_samples(index: int, stage: float, fold_progress: float) -> np.ndarray:
    """Sample one loop of the main coil, or its short closing return."""
    if index < N_LOOPS:
        start = COIL_END * index / N_LOOPS
        end = COIL_END * (index + 1) / N_LOOPS
    else:
        start, end = COIL_END, 1.0
    params = np.linspace(start, end, SAMPLES // (N_LOOPS + 1) + 1)
    return np.array([curve_point(s, stage, fold_progress) for s in params])


def interval_samples(
    start: float, end: float, stage: float, fold_progress: float
) -> np.ndarray:
    count = max(16, int(np.ceil((end - start) * SAMPLES)))
    params = np.linspace(start, end, count + 1)
    return np.array([curve_point(s, stage, fold_progress) for s in params])


def tangent_at(s: float, stage: float, fold_progress: float) -> np.ndarray:
    delta = 0.001
    tangent = curve_point(s + delta, stage, fold_progress) - curve_point(
        s - delta, stage, fold_progress
    )
    norm = np.linalg.norm(tangent)
    if norm < 1e-8:
        return np.array([1.0, 0.0, 0.0])
    return tangent / norm


def ui_text(text: str, size: float, color: str = WHITE) -> Text:
    return Text(text, font="Microsoft YaHei", font_size=size, color=color)


class DirectedCircleDeformation(ThreeDScene):
    def make_direction_arrow(
        self, parameter: float, stage: ValueTracker, fold_progress: ValueTracker
    ) -> Arrow:
        value = curve_point(parameter, stage.get_value(), fold_progress.get_value())
        tangent = tangent_at(parameter, stage.get_value(), fold_progress.get_value())
        length = 0.70
        return Arrow(
            value - tangent * length * 0.52,
            value + tangent * length * 0.48,
            buff=0,
            color=ARROW_COLOR,
            stroke_width=4.4,
            max_tip_length_to_length_ratio=0.62,
        )

    def make_electron(
        self,
        offset: float,
        stage: ValueTracker,
        fold_progress: ValueTracker,
        travel: ValueTracker,
        leading: bool = False,
    ) -> VGroup:
        parameter = (travel.get_value() + offset) % 1.0
        point = curve_point(parameter, stage.get_value(), fold_progress.get_value())
        radius = 0.135 if leading else 0.085
        color = ELECTRON_COLOR
        glow = Dot(point=point, radius=radius * 2.0, color=color, stroke_width=0)
        glow.set_opacity(0.24)
        core = Dot(point=point, radius=radius, color=color, stroke_width=0)
        return VGroup(glow, core)

    def make_annotation_content(self, heading: str, rows: list[tuple[str, str]]) -> VGroup:
        """Build a compact, frameless annotation for the current animation phase."""
        left = 3.22
        heading_mob = ui_text(heading, 18, WHITE)
        heading_mob.move_to([left + heading_mob.width / 2, 1.86, 0])
        content = VGroup(heading_mob)
        y = 1.30
        padded_rows = list(rows[:6])
        while len(padded_rows) < 6:
            padded_rows.append((" ", MUTED))
        for label, color in padded_rows:
            line = ui_text(label, 13, color)
            line.move_to([left + line.width / 2, y, 0])
            content.add(line)
            y -= 0.39
        return content

    def make_flow_legend(self) -> VGroup:
        particle = Dot(point=[-5.45, -3.48, 0], radius=0.095, color=ELECTRON_COLOR)
        particle_glow = Dot(point=[-5.45, -3.48, 0], radius=0.17, color=ELECTRON_COLOR)
        particle_glow.set_opacity(0.22)
        particle_label = ui_text("电子粒子", 15, ELECTRON_COLOR).move_to([-4.85, -3.48, 0])
        arrow = Arrow(
            [-3.80, -3.48, 0], [-3.05, -3.48, 0],
            buff=0,
            color=ARROW_COLOR,
            stroke_width=3.6,
            max_tip_length_to_length_ratio=0.35,
        )
        arrow_label = ui_text("γ 增参方向", 15, ARROW_COLOR).move_to([-2.30, -3.48, 0])
        return VGroup(particle_glow, particle, particle_label, arrow, arrow_label)

    def make_stack_guides(self) -> VGroup:
        rings = VGroup()
        levels = VGroup()
        for index in range(N_LOOPS):
            z = (index + 0.5) * PITCH
            ring = Circle(radius=RING_RADIUS)
            ring.move_to([0, 0, z])
            ring.set_fill(opacity=0)
            ring.set_stroke(color=UNDER_COLOR, width=2.0, opacity=0.20)
            rings.add(ring)

            number = ui_text(str(index + 1), 15, "#8CB8C7")
            number.move_to([-1.95, 0, z])
            levels.add(number)

        axis = DashedLine(
            [0, 0, -0.05],
            [0, 0, N_LOOPS * PITCH + 0.24],
            dash_length=0.11,
            color=ARROW_COLOR,
            stroke_width=2.0,
        ).set_opacity(0.5)
        z_label = ui_text("+z", 17, OVER_COLOR).move_to([0, 0, N_LOOPS * PITCH + 0.38])
        return VGroup(rings, levels, axis, z_label)

    def construct(self) -> None:
        self.camera.background_color = INK
        # Stay almost exactly above the xy-plane while teaching crossings so
        # the visible crossings really are the projection π(x,y,z)=(x,y).
        self.set_camera_orientation(phi=1 * DEGREES, theta=-90 * DEGREES, zoom=1.0)

        title = ui_text("大圆环的交错与逐层折叠", 34, WHITE)
        title.to_edge(UP, buff=0.34).to_edge(LEFT, buff=0.56)
        subtitle = ui_text("同一闭合回路 · 交错成瓣 → 逐环叠层", 18, "#9EB3C9")
        subtitle.next_to(title, DOWN, aligned_edge=LEFT, buff=0.08)
        self.add_fixed_in_frame_mobjects(title, subtitle)

        stage = ValueTracker(1.0)
        fold_progress = ValueTracker(0.0)
        view_phase = ValueTracker(0.0)
        travel = ValueTracker(0.025)

        flat_path = VMobject()
        under_paths = VGroup(*[VMobject() for _ in range(N_LOOPS)])
        over_shadow = VMobject()
        over_path = VMobject()
        projected_curve = VGroup(flat_path, under_paths, over_shadow, over_path)

        def update_projected_curve(group: VGroup) -> None:
            value = stage.get_value()
            opacity = 1.0 - smoothstep(view_phase.get_value())
            if opacity < 0.002:
                flat_path.set_stroke(opacity=0.0)
                for path in under_paths:
                    path.set_stroke(opacity=0.0)
                over_shadow.set_stroke(opacity=0.0)
                over_path.set_stroke(opacity=0.0)
                return
            if value < 1.72:
                flat_path.set_points_smoothly(interval_samples(0.0, 1.0, value, 0.0))
                flat_path.set_stroke(color="#E7F1FA", width=6.4, opacity=opacity)
                for path in under_paths:
                    path.set_stroke(color=UNDER_COLOR, width=6.4, opacity=0.0)
                over_shadow.set_stroke(color=INK, width=14.0, opacity=0.0)
                over_path.set_stroke(color=OVER_COLOR, width=6.6, opacity=0.0)
                return

            flat_path.set_stroke(color="#E7F1FA", width=6.4, opacity=0.0)
            rounded = int(round(value))
            exact_stage = rounded >= 2 and abs(value - rounded) < 0.035
            centers = (
                sorted(1.0 - j / (2.0 * rounded) for j in range(1, rounded))
                if exact_stage else []
            )
            spans = []
            cursor = 0.5
            gap_halfwidth = 0.0042
            for center in centers:
                left = max(cursor, center - gap_halfwidth)
                if left > cursor:
                    spans.append((cursor, left))
                cursor = center + gap_halfwidth
            if cursor < 1.0:
                spans.append((cursor, 1.0))

            for index, path in enumerate(under_paths):
                if index < len(spans):
                    start, end = spans[index]
                    path.set_points_smoothly(interval_samples(start, end, value, 0.0))
                    path.set_stroke(color=UNDER_COLOR, width=6.4, opacity=opacity)
                else:
                    path.set_stroke(color=UNDER_COLOR, width=6.4, opacity=0.0)

            upper_points = interval_samples(0.0, 0.5, value, 0.0)
            over_shadow.set_points_smoothly(upper_points)
            over_shadow.set_stroke(color=INK, width=14.0, opacity=0.98 * opacity)
            over_path.set_points_smoothly(upper_points)
            over_path.set_stroke(color=OVER_COLOR, width=6.6, opacity=opacity)

        projected_curve.add_updater(update_projected_curve)
        update_projected_curve(projected_curve)
        fold_segments = VGroup()
        for index in range(N_LOOPS + 1):
            segment = VMobject()
            segment.set_points_smoothly(
                curve_segment_samples(index, stage.get_value(), fold_progress.get_value())
            )
            segment.set_stroke(color="#E4F0FA", width=6.2, opacity=1.0)

            def update_segment(mobject: VMobject, index: int = index) -> None:
                current_fold = fold_progress.get_value()
                path_opacity = smoothstep(view_phase.get_value())
                if path_opacity < 0.002:
                    mobject.set_stroke(opacity=0.0)
                    return
                mobject.set_points_smoothly(
                    curve_segment_samples(index, stage.get_value(), current_fold)
                )
                if index < N_LOOPS:
                    if current_fold >= index + 1:
                        color = UNDER_COLOR
                    elif current_fold >= index:
                        color = OVER_COLOR
                    else:
                        color = "#E4F0FA"
                else:
                    color = UNDER_COLOR if current_fold >= N_LOOPS + 1 else (
                        OVER_COLOR if current_fold >= N_LOOPS else "#E4F0FA"
                    )
                mobject.set_stroke(
                    color=color,
                    width=6.2,
                    opacity=path_opacity,
                )

            segment.add_updater(update_segment)
            fold_segments.add(segment)
        # The projected crossing view fades out as the camera rotates into the
        # 3-D folding view; one copy of the curve is never drawn over another.
        self.add(projected_curve, fold_segments)

        arrows = VGroup()
        for offset in (0.02, 0.27, 0.52, 0.77):
            arrow = self.make_direction_arrow(
                (travel.get_value() + offset) % 1.0, stage, fold_progress
            )

            def update_arrow(mob: Arrow, offset: float = offset) -> None:
                parameter = (travel.get_value() + offset) % 1.0
                point = curve_point(parameter, stage.get_value(), fold_progress.get_value())
                tangent = tangent_at(parameter, stage.get_value(), fold_progress.get_value())
                length = 0.70
                mob.put_start_and_end_on(
                    point - tangent * length * 0.52,
                    point + tangent * length * 0.48,
                )

            arrow.add_updater(update_arrow)
            arrows.add(arrow)
        electrons = VGroup()
        for offset in np.linspace(0.0, 0.9375, 16):
            leading = bool(offset == 0.0)
            particle = self.make_electron(offset, stage, fold_progress, travel, leading)
            particle.add_updater(
                lambda mob, offset=offset: mob.move_to(
                    curve_point(
                        (travel.get_value() + offset) % 1.0,
                        stage.get_value(),
                        fold_progress.get_value(),
                    )
                )
            )
            electrons.add(particle)
        annotation = self.make_annotation_content(
            "闭合有向曲线",
            [
                ("γ : S¹ → ℝ³，只有一条闭环", WHITE),
                ("绿色粒子沿 +∂γ/∂s 持续前进", ELECTRON_COLOR),
                ("白箭头表示参数 s 增大的方向", ARROW_COLOR),
                ("随后从俯视投影观察交叠", MUTED),
            ],
        )

        def set_annotation(heading: str, rows: list[tuple[str, str]]) -> None:
            replacement = self.make_annotation_content(heading, rows)
            # Replace glyph objects directly; interpolating unlike Text glyph
            # counts with become() distorts formulas and Chinese characters.
            # Refresh the camera's fixed-frame registry too, so replacement
            # glyphs remain upright during the 3-D camera move.
            self.remove_fixed_in_frame_mobjects(annotation)
            annotation.submobjects = replacement.submobjects
            self.add_fixed_in_frame_mobjects(annotation)

        self.add(arrows, electrons)
        self.add_fixed_in_frame_mobjects(annotation, self.make_flow_legend())

        self.wait(0.4)
        self.play(travel.animate.set_value(1.025), run_time=2.4, rate_func=linear)

        # Add one new signed crossing stage at a time; the stream never stops.
        for next_stage in range(2, N_LOOPS + 1):
            set_annotation(
                f"第 {next_stage - 1} → {next_stage} 个环瓣正在形成",
                [
                    ("橙色支段：z 较大的上层", OVER_COLOR),
                    ("青色支段：z 较小的下层", UNDER_COLOR),
                    ("过渡中按交点处 z 值判断遮挡", WHITE),
                    ("ε(c)=sgn det(v上,v下)", MUTED),
                ],
            )
            self.play(
                stage.animate.set_value(float(next_stage)),
                travel.animate.set_value(travel.get_value() + 0.48),
                run_time=1.9,
                rate_func=smooth,
            )
            set_annotation(
                f"交错环瓣 · n = {next_stage}",
                [
                    ("橙色 z+：上层，连续通过", OVER_COLOR),
                    ("青色 z−：下层，交点处留隙", UNDER_COLOR),
                    ("sⱼ⁺=j/(2n)，sⱼ⁻=1−sⱼ⁺", WHITE),
                    ("z(sⱼ⁺)−z(sⱼ⁻)=0.84 sin(πj/n)>0", WHITE),
                    ("εⱼ=sgn det(v⁺,v⁻)=(-1)^(j+1)", MUTED),
                    ("j=1,…,n−1：交点符号交替", MUTED),
                ],
            )
            self.play(
                travel.animate.set_value(travel.get_value() + 0.16),
                run_time=0.6,
                rate_func=linear,
            )

        # Replace the projection crossing convention with a 3-D layer view.
        set_annotation(
            "折叠准备 · 目标高度",
            [
                ("淡色圆环标出目标层 zᵢ=i·p", WHITE),
                ("虚线为 +z；p>0 时逐层上升", OVER_COLOR),
                ("即将从第 1 圈开始折叠", MUTED),
                ("电子仍沿 γ 的正向流动", ELECTRON_COLOR),
            ],
        )
        guides = self.make_stack_guides()
        self.play(
            FadeIn(guides),
            view_phase.animate.set_value(1.0),
            travel.animate.set_value(travel.get_value() + 0.30),
            run_time=1.2,
            rate_func=linear,
        )
        self.move_camera(
            phi=62 * DEGREES,
            theta=-90 * DEGREES,
            zoom=1.0,
            run_time=1.2,
        )

        # The fold front advances around the closed curve one ring at a time.
        for fold_step in range(1, N_LOOPS + 1):
            set_annotation(
                f"逐环折叠 · 第 {fold_step}/{N_LOOPS} 圈",
                [
                    ("白=待折  橙=当前圈  青=已折", WHITE),
                    (f"当前第 {fold_step} 圈沿 +θ 绕轴并抬高", OVER_COLOR),
                    ("θ = +2πNs，dθ/ds > 0", WHITE),
                    ("zᵢ₊₁−zᵢ = +p（p > 0）", MUTED),
                    ("电子流持续经过全部连接段", ELECTRON_COLOR),
                ],
            )
            self.play(
                fold_progress.animate.set_value(float(fold_step)),
                travel.animate.set_value(travel.get_value() + 0.42),
                run_time=1.45,
                rate_func=smooth,
            )
            set_annotation(
                f"第 {fold_step}/{N_LOOPS} 圈已叠合",
                [
                    ("橙色当前环已进入目标高度", OVER_COLOR),
                    ("层间距保持 Δz=+p", WHITE),
                    ("箭头与粒子沿闭环继续运动", ELECTRON_COLOR),
                ],
            )
            self.play(
                travel.animate.set_value(travel.get_value() + 0.12),
                run_time=0.40,
                rate_func=linear,
            )

        # The last short sweep closes the smooth return spiral.
        set_annotation(
            "螺旋回程正在闭合",
            [
                ("主绕行段已逐圈到达第 n 层", WHITE),
                ("平滑内收回程接回首层", OVER_COLOR),
                ("电子沿同一闭环继续前进", ELECTRON_COLOR),
            ],
        )
        self.play(
            fold_progress.animate.set_value(float(N_LOOPS + 1)),
            travel.animate.set_value(travel.get_value() + 0.42),
            run_time=1.6,
            rate_func=smooth,
        )
        set_annotation(
            f"n = {N_LOOPS} 层已闭合",
            [
                ("螺旋回程接回首层，曲线闭合", WHITE),
                ("n 个几何环层仍属于同一条 γ", UNDER_COLOR),
                ("连通分支数仍为 1", WHITE),
                ("分离成 n 圆需切断或改变连通性", MUTED),
            ],
        )
        self.play(FadeOut(guides), travel.animate.set_value(travel.get_value() + 0.28), run_time=1.2)
        self.play(
            travel.animate.set_value(travel.get_value() + 0.55),
            run_time=2.4,
            rate_func=linear,
        )
