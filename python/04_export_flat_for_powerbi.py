"""
04_export_flat_for_powerbi.py
Builds ONE flat table (same columns as Oracle view VW_FLIGHT_DETAIL) so Power BI needs no manual relationships.
Output: data/clean/flight_detail.csv
"""
from pathlib import Path
import pandas as pd

CLEAN = Path(__file__).resolve().parents[1] / "data" / "clean"
f = pd.read_csv(CLEAN / "fact_flight.csv")
d = pd.read_csv(CLEAN / "dim_date.csv")
a = pd.read_csv(CLEAN / "dim_airline.csv")
p = pd.read_csv(CLEAN / "dim_airport.csv")
r = pd.read_csv(CLEAN / "dim_cancel_reason.csv")

df = (f.merge(d, on="DATE_KEY", how="left")
        .merge(a, on="AIRLINE_CODE", how="left")
        .merge(p.add_prefix("ORIGIN_"), left_on="ORIGIN_CODE", right_on="ORIGIN_AIRPORT_CODE", how="left")
        .merge(p.add_prefix("DEST_"), left_on="DEST_CODE", right_on="DEST_AIRPORT_CODE", how="left")
        .merge(r.rename(columns={"REASON_DESC": "CANCELLATION_REASON"}), on="REASON_CODE", how="left"))
df = df.rename(columns={"ORIGIN_CITY": "ORIGIN_CITY", "ORIGIN_LATITUDE": "ORIGIN_LAT", "ORIGIN_LONGITUDE": "ORIGIN_LON"})
cols = ["FLIGHT_ID", "FLIGHT_DATE", "YEAR", "QUARTER", "MONTH_NUM", "MONTH_NAME", "DAY_NAME", "DAY_OF_WEEK_NUM", "IS_WEEKEND",
        "AIRLINE_CODE", "AIRLINE_NAME", "ORIGIN_CODE", "ORIGIN_CITY", "ORIGIN_STATE", "ORIGIN_LAT", "ORIGIN_LON",
        "DEST_CODE", "DEST_CITY", "DEST_STATE", "ROUTE", "DISTANCE", "DISTANCE_BAND", "DEP_HOUR", "IS_OVERNIGHT",
        "DEPARTURE_DELAY", "ARRIVAL_DELAY", "CANCELLED", "DIVERTED", "IS_COMPLETED", "IS_ARR_DELAYED_15", "IS_DEP_DELAYED_15",
        "CANCELLATION_REASON", "AIR_SYSTEM_DELAY", "SECURITY_DELAY", "AIRLINE_DELAY", "LATE_AIRCRAFT_DELAY", "WEATHER_DELAY"]
df[cols].to_csv(CLEAN / "flight_detail.csv", index=False, encoding="utf-8")
print(f"flight_detail.csv written: {len(df):,} rows x {len(cols)} columns")
