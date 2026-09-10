#!/usr/bin/env python3
"""Rebuild the CS2 Wiki charts from the published per-run CSV."""

import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "cs2-benchmark-2026-09-10.csv"
COLORS = {"baseline": "#58a6ff", "allcores": "#3fb950"}
LABELS = {"baseline": "Native: P-cores 0–7", "allcores": "Forced: all cores 0–23"}
BG = "#0d1117"
PANEL = "#161b22"
GRID = "#30363d"
TEXT = "#f0f6fc"
MUTED = "#8b949e"


def load_rows():
    with SOURCE.open(encoding="utf-8") as source:
        rows = list(csv.DictReader(source))
    for row in rows:
        row["repetition"] = int(row["repetition"])
        for key in row.keys() - {"variant", "repetition"}:
            row[key] = float(row[key])
    return rows


ROWS = load_rows()
VARIANTS = ("baseline", "allcores")


def values(variant, field):
    return np.array([row[field] for row in ROWS if row["variant"] == variant])


def mean(variant, field):
    return float(values(variant, field).mean())


def delta(field):
    return (mean("allcores", field) / mean("baseline", field) - 1) * 100


def style_figure(fig, axes):
    fig.patch.set_facecolor(BG)
    for ax in np.atleast_1d(axes).flat:
        ax.set_facecolor(PANEL)
        ax.tick_params(colors=TEXT)
        ax.xaxis.label.set_color(TEXT)
        ax.yaxis.label.set_color(TEXT)
        ax.title.set_color(TEXT)
        for spine in ax.spines.values():
            spine.set_color(GRID)
        ax.grid(axis="y", color=GRID, alpha=0.75, linewidth=0.8)
        ax.set_axisbelow(True)


def grouped_bars(ax, fields, labels, ylabel, formats=None):
    x = np.arange(len(fields), dtype=float)
    width = 0.34
    offsets = (-width / 2, width / 2)
    formats = formats or [".1f"] * len(fields)
    for variant, offset in zip(VARIANTS, offsets):
        heights = [mean(variant, field) for field in fields]
        bars = ax.bar(
            x + offset,
            heights,
            width,
            color=COLORS[variant],
            alpha=0.88,
            label=LABELS[variant],
            edgecolor="#ffffff22",
        )
        for index, (bar, field, fmt) in enumerate(zip(bars, fields, formats)):
            points = values(variant, field)
            jitter = np.linspace(-0.055, 0.055, len(points))
            ax.scatter(
                np.full(len(points), x[index] + offset) + jitter,
                points,
                s=34,
                color=TEXT,
                edgecolor=BG,
                linewidth=0.7,
                zorder=3,
            )
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height(),
                format(bar.get_height(), fmt),
                ha="center",
                va="bottom",
                color=TEXT,
                fontsize=10,
                fontweight="bold",
            )
    ax.set_xticks(x, labels)
    ax.set_ylabel(ylabel)
    ax.legend(frameon=False, labelcolor=TEXT, ncols=2, loc="upper center")


def save_fps():
    fig, ax = plt.subplots(figsize=(12, 6.4))
    style_figure(fig, ax)
    fields = ["average_fps", "p1_fps", "p01_fps"]
    grouped_bars(ax, fields, ["Average FPS", "P1 FPS", "P0.1 FPS"], "Кадров в секунду")
    ax.set_ylim(0, 820)
    ax.set_title("CS2 FPS Benchmark: доступ ко всем ядрам улучшает не только средний FPS", pad=18, fontsize=15)
    for index, field in enumerate(fields):
        ax.text(
            index,
            max(mean(v, field) for v in VARIANTS) + 75,
            f"{delta(field):+.1f}%",
            color="#7ee787",
            ha="center",
            fontsize=12,
            fontweight="bold",
        )
    fig.subplots_adjust(left=0.07, right=0.985, bottom=0.14, top=0.88)
    fig.text(0.5, 0.035, "Столбцы — среднее трёх прогонов; белые точки — отдельные прогоны", ha="center", color=MUTED)
    fig.savefig(ROOT / "cs2-fps-comparison.png", dpi=180, facecolor=fig.get_facecolor())
    plt.close(fig)


