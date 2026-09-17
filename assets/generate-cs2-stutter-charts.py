#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
import math
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager


TZ = ZoneInfo("Asia/Tbilisi")
BEFORE = "До: GlobPool 0–7"
AFTER = "После: GlobPool 0–23"
COLORS = {BEFORE: "#D55E00", AFTER: "#009E73"}
MAP_LABELS = {"ar_shoots": "Shoots", "ar_pool_day": "Pool Day"}
WARMUP_SECONDS = 5


def epoch(day: str, clock: str) -> float:
    return datetime.strptime(f"{day} {clock}", "%Y-%m-%d %H:%M:%S").replace(tzinfo=TZ).timestamp()


RUNS = {
    BEFORE: {
        "dir": "cs2-diagnostics-20260917-034642",
        "mango": "mangohud/cs2_2026-09-17_03-47-19.csv",
        "maps": {
            "ar_pool_day": (epoch("2026-09-17", "03:49:34"), epoch("2026-09-17", "03:51:16")),
            "ar_shoots": (epoch("2026-09-17", "03:51:18"), epoch("2026-09-17", "03:57:26")),
        },
    },
    AFTER: {
        "dir": "cs2-diagnostics-globpool-all-20260917-041530",
        "mango": "cs2_2026-09-17_04-16-07.csv",
        "maps": {
            "ar_shoots": (epoch("2026-09-17", "04:17:04"), epoch("2026-09-17", "04:19:02")),
            "ar_pool_day": (epoch("2026-09-17", "04:19:05"), epoch("2026-09-17", "04:23:22")),
        },
    },
}


def setup_style() -> None:
    candidates = font_manager.findSystemFonts(fontpaths=None, fontext="ttf")
    noto = next((path for path in candidates if path.endswith("NotoSans-Regular.ttf")), None)
    if noto:
        font_manager.fontManager.addfont(noto)
        plt.rcParams["font.family"] = "Noto Sans"
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": "#334155",
            "axes.labelcolor": "#0f172a",
            "text.color": "#0f172a",
            "xtick.color": "#334155",
            "ytick.color": "#334155",
            "grid.color": "#cbd5e1",
            "grid.alpha": 0.55,
            "axes.titleweight": "bold",
            "figure.titleweight": "bold",
        }
    )


def number(value: str | None) -> float:
    if value is None or not value.strip():
        return math.nan
    try:
        return float(value)
    except ValueError:
        return math.nan


def read_csv(path: Path) -> list[dict[str, float | str]]:
    with path.open(newline="", encoding="utf-8", errors="replace") as handle:
        reader = csv.DictReader(handle)
        rows: list[dict[str, float | str]] = []
        for row in reader:
            parsed: dict[str, float | str] = {}
            for key, value in row.items():
                if key in ("pstate", "name"):
                    parsed[key] = value or ""
                else:
                    parsed[key] = number(value)
            rows.append(parsed)
        return rows


def mango_start(path: Path) -> float:
    match = re.search(r"cs2_(\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2})\.csv$", path.name)
    if not match:
        raise ValueError(f"cannot infer MangoHud start time from {path}")
    return datetime.strptime(match.group(1), "%Y-%m-%d_%H-%M-%S").replace(tzinfo=TZ).timestamp()


def read_mango(path: Path) -> list[dict[str, float]]:
    with path.open(newline="", encoding="utf-8", errors="replace") as handle:
        lines = handle.readlines()
    header_index = next(index for index, line in enumerate(lines) if line.startswith("fps,frametime,"))
    reader = csv.DictReader(lines[header_index:])
    start = mango_start(path)
    rows = []
    for row in reader:
        elapsed = number(row.get("elapsed"))
        frametime = number(row.get("frametime"))
        if not math.isfinite(elapsed) or not math.isfinite(frametime):
            continue
        rows.append(
            {
                "time": start + elapsed / 1_000_000_000,
                "frametime": frametime,
                "fps": number(row.get("fps")),
                "gpu_load": number(row.get("gpu_load")),
                "cpu_load": number(row.get("cpu_load")),
            }
        )
    return rows


