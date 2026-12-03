"""
Fetch public GitHub contribution calendar data for RIKASH04 from
https://github.com/users/RIKASH04/contributions (no token required)
and save structured data + computed statistics to data/contributions.json.
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests
from bs4 import BeautifulSoup


DEFAULT_USERNAME = "RIKASH04"
DEFAULT_OUTPUT = Path(__file__).resolve().parent.parent / "data" / "contributions.json"


def parse_tooltip_count(text: str) -> int:
    """Extract numeric contribution count from GitHub's tooltip text."""
    cleaned = " ".join(text.split())
    if not cleaned or cleaned.lower().startswith("no contributions"):
        return 0
    match = re.search(r"(\d+)\s+contribution", cleaned, re.IGNORECASE)
    if match:
        return int(match.group(1))
    return 0


def compute_streaks(days: List[Dict[str, Any]]) -> tuple[int, int]:
    """Compute longest streak and current streak from chronologically sorted days."""
    if not days:
        return 0, 0

    longest = 0
    running = 0
    for d in days:
        if d["count"] > 0:
            running += 1
            if running > longest:
                longest = running
        else:
            running = 0

    # Current streak: count backwards from the most recent day
    # (allow today to be 0 if yesterday had contributions)
    current = 0
    idx = len(days) - 1
    if idx >= 0 and days[idx]["count"] == 0:
        idx -= 1
    while idx >= 0 and days[idx]["count"] > 0:
        current += 1
        idx -= 1

    return current, longest


def fetch_github_contributions(username: str = DEFAULT_USERNAME) -> Dict[str, Any]:
    """
    Fetch and parse public GitHub contribution HTML.
    Raises RuntimeError with a clear diagnostic if GitHub's HTML structure changed.
    """
    url = f"https://github.com/users/{username}/contributions"
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; RIKASH04-Profile-Bot/1.0)",
        "Accept": "text/html,application/xhtml+xml",
    }

    try:
        resp = requests.get(url, headers=headers, timeout=25)
        resp.raise_for_status()
    except requests.RequestException as exc:
        raise RuntimeError(f"Failed to fetch GitHub contributions from {url}: {exc}") from exc

    soup = BeautifulSoup(resp.text, "html.parser")

    day_cells = soup.select("td.ContributionCalendar-day[data-date]")
    if not day_cells:
        raise RuntimeError(
            "Unable to locate 'td.ContributionCalendar-day[data-date]' elements in GitHub's "
            "response. GitHub may have changed its contribution calendar HTML structure."
        )

    # Map tooltip element IDs -> contribution counts
    tooltip_counts: Dict[str, int] = {}
    for tip in soup.select("tool-tip[for]"):
        target_id = tip.get("for")
        if target_id:
            tooltip_counts[str(target_id)] = parse_tooltip_count(tip.get_text(" ", strip=True))

    days: List[Dict[str, Any]] = []
    for cell in day_cells:
        date_str = str(cell.get("data-date", "")).strip()
        if not date_str:
            continue

        level_raw = cell.get("data-level", "0")
        try:
            level = int(level_raw)
        except (TypeError, ValueError):
            level = 0

        cell_id = str(cell.get("id", ""))
        if cell_id in tooltip_counts:
            count = tooltip_counts[cell_id]
        else:
            # Fallback: check aria-label or inner text if tooltips are inline
            aria = str(cell.get("aria-label", "") or cell.get_text(" ", strip=True))
            count = parse_tooltip_count(aria)

        parsed_date = date.fromisoformat(date_str)
        # GitHub Sunday=0 .. Saturday=6
        weekday = (parsed_date.weekday() + 1) % 7

        days.append(
            {
                "date": date_str,
                "count": count,
                "level": max(0, min(4, level)),
                "weekday": weekday,
            }
        )

    if not days:
        raise RuntimeError(
            "Parsed 0 valid contribution days from GitHub HTML. "
            "Refusing to generate fabricated contribution data."
        )

    days.sort(key=lambda d: d["date"])

    # Group into 53-week columns (Sunday-start weeks)
    first_date = date.fromisoformat(days[0]["date"])
    first_sunday_ord = first_date.toordinal() - ((first_date.weekday() + 1) % 7)

    weeks: List[List[Optional[Dict[str, Any]]]] = []
    for d in days:
        cur_ord = date.fromisoformat(d["date"]).toordinal()
        week_idx = (cur_ord - first_sunday_ord) // 7
        while len(weeks) <= week_idx:
            weeks.append([None] * 7)
        weeks[week_idx][d["weekday"]] = d

    # Keep at most the latest 53 weeks
    if len(weeks) > 53:
        weeks = weeks[-53:]

    total_from_days = sum(d["count"] for d in days)

    # Also read GitHub's header total if present
    header_total: Optional[int] = None
    h2 = soup.find("h2")
    if h2:
        m = re.search(r"([\d,]+)\s+contribution", h2.get_text(" ", strip=True), re.IGNORECASE)
        if m:
            header_total = int(m.group(1).replace(",", ""))

    total_contributions = header_total if header_total is not None else total_from_days
    active_days = sum(1 for d in days if d["count"] > 0)
    max_day = max(days, key=lambda d: d["count"])
    current_streak, longest_streak = compute_streaks(days)

    return {
        "username": username,
        "source_url": url,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "range": {
            "start": days[0]["date"],
            "end": days[-1]["date"],
        },
        "stats": {
            "total_contributions": total_contributions,
            "active_days": active_days,
            "total_days": len(days),
            "current_streak": current_streak,
            "longest_streak": longest_streak,
            "best_day": {
                "date": max_day["date"],
                "count": max_day["count"],
            },
        },
        "weeks": weeks,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch public GitHub contribution calendar.")
    parser.add_argument("--username", default=DEFAULT_USERNAME, help="GitHub username.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Output JSON path.")
    args = parser.parse_args()

    payload = fetch_github_contributions(args.username)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    stats = payload["stats"]
    print(
        f"Saved {args.output} | {stats['total_contributions']} contributions "
        f"({stats['active_days']} active days, longest streak: {stats['longest_streak']}d)"
    )


if __name__ == "__main__":
    main()
