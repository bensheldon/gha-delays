# gha-delays

This repo measures how late GitHub Actions workflows start when they run on a schedule with `on: schedule`. It also measures delays for Dependabot, both for its scheduled runs and for its security alerts. The goal is to find out which schedules start closest to the time they're set for.

## Summary

- Schedule at **:55** past the hour. Runs at :55 usually started 2 minutes late. 90% of them started within 4 minutes. The longest delay was 28 minutes.
- **:41** has the lowest median delay, at 1.9 minutes. But more of its runs were very late. 10% of them started more than 10 minutes late, so :55 is the safer choice.
- Avoid **:59 through :13**. Runs at those minutes usually started 8 to 13 minutes late. Some started more than 40 minutes late.
- The **00:00, 06:00 and 12:00 UTC** hours had longer delays than the other hours.
- Don't use a single workflow that runs **more often than every 15 minutes**. GitHub skipped about half the runs of workflows scheduled every 5 minutes. It skipped 92% of the runs of workflows scheduled every minute. No workflow ran more often than about once every 10 minutes.
- For a shorter interval, use **separate hourly workflows**. Hourly workflows have never skipped a run.
- How you **write** the cron expression makes no difference. Ranges, lists, named days and `timezone:` all gave the same delays. Only the minute of the hour in UTC matters.
- **Dependabot** schedules had similar delays to Actions schedules at the same minutes. GitHub probably runs both from the same queue.

## What I looked at

| Data | When | Size |
|---|---|---|
| 83 scheduled workflows in this repo that do nothing | 24 Nov to 11 Dec 2026, about 17 days | about 44,000 runs, 24,000 of them from the hourly workflows |
| 11 Dependabot schedules in this repo | 27 Nov to 11 Dec 2026 | 10 to 15 runs per schedule |
| Scheduled Dependabot runs in `bensheldon/dayoftheshirt`, `bensheldon/good_job` and `frontdoor-benefits/snapper` | February to November 2026 | about 25 runs |
| Security alerts and pull requests from Dependabot in 8 repos | all alerts up to 27 Nov 2026 | 1,104 alerts, 1,683 pull requests |

I added 3 control workflows on 27 Nov, so they have about 14.5 days of data.

### How the workflows are set up

`script/generate.py` writes the workflows in `.github/workflows/`. Each one only prints its schedule.

- **`minute-00` to `minute-59`** each run hourly at one minute of the hour. Together, they cover every minute of every hour.
- **`fmt-*`** workflows write schedules in different ways. Most of them run at :17, so I can compare them with `minute-17`. They use:
  - steps (`*/5`, `0-59/5`, `7/15`)
  - lists, and several `cron:` entries in one workflow
  - ranges for hours, days and months
  - named days and months (`SUN-SAT`, `JAN-DEC`)
  - `timezone:` with New York, Kolkata (+5:30) and Kathmandu (+5:45)
- **Control workflows** test why some workflows are always a few minutes faster or slower than others:
  - `fmt-copy-minute-17` is an exact copy of `minute-17`.
  - `fmt-hour-list-all` writes out every hour (`17 0,1,...,23 * * *`).
  - `fmt-minute-list-all` writes out every minute (`0,1,...,59 * * * *`).

`.github/dependabot.yml` sets up 11 Dependabot schedules. Each schedule checks a dummy action in its own folder under `dependabot/`. The config tells Dependabot to ignore every update, so it never opens a pull request.

### How delay is measured

Delay is the time between the scheduled minute and the run's `created_at`, which is when GitHub creates the run.

After GitHub creates a run, the job still has to wait for a runner. The delay figures don't include that wait. In this repo, it was about 2 seconds.

## Findings: GitHub Actions

### Minute of the hour

Delays depend mostly on the minute of the hour. Each minute has about 405 runs.

