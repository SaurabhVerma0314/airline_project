-- 08_views.sql | Views consumed by Power BI (keeps business logic in the database, one definition of each KPI)

CREATE OR REPLACE VIEW vw_flight_detail AS
SELECT f.flight_id, d.flight_date, d.year, d.quarter, d.month_num, d.month_name, d.day_name, d.day_of_week_num, d.is_weekend,
       f.airline_code, a.airline_name,
       f.origin_code, o.city AS origin_city, o.state AS origin_state, o.latitude AS origin_lat, o.longitude AS origin_lon,
       f.dest_code,   t.city AS dest_city,   t.state AS dest_state,
       f.route, f.distance, f.distance_band, f.dep_hour, f.is_overnight,
       f.departure_delay, f.arrival_delay, f.cancelled, f.diverted, f.is_completed,
       f.is_arr_delayed_15, f.is_dep_delayed_15,
       r.reason_desc AS cancellation_reason,
       f.air_system_delay, f.security_delay, f.airline_delay, f.late_aircraft_delay, f.weather_delay
FROM   fact_flight f
JOIN   dim_date d     ON d.date_key = f.date_key
JOIN   dim_airline a  ON a.airline_code = f.airline_code
JOIN   dim_airport o  ON o.airport_code = f.origin_code
JOIN   dim_airport t  ON t.airport_code = f.dest_code
LEFT   JOIN dim_cancel_reason r ON r.reason_code = f.reason_code;

CREATE OR REPLACE VIEW vw_airline_month_kpi AS
SELECT airline_code, airline_name, month_num, month_name,
       COUNT(*) flights, SUM(is_completed) completed, SUM(cancelled) cancelled,
       SUM(CASE WHEN is_completed=1 THEN arrival_delay END) total_arr_delay_min,
       SUM(is_arr_delayed_15) delayed_15
FROM vw_flight_detail GROUP BY airline_code, airline_name, month_num, month_name;

CREATE OR REPLACE VIEW vw_route_kpi AS
SELECT route, origin_code, dest_code, COUNT(*) flights, SUM(is_completed) completed,
       ROUND(AVG(CASE WHEN is_completed=1 THEN arrival_delay END),2) avg_arr_delay_min,
       ROUND(100*SUM(is_arr_delayed_15)/NULLIF(SUM(is_completed),0),2) delay_rate_pct,
       ROUND(100*SUM(cancelled)/COUNT(*),2) cancel_rate_pct,
       DENSE_RANK() OVER (ORDER BY AVG(CASE WHEN is_completed=1 THEN arrival_delay END) DESC NULLS LAST) worst_rank
FROM vw_flight_detail GROUP BY route, origin_code, dest_code HAVING SUM(is_completed) >= 200;
