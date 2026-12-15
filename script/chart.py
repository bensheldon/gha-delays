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

# Sequential blue ramp, light -> dark (reference palette blue).
RAMP = ["#1a7f37", "#4c9f50", "#9ccc8a", "#e8e6a0", "#f6c177", "#ec8a55", "#d4453a", "#8e1b1b"]  # green (on time) -> red (late)
EDGES = [2, 3, 4, 6, 8, 12, 20]  # minutes; bin upper bounds

def heatmap(path, cells, sub):
    W, L, T, cw, ch = 820, 52, 64, 12.4, 14
    H = T + 24 * ch + 70
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Median delay by UTC hour and minute">',
         STYLE, f'<rect class="bg" width="{W}" height="{H}" rx="8"/>',
         f'<text class="t1 title" x="{L}" y="24">GitHub Actions schedule delay: medians by UTC hour and minute</text>',
         f'<text class="t2" x="{L}" y="44">{sub}</text>']
    for h in range(24):
        s.append(f'<text class="t2" x="{L-6}" y="{T+h*ch+ch-3}" text-anchor="end">{h:02d}:</text>')
        for m in range(60):
            xs = cells.get((h, m))
            if not xs: continue
            med = statistics.median(xs)
            c = RAMP[sum(med > e for e in EDGES)]
            s.append(f'<rect x="{L+m*cw:.1f}" y="{T+h*ch}" width="{cw-1:.1f}" height="{ch-1}" rx="2" fill="{c}">'
                     f'<title>{h:02d}:{m:02d} UTC: median {med:.1f} min, worst {max(xs):.1f} min (n={len(xs)})</title></rect>')
    for m in range(0, 60, 5):
        s.append(f'<text class="t2" x="{L+m*cw+cw/2:.1f}" y="{T+24*ch+14}" text-anchor="middle">:{m:02d}</text>')
    ly = T + 24 * ch + 34
    labels = ["≤2 min", "2–3 min", "3–4 min", "4–6 min", "6–8 min", "8–12 min", "12–20 min", ">20 min"]
    s.append(f'<text class="t2" x="{L}" y="{ly+11}">Delay</text>')
    for i, (c, lab) in enumerate(zip(RAMP, labels)):
        x = L + 48 + i * 90
        s.append(f'<rect x="{x}" y="{ly}" width="22" height="14" rx="2" fill="{c}"/><text class="t2" x="{x+28}" y="{ly+11}">{lab}</text>')
    s.append("</svg>")
    path.write_text("\n".join(s))

def main_heatmap():
    cells = defaultdict(list)
    rows = [r for r in csv.DictReader(open(ROOT / "data/runs.csv")) if r["workflow"].startswith("minute-")]
    for r in rows:
        t = datetime.fromisoformat(r["intended"]); cells[(t.hour, t.minute)].append(float(r["delay_min"]))
    first = min(r["intended"] for r in rows)[:10]; last = max(r["intended"] for r in rows)[:10]
    heatmap(OUT / "delay-heatmap.svg", cells, f"{first} to {last}. About {round(len(rows)/1440)} runs per hour/minute pair.")

main_heatmap()

def q(xs, f):
    xs = sorted(xs); return xs[min(len(xs) - 1, int(f * len(xs)))]