![Bar chart of median delay for each scheduled minute of the hour. Delays are highest at :00 to :05, at about 13 minutes. They fall through the hour to about 2 minutes around :41 to :55. They jump back to 11.5 minutes at :59.](docs/delay-by-minute.svg)

A median doesn't show how much each minute's delays vary. This chart shows the spread. Each box covers the middle half of runs. Each whisker covers the 10th to 90th percentile.

![Box-and-whisker chart of delay for each scheduled minute. Boxes and whiskers are tall and high from :00 to :13. They shrink through the hour. They are short and low from :44 to :57. The longest delays fall along a diagonal from about 50 minutes at :00 to 27 minutes at :57. They all come from the same backlogs at midnight UTC.](docs/delay-spread-by-minute.svg)

| Minute | Median | 90% within | Longest |
|---|---|---|---|
| :00 | 13.1 min | 19.8 min | 42.1 min |
| :41 | 1.9 min | 9.8 min | 40.0 min |
| **:55** | **2.1 min** | **4.0 min** | **28.4 min** |
| :56 | 3.8 min | 4.5 min | 28.0 min |
| :57 | 3.7 min | 4.5 min | 27.4 min |
| :59 | 11.5 min | 17.2 min | 33.8 min |

- :55 has a low median, and few of its runs were very late. Its longest delay was at 00:55 UTC on 4 December.
- :41 has the lowest median, but more of its runs were very late. 10% of them were more than 10 minutes late.
- :56 and :57 are the most consistent. 80% of their runs started between 3.4 and 4.5 minutes late.
- Every minute's longest delay came from a backlog at midnight UTC.

A large batch of runs seems to join GitHub's queue at the top of every hour. GitHub takes up to 30 minutes to work through it. A run due later in the hour waits behind whatever is left. Runs at :59 wait behind the next hour's batch.

### Hour of the day

![Bar chart of median delay for each scheduled UTC hour. 00:00 is highest at about 23 minutes. 06:00 is about 14 minutes and 12:00 is about 9. Every other hour is about 4 to 7 minutes.](docs/delay-by-hour.svg)

This heatmap shows the median delay for every minute of every hour. Hover over a cell to see its numbers.

![Heatmap of median delay by UTC hour and minute. Green means a short delay and red means a long one. The 00:00, 06:00 and 12:00 rows are red until about :30. Most hours are green from :41 to :57. Minute :59 is red in every hour.](docs/delay-heatmap.svg)

- The 00:00 UTC hour is the worst. Its median delay is 23 minutes. The longest delay so far was 55 minutes, for runs due around 00:17 to 00:22 UTC on 4 December.
- The 06:00 and 12:00 UTC hours have medians of 14 and 9 minutes.
- The quietest hours are 19:00 to 23:00 UTC. Their medians are 4 to 4.5 minutes.
- Weekends were faster than weekdays. The median was 4.2 minutes at weekends and 6.6 minutes on weekdays.

### Skipped runs

| Interval | Runs skipped |
|---|---|
| Every minute (`* * * * *` or `0,1,...,59`) | 92% |
| Every 5 minutes (`*/5`, `0-59/5` or a list) | 55 to 60% |
| Every 15 minutes | 5% |
| Every 30 minutes or less often | 0% |

GitHub's docs say that the shortest interval is every 5 minutes. In practice, workflows scheduled every minute or every 5 minutes both ran about once every 9 to 10 minutes. GitHub seems to check each workflow about every 10 minutes and start at most one run each time.

### How the schedule is written

The way a schedule is written made no difference.

- Named days, ranges, `*/1` and `timezone: UTC` all had about the same delay as the plain form.
- `timezone:` works. A schedule for :17 in Kolkata time runs at :47 UTC. Its delays match `minute-47`.
- A list (`17,47`) behaved the same as two separate `cron:` entries.

Each workflow does start a few minutes earlier or later than others, and the difference stays the same over time. The exact copy of `minute-17` started before the original in all 347 hours. The median difference was 2.4 minutes. So small differences between workflows come from the workflow itself. They don't come from how its cron expression is written.

