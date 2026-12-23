# Late by Design

**The UK rates its biggest public projects red, amber or green every year. Does the rating warn anyone about delay?**

![Chart of how often the end date had slipped by 90 days or more a year later, by rating. Green 22%, Amber/Green 14%, Amber 24%, Amber/Red 28%, Red 32%, against 24% for all reports. The 95% intervals are wide and mostly overlap.](chart.png)

Barely. This lines up fourteen annual returns (2013 to 2026, 825 projects) and checks what happened to the end date by the following year.

## What it found

| Rating this year | Reports | End date slipped 90+ days by next year |
|---|---:|---:|
| Green | 68 | 22% (14 to 33) |
| Amber/Green | 154 | 14% (9 to 20) |
| Amber | 798 | 24% (21 to 27) |
| Amber/Red | 218 | 28% (23 to 35) |
| Red | 90 | 32% (23 to 42) |

- On reports from 2021 on, the rating alone scores **0.54** at picking out slips (0.50 is a coin toss; 95% interval 0.50 to 0.58).
- Four plain facts (time left, planned length, slipped last year, final year) score **0.63** (0.59 to 0.68). Better, still not good.
- Of 177 delays longer than a year, **66%** were rated Amber or better the year before.

## If you have to promise a date

Reference class: 232 projects tracked for three years or more, first published end date against the last.

| To be this sure | Add |
|---|---:|
| 50% | 1.2 years |
| 80% | 4.4 years |

## What I would do with this

- Report the slip history next to the colour. It is already in the returns.
- Quote dates as a range with a confidence, not a day.
- Treat Amber as "no information". It covers 60% of all ratings.

## How it works

`clean.py` reads 200 files: some sideways, five date styles, hand-typed ratings, legal exemptions where numbers should be. `analyse.py` trains on reports before 2021 and tests after. Intervals resample whole projects, because one project's years are not independent.

    pip install -r requirements.txt
    python fetch.py && python analyse.py
    python chart.py      # redraws the picture
    python -m pytest tests

## Limits

The rating covers delivery as a whole, not only dates. Projects are matched by name, so a renamed project looks new. An end date can move because the scope was officially changed. Data: UK Government Major Projects Portfolio, Open Government Licence v3.0.
