"""kpi_logic.py - all KPI calculations for the web app (pure pandas, no Streamlit, so it can be unit-tested).
Definitions match docs/problem_statement_and_kpis.md and the Power BI DAX measures."""
import pandas as pd

CAUSES = ["AIR_SYSTEM_DELAY", "SECURITY_DELAY", "AIRLINE_DELAY", "LATE_AIRCRAFT_DELAY", "WEATHER_DELAY"]
CAUSE_LABELS = {"AIR_SYSTEM_DELAY": "Air system", "SECURITY_DELAY": "Security", "AIRLINE_DELAY": "Airline",
                "LATE_AIRCRAFT_DELAY": "Late aircraft", "WEATHER_DELAY": "Weather"}
MONTH_ORDER = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DAY_ORDER = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def completed(df: pd.DataFrame) -> pd.DataFrame:
    return df[df.IS_COMPLETED == 1]


def headline_kpis(df: pd.DataFrame) -> dict:
    c = completed(df)
    n = len(df)
    return {
        "total_flights": n,
        "avg_arrival_delay": c.ARRIVAL_DELAY.mean() if len(c) else float("nan"),
        "avg_departure_delay": c.DEPARTURE_DELAY.mean() if len(c) else float("nan"),
        "delay_rate": c.IS_ARR_DELAYED_15.mean() if len(c) else float("nan"),
        "cancellation_rate": (df.CANCELLED == 1).sum() / n if n else float("nan"),
        "diversion_rate": (df.DIVERTED == 1).sum() / n if n else float("nan"),
    }


def by_airline(df: pd.DataFrame) -> pd.DataFrame:
    c = completed(df)
    out = c.groupby("AIRLINE_NAME").agg(completed_flights=("ARRIVAL_DELAY", "size"),
                                        avg_arrival_delay=("ARRIVAL_DELAY", "mean"),
                                        delay_rate=("IS_ARR_DELAYED_15", "mean"))
    out["cancellation_rate"] = df.groupby("AIRLINE_NAME").CANCELLED.mean()
    return out.sort_values("avg_arrival_delay", ascending=False).reset_index()


def by_month(df: pd.DataFrame) -> pd.DataFrame:
    c = completed(df)
    out = c.groupby("MONTH_NAME").agg(avg_arrival_delay=("ARRIVAL_DELAY", "mean"))
    out["cancellation_rate"] = df.groupby("MONTH_NAME").CANCELLED.mean()
    return out.reindex([m for m in MONTH_ORDER if m in out.index]).reset_index()


def top_routes(df: pd.DataFrame, n: int = 5, min_flights: int = 200) -> pd.DataFrame:
    g = completed(df).groupby("ROUTE").ARRIVAL_DELAY.agg(avg_arrival_delay="mean", completed_flights="size")
    g = g[g.completed_flights >= min_flights].sort_values("avg_arrival_delay", ascending=False).head(n)
    return g.reset_index()


def by_airport(df: pd.DataFrame, airline: str | None = None) -> pd.DataFrame:
    """Drill-down: origin airports (optionally for one airline) ranked by average departure delay."""
    c = completed(df)
    if airline:
        c = c[c.AIRLINE_NAME == airline]
    out = c.groupby("ORIGIN_CODE").agg(completed_flights=("DEPARTURE_DELAY", "size"), avg_departure_delay=("DEPARTURE_DELAY", "mean"))
    return out.sort_values("avg_departure_delay", ascending=False).reset_index()


def cause_shares(df: pd.DataFrame) -> pd.DataFrame:
    late = df[df.IS_ARR_DELAYED_15 == 1]
    tot = late[CAUSES].sum()
    share = (100 * tot / tot.sum()) if tot.sum() else tot
    return pd.DataFrame({"cause": [CAUSE_LABELS[c] for c in CAUSES], "share_pct": share.values.astype(float)})


def hour_weekday_heatmap(df: pd.DataFrame) -> pd.DataFrame:
    c = completed(df)
    p = c.pivot_table(index="DEP_HOUR", columns="DAY_NAME", values="DEPARTURE_DELAY", aggfunc="mean")
    return p.reindex(columns=[d for d in DAY_ORDER if d in p.columns])


def apply_filters(df, airlines=None, months=None, states=None):
    if airlines:
        df = df[df.AIRLINE_NAME.isin(airlines)]
    if months:
        df = df[df.MONTH_NAME.isin(months)]
    if states:
        df = df[df.ORIGIN_STATE.isin(states)]
    return df