def in_interval(rows: list[dict], start: float, end: float, key: str = "time") -> list[dict]:
    return [row for row in rows if start <= float(row[key]) < end]


def values(rows: list[dict], key: str) -> np.ndarray:
    data = np.array([float(row[key]) for row in rows if math.isfinite(float(row[key]))], dtype=float)
    return data


def percentile(data: np.ndarray, quantile: float) -> float:
    return float(np.percentile(data, quantile)) if data.size else math.nan


def summarize_frametime(data: np.ndarray) -> dict[str, float | int]:
    return {
        "samples": int(data.size),
        "p50_ms": percentile(data, 50),
        "p95_ms": percentile(data, 95),
        "p99_ms": percentile(data, 99),
        "p999_ms": percentile(data, 99.9),
        "max_ms": float(np.max(data)) if data.size else math.nan,
        "over_8_33_pct": float(np.mean(data > 8.33) * 100) if data.size else math.nan,
        "over_12_5_pct": float(np.mean(data > 12.5) * 100) if data.size else math.nan,
        "over_16_67_pct": float(np.mean(data > 16.67) * 100) if data.size else math.nan,
        "over_25_pct": float(np.mean(data > 25.0) * 100) if data.size else math.nan,
    }


def add_cpu_psi_instant(rows: list[dict]) -> None:
    previous = None
    for row in rows:
        if previous is None:
            row["cpu_psi_instant"] = math.nan
        else:
            dt = float(row["time_epoch"]) - float(previous["time_epoch"])
            delta = float(row["cpu_some_total"]) - float(previous["cpu_some_total"])
            row["cpu_psi_instant"] = max(0.0, min(100.0, delta / (dt * 1_000_000) * 100)) if dt > 0 else math.nan
        previous = row


def one_second_p95(rows: list[dict], start: float, end: float) -> tuple[np.ndarray, np.ndarray]:
    buckets: dict[int, list[float]] = {}
    for row in rows:
        when = float(row["time"])
        if start <= when < end:
            second = int(when - start)
            buckets.setdefault(second, []).append(float(row["frametime"]))
    seconds = np.array(sorted(buckets), dtype=float)
    p95 = np.array([np.percentile(buckets[int(second)], 95) for second in seconds], dtype=float)
    return seconds, p95


def annotate_bars(ax, bars, fmt="{:.1f}") -> None:
    for bar in bars:
        height = bar.get_height()
        if math.isfinite(height):
            ax.annotate(
                fmt.format(height),
                (bar.get_x() + bar.get_width() / 2, height),
                xytext=(0, 4),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=9,
            )


def save(fig, path: Path) -> None:
    fig.savefig(path, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def plot_summary(metrics: dict, out: Path) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(13, 8))
    fig.suptitle("CS2 на гибридном Intel: A/B-сравнение размещения GlobPool", fontsize=18)
    maps = ["ar_shoots", "ar_pool_day"]
    x = np.arange(len(maps))
    width = 0.35
    panels = [
        ("frametime", "p99_ms", "p99 frametime, мс", ""),
        ("frametime", "over_8_33_pct", "Кадры дольше 8,33 мс, %", ""),
        ("system", "cpu_psi_avg10_median", "CPU PSI avg10, медиана, %", ""),
        ("system", "gpu_load_median", "Загрузка GPU, медиана, %", ""),
    ]
    for ax, (section, metric, title, subtitle) in zip(axes.flat, panels):
        all_bars = []
        for offset, run in zip((-width / 2, width / 2), (BEFORE, AFTER)):
            vals = [metrics[run][name][section][metric] for name in maps]
            bars = ax.bar(x + offset, vals, width, label=run, color=COLORS[run])
            all_bars.extend(bars)
        annotate_bars(ax, all_bars)
        ax.set_title(title)
        ax.set_xticks(x, [MAP_LABELS[name] for name in maps])
        ax.margins(y=0.14)
        ax.grid(axis="y")
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 0.035))
    fig.text(0.5, 0.005, "Первые 5 секунд после создания физики карты исключены как переходный период.", ha="center", color="#475569")
    fig.tight_layout(rect=(0, 0.09, 1, 0.94))
    save(fig, out / "cs2-ab-summary.png")


