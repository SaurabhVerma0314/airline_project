# ✈️ Airline Delay and Cancellation Analysis
**Python · Oracle SQL · Power BI** — II-Year Data Analyst Project #17 (Travel, transport and food)

Which airlines, airports, routes, months and hours have the worst delays and cancellations — and why? This project cleans US flight data
in Python, models it as a star schema in Oracle, computes every KPI in SQL, and presents it in Power BI, with all headline numbers
reconciled across the three tools.

![Dashboard preview](docs/images/00_dashboard_preview.png)

## ⚠️ Data note (read first)
The build environment had no internet access, so the **sample data is synthetic**: same columns and code lists as the Kaggle
*2015 Flight Delays and Cancellations* (US DOT) dataset, invented values, with data-quality problems deliberately injected. All figures
in `docs/insights_summary.md` are therefore **demonstration numbers, not real airline findings**.
**To use real data:** download `flights.csv`, `airlines.csv`, `airports.csv` from Kaggle (`usdot/flight-delays`) into `data/raw/`, run `run_all`. If the real
file contains airports/airlines not in `airports.csv`/`airlines.csv` (e.g. numeric airport IDs in some rows), the integrity assertion in step 1 will tell you which codes to fix.

## Project structure
```
data/raw/        flights.csv, airlines.csv, airports.csv   (input)
data/clean/      fact_flight + 4 dimensions, rejected_rows.csv, dq_log.json   (output → Oracle / Power BI)
python/          00 generate sample · 01 clean & model · 02 verify & test · 03 charts & insights
sql/             01 DDL · 02-06 SQL*Loader · 07 analysis queries · 08 views · 09 reconciliation
powerbi/         Power Query, DAX measures, theme, step-by-step build guide
docs/            problem statement & KPIs · star-schema diagram · insights · test cases · demo script
reports/         data_quality_report.md · reconciliation_report.md
```

## How to run
```bash
pip install -r requirements.txt
run_all.bat            # Windows   (or ./run_all.sh on Mac/Linux)
```
Then in Oracle (schema `AIRLINE_DW`): run `sql/01_ddl.sql` → the six `sqlldr` commands in `sql/02…06_*.ctl` (dimensions first, fact last) → `sql/08_views.sql` → `sql/09_reconciliation.sql`.
Finally follow `powerbi/03_dashboard_build_guide.md`.

## Architecture
`CSV → Python (clean, validate, quarantine) → star-schema CSVs → Oracle (DDL, load, KPI SQL, views) → Power BI (DAX, slicers, drill-down)`
Star schema: `docs/images/star_schema.png`

## Results at a glance (synthetic sample)
| | |
|---|---|
| Raw → clean → rejected | 250,750 → 249,151 → 1,599 (0.64 %) |
| Tests passed | 18 / 18 (`reports/reconciliation_report.md`) |
| 3-airline average-delay check (WN, DL, MQ) | raw-Python = pandas = SQL to 0.01 min |

## Acceptance criteria status
| Criterion (from brief) | Status |
|---|---|
| Avg delay & cancellation rate by airline, airport, month correct | ✅ verified pandas = SQL (SQLite stand-in) · ⏳ confirm in Oracle |
| Top-5 worst routes shown | ✅ query + chart · ⏳ Power BI visual (guide §2 page 3) |
| Verify average delay for 3 airlines | ✅ three-way reconciliation |
| Handles cancelled/no-time flights, negative delays, overnight flights | ✅ TC03–TC07 |
| Power BI `.pbix` with slicers & drill-down | ⏳ **you build it in Power BI Desktop** from the supplied guide/DAX/M (a .pbix can't be produced outside Desktop) |
| Oracle scripts executed | ⏳ written to Oracle 19c syntax; **not run here** — run on your instance |
| GitHub repo & demo video | ⏳ `git init`, push; follow `docs/demo_video_script.md` |

## Limitations & next steps
Time zones are ignored (delay = actual − scheduled in the same local clock, which is correct). Cause columns exist only for delays ≥ 15 min (DOT rule).
Ideas: add weather data, predict delay with a classifier, add a 2016+ year for trend comparison.

## Tech
Python 3.10+ (pandas, numpy, matplotlib) · Oracle 19c+ (SQL*Loader) · Power BI Desktop.
