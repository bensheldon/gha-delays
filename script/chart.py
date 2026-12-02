#!/usr/bin/env python3
"""Draw delay bar charts (SVG) from data/runs.csv into docs/.

Bars are the median delay; the thin line above each bar reaches the 90th percentile.
Usage: python3 script/chart.py
"""
import csv, pathlib, statistics
from collections import defaultdict
from datetime import datetime

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "docs"

STYLE = """<style>
  .bg{fill:#ffffff} .bar{fill:#257de0} .whisk{stroke:#257de0;stroke-width:2;opacity:.45}
  .grid{stroke:#e5e5e5;stroke-width:1} .t1{fill:#191919} .t2{fill:#666666}
  text{font:12px -apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif}
  .title{font-size:15px;font-weight:600}
  @media (prefers-color-scheme: dark){
    .bg{fill:#191919} .bar{fill:#338ced} .whisk{stroke:#338ced}
    .grid{stroke:#383838} .t1{fill:#efefef} .t2{fill:#9c9c9c}}
</style>"""

def p90(xs):
    xs = sorted(xs); return xs[min(len(xs) - 1, int(0.9 * len(xs)))]

def chart(path, title, subtitle, groups, labels, label_every):
    W, H, L, R, T, B = 820, 320, 48, 16, 64, 40
    pw, ph = W - L - R, H - T - B
    keys = list(groups)
    ymax = max(10, -(-max(p90(groups[k]) for k in keys) // 10) * 10)
    y = lambda v: T + ph - v / ymax * ph
    slot = pw / len(keys); bw = max(2, slot - 2)  # 2px gap between bars
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{title}">',
         STYLE, f'<rect class="bg" width="{W}" height="{H}" rx="8"/>',
         f'<text class="t1 title" x="{L}" y="24">{title}</text>',
         f'<text class="t2" x="{L}" y="44">{subtitle}</text>']
    for v in range(0, int(ymax) + 1, 10):
        s.append(f'<line class="grid" x1="{L}" x2="{W-R}" y1="{y(v):.1f}" y2="{y(v):.1f}"/>')
        s.append(f'<text class="t2" x="{L-8}" y="{y(v)+4:.1f}" text-anchor="end">{v}</text>')
    s.append(f'<text class="t2" x="12" y="{T+ph/2}" transform="rotate(-90 12 {T+ph/2})" text-anchor="middle">minutes late</text>')
    for i, k in enumerate(keys):
        xs = groups[k]; med, hi = statistics.median(xs), p90(xs)
        x = L + i * slot + (slot - bw) / 2; cx = x + bw / 2
        h = max(1, y(0) - y(med)); r = min(4, bw / 2, h)
        # bar with rounded top (data end), square base on the baseline
        s.append(f'<line class="whisk" x1="{cx:.1f}" x2="{cx:.1f}" y1="{y(med):.1f}" y2="{y(hi):.1f}"/>')
        s.append(f'<path class="bar" d="M{x:.1f},{y(0):.1f} V{y(med)+r:.1f} Q{x:.1f},{y(med):.1f} {x+r:.1f},{y(med):.1f} '
                 f'H{x+bw-r:.1f} Q{x+bw:.1f},{y(med):.1f} {x+bw:.1f},{y(med)+r:.1f} V{y(0):.1f} Z">'
                 f'<title>{labels[i]}: median {med:.1f} min, 90% within {hi:.1f} min (n={len(xs)})</title></path>')
        if i % label_every == 0:
            s.append(f'<text class="t2" x="{cx:.1f}" y="{H-B+16}" text-anchor="middle">{labels[i]}</text>')
    s.append("</svg>")
    path.write_text("\n".join(s))

def main():
    by_hour, by_min = defaultdict(list), defaultdict(list)
    rows = [r for r in csv.DictReader(open(ROOT / "data/runs.csv")) if r["workflow"].startswith("minute-")]
    for r in rows:
        t = datetime.fromisoformat(r["intended"]); d = float(r["delay_min"])
        by_hour[t.hour].append(d); by_min[t.minute].append(d)
    first = min(r["intended"] for r in rows)[:10]; last = max(r["intended"] for r in rows)[:10]
    sub = f"Bar = median delay, line = 90th percentile. Hourly workflows, {first} to {last}."
    OUT.mkdir(exist_ok=True)
    chart(OUT / "delay-by-minute.svg", "Delay by scheduled minute of the hour", sub,
          {m: by_min[m] for m in range(60)}, [f":{m:02d}" for m in range(60)], 5)
    chart(OUT / "delay-by-hour.svg", "Delay by scheduled hour (UTC)", sub,
          {h: by_hour[h] for h in range(24)}, [f"{h:02d}" for h in range(24)], 1)
    print("wrote", OUT)

if __name__ == "__main__":
    main()