### Intervals made from separate hourly workflows

These numbers combine the real runs of the hourly `minute-NN` workflows. I measured the gap between one run starting and the next. The deviation column covers the middle 80% of those gaps.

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

- The "adjusted for delay" schedules use minutes that end up evenly spaced once you add each minute's typical delay. They use :59 and :00 on purpose. Runs at those minutes usually start around :10.
- I chose the adjusted minutes using the first 3.5 days of data. They still did better than evenly spaced minutes over 17 days. A new workflow may start a few minutes earlier or later than ours did.
- Almost all of the longest gaps come from the backlog at midnight UTC.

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

- On 3 December, the three midnight schedules started 2.8 to 3.5 hours late. The schedule with no time set ran at 03:35 that day instead of around 00:20. GitHub had an incident that affected Actions the day before. These are the only delays over an hour in all the data.
- Apart from that day, :55 schedules usually started 0.9 minutes late. They did so every day from 4 December.
- About once a week, the 09:00 to 09:55 schedules were all 23 to 38 minutes late on the same morning.
- The delays follow the same pattern as Actions. The top of the hour is worst. :55 is best.
- Dependabot can repeat the same delay to the second. The 09:17 cron schedule started at 09:21:43 on 27, 28 and 29 November.
- `interval: daily` and the same time written as `cron` started at the same second. A UTC time and the same time in New York time also started at the same second.
- `interval: daily` runs only on weekdays, as the docs say. Cron schedules also run on weekends.
- A Dependabot `cron` schedule can't run more often than once a day. GitHub rejected the whole config file when it had hourly cron entries.
- With no time set, GitHub picks a time. In this repo, it first ran around 00:20 to 00:24 UTC. It has run at about 00:08 every day since 8 December. In other repos, a time picked this way stayed within a minute or two for months. Sometimes it moved by an hour or more.
- Pushing a change to `dependabot.yml` starts every entry within about 10 seconds.

### Security alerts

| Step | Median | 90% within |
|---|---|---|
| From GitHub publishing an advisory to the alert in the repo | 3.4 hours | about 7 days |
| From the alert to Dependabot opening a pull request | 1.6 minutes | 96 minutes |

- Critical alerts came fastest, with a median of 1.2 hours. Low-severity alerts came slowest, with a median of 6.9 hours.
- Alerts for Ruby gems came much faster than alerts for npm packages. Their medians were 1.6 hours and 23.3 hours.
- The same advisory reached different repos a median of 75 minutes apart.
- GitHub doesn't document any way to make alerts arrive sooner.
- I matched each alert to a pull request by looking for the package name in the pull request's title. A few matches may be wrong.

## Recommendations

| Goal | Schedule |
|---|---|
| Once a day | `55 H * * *`, at any hour |
| Once a day, within a window | `55 H * * *`, with H any hour inside the window |
| Once an hour | `55 * * * *` |
| Every 15 to 30 minutes | separate hourly workflows at minutes from the table above. For every 15 minutes, use :00, :23, :37 and :55. |
| Every minute | not possible with `schedule` |

## Running the analysis

```sh
python3 script/analyze.py --refresh     # Actions workflows; writes data/runs.csv
python3 script/analyze_dependabot.py    # Dependabot schedules in this repo
python3 script/chart.py                 # redraws docs/*.svg from data/runs.csv
```

`analyze.py` downloads runs for each workflow one day at a time. It does this because GitHub's API returns at most 1,000 results per query. It then reports skipped runs and delays by workflow, by hour and by minute.

The analysis has a few limits:
- The delay figures leave out workflows that run more often than every 30 minutes. On a short interval, the script can match a late run to the wrong scheduled time.
- GitHub disables scheduled workflows in public repos after 60 days with no repository activity.

## License

MIT
