"""Draw the benchmark chart as an SVG file, with no library.

Reads the lines that scripts/benchmark.sh prints
("workers=1 run=1 crawl=318 pages=624 seconds=360.2 pages_per_second=1.73")
and draws, for 1, 2 and 4 workers, the pages per minute of each run and
their median, next to the ideal of perfect scaling from one worker.

Usage:
    python scripts/benchmark_chart.py results.txt docs/evidence/benchmark.svg
"""

import re
import statistics
import sys
from pathlib import Path

LINE = re.compile(r"workers=(\d+) run=\d+ crawl=\d+ pages=(\d+) seconds=([\d.]+)")

WIDTH, HEIGHT = 640, 400
LEFT, RIGHT, TOP, BOTTOM = 70, 30, 50, 60
BAR = "#0b6e69"
IDEAL = "#9a6700"
TEXT = "#1f2328"
GRID = "#d6d3cb"


def read(path: str) -> dict[int, list[tuple[int, float]]]:
    runs: dict[int, list[tuple[int, float]]] = {}
    for match in LINE.finditer(Path(path).read_text(encoding="utf-8")):
        workers, pages, seconds = int(match[1]), int(match[2]), float(match[3])
        runs.setdefault(workers, []).append((pages, seconds))
    return runs


def draw(runs: dict[int, list[tuple[int, float]]]) -> str:
    workers = sorted(runs)
    per_minute = {
        count: [(pages - 1) / seconds * 60 for pages, seconds in runs[count]] for count in workers
    }
    medians = {count: statistics.median(values) for count, values in per_minute.items()}
    ideal = {count: medians[workers[0]] * count / workers[0] for count in workers}
    top = max(max(ideal.values()), max(max(values) for values in per_minute.values())) * 1.1
    plot_w, plot_h = WIDTH - LEFT - RIGHT, HEIGHT - TOP - BOTTOM

    def y(value: float) -> float:
        return TOP + plot_h - value / top * plot_h

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
        f'viewBox="0 0 {WIDTH} {HEIGHT}" font-family="sans-serif" font-size="13">',
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#ffffff"/>',
        f'<text x="{LEFT}" y="24" font-size="15" font-weight="bold" fill="{TEXT}">'
        "Pages per minute with 1, 2 and 4 workers</text>",
    ]
    step = 50 if top < 600 else 100
    for value in range(0, int(top) + 1, step):
        parts.append(
            f'<line x1="{LEFT}" x2="{WIDTH - RIGHT}" y1="{y(value):.1f}" y2="{y(value):.1f}" '
            f'stroke="{GRID}"/>'
        )
        parts.append(
            f'<text x="{LEFT - 8}" y="{y(value) + 4:.1f}" text-anchor="end" fill="{TEXT}">'
            f"{value}</text>"
        )
    slot = plot_w / len(workers)
    for index, count in enumerate(workers):
        center = LEFT + slot * (index + 0.5)
        width = slot * 0.45
        parts.append(
            f'<rect x="{center - width / 2:.1f}" y="{y(medians[count]):.1f}" width="{width:.1f}" '
            f'height="{TOP + plot_h - y(medians[count]):.1f}" fill="{BAR}"/>'
        )
        for value in per_minute[count]:
            parts.append(
                f'<circle cx="{center:.1f}" cy="{y(value):.1f}" r="3" fill="#ffffff" '
                f'stroke="{TEXT}"/>'
            )
        parts.append(
            f'<line x1="{center - width / 2 - 6:.1f}" x2="{center + width / 2 + 6:.1f}" '
            f'y1="{y(ideal[count]):.1f}" y2="{y(ideal[count]):.1f}" stroke="{IDEAL}" '
            'stroke-width="2" stroke-dasharray="6 4"/>'
        )
        parts.append(
            f'<text x="{center:.1f}" y="{y(medians[count]) - 8:.1f}" text-anchor="middle" '
            f'fill="{TEXT}" font-weight="bold">{medians[count]:.0f}</text>'
        )
        label = f"{count} worker" + ("s" if count > 1 else "")
        parts.append(
            f'<text x="{center:.1f}" y="{TOP + plot_h + 20:.1f}" text-anchor="middle" '
            f'fill="{TEXT}">{label}</text>'
        )
    parts.append(
        f'<text x="{LEFT}" y="{HEIGHT - 14}" fill="{TEXT}">Bars: median of the runs; '
        f"circles: each run; dashed: {workers[0]} worker × n (perfect scaling).</text>"
    )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    Path(sys.argv[2]).write_text(draw(read(sys.argv[1])), encoding="utf-8")
