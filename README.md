# gha-delays

This repo measures how late GitHub Actions scheduled (`on: schedule`) workflows start. It also looks at scheduled Dependabot runs and Dependabot security alerts. The goal is a set of rules for picking schedules that start as close as possible to their intended time.

The repo is public, so its Actions minutes are free.

## Summary

- Schedule at **:55** past the hour. Runs at :55 usually started 2 minutes late. 90% started within 4 minutes, and the worst was 28 minutes.
- Avoid **:59 through :13**. Those runs usually started 8 to 13 minutes late, and sometimes more than 40.
- The **00:00, 06:00 and 12:00 UTC** hours had longer delays than the other hours.
- Don't use a single workflow that runs **more often than every 15 minutes**. GitHub skipped about half the runs of every-5-minute schedules, and 92% of every-minute schedules. In practice, no schedule ran more often than about once every 10 minutes.
- For a shorter interval, use **separate hourly workflows**. Hourly workflows have never skipped a run.
- How you **write** the cron makes no difference. Ranges, lists, named days and `timezone:` all behave the same. Only the UTC minute that the schedule lands on matters.
- **Dependabot** schedules seem to wait in the same queue as Actions schedules, with similar delays at the same minutes.

## What we looked at

| Data | When | Size |
|---|---|---|
| 83 no-op scheduled workflows in this repo | 24 Nov to 11 Dec 2026 (about 17 days) | about 44,000 runs, 24,000 of them from the hourly workflows |
| 11 Dependabot schedules in this repo | 27 Nov to 11 Dec 2026 | 10 to 15 runs per schedule |
| Scheduled Dependabot runs in `bensheldon/dayoftheshirt`, `bensheldon/good_job` and `frontdoor-benefits/snapper` | February to November 2026 | about 25 runs |
| Dependabot security alerts and pull requests across 8 repos | alert history as of 27 Nov 2026 | 1,104 alerts, 1,683 pull requests |

The 3 extra workflows that test where delays come from started on 27 Nov, so they have about 14.5 days of data.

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

Delays depend mostly on the minute of the hour. Each minute has about 405 runs.

![Bar chart of median delay for each scheduled minute of the hour. Delays are highest at :00 to :05 at about 13 minutes, fall through the hour to about 2 minutes around :41 to :55, then jump back to 11.5 minutes at :59.](docs/delay-by-minute.svg)

The median hides how spread out each minute's delays are. In this chart, each box covers the middle half of runs and each whisker covers the 10th to 90th percentile:

![Box-and-whisker chart of delay for each scheduled minute. Boxes and whiskers are tall and high from :00 to :13, shrink through the hour, and are short and low from :44 to :57. The longest delays fall along a diagonal from about 50 minutes at :00 to 27 minutes at :57, because they all come from the same midnight backlogs.](docs/delay-spread-by-minute.svg)

| Minute | Median | 90% within | Longest |
|---|---|---|---|
| :00 | 13.1 min | 19.8 min | 42.1 min |
| :41 | 1.9 min | 9.8 min | 40.0 min |
| **:55** | **2.1 min** | **4.0 min** | **28.4 min** |
| :56 | 3.8 min | 4.5 min | 28.0 min |
| :57 | 3.7 min | 4.5 min | 27.4 min |
| :59 | 11.5 min | 17.2 min | 33.8 min |

- :55 has the best mix of a low median and a short tail. Its longest delay was at 00:55 UTC on 4 December.
- :41 has the lowest median but a long tail. 10% of its runs were more than 10 minutes late.
- :56 and :57 are the most consistent. 80% of their runs started within about a minute of each other, between 3.4 and 4.5 minutes late.
- Every minute's longest delay came from a backlog at midnight UTC.

A large batch of runs seems to join the queue at the top of every hour, and it takes up to 30 minutes to clear. A run due later in the hour joins behind what's left of that batch. Runs at :59 get caught in the next hour's batch.

### Hour of the day

![Bar chart of median delay for each scheduled UTC hour. 00:00 stands out at about 23 minutes, 06:00 at about 14 and 12:00 at about 9. Every other hour is about 4 to 7 minutes.](docs/delay-by-hour.svg)

This heatmap shows the median delay for every minute of every hour. Hover over a cell for its numbers.

![Heatmap of median delay by UTC hour and minute, green for short delays and red for long ones. The 00:00, 06:00 and 12:00 rows are red until about :30. Most hours are green from :41 to :57, and :59 is red in every hour.](docs/delay-heatmap.svg)

- The 00:00 UTC hour is the worst, with a median of 23 minutes. The longest delay so far was 55 minutes, for runs due around 00:17 to 00:22 UTC on 4 December.
- The 06:00 and 12:00 UTC hours have medians of 14 and 9 minutes.
- The quietest hours are 19:00 to 23:00 UTC, with medians of 4 to 4.5 minutes.
- Weekends were faster than weekdays, with a median of 4.2 minutes against 6.6.

