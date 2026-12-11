"""
03_charts_and_insights.py
-------------------------
Builds the analysis charts (docs/images/), a star-schema diagram, and writes docs/insights_summary.md
with every number pulled from the clean data (nothing typed by hand).
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN, IMG, DOCS = ROOT / "data" / "clean", ROOT / "docs" / "images", ROOT / "docs"
IMG.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 130})
BLUE, RED, GREY = "#1F4E79", "#C0392B", "#7F8C8D"

f = pd.read_csv(CLEAN / "fact_flight.csv")
air = pd.read_csv(CLEAN / "dim_airline.csv"); apt = pd.read_csv(CLEAN / "dim_airport.csv")
f["MONTH"] = f.DATE_KEY // 100 % 100
f["DOW"] = pd.to_datetime(f.DATE_KEY.astype(str), format="%Y%m%d").dt.dayofweek
c = f[f.IS_COMPLETED == 1]
short = dict(zip(air.AIRLINE_CODE, air.AIRLINE_NAME.str.replace(r" (Inc\.|Co\.|Air Lines|Airways|Airlines).*", "", regex=True)))

# ---- numbers
al = c.groupby("AIRLINE_CODE").agg(flights=("FLIGHT_ID", "count"), avg=("ARRIVAL_DELAY", "mean"), dr=("IS_ARR_DELAYED_15", "mean"))
al["canc"] = f.groupby("AIRLINE_CODE").CANCELLED.mean()
al = al.sort_values("avg", ascending=False)
mo = c.groupby("MONTH").agg(avg=("ARRIVAL_DELAY", "mean"), dr=("IS_ARR_DELAYED_15", "mean"))
mo["canc"] = f.groupby("MONTH").CANCELLED.mean()
ao = c.groupby("ORIGIN_CODE").agg(n=("FLIGHT_ID", "count"), dep=("DEPARTURE_DELAY", "mean")).sort_values("dep", ascending=False)
rt = c.groupby("ROUTE").ARRIVAL_DELAY.agg(["mean", "count"]); rt = rt[rt["count"] >= 200].sort_values("mean", ascending=False).head(5)
hr = c.groupby("DEP_HOUR").DEPARTURE_DELAY.mean()
causes = ["AIR_SYSTEM_DELAY", "SECURITY_DELAY", "AIRLINE_DELAY", "LATE_AIRCRAFT_DELAY", "WEATHER_DELAY"]
cs = f.loc[f.IS_ARR_DELAYED_15 == 1, causes].sum(); cs = 100 * cs / cs.sum()
cr = f[f.CANCELLED == 1].REASON_CODE.value_counts(normalize=True) * 100
on = c.groupby("IS_OVERNIGHT").agg(avg=("ARRIVAL_DELAY", "mean"), dr=("IS_ARR_DELAYED_15", "mean"), n=("FLIGHT_ID", "count"))
heat = c.pivot_table(index="DEP_HOUR", columns="DOW", values="DEPARTURE_DELAY", aggfunc="mean")

# ---- charts
def save(fig, name): fig.tight_layout(); fig.savefig(IMG / name); plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 4.5)); a = al.sort_values("avg")
ax.barh([short[i] for i in a.index], a.avg, color=[RED if v > c.ARRIVAL_DELAY.mean() else BLUE for v in a.avg])
ax.axvline(c.ARRIVAL_DELAY.mean(), color=GREY, ls="--"); ax.set_xlabel("Average arrival delay (min)  — dashed = network average")
ax.set_title("Average arrival delay by airline"); save(fig, "01_delay_by_airline.png")

fig, ax = plt.subplots(figsize=(7, 4.2)); ax.plot(mo.index, mo.avg, marker="o", color=BLUE, label="Avg arrival delay (min)")
ax.set_xticks(range(1, 13)); ax.set_xticklabels(list("JFMAMJJASOND")); ax.set_ylabel("minutes")
ax2 = ax.twinx(); ax2.bar(mo.index, mo.canc * 100, alpha=.25, color=RED, label="Cancellation rate (%)"); ax2.set_ylabel("cancellation %"); ax2.spines["right"].set_visible(True)
ax.set_title("Monthly delay and cancellation rate"); save(fig, "02_monthly_trend.png")

fig, ax = plt.subplots(figsize=(6, 5)); im = ax.imshow(heat.values, aspect="auto", cmap="YlOrRd", origin="lower")
ax.set_xticks(range(7)); ax.set_xticklabels(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]); ax.set_yticks(range(len(heat.index)))
ax.set_yticklabels(heat.index); ax.set_ylabel("Scheduled departure hour"); plt.colorbar(im, label="Avg departure delay (min)")
ax.set_title("Departure delay by hour × weekday"); save(fig, "03_hour_weekday_heatmap.png")

fig, ax = plt.subplots(figsize=(6, 3.8)); lab = ["Air system", "Security", "Airline", "Late aircraft", "Weather"]
ax.bar(lab, cs.values, color=BLUE); [ax.text(i, v + .6, f"{v:.1f}%", ha="center") for i, v in enumerate(cs.values)]
ax.set_ylabel("% of delay minutes"); ax.set_title("What causes delays ≥ 15 min?"); save(fig, "04_delay_causes.png")

fig, ax = plt.subplots(figsize=(6.5, 3.5)); ax.barh(rt.index[::-1], rt["mean"][::-1], color=RED)
ax.set_xlabel("Avg arrival delay (min)"); ax.set_title("Top 5 worst routes (≥ 200 completed flights)"); save(fig, "05_worst_routes.png")

fig, ax = plt.subplots(figsize=(8, 4)); t = ao.head(10)
ax.bar(t.index, t.dep, color=BLUE); ax.set_ylabel("Avg departure delay (min)"); ax.set_title("10 worst origin airports"); save(fig, "06_airports.png")

# composite dashboard preview
fig, axs = plt.subplots(2, 3, figsize=(15, 8.2))
a = al.sort_values("avg"); axs[0, 0].barh(a.index, a.avg, color=BLUE); axs[0, 0].set_title("Avg arrival delay by airline (min)")
axs[0, 1].plot(mo.index, mo.avg, marker="o", color=BLUE); axs[0, 1].set_title("Monthly avg arrival delay (min)"); axs[0, 1].set_xticks(range(1, 13))
axs[0, 2].bar(lab, cs.values, color=BLUE); axs[0, 2].tick_params(axis="x", rotation=25); axs[0, 2].set_title("Delay cause share (%)")
axs[1, 0].barh(rt.index[::-1], rt["mean"][::-1], color=RED); axs[1, 0].set_title("Top 5 worst routes")
axs[1, 1].bar(t.index, t.dep, color=BLUE); axs[1, 1].set_title("Worst origin airports (dep delay)")
axs[1, 2].imshow(heat.values, aspect="auto", cmap="YlOrRd", origin="lower"); axs[1, 2].set_title("Hour (y) × weekday (x) heat-map")
axs[1, 2].set_xticks(range(7)); axs[1, 2].set_xticklabels(["M", "T", "W", "T", "F", "S", "S"]); axs[1, 2].set_yticks(range(0, len(heat.index), 3)); axs[1, 2].set_yticklabels(heat.index[::3])
fig.suptitle(f"PREVIEW of Power BI page 1 — {len(f):,} flights | avg arr delay {c.ARRIVAL_DELAY.mean():.1f} min | "
             f"delay rate {100 * c.IS_ARR_DELAYED_15.mean():.1f}% | cancel rate {100 * f.CANCELLED.mean():.2f}%", fontsize=12, y=1.0)
save(fig, "00_dashboard_preview.png")

# ER diagram
fig, ax = plt.subplots(figsize=(11, 6.5)); ax.axis("off"); ax.set_xlim(0, 11); ax.set_ylim(0, 6.5)
def box(x, y, w, h, title, lines, col):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02", fc="white", ec=col, lw=2))
    ax.add_patch(FancyBboxPatch((x, y + h - .4), w, .4, boxstyle="round,pad=0.02", fc=col, ec=col))
    ax.text(x + w / 2, y + h - .2, title, ha="center", va="center", color="white", fontweight="bold")
    for i, l in enumerate(lines): ax.text(x + .1, y + h - .65 - i * .27, l, fontsize=8, va="center")
box(4.1, 1.0, 2.8, 4.6, "FACT_FLIGHT", ["PK flight_id", "FK date_key", "FK airline_code", "FK origin_code", "FK dest_code", "FK reason_code",
    "route, distance, dep_hour", "departure_delay", "arrival_delay", "cancelled, diverted", "is_completed", "is_arr_delayed_15", "is_overnight",
    "5 × delay-cause minutes"], BLUE)
box(0.2, 4.2, 2.6, 1.6, "DIM_DATE", ["PK date_key (YYYYMMDD)", "flight_date, year, quarter", "month_name, day_name", "is_weekend"], "#2E86C1")
box(0.2, 1.6, 2.6, 1.3, "DIM_AIRLINE", ["PK airline_code", "airline_name"], "#2E86C1")
box(8.2, 3.9, 2.6, 1.9, "DIM_AIRPORT", ["PK airport_code", "airport_name, city, state", "latitude, longitude", "(role-playing: origin & dest)"], "#2E86C1")
box(8.2, 1.3, 2.6, 1.2, "DIM_CANCEL_REASON", ["PK reason_code", "reason_desc"], "#2E86C1")
for (x1, y1, x2, y2) in [(2.8, 5.0, 4.1, 4.6), (2.8, 2.3, 4.1, 3.2), (6.9, 4.6, 8.2, 4.8), (6.9, 3.0, 8.2, 2.0)]:
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color=GREY, lw=1.5))
ax.text(5.5, .4, "Star schema: one fact table, four dimensions. DIM_AIRPORT joins twice (origin_code, dest_code).", ha="center", fontsize=9, style="italic")
fig.savefig(IMG / "star_schema.png", bbox_inches="tight"); plt.close(fig)

# ---- insights markdown (numbers pulled live)
worst, best = al.index[0], al.index[-1]
q = f
peak_m, low_m = mo.avg.idxmax(), mo.avg.idxmin()
mn = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
canc_peak = mo.canc.idxmax()
hr_peak = hr.idxmax(); hr_low = hr.idxmin()
top_cause = cs.idxmax()
L = [
 "# Insights Summary", "",
 "> **Data note:** these figures come from the *synthetic* sample generated by `python/00_generate_sample_data.py` (same schema as the US DOT 2015 file, "
 "invented values). They demonstrate the method. Re-run the pipeline on the real Kaggle/DOT file and this document regenerates with real findings.", "",
 f"**Scope:** {len(f):,} scheduled flights, {len(air)} airlines, {len(apt)} airports, calendar year 2015. Delay metrics use the {len(c):,} completed flights (cancelled and diverted flights excluded).", "",
 "## Headline KPIs", "", "| KPI | Value |", "|---|---:|",
 f"| Average arrival delay | {c.ARRIVAL_DELAY.mean():.2f} min |", f"| Average departure delay | {c.DEPARTURE_DELAY.mean():.2f} min |",
 f"| Flights delayed ≥ 15 min | {100 * c.IS_ARR_DELAYED_15.mean():.1f} % |", f"| Cancellation rate | {100 * f.CANCELLED.mean():.2f} % |",
 f"| Diversion rate | {100 * f.DIVERTED.mean():.2f} % |", "",
 "## Insight 1 — Airline performance varies by a wide margin",
 f"{short[worst]} ({worst}) had the highest average arrival delay at **{al.avg.iloc[0]:.1f} min**, while {short[best]} ({best}) had the lowest at **{al.avg.iloc[-1]:.1f} min** "
 f"— a gap of {al.avg.iloc[0] - al.avg.iloc[-1]:.1f} min per flight. The airline with the highest cancellation rate was "
 f"{short[al.canc.idxmax()]} ({al.canc.max() * 100:.2f} %).", "![](images/01_delay_by_airline.png)", "",
 "## Insight 2 — Seasonality: summer delays, winter cancellations",
 f"Average delay peaks in **{mn[peak_m]}** ({mo.avg.max():.1f} min) and is lowest in **{mn[low_m]}** ({mo.avg.min():.1f} min). "
 f"Cancellations peak in **{mn[canc_peak]}** at {mo.canc.max() * 100:.2f} % versus a yearly {100 * f.CANCELLED.mean():.2f} %. "
 f"Weather accounts for {cr.get('B', 0):.0f} % of all cancellations.", "![](images/02_monthly_trend.png)", "",
 "## Insight 3 — Delays build through the day",
 f"Average departure delay is lowest for the **{hr_low}:00** hour ({hr.min():.1f} min) and highest for the **{hr_peak}:00** hour ({hr.max():.1f} min), "
 "consistent with delays cascading as aircraft rotate through the day.", "![](images/03_hour_weekday_heatmap.png)", "",
 "## Insight 4 — The dominant delay cause",
 f"**{top_cause.replace('_', ' ').title()}** accounts for {cs.max():.1f} % of delay minutes on delayed flights. "
 "The rest: " + ", ".join(f"{k.replace('_DELAY','').replace('_',' ').lower()} {v:.1f} %" for k, v in cs.sort_values(ascending=False).iloc[1:].items()) + ".",
 "![](images/04_delay_causes.png)", "",
 "## Insight 5 — Congested hubs and the five worst routes",
 f"The worst origin airport for departure delay is **{ao.index[0]}** ({ao.dep.iloc[0]:.1f} min), followed by {ao.index[1]} ({ao.dep.iloc[1]:.1f}) and {ao.index[2]} ({ao.dep.iloc[2]:.1f}).",
 "", "| Rank | Route | Avg arrival delay (min) | Completed flights |", "|---:|---|---:|---:|",
 *[f"| {i + 1} | {r} | {v['mean']:.1f} | {int(v['count']):,} |" for i, (r, v) in enumerate(rt.iterrows())],
 "", "![](images/05_worst_routes.png)", "",
 "## Insight 6 — Overnight flights",
 f"Flights scheduled to land after midnight ({int(on.loc[1, 'n']):,} flights) average {on.loc[1, 'avg']:.1f} min late vs {on.loc[0, 'avg']:.1f} min for same-day flights; "
 f"delay rates are {100 * on.loc[1, 'dr']:.1f} % and {100 * on.loc[0, 'dr']:.1f} %.", "",
 "## Recommendations (framework — validate on real data)",
 "1. Target schedule padding on the worst routes and the late-afternoon/evening departure banks.",
 "2. Build winter contingency capacity (re-booking, spare aircraft) at the airports and airlines with the highest cancellation share.",
 "3. Track the *late-aircraft* share as a leading indicator — it measures knock-on damage from earlier delays.",
 "4. Re-run this pipeline monthly; the reconciliation report must show 100 % PASS before numbers are published.", ""]
(DOCS / "insights_summary.md").write_text("\n".join(L))
print("\n".join(L[:30]))
