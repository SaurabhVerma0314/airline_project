"""
01_clean_flights.py
-------------------
Cleans raw US flight-delay data, quarantines bad rows with a reason code,
builds a star schema (CSV) ready for Oracle SQL*Loader / Power BI and writes a
machine-readable + human-readable data-quality report.

Run:  python python/01_clean_flights.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, CLEAN, REPORTS = ROOT / "data" / "raw", ROOT / "data" / "clean", ROOT / "reports"
CLEAN.mkdir(parents=True, exist_ok=True); REPORTS.mkdir(parents=True, exist_ok=True)

# ------------------------------------------------------------------ business rules
MAX_DELAY_MIN = 1500      # > 25 h late is treated as a recording error
MIN_DELAY_MIN = -120      # > 2 h early is treated as a recording error
CLOCK_TOLERANCE_MIN = 5   # allowed gap between reported delay and delay derived from clock times
DELAY_THRESHOLD = 15      # DOT convention: >= 15 min late = "delayed"
CAUSES = ["AIR_SYSTEM_DELAY", "SECURITY_DELAY", "AIRLINE_DELAY", "LATE_AIRCRAFT_DELAY", "WEATHER_DELAY"]
REASON_DESC = {"A": "Airline/Carrier", "B": "Weather", "C": "National Air System", "D": "Security", "U": "Unknown"}


def hhmm_to_min(s: pd.Series) -> pd.Series:
    """HHMM (e.g. 1659) -> minutes after midnight. 2400 is normalised to 0."""
    s = pd.to_numeric(s, errors="coerce")
    return ((s // 100) * 60 + (s % 100)) % 1440


def clock_diff(actual_min: pd.Series, sched_min: pd.Series) -> pd.Series:
    """Signed minute difference actual - scheduled that is safe across midnight.
    A flight scheduled 23:50 and leaving 00:10 is +20, not -1420."""
    d = (actual_min - sched_min + 720) % 1440 - 720
    return d


log = {}
df = pd.read_csv(RAW / "flights.csv", low_memory=False)
log["raw_rows"] = len(df)
rejects = []


def quarantine(mask: pd.Series, reason: str):
    """Move rows matching mask to the reject list (once) and return the survivors."""
    global df
    n = int(mask.sum())
    log[f"reject_{reason}"] = n
    if n:
        r = df[mask].copy(); r["REJECT_REASON"] = reason; rejects.append(r)
    df = df[~mask]


# 1 ---- exact duplicates ------------------------------------------------------
quarantine(df.duplicated(keep="first"), "DUPLICATE_ROW")

# 2 ---- mandatory keys --------------------------------------------------------
quarantine(df.AIRLINE.isna() | df.ORIGIN_AIRPORT.isna() | df.DESTINATION_AIRPORT.isna(), "MISSING_KEY")
quarantine(df.ORIGIN_AIRPORT == df.DESTINATION_AIRPORT, "ORIGIN_EQUALS_DESTINATION")

# 3 ---- valid calendar date ---------------------------------------------------
df = df.copy()
df["FLIGHT_DATE"] = pd.to_datetime(dict(year=df.YEAR, month=df.MONTH, day=df.DAY), errors="coerce")
quarantine(df.FLIGHT_DATE.isna(), "INVALID_DATE")

# 4 ---- normalise HHMM times (2400 -> 0000) -----------------------------------
for c in ["SCHEDULED_DEPARTURE", "DEPARTURE_TIME", "SCHEDULED_ARRIVAL", "ARRIVAL_TIME"]:
    df[c + "_MIN"] = hhmm_to_min(df[c])
log["times_2400_normalised"] = int((df.ARRIVAL_TIME == 2400).sum() + (df.DEPARTURE_TIME == 2400).sum())

active = (df.CANCELLED == 0) & (df.DIVERTED == 0)   # flights that completed normally

# 5 ---- cancelled flights: no times expected, reason must exist ---------------
canc = df.CANCELLED == 1
log["cancelled_rows"] = int(canc.sum())
log["cancelled_with_times_cleared"] = int((canc & df[["DEPARTURE_TIME", "ARRIVAL_TIME"]].notna().any(axis=1)).sum())
df.loc[canc, ["DEPARTURE_TIME", "DEPARTURE_DELAY", "ARRIVAL_TIME", "ARRIVAL_DELAY"]] = np.nan
df.loc[canc & df.CANCELLATION_REASON.isna(), "CANCELLATION_REASON"] = "U"
df.loc[~canc, "CANCELLATION_REASON"] = np.nan

# 6 ---- derive delay from clock times (overnight-safe) -------------------------
df["ARR_DELAY_FROM_CLOCK"] = clock_diff(df.ARRIVAL_TIME_MIN, df.SCHEDULED_ARRIVAL_MIN)
df["DEP_DELAY_FROM_CLOCK"] = clock_diff(df.DEPARTURE_TIME_MIN, df.SCHEDULED_DEPARTURE_MIN)
active = (df.CANCELLED == 0) & (df.DIVERTED == 0)

# 6a missing ARRIVAL_DELAY on a completed flight -> recover from clock when possible
miss = active & df.ARRIVAL_DELAY.isna() & df.ARR_DELAY_FROM_CLOCK.notna()
log["arrival_delay_recovered_from_clock"] = int(miss.sum())
df.loc[miss, "ARRIVAL_DELAY"] = df.loc[miss, "ARR_DELAY_FROM_CLOCK"]
active = (df.CANCELLED == 0) & (df.DIVERTED == 0)
quarantine(active & df.ARRIVAL_DELAY.isna(), "MISSING_ARRIVAL_DELAY_UNRECOVERABLE")

# 6b impossible values
active = (df.CANCELLED == 0) & (df.DIVERTED == 0)
quarantine(active & ((df.ARRIVAL_DELAY > MAX_DELAY_MIN) | (df.ARRIVAL_DELAY < MIN_DELAY_MIN)), "DELAY_OUT_OF_RANGE")

# 6c reported delay disagrees with clock times
active = (df.CANCELLED == 0) & (df.DIVERTED == 0)
gap = (df.ARRIVAL_DELAY - df.ARR_DELAY_FROM_CLOCK).abs()
quarantine(active & (gap > CLOCK_TOLERANCE_MIN), "DELAY_CLOCK_CONFLICT")

# 7 ---- derived analytical columns ---------------------------------------------
active = (df.CANCELLED == 0) & (df.DIVERTED == 0)
df["IS_COMPLETED"] = active.astype(int)
df["IS_ARR_DELAYED_15"] = np.where(active, (df.ARRIVAL_DELAY >= DELAY_THRESHOLD).astype(int), np.nan)
df["IS_DEP_DELAYED_15"] = np.where(active & df.DEPARTURE_DELAY.notna(), (df.DEPARTURE_DELAY >= DELAY_THRESHOLD).astype(int), np.nan)
df["IS_OVERNIGHT"] = (df.SCHEDULED_ARRIVAL_MIN < df.SCHEDULED_DEPARTURE_MIN).astype(int)   # arrives after midnight
df["DEP_HOUR"] = (df.SCHEDULED_DEPARTURE_MIN // 60).astype(int)
df["ROUTE"] = df.ORIGIN_AIRPORT + "-" + df.DESTINATION_AIRPORT
df["DISTANCE_BAND"] = pd.cut(df.DISTANCE, [0, 500, 1000, 1500, 2500, 99999],
                             labels=["<500", "500-999", "1000-1499", "1500-2499", "2500+"], right=False).astype(str)
# cause columns only exist for delays >= 15; confirm they add up
late = active & (df.ARRIVAL_DELAY >= DELAY_THRESHOLD)
cause_sum = df.loc[late, CAUSES].sum(axis=1)
log["late_flights_cause_sum_mismatch"] = int((cause_sum != df.loc[late, "ARRIVAL_DELAY"]).sum())
df.loc[~late, CAUSES] = np.nan

df = df.sort_values(["FLIGHT_DATE", "SCHEDULED_DEPARTURE", "AIRLINE", "FLIGHT_NUMBER"]).reset_index(drop=True)
df.insert(0, "FLIGHT_ID", np.arange(1, len(df) + 1))
df["DATE_KEY"] = df.FLIGHT_DATE.dt.strftime("%Y%m%d").astype(int)
log["clean_rows"] = len(df)

# 8 ---- star schema -----------------------------------------------------------
airlines = pd.read_csv(RAW / "airlines.csv").rename(columns={"IATA_CODE": "AIRLINE_CODE", "AIRLINE": "AIRLINE_NAME"})
airports = pd.read_csv(RAW / "airports.csv").rename(columns={"IATA_CODE": "AIRPORT_CODE", "AIRPORT": "AIRPORT_NAME"})
unknown_air = set(df.AIRLINE) - set(airlines.AIRLINE_CODE)
unknown_ap = (set(df.ORIGIN_AIRPORT) | set(df.DESTINATION_AIRPORT)) - set(airports.AIRPORT_CODE)
log["orphan_airline_codes"] = sorted(unknown_air); log["orphan_airport_codes"] = sorted(unknown_ap)
assert not unknown_air and not unknown_ap, "orphan dimension keys - extend the dimension files"

dim_date = pd.DataFrame({"FLIGHT_DATE": pd.date_range(df.FLIGHT_DATE.min(), df.FLIGHT_DATE.max())})
dim_date["DATE_KEY"] = dim_date.FLIGHT_DATE.dt.strftime("%Y%m%d").astype(int)
dim_date["YEAR"] = dim_date.FLIGHT_DATE.dt.year
dim_date["QUARTER"] = dim_date.FLIGHT_DATE.dt.quarter
dim_date["MONTH_NUM"] = dim_date.FLIGHT_DATE.dt.month
dim_date["MONTH_NAME"] = dim_date.FLIGHT_DATE.dt.strftime("%b")
dim_date["DAY_OF_MONTH"] = dim_date.FLIGHT_DATE.dt.day
dim_date["DAY_OF_WEEK_NUM"] = dim_date.FLIGHT_DATE.dt.dayofweek + 1
dim_date["DAY_NAME"] = dim_date.FLIGHT_DATE.dt.strftime("%a")
dim_date["IS_WEEKEND"] = (dim_date.DAY_OF_WEEK_NUM >= 6).astype(int)
dim_cancel = pd.DataFrame({"REASON_CODE": list(REASON_DESC), "REASON_DESC": list(REASON_DESC.values())})

fact_cols = ["FLIGHT_ID", "DATE_KEY", "AIRLINE", "FLIGHT_NUMBER", "TAIL_NUMBER", "ORIGIN_AIRPORT", "DESTINATION_AIRPORT",
             "ROUTE", "SCHEDULED_DEPARTURE", "DEPARTURE_TIME", "DEPARTURE_DELAY", "SCHEDULED_TIME", "SCHEDULED_ARRIVAL",
             "ARRIVAL_TIME", "ARRIVAL_DELAY", "DISTANCE", "DISTANCE_BAND", "DEP_HOUR", "CANCELLED", "DIVERTED",
             "CANCELLATION_REASON", "IS_COMPLETED", "IS_ARR_DELAYED_15", "IS_DEP_DELAYED_15", "IS_OVERNIGHT"] + CAUSES
fact = df[fact_cols].rename(columns={"AIRLINE": "AIRLINE_CODE", "ORIGIN_AIRPORT": "ORIGIN_CODE",
                                     "DESTINATION_AIRPORT": "DEST_CODE", "CANCELLATION_REASON": "REASON_CODE"})
# integer-valued columns -> nullable ints so no "12.0" in the CSV
for c in ["DEPARTURE_TIME", "DEPARTURE_DELAY", "SCHEDULED_TIME", "ARRIVAL_TIME", "ARRIVAL_DELAY", "IS_ARR_DELAYED_15",
          "IS_DEP_DELAYED_15"] + CAUSES:
    fact[c] = fact[c].astype("Int64")

fact.to_csv(CLEAN / "fact_flight.csv", index=False)
airlines.to_csv(CLEAN / "dim_airline.csv", index=False)
airports.to_csv(CLEAN / "dim_airport.csv", index=False)
dim_date.assign(FLIGHT_DATE=dim_date.FLIGHT_DATE.dt.strftime("%Y-%m-%d")).to_csv(CLEAN / "dim_date.csv", index=False)
dim_cancel.to_csv(CLEAN / "dim_cancel_reason.csv", index=False)
rej = pd.concat(rejects) if rejects else pd.DataFrame()
rej.to_csv(CLEAN / "rejected_rows.csv", index=False)

# 9 ---- data-quality report ----------------------------------------------------
log["total_rejected"] = int(len(rej)); log["reject_pct"] = round(100 * len(rej) / log["raw_rows"], 3)
log["row_reconciliation_ok"] = bool(log["raw_rows"] == log["clean_rows"] + log["total_rejected"])
(CLEAN / "dq_log.json").write_text(json.dumps(log, indent=2, default=str))

rules = [
    ("DUPLICATE_ROW", "Exact duplicate of an earlier row", "Dropped (first copy kept)"),
    ("MISSING_KEY", "Airline / origin / destination code is blank", "Quarantined"),
    ("ORIGIN_EQUALS_DESTINATION", "Flight departs and arrives at the same airport", "Quarantined"),
    ("MISSING_ARRIVAL_DELAY_UNRECOVERABLE", "Completed flight with no arrival delay and no usable clock time", "Quarantined"),
    ("DELAY_OUT_OF_RANGE", f"Arrival delay > {MAX_DELAY_MIN} or < {MIN_DELAY_MIN} min", "Quarantined"),
    ("DELAY_CLOCK_CONFLICT", f"Reported delay differs from clock-derived delay by > {CLOCK_TOLERANCE_MIN} min", "Quarantined"),
]
L = ["# Data-Quality Report — Airline Delay & Cancellation Analysis", "",
     f"*Generated by `python/01_clean_flights.py`.*", "",
     "## 1. Row reconciliation", "", "| Stage | Rows |", "|---|---:|",
     f"| Raw rows read | {log['raw_rows']:,} |", f"| Rejected / quarantined | {log['total_rejected']:,} ({log['reject_pct']} %) |",
     f"| **Clean rows loaded** | **{log['clean_rows']:,}** |",
     f"| Raw = Clean + Rejected? | {'✅ Yes' if log['row_reconciliation_ok'] else '❌ NO'} |", "",
     "## 2. Rejection rules", "", "| Rule code | Definition | Action | Rows |", "|---|---|---|---:|"]
for code, d, a in rules:
    L.append(f"| `{code}` | {d} | {a} | {log.get('reject_' + code, 0):,} |")
L += ["", "## 3. Repairs (rows kept)", "", "| Repair | Rows |", "|---|---:|",
      f"| Time value `2400` normalised to `0000` | {log['times_2400_normalised']:,} |",
      f"| Missing arrival delay recovered from clock times | {log['arrival_delay_recovered_from_clock']:,} |",
      f"| Cancelled flights: leftover time/delay values cleared | {log['cancelled_with_times_cleared']:,} |", "",
      "## 4. Valid-but-unusual records (kept, handled explicitly)", "",
      "| Pattern | Handling | Rows |", "|---|---|---:|",
      f"| Cancelled flights (no departure/arrival times) | Kept in fact table; excluded from delay averages (`IS_COMPLETED = 0`) | {log['cancelled_rows']:,} |",
      f"| Negative delays (early departure/arrival) | Kept and averaged — they are real; a separate 'average positive delay' KPI is also provided | {int(((fact.ARRIVAL_DELAY < 0)).sum()):,} |",
      f"| Overnight flights (scheduled arrival after midnight) | Delay derived with midnight-safe modular arithmetic; flagged `IS_OVERNIGHT` | {int(fact.IS_OVERNIGHT.sum()):,} |",
      f"| Diverted flights | Kept; excluded from delay averages (no arrival) | {int((fact.DIVERTED == 1).sum()):,} |", "",
      "## 5. Integrity checks", "",
      f"- Orphan airline codes: **{len(unknown_air)}**; orphan airport codes: **{len(unknown_ap)}**",
      f"- Delayed flights whose 5 cause columns do not add up to the arrival delay: **{log['late_flights_cause_sum_mismatch']}**",
      f"- Duplicate `FLIGHT_ID`: **{int(fact.FLIGHT_ID.duplicated().sum())}**", ""]
(REPORTS / "data_quality_report.md").write_text("\n".join(L))
print(json.dumps(log, indent=2, default=str))