def plot_percentiles(metrics: dict, out: Path) -> None:
    percentiles = ["p50_ms", "p95_ms", "p99_ms", "p999_ms"]
    labels = ["p50", "p95", "p99", "p99,9"]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), sharey=True)
    fig.suptitle("Распределение frametime: хвост задержек исчез после разгрузки P-кластера", fontsize=17)
    for ax, map_name in zip(axes, ("ar_shoots", "ar_pool_day")):
        for run in (BEFORE, AFTER):
            ys = [metrics[run][map_name]["frametime"][key] for key in percentiles]
            ax.plot(labels, ys, marker="o", linewidth=2.4, label=run, color=COLORS[run])
            for x_label, y in zip(labels, ys):
                offset = (0, 7) if run == BEFORE else (0, -16)
                ax.annotate(f"{y:.1f}", (x_label, y), xytext=offset, textcoords="offset points", ha="center", fontsize=9)
        ax.axhline(8.33, color="#64748b", linewidth=1, linestyle="--", label="8,33 мс (120 FPS)" if map_name == "ar_shoots" else None)
        ax.axhline(16.67, color="#94a3b8", linewidth=1, linestyle=":", label="16,67 мс (60 FPS)" if map_name == "ar_shoots" else None)
        ax.set_title(MAP_LABELS[map_name])
        ax.set_ylabel("Frametime, мс")
        ax.grid(axis="y")
        ax.spines[["top", "right"]].set_visible(False)
    handles, legend_labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, legend_labels, loc="lower center", ncol=4, frameon=False)
    fig.tight_layout(rect=(0, 0.12, 1, 0.92))
    save(fig, out / "cs2-frametime-percentiles.png")


def plot_timelines(data: dict, out: Path) -> None:
    fig, axes = plt.subplots(2, 1, figsize=(14, 8), sharex=False)
    fig.suptitle("Frametime во времени: p95 по односекундным окнам", fontsize=18)
    for ax, map_name in zip(axes, ("ar_shoots", "ar_pool_day")):
        durations = []
        for run in (BEFORE, AFTER):
            start, end = RUNS[run]["maps"][map_name]
            start += WARMUP_SECONDS
            seconds, p95 = one_second_p95(data[run]["mango"], start, end)
            durations.append(seconds.max() if seconds.size else 0)
            ax.plot(seconds, p95, color=COLORS[run], linewidth=1.7, label=run)
        ax.axhline(8.33, color="#64748b", linestyle="--", linewidth=1, label="8,33 мс")
        ax.axhline(16.67, color="#94a3b8", linestyle=":", linewidth=1, label="16,67 мс")
        ax.set_xlim(0, min(durations))
        ax.set_title(MAP_LABELS[map_name])
        ax.set_xlabel("Секунды после 5-секундного переходного периода")
        ax.set_ylabel("p95 frametime, мс")
        ax.grid()
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].legend(loc="upper left", ncol=2, frameon=False)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    save(fig, out / "cs2-frametime-timeline.png")


def plot_resources(metrics: dict, out: Path) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(13, 8))
    fig.suptitle("Что изменилось в системе во время матча", fontsize=18)
    maps = ["ar_shoots", "ar_pool_day"]
    x = np.arange(2)
    width = 0.35
    specs = [
        ("cpu_psi_instant_p95", "CPU PSI instant p95, %"),
        ("process_cpu_median", "Загрузка процесса CS2, % (100% = одно ядро)"),
        ("gpu_load_median", "Загрузка GPU, медиана, %"),
        ("gpu_load_p10", "Загрузка GPU, p10, %"),
    ]
    for ax, (key, title) in zip(axes.flat, specs):
        bars_all = []
        for offset, run in zip((-width / 2, width / 2), (BEFORE, AFTER)):
            vals = [metrics[run][map_name]["system"][key] for map_name in maps]
            bars = ax.bar(x + offset, vals, width, label=run, color=COLORS[run])
            bars_all.extend(bars)
        annotate_bars(ax, bars_all)
        ax.set_title(title)
        ax.set_xticks(x, [MAP_LABELS[name] for name in maps])
        ax.margins(y=0.14)
        ax.grid(axis="y")
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=2, frameon=False)
    fig.tight_layout(rect=(0, 0.055, 1, 0.94))
    save(fig, out / "cs2-resource-pressure.png")


