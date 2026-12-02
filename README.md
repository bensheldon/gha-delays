# gha-delays

This repo measures how late GitHub Actions scheduled (`on: schedule`) workflows start. It also looks at scheduled Dependabot runs and Dependabot security alerts. The goal is a set of rules for picking schedules that start as close as possible to their intended time.

The repo is public, so its Actions minutes are free.

## Summary

- Schedule at **:55** past the hour. Runs at :55 usually started 2 minutes late. 90% started within 4 minutes, and the worst was 19.5 minutes.
- Avoid **:59 through :13**. Those runs usually started 7 to 12 minutes late, and sometimes more than 30.
- The **00:00, 06:00 and 12:00 UTC** hours had longer delays than the other hours.
- Don't use a single workflow that runs **more often than every 15 minutes**. GitHub skipped about half the runs of every-5-minute schedules, and about 90% of every-minute schedules. In practice, no schedule ran more often than about once every 10 minutes.
- For a shorter interval, use **separate hourly workflows**. Hourly workflows have never skipped a run.
- How you **write** the cron makes no difference. Ranges, lists, named days and `timezone:` all behave the same. Only the UTC minute that the schedule lands on matters.
- **Dependabot** schedules seem to wait in the same queue as Actions schedules, with similar delays at the same minutes.

## What we looked at

| Data | When | Size |
|---|---|---|
| 83 no-op scheduled workflows in this repo | 24 Nov to 2 Dec 2026 (about 8 days) | about 20,000 runs |
| 11 Dependabot schedules in this repo | 27 Nov to 1 Dec 2026 | 1 to 4 runs per schedule |
| Scheduled Dependabot runs in `bensheldon/dayoftheshirt`, `bensheldon/good_job` and `frontdoor-benefits/snapper` | February to November 2026 | about 25 runs |
| Dependabot security alerts and pull requests across 8 repos | alert history as of 27 Nov 2026 | 1,104 alerts, 1,683 pull requests |

The 3 extra workflows that test where delays come from started on 27 Nov, so they have about 3.5 days of data.

### How the workflows are set up

`script/generate.py` writes the workflows in `.github/workflows/`. Each one only prints its schedule.

- **`minute-00` to `minute-59`** each run hourly at one minute of the hour. Together, they cover every minute of every hour.
- **`fmt-*`** workflows write schedules in different ways. Most run at :17, so they can be compared with `minute-17`. They include:
  - steps (`*/5`, `0-59/5`, `7/15`)
  - lists, and several `cron:` entries in one workflow
  - ranges for hours, days and months
  - named days and months (`SUN-SAT`, `JAN-DEC`)
  - `timezone:` with New York, Kolkata (+5:30) and Kathmandu (+5:45)
- **Control workflows**, added 27 Nov, test what causes the steady differences between workflows:
  - `fmt-copy-minute-17` is an exact copy of `minute-17`.
  - `fmt-hour-list-all` writes out every hour (`17 0,1,...,23 * * *`).
  - `fmt-minute-list-all` writes out every minute (`0,1,...,59 * * * *`).

`.github/dependabot.yml` sets up 11 Dependabot schedules. Each one watches a dummy action in its own folder under `dependabot/`. Every update is ignored, so no pull requests open.

### How delay is measured

Delay is the time from the scheduled minute to the run's `created_at`. That's when GitHub's scheduler creates the run.

A second wait, between the run being created and a runner picking up the job, is not included. In this repo, that wait was about 2 seconds.

## Findings: GitHub Actions

### Minute of the hour

Delays depend mostly on the minute of the hour. Each minute has about 190 runs.

![Bar chart of median delay for each scheduled minute of the hour. Delays are highest at :00 to :05 at about 12 minutes, fall steadily through the hour to about 2 minutes around :41 to :55, then jump back to 11 minutes at :59.](docs/delay-by-minute.svg)

At :55, the median delay was 2.1 minutes and 90% of runs started within 4 minutes. The worst was 19.5 minutes, at 00:55 UTC on 1 December.

A large batch of runs seems to join the queue at the top of every hour, and it takes up to 30 minutes to clear. A run due later in the hour joins behind what's left of that batch. Runs at :59 get caught in the next hour's batch.

### Hour of the day

![Bar chart of median delay for each scheduled UTC hour. 00:00 stands out at about 19 minutes, 06:00 at about 12 and 12:00 at about 7. Every other hour is about 4 to 6 minutes.](docs/delay-by-hour.svg)

The longest delay so far was 46 minutes, for a run due at 00:02 UTC on 1 December. The start of a month seems to add to the midnight backlog, probably because many monthly jobs run then.

Weekends were a little faster than weekdays, with a median of 4.2 minutes against 4.8.

### Skipped runs

| Interval | Runs skipped |
|---|---|
| Every minute (`* * * * *` or `0,1,...,59`) | 91% |
| Every 5 minutes (`*/5`, `0-59/5` or a list) | 51 to 57% |
| Every 15 minutes | 2 to 5% |
| Every 30 minutes or less often | 0% |

GitHub's docs say that the shortest interval is every 5 minutes. In practice, every-minute and every-5-minute schedules both ran about once every 9 to 10 minutes. The scheduler seems to check each workflow about every 10 minutes and start at most one run each time.

