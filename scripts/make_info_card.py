"""
Generate an animated neofetch-style terminal developer information card SVG
(info-card.svg). All profile content is defined in PROFILE_DATA below for easy editing.
"""

from __future__ import annotations

import argparse
from html import escape
from pathlib import Path
from typing import Dict, List


DEFAULT_OUTPUT = Path(__file__).resolve().parent.parent / "info-card.svg"

# Editable developer profile data
PROFILE_DATA: Dict[str, object] = {
    "terminal_title": "rikash@github: ~/neofetch",
    "prompt": "rikash@github ~ $ neofetch --developer",
    "identity": [
        ("NAME", "P. Hassanul Rikash"),
        ("USERNAME", "RIKASH04"),
        ("ROLE", "AI & Full Stack Developer"),
        ("EDUCATION", "Computer Science Engineering"),
        ("LOCATION", "India"),
    ],
    "tech_stack": [
        ("FRONTEND", "React, Next.js, TypeScript"),
        ("BACKEND", "Supabase, PostgreSQL, FastAPI"),
        ("LANGUAGES", "JavaScript, Python"),
        ("TOOLS", "Git, GitHub, Vercel, Netlify"),
    ],
    "projects": [
        {
            "name": "1. KrishiMitra",
            "bullets": [
                "AI-powered multilingual agriculture assistant.",
                "Kannada-first voice AI for farmers.",
                "Crop disease detection and market intelligence.",
            ],
        },
        {
            "name": "2. SheSafe",
            "bullets": [
                "Intelligent passive women safety application.",
                "Motion-based distress detection.",
                "GPS-based emergency alerts.",
            ],
        },
    ],
    "achievements": [
        "First Prize — PACE NIRMAN-25.",
        "First Prize — Kaushal 2026.",
        "Runner-up — Krishimanthan Hackathon.",
        "Second Prize — Eureka Pitching Competition, IIT Bombay NEC 2026.",
    ],
    "experience": [
        "Freelance Development.",
        "Client Website Development.",
        "Full Stack Application Development.",
        "AI Integration.",
    ],
}


