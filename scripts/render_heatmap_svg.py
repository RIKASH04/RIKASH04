"""
Render an animated 53-week x 7-day GitHub contribution heatmap SVG
(contrib-heatmap.svg) from data/contributions.json.
"""

from __future__ import annotations

import argparse
import json
from datetime import date
from html import escape
from pathlib import Path
from typing import Any, Dict, List, Optional


DEFAULT_INPUT = Path(__file__).resolve().parent.parent / "data" / "contributions.json"
DEFAULT_OUTPUT = Path(__file__).resolve().parent.parent / "contrib-heatmap.svg"

LEVEL_COLORS = [
    "#161b22",  # 0: no contributions
    "#0e4429",  # 1: low
    "#006d32",  # 2: medium-low
    "#26a641",  # 3: medium-high
    "#39d353",  # 4: high
]

MONTH_ABBR = [
    "", "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]


def render_heatmap_svg(
    input_path: Path | str = DEFAULT_INPUT,
    output_path: Path | str = DEFAULT_OUTPUT,
) -> Path:
    in_file = Path(input_path)
    if not in_file.exists():
        raise FileNotFoundError(
            f"Contribution data not found at {in_file}. Run scripts/fetch_contributions.py first."
        )

    data: Dict[str, Any] = json.loads(in_file.read_text(encoding="utf-8"))
    weeks: List[List[Optional[Dict[str, Any]]]] = data.get("weeks", [])
    stats: Dict[str, Any] = data.get("stats", {})
    date_range: Dict[str, str] = data.get("range", {})

    if not weeks:
        raise ValueError("Contribution JSON contains no weeks data.")

    width = 926
    height = 236
    title_h = 34
    pad_x = 30

    cell_size = 12
    cell_gap = 3.5
    pitch = cell_size + cell_gap

    label_col_w = 34
    grid_x = pad_x + label_col_w
    grid_y = title_h + 52

    total_contrib = int(stats.get("total_contributions", 0))
    active_days = int(stats.get("active_days", 0))
    current_streak = int(stats.get("current_streak", 0))
    longest_streak = int(stats.get("longest_streak", 0))
    best_day = stats.get("best_day", {"date": "-", "count": 0})

    # Month labels: place label when month changes on the first valid day of a week
    month_labels: List[str] = []
    last_month: Optional[int] = None
    last_label_x = -100.0
    for w_idx, week in enumerate(weeks):
        first_day = next((d for d in week if d is not None), None)
        if not first_day:
            continue
        dt = date.fromisoformat(first_day["date"])
        if dt.month != last_month:
            x_pos = grid_x + w_idx * pitch
            # Avoid overlapping adjacent month labels at the left edge
            if x_pos - last_label_x >= 28:
                month_labels.append(
                    f'    <text class="axis-label" x="{x_pos:.1f}" y="{grid_y - 8}">{MONTH_ABBR[dt.month]}</text>'
                )
                last_label_x = x_pos
            last_month = dt.month

    # Weekday labels (Mon, Wed, Fri)
    weekday_labels = [
        (1, "Mon"),
        (3, "Wed"),
        (5, "Fri"),
    ]
    weekday_xml = "\n".join(
        f'    <text class="axis-label" x="{pad_x}" y="{grid_y + row * pitch + 9.5:.1f}">{name}</text>'
        for row, name in weekday_labels
    )

    # Contribution cells with diagonal staggered reveal
    cells_xml: List[str] = []
    for w_idx, week in enumerate(weeks):
        x = grid_x + w_idx * pitch
        for d_idx, day in enumerate(week):
            if day is None:
                continue
            y = grid_y + d_idx * pitch
            level = max(0, min(4, int(day.get("level", 0))))
            count = int(day.get("count", 0))
            dt_str = escape(str(day.get("date", "")))
            color = LEVEL_COLORS[level]
            stroke_attr = ' stroke="#21262d" stroke-width="0.8"' if level == 0 else ""
            delay = (w_idx + d_idx) * 0.016
            cells_xml.append(
                f'      <rect class="cell" x="{x:.1f}" y="{y:.1f}" width="{cell_size}" height="{cell_size}" '
                f'rx="2.5" ry="2.5" fill="{color}"{stroke_attr} style="animation-delay:{delay:.3f}s">'
                f"<title>{dt_str}: {count} contribution{'s' if count != 1 else ''}</title></rect>"
            )

    # Legend (Less -> More)
    legend_y = height - 24
    legend_x_end = width - pad_x
    legend_cells: List[str] = []
    for idx, color in enumerate(LEVEL_COLORS):
        lx = legend_x_end - 36 - (4 - idx) * 16
        stroke_attr = ' stroke="#21262d" stroke-width="0.8"' if idx == 0 else ""
        legend_cells.append(
            f'    <rect x="{lx}" y="{legend_y - 10}" width="11" height="11" rx="2.2" ry="2.2" fill="{color}"{stroke_attr}/>'
        )

    stats_right = (
        f"Active: {active_days}d · Streak: {current_streak}d · "
        f"Longest: {longest_streak}d · Best: {best_day.get('count', 0)}"
    )
    range_str = f"{date_range.get('start', '')} → {date_range.get('end', '')}"

    svg_content = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="GitHub contribution heatmap for RIKASH04">
  <defs>
    <clipPath id="heatmapClip"><rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="10"/></clipPath>
  </defs>
  <style>
    .bg {{ fill: #0d1117; stroke: #30363d; stroke-width: 1.2; }}
    .titlebar {{ fill: #161b22; }}
    .title-text {{ fill: #8b949e; font-family: 'JetBrains Mono', 'Fira Code', 'Cascadia Code', Consolas, monospace; font-size: 11px; }}
    .stat-main {{ fill: #e6edf3; font-family: 'JetBrains Mono', 'Fira Code', 'Cascadia Code', Consolas, monospace; font-size: 12px; font-weight: 600; }}
    .stat-sub {{ fill: #8b949e; font-family: 'JetBrains Mono', 'Fira Code', 'Cascadia Code', Consolas, monospace; font-size: 10.5px; }}
    .axis-label {{ fill: #6e7681; font-family: 'JetBrains Mono', 'Fira Code', 'Cascadia Code', Consolas, monospace; font-size: 10px; }}
    .cell {{ opacity: 0; animation: cellReveal 0.35s ease-out forwards; }}
    @keyframes cellReveal {{
      from {{ opacity: 0; }}
      to {{ opacity: 1; }}
    }}
  </style>
  <rect class="bg" x="1" y="1" width="{width - 2}" height="{height - 2}" rx="10"/>
  <g clip-path="url(#heatmapClip)">
    <rect class="titlebar" x="1" y="1" width="{width - 2}" height="{title_h}"/>
    <line x1="1" y1="{title_h}" x2="{width - 1}" y2="{title_h}" stroke="#30363d" stroke-width="1"/>
    <circle cx="18" cy="18" r="5" fill="#ff5f56"/>
    <circle cx="34" cy="18" r="5" fill="#ffbd2e"/>
    <circle cx="50" cy="18" r="5" fill="#27c93f"/>
    <text class="title-text" x="{width / 2:.1f}" y="22" text-anchor="middle">rikash@github: ~/contributions --calendar</text>

    <text class="stat-main" x="{pad_x}" y="{title_h + 24}">{total_contrib:,} contributions in the last year</text>
    <text class="stat-sub" x="{width - pad_x}" y="{title_h + 24}" text-anchor="end">{escape(stats_right)}</text>

{chr(10).join(month_labels)}
{weekday_xml}
    <g id="heatmap-cells">
{chr(10).join(cells_xml)}
    </g>

    <text class="axis-label" x="{pad_x}" y="{legend_y}">{escape(range_str)}</text>
    <text class="axis-label" x="{legend_x_end - 110}" y="{legend_y}" text-anchor="end">Less</text>
{chr(10).join(legend_cells)}
    <text class="axis-label" x="{legend_x_end}" y="{legend_y}" text-anchor="end">More</text>
  </g>
</svg>
"""
    out = Path(output_path)
    out.write_text(svg_content, encoding="utf-8")
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Render GitHub contribution heatmap SVG.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="Input JSON path.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Output SVG path.")
    args = parser.parse_args()

    out = render_heatmap_svg(args.input, args.output)
    size_kb = out.stat().st_size / 1024
    print(f"Generated {out} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