def save_frametime():
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.8))
    style_figure(fig, axes)
    panels = [
        (axes[0], "frame_time_p99_ms", "P99 frametime", "мс", "Чем меньше, тем лучше"),
        (axes[1], "frame_time_max_ms", "Худший единичный кадр", "мс", "Показаны редкие выбросы"),
    ]
    for ax, field, title, ylabel, note in panels:
        x = np.arange(2)
        heights = [mean(v, field) for v in VARIANTS]
        bars = ax.bar(x, heights, color=[COLORS[v] for v in VARIANTS], width=0.58, alpha=0.88)
        for index, (variant, bar) in enumerate(zip(VARIANTS, bars)):
            points = values(variant, field)
            ax.scatter(
                np.full(len(points), index) + np.linspace(-0.07, 0.07, len(points)),
                points,
                s=42,
                color=TEXT,
                edgecolor=BG,
                zorder=3,
            )
            ax.text(index, bar.get_height(), f"{bar.get_height():.2f}", ha="center", va="bottom", color=TEXT, fontweight="bold")
        ax.set_xticks(x, ["0–7", "0–23"])
        ax.set_ylabel(ylabel)
        ax.set_title(f"{title}\n{note}")
        ax.text(0.5, 0.93, f"Δ {delta(field):+.1f}%", transform=ax.transAxes, color="#7ee787", ha="center", fontweight="bold")
    fig.suptitle("CS2: распределение времени кадра", color=TEXT, fontsize=15, fontweight="bold")
    fig.subplots_adjust(left=0.06, right=0.985, bottom=0.15, top=0.78, wspace=0.12)
    fig.text(0.5, 0.035, "Столбцы — среднее; точки показывают, почему максимум нельзя оценивать по одному прогону", ha="center", color=MUTED)
    fig.savefig(ROOT / "cs2-frametime-comparison.png", dpi=180, facecolor=fig.get_facecolor())
    plt.close(fig)


def single_panel(ax, field, title, ylabel, value_format=".1f", delta_color="#7ee787"):
    x = np.arange(2)
    heights = [mean(v, field) for v in VARIANTS]
    bars = ax.bar(x, heights, color=[COLORS[v] for v in VARIANTS], width=0.58, alpha=0.88)
    for index, (variant, bar) in enumerate(zip(VARIANTS, bars)):
        points = values(variant, field)
        ax.scatter(np.full(len(points), index) + np.linspace(-0.06, 0.06, len(points)), points, s=30, color=TEXT, edgecolor=BG, zorder=3)
        ax.text(index, bar.get_height(), format(bar.get_height(), value_format), ha="center", va="bottom", color=TEXT, fontsize=9, fontweight="bold")
    ax.set_xticks(x, ["0–7", "0–23"])
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.text(0.5, 0.90, f"Δ {delta(field):+.1f}%", transform=ax.transAxes, color=delta_color, ha="center", fontweight="bold")


