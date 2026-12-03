"""
Generate an animated monochrome terminal ASCII portrait SVG (rikash-ascii.svg)
from assets/rikash-avatar.png using scripts/prep_photo.py.
"""

from __future__ import annotations

import argparse
from html import escape
from pathlib import Path
from typing import List, Tuple

from prep_photo import DEFAULT_INPUT, prepare_portrait


DEFAULT_OUTPUT = Path(__file__).resolve().parent.parent / "rikash-ascii.svg"

# Ordered sparse-to-dense monochrome character ramp
ASCII_RAMP = " .:-=+*#%@"

# 6-level monochrome terminal palette (darkest to brightest)
SHADE_CLASSES = [
    ("c0", "#484f58"),  # deep shadow / hair
    ("c1", "#6e7681"),  # dark midtone
    ("c2", "#8b949e"),  # midtone
    ("c3", "#b1bac4"),  # light midtone
    ("c4", "#d0d7de"),  # skin highlight
    ("c5", "#f0f6fc"),  # brightest highlight / teeth
]


def quantize_row(gray_row, mask_row) -> List[Tuple[str, str]]:
    """
    Convert a single row of grayscale pixels into run-length grouped
    (css_class, text) spans to keep the SVG compact and fast.
    """
    spans: List[Tuple[str, str]] = []
    current_cls = ""
    buf: List[str] = []

    ramp_max = len(ASCII_RAMP) - 1
    shade_max = len(SHADE_CLASSES) - 1

    for val, is_fg in zip(gray_row, mask_row):
        if not is_fg:
            ch = " "
            cls = "c0"
        else:
            norm = float(val) / 255.0
            ramp_idx = min(ramp_max, max(1, int(round(norm * ramp_max))))
            shade_idx = min(shade_max, max(0, int(round(norm * shade_max))))
            ch = ASCII_RAMP[ramp_idx]
            cls = SHADE_CLASSES[shade_idx][0]

        if cls == current_cls:
            buf.append(ch)
        else:
            if buf:
                spans.append((current_cls, "".join(buf)))
            current_cls = cls
            buf = [ch]

    if buf:
        spans.append((current_cls, "".join(buf)))

    return spans