def build_info_card_svg(output_path: Path | str = DEFAULT_OUTPUT) -> Path:
    width = 520
    height = 560
    title_h = 34
    footer_h = 24
    pad_x = 18

    y = title_h + 20
    line_h = 12.8
    section_gap = 6.0
    delay = 0.05
    delay_step = 0.045

    elements: List[str] = []

    def add_line(inner_xml: str, extra_gap: float = 0.0) -> None:
        nonlocal y, delay
        elements.append(
            f'      <text class="line" x="{pad_x}" y="{y:.1f}" xml:space="preserve" '
            f'style="animation-delay:{delay:.3f}s">{inner_xml}</text>'
        )
        y += line_h + extra_gap
        delay += delay_step

    # Command prompt header
    add_line(
        f'<tspan class="prompt-user">rikash@github</tspan>'
        f'<tspan class="muted"> ~ $ </tspan>'
        f'<tspan class="cmd">neofetch --developer</tspan>',
        extra_gap=4.0,
    )

    # [IDENTITY]
    add_line('<tspan class="section">[IDENTITY]</tspan>')
    for key, val in PROFILE_DATA["identity"]:  # type: ignore[index]
        label = f"{key:<10}"
        add_line(
            f'<tspan class="key">{escape(label)}</tspan>'
            f'<tspan class="sep"> : </tspan>'
            f'<tspan class="val">{escape(val)}</tspan>'
        )

    y += section_gap

    # [TECH STACK]
    add_line('<tspan class="section">[TECH STACK]</tspan>')
    for key, val in PROFILE_DATA["tech_stack"]:  # type: ignore[index]
        label = f"{key:<10}"
        add_line(
            f'<tspan class="key">{escape(label)}</tspan>'
            f'<tspan class="sep"> : </tspan>'
            f'<tspan class="val">{escape(val)}</tspan>'
        )

    y += section_gap

    # [PROJECTS]
    add_line('<tspan class="section">[PROJECTS]</tspan>')
    for proj in PROFILE_DATA["projects"]:  # type: ignore[index]
        add_line(f'<tspan class="proj-title">{escape(proj["name"])}</tspan>')
        for bullet in proj["bullets"]:
            add_line(
                f'<tspan class="bullet">  - </tspan>'
                f'<tspan class="val">{escape(bullet)}</tspan>'
            )

    y += section_gap

    # [ACHIEVEMENTS]
    add_line('<tspan class="section">[ACHIEVEMENTS]</tspan>')
    for item in PROFILE_DATA["achievements"]:  # type: ignore[index]
        add_line(
            f'<tspan class="bullet">- </tspan>'
            f'<tspan class="val">{escape(item)}</tspan>'
        )

    y += section_gap

    # [EXPERIENCE]
    add_line('<tspan class="section">[EXPERIENCE]</tspan>')
    for item in PROFILE_DATA["experience"]:  # type: ignore[index]
        add_line(
            f'<tspan class="bullet">- </tspan>'
            f'<tspan class="val">{escape(item)}</tspan>'
        )

    svg_content = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Neofetch developer information card for P. Hassanul Rikash">
  <defs>
    <clipPath id="cardClip"><rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="10"/></clipPath>
  </defs>
  <style>
    .bg {{ fill: #0d1117; stroke: #30363d; stroke-width: 1.2; }}
    .titlebar {{ fill: #161b22; }}
    .title-text {{ fill: #8b949e; font-family: 'JetBrains Mono', 'Fira Code', 'Cascadia Code', Consolas, monospace; font-size: 11px; }}
    .line {{ font-family: 'JetBrains Mono', 'Fira Code', 'Cascadia Code', Consolas, monospace; font-size: 10.4px; white-space: pre; opacity: 0; animation: fadeSlide 0.28s ease-out forwards; }}
    .prompt-user {{ fill: #3fb950; font-weight: 600; }}
    .cmd {{ fill: #e6edf3; }}
    .muted {{ fill: #6e7681; }}
    .section {{ fill: #58a6ff; font-weight: 700; }}
    .key {{ fill: #7ee787; font-weight: 600; }}
    .sep {{ fill: #6e7681; }}
    .proj-title {{ fill: #d2a8ff; font-weight: 600; }}
    .bullet {{ fill: #79c0ff; }}
    .val {{ fill: #c9d1d9; }}
    .footer-text {{ fill: #6e7681; font-family: 'JetBrains Mono', 'Fira Code', 'Cascadia Code', Consolas, monospace; font-size: 10px; opacity: 0; animation: fadeSlide 0.3s ease-out forwards; }}
    @keyframes fadeSlide {{
      from {{ opacity: 0; transform: translateY(3px); }}
      to {{ opacity: 1; transform: translateY(0); }}
    }}
  </style>
  <rect class="bg" x="1" y="1" width="{width - 2}" height="{height - 2}" rx="10"/>
  <g clip-path="url(#cardClip)">
    <rect class="titlebar" x="1" y="1" width="{width - 2}" height="{title_h}"/>
    <line x1="1" y1="{title_h}" x2="{width - 1}" y2="{title_h}" stroke="#30363d" stroke-width="1"/>
    <circle cx="18" cy="18" r="5" fill="#ff5f56"/>
    <circle cx="34" cy="18" r="5" fill="#ffbd2e"/>
    <circle cx="50" cy="18" r="5" fill="#27c93f"/>
    <text class="title-text" x="{width / 2:.1f}" y="22" text-anchor="middle">{escape(str(PROFILE_DATA["terminal_title"]))}</text>
    <g id="neofetch-body">
{chr(10).join(elements)}
    </g>
    <line x1="1" y1="{height - footer_h}" x2="{width - 1}" y2="{height - footer_h}" stroke="#21262d" stroke-width="1"/>
    <text class="footer-text" x="{pad_x}" y="{height - 8}" style="animation-delay:{delay:.2f}s">status: ready · shell: bash · theme: github-dark</text>
  </g>
</svg>
"""
    out = Path(output_path)
    out.write_text(svg_content, encoding="utf-8")
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate animated neofetch info card SVG.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Output SVG path.")
    args = parser.parse_args()

    out = build_info_card_svg(args.output)
    size_kb = out.stat().st_size / 1024
    print(f"Generated {out} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
