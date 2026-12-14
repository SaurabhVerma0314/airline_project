"""Airline Delay & Cancellation Analysis - web version of the Power BI dashboard.
Run locally:  streamlit run app/streamlit_app.py"""
from pathlib import Path

import pandas as pd
import streamlit as st

import kpi_logic as k

st.set_page_config(page_title="Airline Delay & Cancellation Analysis", page_icon="✈️", layout="wide")


@st.cache_data
def load() -> pd.DataFrame:
    return pd.read_csv(Path(__file__).parent / "data" / "flights_app.csv.gz", low_memory=False)


df = load()

st.title("✈️ Airline Delay & Cancellation Analysis - 2015")
st.caption("Sample dataset with the structure of the US DOT 2015 flight-delay file. Figures demonstrate the method; they are not real airline findings.")

# ---------- slicers (sidebar) ----------
st.sidebar.header("Filters")
airlines = st.sidebar.multiselect("Airline", sorted(df.AIRLINE_NAME.dropna().unique()))
months = st.sidebar.multiselect("Month", k.MONTH_ORDER)
states = st.sidebar.multiselect("Origin state", sorted(df.ORIGIN_STATE.dropna().unique()))
f = k.apply_filters(df, airlines, months, states)
if f.empty:
    st.warning("No flights match these filters.")
    st.stop()

# ---------- KPI cards ----------
m = k.headline_kpis(f)
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total flights", f"{m['total_flights']:,}")
c2.metric("Avg arrival delay", f"{m['avg_arrival_delay']:.2f} min")
c3.metric("Avg departure delay", f"{m['avg_departure_delay']:.2f} min")
c4.metric("Delay rate (≥15 min)", f"{100 * m['delay_rate']:.2f}%")
c5.metric("Cancellation rate", f"{100 * m['cancellation_rate']:.2f}%")

tab1, tab2, tab3, tab4 = st.tabs(["Airlines", "Months", "Routes & airports", "Causes & timing"])

with tab1:
    a = k.by_airline(f)
    st.subheader("Average arrival delay by airline (minutes)")
    st.bar_chart(a.set_index("AIRLINE_NAME")["avg_arrival_delay"], horizontal=True)
    st.dataframe(a.rename(columns={"AIRLINE_NAME": "Airline", "completed_flights": "Completed flights",
                                   "avg_arrival_delay": "Avg arrival delay", "delay_rate": "Delay rate",
                                   "cancellation_rate": "Cancellation rate"})
                 .style.format({"Avg arrival delay": "{:.2f}", "Delay rate": "{:.2%}", "Cancellation rate": "{:.2%}"}),
                 hide_index=True)

with tab2:
    mo = k.by_month(f)
    st.subheader("Average arrival delay by month (minutes)")
    st.line_chart(mo.set_index("MONTH_NAME")["avg_arrival_delay"])
    st.subheader("Cancellation rate by month")
    st.bar_chart(mo.set_index("MONTH_NAME")["cancellation_rate"] * 100)

with tab3:
    left, right = st.columns(2)
    with left:
        st.subheader("Top 5 worst routes")
        st.caption("Average arrival delay; routes with at least 200 completed flights.")
        r = k.top_routes(f)
        if r.empty:
            st.info("No route has 200+ completed flights under the current filters.")
        else:
            st.bar_chart(r.set_index("ROUTE")["avg_arrival_delay"], horizontal=True)
            st.dataframe(r, hide_index=True)
    with right:
        st.subheader("Drill-down: airports for one airline")
        choice = st.selectbox("Airline", ["All airlines"] + sorted(f.AIRLINE_NAME.unique()))
        ap = k.by_airport(f, None if choice == "All airlines" else choice).head(10)
        st.caption("10 worst origin airports by average departure delay (minutes).")
        st.bar_chart(ap.set_index("ORIGIN_CODE")["avg_departure_delay"])

with tab4:
    left, right = st.columns(2)
    with left:
        st.subheader("What causes delays ≥ 15 min?")
        cs = k.cause_shares(f)
        st.bar_chart(cs.set_index("cause")["share_pct"])
    with right:
        st.subheader("Departure delay: hour × weekday")
        st.dataframe(k.hour_weekday_heatmap(f).style.background_gradient(cmap="YlOrRd").format("{:.1f}"))