def build_ascii_svg(
    input_path: Path | str = DEFAULT_INPUT,
    output_path: Path | str = DEFAULT_OUTPUT,
    cols: int = 64,
) -> Path:
    gray_grid, mask_grid = prepare_portrait(input_path, cols=cols)
    rows, actual_cols = gray_grid.shape

    width = 400
    height = 560
    title_h = 34
    footer_h = 28

    # Character cell metrics for monospace font
    font_size = 9.4
    line_height = 9.8
    char_width = 5.65

    art_w = actual_cols * char_width
    art_h = rows * line_height
    start_x = (width - art_w) / 2.0
    body_h = height - title_h - footer_h
    start_y = title_h + (body_h - art_h) / 2.0 + font_size * 0.85

    row_delay_step = 0.042
    total_typing_time = rows * row_delay_step

    # Build CSS
    shade_css = "\n".join(f"      .{cls} {{ fill: {color}; }}" for cls, color in SHADE_CLASSES)

    # Keyframes for cursor stepping down each row, then resting at bottom prompt
    cursor_x_start = start_x
    cursor_x_end = 18.0
    cursor_y_start = start_y - font_size * 0.8
    cursor_y_end = height - 18.0

    svg_lines: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Animated ASCII portrait of P. Hassanul Rikash">',
        "  <defs>",
        f'    <clipPath id="termClip"><rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="10"/></clipPath>',
        "  </defs>",
        "  <style>",
        "    .bg { fill: #0d1117; stroke: #30363d; stroke-width: 1.2; }",
        "    .titlebar { fill: #161b22; }",
        "    .title-text { fill: #8b949e; font-family: 'JetBrains Mono', 'Fira Code', 'Cascadia Code', Consolas, monospace; font-size: 11px; }",
        "    .ascii-row { font-family: 'JetBrains Mono', 'Fira Code', 'Cascadia Code', Consolas, monospace; font-size: 9.4px; white-space: pre; opacity: 0; animation: typeRow 0.06s ease-out forwards; }",
        "    .status-text { fill: #6e7681; font-family: 'JetBrains Mono', 'Fira Code', 'Cascadia Code', Consolas, monospace; font-size: 10px; opacity: 0; animation: typeRow 0.3s ease-out forwards; }",
        "    .cursor { fill: #c9d1d9; animation: moveCursor "
        + f"{total_typing_time:.2f}s steps({rows}, end) forwards, blinkCursor 0.65s step-end {total_typing_time:.2f}s 4 forwards; }}",
        shade_css,
        "    @keyframes typeRow { from { opacity: 0; } to { opacity: 1; } }",
        "    @keyframes moveCursor {",
        f"      0% {{ transform: translate({cursor_x_start:.1f}px, {cursor_y_start:.1f}px); opacity: 0.9; }}",
        f"      99% {{ transform: translate({cursor_x_start + art_w * 0.65:.1f}px, {start_y + (rows - 1) * line_height - font_size * 0.8:.1f}px); opacity: 0.9; }}",
        f"      100% {{ transform: translate({cursor_x_end:.1f}px, {cursor_y_end:.1f}px); opacity: 0.85; }}",
        "    }",
        "    @keyframes blinkCursor {",
        "      0%, 100% { opacity: 0.85; }",
        "      50% { opacity: 0.15; }",
        "    }",
        "  </style>",
        f'  <rect class="bg" x="1" y="1" width="{width - 2}" height="{height - 2}" rx="10"/>',
        '  <g clip-path="url(#termClip)">',
        f'    <rect class="titlebar" x="1" y="1" width="{width - 2}" height="{title_h}"/>',
        f'    <line x1="1" y1="{title_h}" x2="{width - 1}" y2="{title_h}" stroke="#30363d" stroke-width="1"/>',
        '    <circle cx="18" cy="18" r="5" fill="#ff5f56"/>',
        '    <circle cx="34" cy="18" r="5" fill="#ffbd2e"/>',
        '    <circle cx="50" cy="18" r="5" fill="#27c93f"/>',
        f'    <text class="title-text" x="{width / 2:.1f}" y="22" text-anchor="middle">rikash@github: ~/portrait.ascii</text>',
        '    <g id="ascii-art">',
    ]

    for r in range(rows):
        y = start_y + r * line_height
        delay = r * row_delay_step
        spans = quantize_row(gray_grid[r], mask_grid[r])
        # Skip completely empty space-only spans if entire row is blank
        if len(spans) == 1 and spans[0][1].strip() == "":
            continue
        tspan_xml = "".join(
            f'<tspan class="{cls}">{escape(txt)}</tspan>'
            for cls, txt in spans
            if txt
        )
        svg_lines.append(
            f'      <text class="ascii-row" x="{start_x:.2f}" y="{y:.2f}" xml:space="preserve" style="animation-delay:{delay:.3f}s">{tspan_xml}</text>'
        )

    svg_lines.extend([
        "    </g>",
        f'    <line x1="1" y1="{height - footer_h}" x2="{width - 1}" y2="{height - footer_h}" stroke="#21262d" stroke-width="1"/>',
        f'    <text class="status-text" x="30" y="{height - 10}" style="animation-delay:{total_typing_time:.2f}s">render: {actual_cols}x{rows} monochrome · src: rikash-avatar.png</text>',
        '    <rect class="cursor" x="0" y="0" width="6" height="11" rx="1"/>',
        "  </g>",
        "</svg>",
    ])

    out = Path(output_path)
    out.write_text("\n".join(svg_lines), encoding="utf-8")
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate animated ASCII portrait SVG.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="Source avatar path.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Output SVG path.")
    parser.add_argument("--cols", type=int, default=64, help="ASCII grid width in columns.")
    args = parser.parse_args()

    out = build_ascii_svg(args.input, args.output, cols=args.cols)
    size_kb = out.stat().st_size / 1024
    print(f"Generated {out} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
