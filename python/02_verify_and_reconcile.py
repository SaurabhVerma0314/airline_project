"""
02_verify_and_reconcile.py
--------------------------
Proves the numbers three independent ways before they reach the dashboard:
  A. pure-Python re-implementation (csv module, no pandas) straight from the RAW file
  B. pandas on the CLEAN star schema
  C. SQL (SQLite stand-in for Oracle) on the CLEAN star schema, using the same GROUP BY logic as sql/07_analysis_queries.sql
Also runs the test-case suite (see docs/test_cases.md) and writes reports/reconciliation_report.md.

SQLite is only a local stand-in so the logic can be tested offline; the Oracle scripts in sql/ are the deliverable.
"""
import csv
import sqlite3
from collections import defaultdict
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, CLEAN, REPORTS = ROOT / "data" / "raw", ROOT / "data" / "clean", ROOT / "reports"
AIRLINES_TO_CHECK = ["WN", "DL", "MQ"]
TOL = 0.01  # minutes

# ---------------------------------------------------------------- A. pure python from raw
def hm(v):  # HHMM -> minutes, 2400 -> 0
    v = int(float(v)); return ((v // 100) * 60 + v % 100) % 1440

seen, tot, cnt = set(), defaultdict(float), defaultdict(int)
raw_n = canc_n = 0
with open(RAW / "flights.csv", newline="") as fh:
    rd = csv.DictReader(fh)
    for row in rd:
        raw_n += 1
        key = tuple(row.values())
        if key in seen:
            continue
        seen.add(key)
        if not row["AIRLINE"] or row["ORIGIN_AIRPORT"] == row["DESTINATION_AIRPORT"]:
            continue
        if row["CANCELLED"] == "1" or row["DIVERTED"] == "1":
            continue
        clock = ((hm(row["ARRIVAL_TIME"]) - hm(row["SCHEDULED_ARRIVAL"]) + 720) % 1440) - 720 if row["ARRIVAL_TIME"] else None
        rep = float(row["ARRIVAL_DELAY"]) if row["ARRIVAL_DELAY"] else clock   # recover missing from clock
        if rep is None or rep > 1500 or rep < -120 or (clock is not None and abs(rep - clock) > 5):
            continue
        tot[row["AIRLINE"]] += rep; cnt[row["AIRLINE"]] += 1
A = {a: (tot[a] / cnt[a], cnt[a]) for a in AIRLINES_TO_CHECK}

# ---------------------------------------------------------------- B. pandas on clean
fact = pd.read_csv(CLEAN / "fact_flight.csv")
comp = fact[fact.IS_COMPLETED == 1]
B = comp[comp.AIRLINE_CODE.isin(AIRLINES_TO_CHECK)].groupby("AIRLINE_CODE").ARRIVAL_DELAY.agg(["mean", "count"])
B = {a: (B.loc[a, "mean"], int(B.loc[a, "count"])) for a in AIRLINES_TO_CHECK}

# ---------------------------------------------------------------- C. SQL on clean (SQLite stand-in)
con = sqlite3.connect(":memory:")
for t in ["fact_flight", "dim_airline", "dim_airport", "dim_date", "dim_cancel_reason"]:
    pd.read_csv(CLEAN / f"{t}.csv").to_sql(t, con, index=False)
con.execute("CREATE INDEX ix1 ON fact_flight(AIRLINE_CODE)")
q = """SELECT AIRLINE_CODE, AVG(ARRIVAL_DELAY), COUNT(*) FROM fact_flight
       WHERE IS_COMPLETED=1 AND AIRLINE_CODE IN ('WN','DL','MQ') GROUP BY AIRLINE_CODE"""
C = {r[0]: (r[1], r[2]) for r in con.execute(q)}

rows, ok_all = [], True
for a in AIRLINES_TO_CHECK:
    ok = abs(A[a][0] - B[a][0]) < TOL and abs(B[a][0] - C[a][0]) < TOL and A[a][1] == B[a][1] == C[a][1]
    ok_all &= ok
    rows.append(f"| {a} | {A[a][0]:.3f} ({A[a][1]:,}) | {B[a][0]:.3f} ({B[a][1]:,}) | {C[a][0]:.3f} ({C[a][1]:,}) | {'✅' if ok else '❌'} |")

# ---------------------------------------------------------------- test-case suite
tests = []
def t(id_, desc, passed, detail=""):
    tests.append((id_, desc, bool(passed), detail))

dq = pd.read_json(CLEAN / "dq_log.json", typ="series")
rej = pd.read_csv(CLEAN / "rejected_rows.csv", low_memory=False)

t("TC01", "Raw rows = clean rows + rejected rows", dq["raw_rows"] == dq["clean_rows"] + dq["total_rejected"],
  f"{dq['raw_rows']:,} = {dq['clean_rows']:,} + {dq['total_rejected']:,}")
t("TC02", "No duplicate FLIGHT_ID in fact table", not fact.FLIGHT_ID.duplicated().any())
t("TC03", "Cancelled flights have no departure/arrival time or delay",
  fact.loc[fact.CANCELLED == 1, ["DEPARTURE_TIME", "ARRIVAL_TIME", "DEPARTURE_DELAY", "ARRIVAL_DELAY"]].isna().all().all(),
  f"{int((fact.CANCELLED == 1).sum()):,} cancelled flights checked")
t("TC04", "Cancelled flights excluded from delay averages (IS_COMPLETED = 0)",
  (fact.loc[fact.CANCELLED == 1, "IS_COMPLETED"] == 0).all())
t("TC05", "Every cancelled flight has a cancellation reason", fact.loc[fact.CANCELLED == 1, "REASON_CODE"].notna().all())
t("TC06", "Negative (early) delays retained, none below -120 min",
  (comp.ARRIVAL_DELAY < 0).sum() > 0 and comp.ARRIVAL_DELAY.min() >= -120,
  f"{int((comp.ARRIVAL_DELAY < 0).sum()):,} early arrivals; min = {int(comp.ARRIVAL_DELAY.min())}")
# overnight test: for overnight flights the clock-derived delay must equal reported delay (no ±1440 error)
on = comp[comp.IS_OVERNIGHT == 1].copy()
h = lambda s: ((s // 100) * 60 + s % 100) % 1440
on["clock"] = ((h(on.ARRIVAL_TIME) - h(on.SCHEDULED_ARRIVAL) + 720) % 1440) - 720
t("TC07", "Overnight flights: no ±1440 min midnight error", ((on.clock - on.ARRIVAL_DELAY).abs() <= 5).all() and (on.ARRIVAL_DELAY.abs() < 1000).all(),
  f"{len(on):,} overnight flights checked")
t("TC08", "No time value 2400 remains", not (fact[["ARRIVAL_TIME", "DEPARTURE_TIME"]] == 2400).any().any())
t("TC09", "Delayed-flight cause minutes add up to arrival delay",
  dq["late_flights_cause_sum_mismatch"] == 0)
t("TC10", "No orphan airline / airport keys", not dq["orphan_airline_codes"] and not dq["orphan_airport_codes"])
t("TC11", "Origin never equals destination", (fact.ORIGIN_CODE != fact.DEST_CODE).all())
t("TC12", "Average arrival delay for WN, DL, MQ: raw-python = pandas = SQL", ok_all)
# SQL-vs-pandas on cancellation rate by airline
s = {r[0]: r[1] for r in con.execute("SELECT AIRLINE_CODE, 100.0*SUM(CANCELLED)/COUNT(*) FROM fact_flight GROUP BY AIRLINE_CODE")}
p = (fact.groupby("AIRLINE_CODE").CANCELLED.mean() * 100).to_dict()
t("TC13", "Cancellation rate by airline: SQL = pandas (all 14 airlines)", all(abs(s[k] - p[k]) < 1e-6 for k in p), f"{len(p)} airlines")
sm = {r[0]: r[1] for r in con.execute("""SELECT d.MONTH_NUM, AVG(f.ARRIVAL_DELAY) FROM fact_flight f JOIN dim_date d USING(DATE_KEY)
                                         WHERE f.IS_COMPLETED=1 GROUP BY d.MONTH_NUM""")}
pm = comp.assign(m=comp.DATE_KEY // 100 % 100).groupby("m").ARRIVAL_DELAY.mean().to_dict()
t("TC14", "Average delay by month: SQL = pandas (12 months)", len(sm) == 12 and all(abs(sm[k] - pm[k]) < 1e-6 for k in pm))
# airport (origin) aggregation
sa = {r[0]: r[1] for r in con.execute("SELECT ORIGIN_CODE, AVG(DEPARTURE_DELAY) FROM fact_flight WHERE IS_COMPLETED=1 GROUP BY ORIGIN_CODE")}
pa = comp.groupby("ORIGIN_CODE").DEPARTURE_DELAY.mean().to_dict()
t("TC15", "Average departure delay by airport: SQL = pandas (30 airports)", all(abs(sa[k] - pa[k]) < 1e-6 for k in pa), f"{len(pa)} airports")
# worst routes
wr_sql = [r[0] for r in con.execute("""SELECT ROUTE FROM fact_flight WHERE IS_COMPLETED=1 GROUP BY ROUTE HAVING COUNT(*)>=200
                                       ORDER BY AVG(ARRIVAL_DELAY) DESC LIMIT 5""")]
g = comp.groupby("ROUTE").ARRIVAL_DELAY.agg(["mean", "count"]); g = g[g["count"] >= 200].sort_values("mean", ascending=False)
t("TC16", "Top-5 worst routes: SQL = pandas, 5 routes returned", wr_sql == list(g.index[:5]) and len(wr_sql) == 5, ", ".join(wr_sql))
# rejection reasons all documented
known = {"DUPLICATE_ROW", "MISSING_KEY", "ORIGIN_EQUALS_DESTINATION", "MISSING_ARRIVAL_DELAY_UNRECOVERABLE", "DELAY_OUT_OF_RANGE", "DELAY_CLOCK_CONFLICT", "INVALID_DATE"}
t("TC17", "Every rejected row carries a documented reason code", set(rej.REJECT_REASON.unique()) <= known and rej.REJECT_REASON.notna().all())
# date-format check on raw
raw = pd.read_csv(RAW / "flights.csv", usecols=["YEAR", "MONTH", "DAY"])
bad = pd.to_datetime(dict(year=raw.YEAR, month=raw.MONTH, day=raw.DAY), errors="coerce").isna().sum()
t("TC18", "All raw rows have a valid calendar date", bad == 0, f"{bad} invalid")

passed = sum(x[2] for x in tests)
L = ["# Reconciliation & Test Report", "", "*Generated by `python/02_verify_and_reconcile.py`.*", "",
     "## 1. Average arrival delay — three airlines, three independent calculations (minutes, completed flights in brackets)", "",
     "| Airline | A. Pure Python on RAW file | B. pandas on CLEAN | C. SQL on CLEAN | Match (±0.01) |", "|---|---|---|---|---|", *rows, "",
     "## 2. Test-case results", "", f"**{passed} / {len(tests)} passed**", "", "| ID | Test | Result | Detail |", "|---|---|---|---|"]
for i, d, ok, det in tests:
    L.append(f"| {i} | {d} | {'✅ PASS' if ok else '❌ FAIL'} | {det} |")
control = fact.agg({"FLIGHT_ID": "count", "CANCELLED": "sum", "DIVERTED": "sum", "IS_COMPLETED": "sum", "IS_ARR_DELAYED_15": "sum"})
L += ["", "## 3. Control totals to match in Oracle (`sql/09_reconciliation.sql` R2) and Power BI cards", "",
      f"| Flights | Cancelled | Diverted | Completed | Delayed ≥15 min | Sum arrival delay (min) |", "|---:|---:|---:|---:|---:|---:|",
      f"| {int(control.FLIGHT_ID):,} | {int(control.CANCELLED):,} | {int(control.DIVERTED):,} | {int(control.IS_COMPLETED):,} | {int(control.IS_ARR_DELAYED_15):,} | {int(comp.ARRIVAL_DELAY.sum()):,} |", ""]
(REPORTS / "reconciliation_report.md").write_text("\n".join(L))
print("\n".join(L))