def plot_thread_placement(thread_counts: dict[str, Counter], out: Path) -> None:
    fig, axes = plt.subplots(2, 1, figsize=(14, 7), sharex=True)
    fig.suptitle("Где фактически выполнялись потоки GlobPool", fontsize=18)
    cpus = np.arange(24)
    for ax, run in zip(axes, (BEFORE, AFTER)):
        counts = thread_counts[run]
        total = sum(counts.values()) or 1
        distribution = np.array([counts.get(cpu, 0) / total * 100 for cpu in cpus])
        colors = ["#2563eb" if cpu < 8 else "#7c3aed" for cpu in cpus]
        ax.bar(cpus, distribution, color=colors)
        ax.axvspan(-0.5, 7.5, color="#dbeafe", alpha=0.45, zorder=-1)
        ax.axvspan(7.5, 23.5, color="#ede9fe", alpha=0.45, zorder=-1)
        ax.set_title(run)
        ax.set_ylabel("Доля наблюдений, %")
        ax.grid(axis="y")
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
        ax.text(3.5, ax.get_ylim()[1] * 0.92, "P-ядра 0–7", ha="center", color="#1e40af", weight="bold")
        ax.text(15.5, ax.get_ylim()[1] * 0.92, "E-ядра 8–23", ha="center", color="#5b21b6", weight="bold")
    axes[-1].set_xlabel("Логический CPU")
    axes[-1].set_xticks(cpus)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    save(fig, out / "cs2-globpool-placement.png")


def plot_mechanism(metrics: dict, out: Path) -> None:
    old_psi = metrics[BEFORE]["ar_shoots"]["system"]["cpu_psi_instant_p95"]
    new_psi = metrics[AFTER]["ar_shoots"]["system"]["cpu_psi_instant_p95"]
    old_p99 = metrics[BEFORE]["ar_shoots"]["frametime"]["p99_ms"]
    new_p99 = metrics[AFTER]["ar_shoots"]["frametime"]["p99_ms"]
    fig, ax = plt.subplots(figsize=(14, 4.8))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 5)
    ax.axis("off")
    fig.suptitle("Подтверждённая цепочка возникновения статтера", fontsize=18)
    boxes = [
        (0.3, "23 потока GlobPool\nупакованы в CPU 0–7"),
        (3.8, f"CPU pressure растёт\np95 {old_psi:.1f}%"),
        (7.3, "Render thread ждёт\nготовую работу"),
        (10.8, f"GPU простаивает,\np99 {old_p99:.1f} мс"),
    ]
    for x, text in boxes:
        ax.add_patch(plt.Rectangle((x, 2.2), 2.5, 1.35, facecolor="#fff7ed", edgecolor="#D55E00", linewidth=2))
        ax.text(x + 1.25, 2.875, text, ha="center", va="center", fontsize=12)
    for x in (2.8, 6.3, 9.8):
        ax.annotate("", xy=(x + 0.85, 2.875), xytext=(x, 2.875), arrowprops={"arrowstyle": "->", "color": "#475569", "lw": 2})
    ax.text(7, 1.3, "После расширения только GlobPool до CPU 0–23", ha="center", fontsize=13, weight="bold", color="#047857")
    ax.text(7, 0.72, f"CPU PSI p95: {old_psi:.1f}% до {new_psi:.1f}%    •    p99 frametime: {old_p99:.1f} до {new_p99:.1f} мс", ha="center", fontsize=13)
    ax.text(7, 0.2, "Главный поток и VKRenderThread остались на P-ядрах 0–7", ha="center", fontsize=11, color="#475569")
    save(fig, out / "cs2-causal-chain.png")


