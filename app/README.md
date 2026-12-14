# Web app (Streamlit)
Web version of the Power BI dashboard: KPI cards, airline / month / route charts, sidebar slicers, airline-to-airport drill-down, delay causes and hour x weekday heat-map.
Run locally:  `pip install -r requirements.txt`  then  `streamlit run app/streamlit_app.py`
Data: `app/data/flights_app.csv.gz` (compact export of the cleaned flight table, 2.5 MB).
Calculations: `app/kpi_logic.py` (same definitions as the DAX measures).
