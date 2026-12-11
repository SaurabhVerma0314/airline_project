-- 07_analysis_queries.sql | Oracle 19c+ | Core analysis (all KPIs exclude cancelled/diverted via is_completed = 1)

-- Q1. Average delay & on-time performance by airline
SELECT a.airline_name,
       COUNT(*)                                             AS scheduled_flights,
       SUM(f.is_completed)                                  AS completed_flights,
       ROUND(AVG(CASE WHEN f.is_completed=1 THEN f.arrival_delay   END),2) AS avg_arr_delay_min,
       ROUND(AVG(CASE WHEN f.is_completed=1 THEN f.departure_delay END),2) AS avg_dep_delay_min,
       ROUND(100*SUM(f.is_arr_delayed_15)/NULLIF(SUM(f.is_completed),0),2) AS delay_rate_pct,
       ROUND(100*SUM(f.cancelled)/COUNT(*),2)               AS cancel_rate_pct
FROM   fact_flight f JOIN dim_airline a ON a.airline_code = f.airline_code
GROUP  BY a.airline_name
ORDER  BY avg_arr_delay_min DESC;

-- Q2. Origin-airport delay & cancellation (min 1,000 departures to avoid noisy small samples)
SELECT p.airport_code, p.city,
       COUNT(*) AS departures,
       ROUND(AVG(CASE WHEN f.is_completed=1 THEN f.departure_delay END),2) AS avg_dep_delay_min,
       ROUND(100*SUM(f.is_dep_delayed_15)/NULLIF(SUM(f.is_completed),0),2) AS dep_delay_rate_pct,
       ROUND(100*SUM(f.cancelled)/COUNT(*),2) AS cancel_rate_pct
FROM   fact_flight f JOIN dim_airport p ON p.airport_code = f.origin_code
GROUP  BY p.airport_code, p.city
HAVING COUNT(*) >= 1000
ORDER  BY avg_dep_delay_min DESC;

-- Q3. Monthly trend + 3-month moving average (window function)
WITH m AS (
  SELECT d.month_num, d.month_name,
         ROUND(AVG(CASE WHEN f.is_completed=1 THEN f.arrival_delay END),2) AS avg_arr_delay_min,
         ROUND(100*SUM(f.cancelled)/COUNT(*),2)                           AS cancel_rate_pct,
         COUNT(*) AS flights
  FROM fact_flight f JOIN dim_date d ON d.date_key = f.date_key
  GROUP BY d.month_num, d.month_name)
SELECT m.*,
       ROUND(AVG(avg_arr_delay_min) OVER (ORDER BY month_num ROWS BETWEEN 2 PRECEDING AND CURRENT ROW),2) AS ma3_delay
FROM m ORDER BY month_num;

-- Q4. TOP-5 WORST ROUTES by average arrival delay (min 200 completed flights per route)
SELECT * FROM (
  SELECT f.route, COUNT(*) AS completed_flights,
         ROUND(AVG(f.arrival_delay),2)                        AS avg_arr_delay_min,
         ROUND(100*SUM(f.is_arr_delayed_15)/COUNT(*),2)       AS delay_rate_pct,
         RANK() OVER (ORDER BY AVG(f.arrival_delay) DESC)     AS worst_rank
  FROM   fact_flight f
  WHERE  f.is_completed = 1
  GROUP  BY f.route
  HAVING COUNT(*) >= 200)
WHERE worst_rank <= 5
ORDER BY worst_rank;

-- Q5. Cancellation rate by airline x reason
SELECT a.airline_name, r.reason_desc, COUNT(*) AS cancelled_flights,
       ROUND(100*RATIO_TO_REPORT(COUNT(*)) OVER (PARTITION BY a.airline_name),1) AS pct_of_airline_cancels
FROM   fact_flight f
JOIN   dim_airline a       ON a.airline_code = f.airline_code
JOIN   dim_cancel_reason r ON r.reason_code  = f.reason_code
WHERE  f.cancelled = 1
GROUP  BY a.airline_name, r.reason_desc
ORDER  BY a.airline_name, cancelled_flights DESC;

-- Q6. Delay-cause breakdown (minutes) for delayed flights
SELECT ROUND(SUM(air_system_delay)/SUM(arrival_delay)*100,1)     AS pct_air_system,
       ROUND(SUM(security_delay)/SUM(arrival_delay)*100,1)       AS pct_security,
       ROUND(SUM(airline_delay)/SUM(arrival_delay)*100,1)        AS pct_airline,
       ROUND(SUM(late_aircraft_delay)/SUM(arrival_delay)*100,1)  AS pct_late_aircraft,
       ROUND(SUM(weather_delay)/SUM(arrival_delay)*100,1)        AS pct_weather
FROM   fact_flight WHERE is_arr_delayed_15 = 1;

-- Q7. Hour-of-day x day-of-week heat-map data
SELECT f.dep_hour, d.day_of_week_num, d.day_name,
       ROUND(AVG(f.departure_delay),2) AS avg_dep_delay_min, COUNT(*) AS flights
FROM   fact_flight f JOIN dim_date d ON d.date_key = f.date_key
WHERE  f.is_completed = 1 AND f.departure_delay IS NOT NULL
GROUP  BY f.dep_hour, d.day_of_week_num, d.day_name
ORDER  BY f.dep_hour, d.day_of_week_num;

-- Q8. Overnight flights vs same-day flights
SELECT is_overnight, COUNT(*) AS flights,
       ROUND(AVG(arrival_delay),2) AS avg_arr_delay_min,
       ROUND(100*SUM(is_arr_delayed_15)/COUNT(*),2) AS delay_rate_pct
FROM   fact_flight WHERE is_completed = 1 GROUP BY is_overnight;

-- Q9. Airline rank within each month (DENSE_RANK) - who is best/worst each month?
SELECT * FROM (
  SELECT d.month_num, a.airline_name,
         ROUND(AVG(f.arrival_delay),2) AS avg_arr_delay_min,
         DENSE_RANK() OVER (PARTITION BY d.month_num ORDER BY AVG(f.arrival_delay)) AS month_rank
  FROM fact_flight f
  JOIN dim_date d    ON d.date_key = f.date_key
  JOIN dim_airline a ON a.airline_code = f.airline_code
  WHERE f.is_completed = 1
  GROUP BY d.month_num, a.airline_name)
WHERE month_rank IN (1,2,13,14) ORDER BY month_num, month_rank;