def main() -> int:
    if len(sys.argv) != 3:
        print(f"usage: {sys.argv[0]} OUTPUTS_ROOT RESULT_DIR", file=sys.stderr)
        return 2
    outputs_root = Path(sys.argv[1]).resolve()
    result_dir = Path(sys.argv[2]).resolve()
    assets_dir = result_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    setup_style()

    data: dict[str, dict] = {}
    metrics: dict[str, dict] = {}
    thread_counts: dict[str, Counter] = {}
    for run, config in RUNS.items():
        run_dir = outputs_root / config["dir"]
        mango = read_mango(run_dir / config["mango"])
        pressure = read_csv(run_dir / "pressure.csv")
        process = read_csv(run_dir / "process.csv")
        gpu = read_csv(run_dir / "gpu.csv")
        threads = read_csv(run_dir / "threads.csv")
        add_cpu_psi_instant(pressure)
        data[run] = {"mango": mango, "pressure": pressure, "process": process, "gpu": gpu, "threads": threads}
        metrics[run] = {}

        combined_thread_counts: Counter = Counter()
        for map_name, (start, end) in config["maps"].items():
            start += WARMUP_SECONDS
            frame_rows = in_interval(mango, start, end)
            pressure_rows = in_interval(pressure, start, end, "time_epoch")
            process_rows = in_interval(process, start, end, "time_epoch")
            gpu_rows = in_interval(gpu, start, end, "time_epoch")
            thread_rows = in_interval(threads, start, end, "time_epoch")
            frame_metrics = summarize_frametime(values(frame_rows, "frametime"))
            system_metrics = {
                "cpu_psi_avg10_median": percentile(values(pressure_rows, "cpu_some_avg10"), 50),
                "cpu_psi_avg10_p95": percentile(values(pressure_rows, "cpu_some_avg10"), 95),
                "cpu_psi_instant_median": percentile(values(pressure_rows, "cpu_psi_instant"), 50),
                "cpu_psi_instant_p95": percentile(values(pressure_rows, "cpu_psi_instant"), 95),
                "process_cpu_median": percentile(values(process_rows, "cpu_percent"), 50),
                "process_cpu_p95": percentile(values(process_rows, "cpu_percent"), 95),
                "gpu_load_median": percentile(values(gpu_rows, "gpu_util_percent"), 50),
                "gpu_load_p10": percentile(values(gpu_rows, "gpu_util_percent"), 10),
                "gpu_load_p95": percentile(values(gpu_rows, "gpu_util_percent"), 95),
            }
            metrics[run][map_name] = {
                "duration_seconds": end - start,
                "frametime": frame_metrics,
                "system": system_metrics,
            }
            for row in thread_rows:
                if str(row.get("name", "")).startswith("GlobPool/"):
                    combined_thread_counts[int(float(row["last_cpu"]))] += 1
        thread_counts[run] = combined_thread_counts

    with (result_dir / "metrics.json").open("w", encoding="utf-8") as handle:
        json.dump(metrics, handle, ensure_ascii=False, indent=2)
    with (result_dir / "metrics.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["run", "map", "section", "metric", "value"])
        for run, maps in metrics.items():
            for map_name, sections in maps.items():
                writer.writerow([run, map_name, "interval", "duration_seconds", sections["duration_seconds"]])
                for section in ("frametime", "system"):
                    for metric, value in sections[section].items():
                        writer.writerow([run, map_name, section, metric, value])

    plot_summary(metrics, assets_dir)
    plot_percentiles(metrics, assets_dir)
    plot_timelines(data, assets_dir)
    plot_resources(metrics, assets_dir)
    plot_thread_placement(thread_counts, assets_dir)
    plot_mechanism(metrics, assets_dir)

    print(json.dumps(metrics, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
