# Problem Statement & KPI Definitions — Airline Delay and Cancellation Analysis

## Problem statement
Flight delays and cancellations cost passengers time and airlines money. Operations managers need to know **which airlines, airports,
routes, months and hours perform worst, how much of the problem is cancellations vs delays, and what causes the delay minutes** — and
they need numbers they can trust. This project builds a reproducible pipeline: **Python** cleans the US flight data, **Oracle SQL** stores it
in a star schema and computes every KPI, and **Power BI** presents the results with slicers and drill-down, with every figure reconciled across the three tools.

**Stakeholders:** airline operations analyst, airport operations manager, passenger-experience team.
**Business questions:** (1) Who are the best/worst airlines on delay and cancellations? (2) Which airports and the top 5 routes are worst? (3) How do delays vary by month, weekday and hour? (4) What drives delay minutes? (5) Do overnight flights behave differently?

## Scope & grain
- **Grain of the fact table:** one scheduled flight (flight number on a date).
- **Population for delay KPIs:** *completed* flights (not cancelled, not diverted). Cancelled/diverted flights have no arrival, so they are counted in volume and cancellation KPIs only.

## KPI dictionary
| KPI | Definition | Population |
|---|---|---|
| Total flights | Count of scheduled flights | All |
| Cancellation rate | cancelled ÷ total flights | All |
| Diversion rate | diverted ÷ total flights | All |
| Avg arrival delay (min) | mean of `arrival_delay`; **early arrivals count as negative** (DOT convention) | Completed |
| Avg departure delay (min) | mean of `departure_delay` | Completed |
| Delay rate | share of completed flights with arrival delay **≥ 15 min** (DOT "delayed") | Completed |
| On-time % | 1 − delay rate | Completed |
| Avg delay of delayed flights | mean arrival delay where ≥ 15 min | Delayed |
| Delay-cause share | cause minutes ÷ total cause minutes (air system, security, airline, late aircraft, weather) | Delayed ≥ 15 min |
| Worst-route rank | `DENSE_RANK` by avg arrival delay, **only routes with ≥ 200 completed flights** (avoids tiny-sample noise) | Completed |

## Business rules (all documented and enforced in code)
1. Delay computed from clock times uses modular arithmetic so a flight scheduled 23:50 departing 00:10 is +20 min, not −1,420.
2. Time value `2400` is normalised to `0000`.
3. Arrival delay outside [−120, +1,500] min is treated as a recording error and quarantined.
4. If reported delay and clock-derived delay differ by more than 5 min, the row is quarantined (cannot tell which is wrong).
5. Rejected rows are never silently dropped — they are written to `data/clean/rejected_rows.csv` with a reason code.

## Data source
Target: Kaggle **"2015 Flight Delays and Cancellations"** (US DOT On-Time Performance; `flights.csv`, `airlines.csv`, `airports.csv`).
Sample supplied here: synthetic data with identical columns (see README → *Data note*).