### How the schedule is written

The way a schedule is written made no difference.

- Named days, ranges, `*/1` and `timezone: UTC` all had about the same delay as the plain form.
- `timezone:` works. A Kolkata schedule at local :17 runs at :47 UTC, and its delays match `minute-47`.
- A list (`17,47`) behaved the same as two separate `cron:` entries.

Each workflow does get its own steady offset of a few minutes. The exact copy of `minute-17` started before the original in all 90 hours, by a median of 2.3 minutes. So differences of a few minutes between workflows come from the workflow itself, not from how its cron is written.

### Intervals made from separate hourly workflows

These numbers combine the real runs of the hourly `minute-NN` workflows. The deviation covers the middle 80% of gaps between one run starting and the next.

| Interval | Minutes | Deviation | Longest gap |
|---|---|---|---|
| 10 min | 7,17,27,37,47,57 | −34% to +38% | 38 min |
| 10 min, adjusted for delay | 12,26,36,46,56,59 | −20% to +13% | 26 min |
| 15 min | 0,15,30,45 | −48% to +68% | 45 min |
| 15 min | 13,28,43,58 | −26% to +21% | 37 min |
| 15 min, adjusted for delay | 0,23,37,55 | −15% to +12% | 35 min |
| 20 min | 16,36,56 | −13% to +11% | 43 min |
| 30 min | 0,30 | −37% to +42% | 60 min |
| 30 min | 28,58 | −3% to +6% | 46 min |
| 60 min | 0 | −9% to +10% | 82 min |
| 60 min | 55 | −1% to +1% | 66 min |

- The "adjusted for delay" schedules choose minutes that land evenly spaced once each minute's typical delay is added. They use :59 and :00 on purpose, because those runs usually start around :10.
- I chose the adjusted minutes from this same data, so their results are optimistic. A new workflow may also get a different steady offset.
- The longest gaps almost all come from the backlog at midnight UTC.

## Findings: Dependabot

### Scheduled runs

| Schedule (UTC) | Delays in this repo |
|---|---|
| 00:00 | 24.4 min |
| 00:17 | 12.3 min |
| 00:55 | 1.6 min |
| 09:00, and 04:00 New York time | 11.4 and 35.6 min |
| 09:17 | `daily`: 4.7 and 23.6 min. Cron: 4.7, 4.7, 4.7 and 23.6 min |
| 09:55 | `daily`: 1.7 and 5.2 min. Cron: 1.7, 1.7, 1.7 and 5.2 min |
| 15:30 | 5.0 and 7.9 min |

- The delays follow the same pattern as Actions. The top of the hour is worst, and :55 is best.
- Dependabot can repeat the same delay to the second. The 09:17 cron schedule started at 09:21:43 on 27, 28 and 29 November.
- `interval: daily` and an equivalent `cron` started at the same second. A UTC time and the same time written in New York time also matched.
- `interval: daily` runs only on weekdays, as the docs say. Cron schedules also run on weekends.
- A Dependabot `cron` schedule can't run more often than once a day. GitHub rejected the whole config file when it had hourly cron entries.
- With no time set, GitHub picks a time. In this repo, it ran at 00:24, at the same second as the 00:00 schedule. In other repos, a time picked this way stayed within a minute or two for months, though it sometimes moved by an hour or more.
- Pushing a change to `dependabot.yml` starts every entry within about 10 seconds.

### Security alerts

| Step | Median | 90% within |
|---|---|---|
| Advisory published to alert in the repo | 3.4 hours | about 7 days |
| Alert to Dependabot pull request | 1.6 minutes | 96 minutes |

- Critical alerts came fastest (median 1.2 hours) and low-severity alerts slowest (6.9 hours).
- Ruby gems were much faster than npm, with medians of 1.6 hours against 23.3 hours.
- The same advisory reached different repos a median of 75 minutes apart.
- No setting or trigger is documented for making the alert arrive sooner.
- These numbers come from matching each alert to a pull request with the package name in its title, so a few matches may be wrong.

## Recommendations

| Goal | Schedule |
|---|---|
| Once a day | `55 H * * *`, at any hour |
| Once a day, within a window | `55 H * * *`, with H any hour inside the window |
| Once an hour | `55 * * * *` |
| Every 15 to 30 minutes | separate hourly workflows at minutes from the table above, such as `28` and `58` for every 30 minutes |
| Every minute | not possible with `schedule` |

## Running the analysis

```sh
python3 script/analyze.py --refresh     # Actions workflows; writes data/runs.csv
python3 script/analyze_dependabot.py    # Dependabot schedules in this repo
python3 script/chart.py                 # redraws docs/*.svg from data/runs.csv
```

`analyze.py` downloads runs for each workflow one day at a time, because GitHub's API returns at most 1,000 results per query. It then reports skipped runs and delays by workflow, by hour and by minute.

The analysis has a few limits:
- Delays for workflows that run more often than every 30 minutes are left out. A late run on a short interval gets matched to the wrong scheduled time.
- GitHub disables scheduled workflows in public repos after 60 days with no repository activity.

## License

MIT
