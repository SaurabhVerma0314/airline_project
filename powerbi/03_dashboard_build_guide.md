# Power BI Build Guide (≈ 60–90 min)

> The `.pbix` binary cannot be generated outside Power BI Desktop. Everything needed to build it is in this folder:
> `01_power_query_oracle.m` (data load), `02_dax_measures.dax` (all measures), `airline_theme.json` (View → Themes → Browse for themes).
> Reference picture of page 1: `../docs/images/00_dashboard_preview.png`.

## 1. Load and model
1. Get Data → Oracle (or the CSV fallback) → load `VW_FLIGHT_DETAIL` as **FlightDetail** and `DIM_AIRPORT` as **Airport**; optionally `DIM_DATE` as **Calendar**.
2. Relationships: `Calendar[FLIGHT_DATE] 1—* FlightDetail[FLIGHT_DATE]` (mark Calendar as date table); `Airport[AIRPORT_CODE] 1—* FlightDetail[ORIGIN_CODE]` (active) and `… FlightDetail[DEST_CODE]` (inactive; use `USERELATIONSHIP` for arrival-airport measures).
3. Sort `MONTH_NAME` by `MONTH_NUM`, `DAY_NAME` by `DAY_OF_WEEK_NUM`. Import `02_dax_measures.dax` measures into a `_Measures` table.

## 2. Pages
| Page | Visuals |
|---|---|
| **1 Executive Overview** | **KPI cards (6):** Total Flights, Avg Arrival Delay, Delay Rate %, On-Time %, Cancellation Rate %, Diversion Rate %. Bar: Avg Arrival Delay by Airline (conditional colour = `Delay Colour`). Line + column: monthly Avg Arrival Delay and Cancellation Rate %. |
| **2 Airline Scorecard** | Table: airline, flights, Avg Arr Delay, Delay Rate %, Cancellation Rate %, `Airline Rank`. Matrix: airline × month heat-map (conditional formatting on Avg Arrival Delay). Stacked bar: cancellation reason by airline. |
| **3 Airports & Routes** | Map (bubble size = flights, colour = Avg Departure Delay) by origin lat/lon. Bar: 10 worst origin airports. **Top-5 worst routes** bar (filter `Route Worst Rank ≤ 5`). Table of routes with drill-through to page 5. |
| **4 Causes & Timing** | Column: delay-cause shares (unpivot the 5 cause columns). Heat-map matrix: `DEP_HOUR` × `DAY_NAME` → Avg Departure Delay. Overnight vs same-day card pair. |
| **5 Flight Detail (drill-through)** | Right-click a route/airline on pages 2–3 → *Drill through*. Table of flights (date, flight no., delay, cause minutes). |

## 3. Slicers (≥ 3 required — build 6, sync across pages 1–4)
Month (or date range) · Airline · Origin state · Origin airport · Distance band · Day type (weekday/weekend).

## 4. Drill-down hierarchies
`Airline → Origin airport → Route` · `Year → Quarter → Month → Day` · `Origin state → Origin city → Origin airport`.

## 5. Acceptance checks before publishing (must match `reports/reconciliation_report.md`)
- [ ] Total Flights card = control-total row 3 of the reconciliation report
- [ ] Avg Arrival Delay for WN, DL, MQ = section 1 of the report (±0.01)
- [ ] Cancellation Rate % by airline = Oracle query Q1 / pandas
- [ ] Top-5 worst routes = Oracle query Q4 (same five routes, same order)
- [ ] ≥ 5 KPI cards ✔ ≥ 3 slicers ✔ drill-down + drill-through working ✔