def boxplot(path, groups, labels, sub):
    W, H, L, R, T, B = 820, 360, 48, 16, 64, 58
    pw, ph = W - L - R, H - T - B
    ymax = max(10, -(-max(max(v) for v in groups.values()) // 10) * 10)
    y = lambda v: T + ph - v / ymax * ph
    slot = pw / len(groups); bw = max(3, slot - 4)
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Spread of delay for each scheduled minute">',
         STYLE.replace("</style>", ".box{fill:#c5dcf7;stroke:#257de0;stroke-width:1} .med{stroke:#11427c;stroke-width:2} .wk{stroke:#257de0;stroke-width:1.5} .mx{fill:#11427c} .mn{fill:none;stroke:#11427c;stroke-width:1.2}"
                       "@media (prefers-color-scheme: dark){.box{fill:#1a3a63;stroke:#338ced} .med{stroke:#c5dcf7} .wk{stroke:#338ced} .mx{fill:#c5dcf7} .mn{stroke:#c5dcf7}}</style>"),
         f'<rect class="bg" width="{W}" height="{H}" rx="8"/>',
         f'<text class="t1 title" x="{L}" y="24">GitHub Actions schedule delay: distributions by minute</text>',
         f'<text class="t2" x="{L}" y="44">{sub}</text>']
    for v in range(0, int(ymax) + 1, 10):
        s.append(f'<line class="grid" x1="{L}" x2="{W-R}" y1="{y(v):.1f}" y2="{y(v):.1f}"/>')
        s.append(f'<text class="t2" x="{L-8}" y="{y(v)+4:.1f}" text-anchor="end">{v}</text>')
    s.append(f'<text class="t2" x="12" y="{T+ph/2}" transform="rotate(-90 12 {T+ph/2})" text-anchor="middle">minutes late</text>')
    for i, (k, xs) in enumerate(groups.items()):
        x = L + i * slot + (slot - bw) / 2; cx = x + bw / 2
        p10, p25, p50, p75, p90, mx = q(xs, .1), q(xs, .25), statistics.median(xs), q(xs, .75), q(xs, .9), max(xs)
        mn = min(xs)
        tip = f'<title>{labels[i]}: median {p50:.1f}, middle half {p25:.1f}–{p75:.1f}, 80% within {p10:.1f}–{p90:.1f}, shortest {mn:.1f}, longest {mx:.1f} min (n={len(xs)})</title>'
        s.append(f'<g>{tip}<rect x="{x:.1f}" y="{y(mx)-3:.1f}" width="{bw:.1f}" height="{y(0)-y(mx)+3:.1f}" fill="transparent"/>'
                 f'<line class="wk" x1="{cx:.1f}" x2="{cx:.1f}" y1="{y(p10):.1f}" y2="{y(p90):.1f}"/>'
                 f'<rect class="box" x="{x:.1f}" y="{y(p75):.1f}" width="{bw:.1f}" height="{max(1,y(p25)-y(p75)):.1f}" rx="1.5"/>'
                 f'<line class="med" x1="{x:.1f}" x2="{x+bw:.1f}" y1="{y(p50):.1f}" y2="{y(p50):.1f}"/>'
                 f'<circle class="mx" cx="{cx:.1f}" cy="{y(mx):.1f}" r="2"/>'
                 f'<circle class="mn" cx="{cx:.1f}" cy="{y(mn):.1f}" r="2"/></g>')
        if i % 5 == 0:
            s.append(f'<text class="t2" x="{cx:.1f}" y="{T+ph+16}" text-anchor="middle">{labels[i]}</text>')
    ly = H - 18
    s.append(f'<rect class="box" x="{L}" y="{ly-10}" width="10" height="12"/><line class="med" x1="{L}" x2="{L+10}" y1="{ly-4}" y2="{ly-4}"/>'
             f'<text class="t2" x="{L+16}" y="{ly}">box: 25th–75th percentile, line: median</text>'
             f'<line class="wk" x1="{L+280}" x2="{L+280}" y1="{ly-11}" y2="{ly+1}"/><text class="t2" x="{L+288}" y="{ly}">whisker: 10th–90th percentile</text>'
             f'<circle class="mx" cx="{L+470}" cy="{ly-4}" r="2.5"/><text class="t2" x="{L+478}" y="{ly}">max delay</text>'
             f'<circle class="mn" cx="{L+560}" cy="{ly-4}" r="2.5"/><text class="t2" x="{L+568}" y="{ly}">min delay</text>')
    s.append("</svg>")
    path.write_text("\n".join(s))

def main_box():
    g = defaultdict(list)
    rows = [r for r in csv.DictReader(open(ROOT / "data/runs.csv")) if r["workflow"].startswith("minute-")]
    for r in rows: g[int(r["workflow"][7:])].append(float(r["delay_min"]))
    first = min(r["intended"] for r in rows)[:10]; last = max(r["intended"] for r in rows)[:10]
    boxplot(OUT / "delay-spread-by-minute.svg", {m: g[m] for m in range(60)}, [f":{m:02d}" for m in range(60)],
            f"{first} to {last}. About {round(len(rows)/60)} runs per minute.")

main_box()
