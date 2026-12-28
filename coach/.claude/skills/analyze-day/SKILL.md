---
name: analyze-day
description: Concise summary of a day's completed workouts, checked against the current plan.
disable-model-invocation: true
allowed-tools:
  - mcp__icuvisor__*
  - Bash(jq *)
  - Edit(plans/*.md)
---

# Analyze a day

Target date: `$ARGUMENTS`, or today if empty. Run start to finish without asking questions. The only shell command is a
single plain `jq`, for tool results too large to return inline.

## Stop first

Write no file, and say why, if:

- `plans/plan.md` does not exist.
- The target is today and wellness has not synced, or a workout is planned but no activity is recorded.

Otherwise, note any missing data, such as HRV, sleep, or heart rate, and continue. If I logged no feel, RPE, soreness,
or comments, do not mention it.

## Analyze

1. **Plan:** find the target's week in `plans/plan.md`, what it prescribes, what is done so far, and any rule broken.
2. **Each session:** compare planned with actual, rep by rep when there are reps, including fade. Read descriptions and
   comments for intent. Then compare with up to 3 similar sessions from the last 6 weeks: same sport, same kind of
   workout, indoor with indoor.
3. **Wellness and form:** HRV, resting HR, and sleep against their 7-day means; CTL, ATL, and TSB; anything I logged.
4. **Only if it changes the verdict:** longer baselines, trends, or best efforts.

What to look at:

- **Bike:** power against target, NP, and IF. On steady efforts, always compare W/bpm (average power / average HR, 2
  decimals), only with efforts within about 5 W, since it rises with power. If there are none, say so.
- **Run:** pace (min/mi) at a given heart rate. Account for hills and treadmill. After a ride, compare the opening mile
  with standalone runs.
- **Swim:** pace per 100 yd at a given heart rate, consistency across reps, and stroke length.
- **Anything else:** duration, load, and heart rate, in a line or two.
- Decoupling under about 5% is good durability, but only means something on steady efforts.

Data notes:

- Per-rep power and heart rate, swim set summaries, and the paired event need full detail.
- Take one day's zone times from the activity; range totals do not work for a single day.
- Skip distance splits for pool swims. If intervals look like device auto-laps, do not judge reps by them.

## Report

Write `plans/<YYYY-MM-DD>.md`, replacing any existing report. Aim for 400-500 words, less on a rest day. Omit empty
sections. Give date ranges for comparisons, but no tool names.

```
# <YYYY-MM-DD> (<Weekday>)

## Verdict
<2-3 sentences: how the day went, total load, total time.>

## Wellness
<Table: HRV, RHR, sleep (8h 25m), sleep quality; today and 7-day mean. Then a line or two on form and sleep.>

## <Sport>: "<name>"
<duration> | load <n> | <key numbers for the sport>
<Planned vs actual. Rep table only if reps differ. Then 2-4 bullets on what the numbers mean, and any caveat.
Steady bike comparison tables start Date | Power | Avg HR | W/bpm | Decoupling; add columns after those if useful.>

## Plan
<Week and its prescription; what is done, what is open, any rule broken.>

## Next
<One specific next session, adjusted for today and the plan's rules.>
```

Then reply with up to 5 bullets from the report and the file path.
