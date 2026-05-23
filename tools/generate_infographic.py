"""
Renders infographics from a spec dict using Matplotlib + Pillow.
Supports: bar, pie, line, stat_block, comparison chart types.

Usage:
    python tools/generate_infographic.py --spec '{"type":"bar",...}' --output .tmp/chart.png

    Or pass a research JSON file and section index:
    python tools/generate_infographic.py --research .tmp/research_ai.json --section 0 --output .tmp/infographic_0.png
"""

import argparse
import json
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
from PIL import Image, ImageDraw, ImageFont

matplotlib.use("Agg")

PALETTE = ["#2D6BE4", "#22C55E", "#F59E0B", "#EF4444", "#8B5CF6", "#06B6D4"]
BG_COLOR = "#F8FAFC"
TEXT_COLOR = "#1E293B"
FONT_SIZE_TITLE = 14
FIGSIZE = (8, 5)


def render_bar(spec: dict, ax):
    labels = spec["data"]["labels"]
    values = spec["data"]["values"]
    colors = PALETTE[: len(labels)]
    bars = ax.bar(labels, values, color=colors, edgecolor="white", linewidth=0.8)
    ax.set_xlabel(spec["data"].get("x_label", ""), fontsize=10, color=TEXT_COLOR)
    ax.set_ylabel(spec["data"].get("y_label", ""), fontsize=10, color=TEXT_COLOR)
    for bar, val in zip(bars, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + max(values) * 0.01,
            str(val),
            ha="center",
            va="bottom",
            fontsize=9,
            color=TEXT_COLOR,
        )
    ax.set_facecolor(BG_COLOR)
    ax.spines[["top", "right"]].set_visible(False)


def render_pie(spec: dict, ax):
    labels = spec["data"]["labels"]
    values = spec["data"]["values"]
    wedge_props = {"edgecolor": "white", "linewidth": 2}
    ax.pie(
        values,
        labels=labels,
        colors=PALETTE[: len(labels)],
        autopct="%1.1f%%",
        startangle=140,
        wedgeprops=wedge_props,
        textprops={"color": TEXT_COLOR, "fontsize": 9},
    )
    ax.set_facecolor(BG_COLOR)


def render_line(spec: dict, ax):
    x = spec["data"]["x"]
    y = spec["data"]["y"]
    ax.plot(x, y, color=PALETTE[0], linewidth=2.5, marker="o", markersize=5)
    ax.fill_between(x, y, alpha=0.15, color=PALETTE[0])
    ax.set_xlabel(spec["data"].get("x_label", ""), fontsize=10, color=TEXT_COLOR)
    ax.set_ylabel(spec["data"].get("y_label", ""), fontsize=10, color=TEXT_COLOR)
    ax.set_facecolor(BG_COLOR)
    ax.spines[["top", "right"]].set_visible(False)


def render_stat_block(spec: dict, output_path: str):
    stats = spec["data"]["stats"]
    n = len(stats)
    fig_width = max(6, n * 2.5)
    fig, ax = plt.subplots(figsize=(fig_width, 3))
    ax.set_xlim(0, n)
    ax.set_ylim(0, 1)
    ax.axis("off")
    fig.patch.set_facecolor(BG_COLOR)

    for i, stat in enumerate(stats):
        x = i + 0.5
        ax.text(x, 0.72, stat["value"], ha="center", va="center",
                fontsize=28, fontweight="bold", color=PALETTE[i % len(PALETTE)])
        unit = stat.get("unit", "")
        if unit:
            ax.text(x, 0.72, f"  {unit}", ha="left", va="center",
                    fontsize=12, color=PALETTE[i % len(PALETTE)])
        ax.text(x, 0.38, stat["label"], ha="center", va="center",
                fontsize=10, color=TEXT_COLOR, wrap=True)

    ax.set_title(spec["title"], fontsize=FONT_SIZE_TITLE, color=TEXT_COLOR,
                 fontweight="bold", pad=10)
    fig.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight", facecolor=BG_COLOR)
    plt.close(fig)


def render_comparison(spec: dict, output_path: str):
    items = spec["data"]["items"]
    metrics = [m["label"] for m in items[0]["metrics"]]
    n_metrics = len(metrics)
    n_items = len(items)
    x = np.arange(n_metrics)
    width = 0.8 / n_items

    fig, ax = plt.subplots(figsize=FIGSIZE)
    fig.patch.set_facecolor(BG_COLOR)

    for i, item in enumerate(items):
        values = [m["value"] for m in item["metrics"]]
        offset = (i - n_items / 2 + 0.5) * width
        ax.bar(x + offset, values, width, label=item["name"],
               color=PALETTE[i % len(PALETTE)], edgecolor="white")

    ax.set_xticks(x)
    ax.set_xticklabels(metrics, fontsize=9)
    ax.legend(fontsize=9)
    ax.set_facecolor(BG_COLOR)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title(spec["title"], fontsize=FONT_SIZE_TITLE, color=TEXT_COLOR,
                 fontweight="bold", pad=10)
    fig.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight", facecolor=BG_COLOR)
    plt.close(fig)


def render_infographic(spec: dict, output_path: str):
    chart_type = spec.get("type", "bar")

    if chart_type == "stat_block":
        render_stat_block(spec, output_path)
        return

    if chart_type == "comparison":
        render_comparison(spec, output_path)
        return

    fig, ax = plt.subplots(figsize=FIGSIZE)
    fig.patch.set_facecolor(BG_COLOR)

    if chart_type == "bar":
        render_bar(spec, ax)
    elif chart_type == "pie":
        render_pie(spec, ax)
    elif chart_type == "line":
        render_line(spec, ax)
    else:
        raise ValueError(f"Unknown chart type: {chart_type}")

    ax.set_title(spec["title"], fontsize=FONT_SIZE_TITLE, color=TEXT_COLOR,
                 fontweight="bold", pad=12)
    fig.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight", facecolor=BG_COLOR)
    plt.close(fig)
    print(f"Infographic saved to {output_path}")


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--spec", help="JSON spec string")
    group.add_argument("--research", help="Path to research JSON file")
    parser.add_argument("--section", type=int, default=0,
                        help="Section index when using --research")
    parser.add_argument("--output", required=True, help="Output PNG path")
    args = parser.parse_args()

    if args.spec:
        spec = json.loads(args.spec)
    else:
        research = json.loads(Path(args.research).read_text())
        section = research["sections"][args.section]
        spec = section["infographic"]

    Path(args.output).parent.mkdir(exist_ok=True)
    render_infographic(spec, args.output)


if __name__ == "__main__":
    main()