def save_telemetry():
    fig, axes = plt.subplots(2, 2, figsize=(12, 9))
    style_figure(fig, axes)
    single_panel(axes[0, 0], "gpu_util_average", "Средняя загрузка GPU", "%")
    single_panel(axes[0, 1], "gpu_power_average", "Средняя мощность GPU", "Вт")
    single_panel(axes[1, 0], "cpu_power_average", "Средняя CPU Package Power", "Вт", delta_color="#7ee787")

    ax = axes[1, 1]
    x = np.arange(2)
    width = 0.34
    cpu = [mean(v, "cpu_temp_max") for v in VARIANTS]
    gpu = [mean(v, "gpu_temp_max") for v in VARIANTS]
    cpu_bars = ax.bar(x - width / 2, cpu, width, color="#d2a8ff", alpha=0.9, label="CPU max")
    gpu_bars = ax.bar(x + width / 2, gpu, width, color="#f0883e", alpha=0.9, label="GPU max")
    for bars in (cpu_bars, gpu_bars):
        for bar in bars:
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height(), f"{bar.get_height():.1f}", ha="center", va="bottom", color=TEXT, fontsize=9, fontweight="bold")
    ax.set_xticks(x, ["0–7", "0–23"])
    ax.set_ylabel("°C")
    ax.set_ylim(0, 115)
    ax.set_title("Максимальные температуры")
    ax.legend(frameon=False, labelcolor=TEXT, ncols=2, loc="upper center")

    fig.suptitle("CS2: аппаратная телеметрия во время теста", color=TEXT, fontsize=15, fontweight="bold")
    fig.subplots_adjust(left=0.075, right=0.985, bottom=0.10, top=0.90, hspace=0.28, wspace=0.13)
    fig.text(0.5, 0.025, "MangoHud per-frame + NVIDIA NVML с интервалом 500 мс; три прогона на вариант", ha="center", color=MUTED)
    fig.savefig(ROOT / "cs2-hardware-telemetry.png", dpi=180, facecolor=fig.get_facecolor())
    plt.close(fig)


def box(ax, xy, width, height, title, detail, color):
    patch = FancyBboxPatch(
        xy,
        width,
        height,
        boxstyle="round,pad=0.025,rounding_size=0.025",
        facecolor=PANEL,
        edgecolor=color,
        linewidth=2,
    )
    ax.add_patch(patch)
    ax.text(xy[0] + width / 2, xy[1] + height * 0.63, title, ha="center", va="center", color=TEXT, fontsize=12, fontweight="bold")
    ax.text(xy[0] + width / 2, xy[1] + height * 0.28, detail, ha="center", va="center", color=MUTED, fontsize=10)


def save_affinity():
    fig, ax = plt.subplots(figsize=(13, 5.8), constrained_layout=True)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    box(ax, (0.04, 0.61), 0.25, 0.22, "CS2 запускается", "Система разрешает CPU 0–23", COLORS["baseline"])
    box(ax, (0.375, 0.61), 0.25, 0.22, "CS2 меняет affinity", "Фактически остаются CPU 0–7", COLORS["baseline"])
    box(ax, (0.71, 0.61), 0.25, 0.22, "Native baseline", "662.6 Avg · 223.6 P1 · 136.1 P0.1", COLORS["baseline"])
    box(ax, (0.375, 0.16), 0.25, 0.22, "taskset --all-tasks", "После старта: CPU 0–23", COLORS["allcores"])
    box(ax, (0.71, 0.16), 0.25, 0.22, "All-core result", "714.5 Avg · 242.0 P1 · 172.0 P0.1", COLORS["allcores"])
    arrow = dict(arrowstyle="-|>", color=MUTED, lw=2, mutation_scale=18)
    ax.annotate("", xy=(0.37, 0.72), xytext=(0.295, 0.72), arrowprops=arrow)
    ax.annotate("", xy=(0.705, 0.72), xytext=(0.63, 0.72), arrowprops=arrow)
    ax.annotate("", xy=(0.50, 0.39), xytext=(0.50, 0.60), arrowprops=arrow)
    ax.annotate("", xy=(0.705, 0.27), xytext=(0.63, 0.27), arrowprops=arrow)
    ax.text(0.5, 0.96, "Почему одного taskset в параметрах запуска недостаточно", ha="center", color=TEXT, fontsize=16, fontweight="bold")
    ax.text(0.67, 0.47, "+7.8% Avg · +8.2% P1 · +26.4% P0.1", ha="center", color="#7ee787", fontsize=12, fontweight="bold")
    ax.text(0.5, 0.035, "Во всех трёх all-core прогонах маска 0–23 сохранилась до конца теста", ha="center", color=MUTED, fontsize=10)
    fig.savefig(ROOT / "cs2-affinity-flow.png", dpi=180, facecolor=fig.get_facecolor())
    plt.close(fig)


if __name__ == "__main__":
    save_fps()
    save_frametime()
    save_telemetry()
    save_affinity()
    print("Generated four CS2 benchmark charts")
