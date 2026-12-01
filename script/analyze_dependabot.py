#!/usr/bin/env python3
"""Report delay of scheduled Dependabot runs for the probes in .github/dependabot.yml.

Usage: python3 script/analyze_dependabot.py   (requires `gh` auth)
Skips runs that start within 2 minutes of a dependabot.yml push and security-update
runs (titles containing " for <package>").
"""
import json, pathlib, re, statistics, subprocess
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
p = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))

def gh(path, jq):
    out = subprocess.check_output(["gh", "api", "--paginate", path, "--jq", jq], cwd=ROOT, text=True)
    return [json.loads(l) for l in out.splitlines() if l]

def probes():
    """Parse directory -> (hour, minute, tz, weekdays_only) from dependabot.yml."""
    res, cur = {}, {}
    for line in (ROOT / ".github/dependabot.yml").read_text().splitlines():
        line = line.strip()
        if line.startswith("directory:"):
            cur = {"dir": line.split(":", 1)[1].strip()}
            res[cur["dir"]] = cur
        for key in ("interval", "time", "timezone", "cronjob"):
            if line.startswith(key + ":"):
                cur[key] = line.split(":", 1)[1].strip().strip('"')
    return res

def intended(probe, created):
    tz = ZoneInfo(probe.get("timezone", "UTC"))
    if "cronjob" in probe:
        mi, h = (int(x) for x in probe["cronjob"].split()[:2]); weekdays = False
    elif "time" in probe:
        h, mi = (int(x) for x in probe["time"].split(":")); weekdays = True
    else:
        return None  # randomly assigned time
    local = created.astimezone(tz)
    t = local.replace(hour=h, minute=mi, second=0, microsecond=0)
    if t > local: t -= timedelta(days=1)
    return t.astimezone(timezone.utc), weekdays

def main():
    runs = gh("repos/{owner}/{repo}/actions/runs?event=dynamic&per_page=100",
              ".workflow_runs[] | {created_at, title: .display_title}")
    pushes = [p(c) for c in gh("repos/{owner}/{repo}/commits?path=.github/dependabot.yml&per_page=100",
                                ".[] | .commit.committer.date | tojson")]
    pr = probes()
    rows = []
    for r in runs:
        m = re.match(r"\S+ in (\S+) - Update #\d+$", r["title"])
        if not m or m.group(1) not in pr: continue
        c = p(r["created_at"])
        if any(timedelta(0) <= c - x <= timedelta(minutes=2) for x in pushes): continue
        name = m.group(1).rsplit("/", 1)[-1]
        it = intended(pr[m.group(1)], c)
        rows.append((name, c, it[0] if it else None))
    print(f"{'probe':20}{'n':>4}  delays (min), or start times (UTC) if no time is set")
    for name in sorted({r[0] for r in rows}):
        rs = sorted(r for r in rows if r[0] == name)
        if rs[0][2] is None:
            print(f"{name:20}{len(rs):>4}  " + " ".join(f"{c:%m-%d %H:%M:%S}" for _, c, _ in rs))
        else:
            d = [(c - i).total_seconds() / 60 for _, c, i in rs]
            print(f"{name:20}{len(rs):>4}  median {statistics.median(d):5.1f}  max {max(d):5.1f}  [" +
                  " ".join(f"{x:.1f}" for x in d) + "]")

if __name__ == "__main__":
    main()