### Skipped runs

| Interval | Runs skipped |
|---|---|
| Every minute (`* * * * *` or `0,1,...,59`) | 92% |
| Every 5 minutes (`*/5`, `0-59/5` or a list) | 55 to 60% |
| Every 15 minutes | 5% |
| Every 30 minutes or less often | 0% |

GitHub's docs say that the shortest interval is every 5 minutes. In practice, every-minute and every-5-minute schedules both ran about once every 9 to 10 minutes. The scheduler seems to check each workflow about every 10 minutes and start at most one run each time.

### How the schedule is written

The way a schedule is written made no difference.

- Named days, ranges, `*/1` and `timezone: UTC` all had about the same delay as the plain form.
- `timezone:` works. A Kolkata schedule at local :17 runs at :47 UTC, and its delays match `minute-47`.
- A list (`17,47`) behaved the same as two separate `cron:` entries.

Each workflow does get its own steady offset of a few minutes. The exact copy of `minute-17` started before the original in all 347 hours, by a median of 2.4 minutes. So differences of a few minutes between workflows come from the workflow itself, not from how its cron is written.

### Intervals made from separate hourly workflows

These numbers combine the real runs of the hourly `minute-NN` workflows. The deviation covers the middle 80% of gaps between one run starting and the next.

| Interval | Minutes | Deviation | Longest gap |
|---|---|---|---|
| 10 min | 7,17,27,37,47,57 | −37% to +50% | 56 min |
| 10 min, adjusted for delay | 12,26,36,46,56,59 | −23% to +18% | 33 min |
| 15 min | 0,15,30,45 | −45% to +69% | 55 min |
| 15 min | 13,28,43,58 | −28% to +31% | 57 min |
| 15 min, adjusted for delay | 0,23,37,55 | −20% to +18% | 45 min |
| 20 min | 16,36,56 | −19% to +17% | 63 min |
| 30 min | 0,30 | −36% to +41% | 70 min |
| 30 min | 28,58 | −17% to +13% | 71 min |
| 60 min | 0 | −9% to +11% | 91 min |
| 60 min | 55 | −1% to +1% | 86 min |

- The "adjusted for delay" schedules choose minutes that land evenly spaced once each minute's typical delay is added. They use :59 and :00 on purpose, because those runs usually start around :10.
- I chose the adjusted minutes from the first 3.5 days of data. They still beat the evenly spaced schedules over 17 days. A new workflow may also get a different steady offset.
- The longest gaps almost all come from the backlog at midnight UTC.

## Findings: Dependabot

### Scheduled runs

| Schedule (UTC) | Runs | Median | Longest |
|---|---|---|---|
| 00:00 | 10 | 14.5 min | 208 min |
| 00:17 | 10 | 4.2 min | 194 min |
| 00:55 | 10 | 0.9 min | 168 min |
| 09:00, and 04:00 New York time | 11 | 11.3 min | 37.9 min |
| 09:17 as `daily` | 11 | 4.7 min | 30.6 min |
| 09:17 as cron | 15 | 4.7 min | 30.6 min |
| 09:55 as `daily` | 11 | 1.7 min | 30.6 min |
| 09:55 as cron | 15 | 1.7 min | 30.6 min |
| 15:30 | 11 | 5.0 min | 38.1 min |

- On 3 December, the three midnight schedules started 2.8 to 3.5 hours late. The schedule with no time set ran at 03:35 that day instead of around 00:20. That was the day after a GitHub incident that affected Actions, and it's the only delay over an hour in all the data.
- Apart from that day, :55 schedules usually started 0.9 minutes late. They did so every day from 4 December.
- About once a week, the 09:00 to 09:55 schedules were all 23 to 38 minutes late on the same morning.
- The delays follow the same pattern as Actions. The top of the hour is worst, and :55 is best.
- Dependabot can repeat the same delay to the second. The 09:17 cron schedule started at 09:21:43 on 27, 28 and 29 November.
- `interval: daily` and an equivalent `cron` started at the same second. A UTC time and the same time written in New York time also matched.
- `interval: daily` runs only on weekdays, as the docs say. Cron schedules also run on weekends.
- A Dependabot `cron` schedule can't run more often than once a day. GitHub rejected the whole config file when it had hourly cron entries.
- With no time set, GitHub picks a time. In this repo, it first ran around 00:20 to 00:24 UTC and has run at about 00:08 every day since 8 December. In other repos, a time picked this way stayed within a minute or two for months, though it sometimes moved by an hour or more.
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
| Every 15 to 30 minutes | separate hourly workflows at minutes from the table above, such as `0,23,37,55` for every 15 minutes |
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
