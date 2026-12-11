-- 09_reconciliation.sql | Run AFTER loading. Compare every number with data/clean/dq_log.json and the pandas output.

-- R1. Row counts (expected: fact = clean_rows in dq_log.json, dims = 14 / 30 / 365 / 5)
SELECT 'fact_flight' t, COUNT(*) n FROM fact_flight UNION ALL
SELECT 'dim_airline',   COUNT(*) FROM dim_airline UNION ALL
SELECT 'dim_airport',   COUNT(*) FROM dim_airport UNION ALL
SELECT 'dim_date',      COUNT(*) FROM dim_date    UNION ALL
SELECT 'dim_cancel_reason', COUNT(*) FROM dim_cancel_reason;

-- R2. Control totals (compare with reports/reconciliation_report.md)
SELECT COUNT(*) flights, SUM(cancelled) cancelled, SUM(diverted) diverted, SUM(is_completed) completed,
       SUM(arrival_delay) total_arr_delay_min, SUM(is_arr_delayed_15) delayed_15
FROM fact_flight;

-- R3. Referential integrity - every query must return 0
SELECT COUNT(*) orphan_airline FROM fact_flight f WHERE NOT EXISTS (SELECT 1 FROM dim_airline a WHERE a.airline_code=f.airline_code);
SELECT COUNT(*) orphan_date    FROM fact_flight f WHERE NOT EXISTS (SELECT 1 FROM dim_date d WHERE d.date_key=f.date_key);
SELECT COUNT(*) bad_complete   FROM fact_flight WHERE is_completed=1 AND arrival_delay IS NULL;
SELECT COUNT(*) cause_mismatch FROM fact_flight WHERE is_arr_delayed_15=1
       AND NVL(air_system_delay,0)+NVL(security_delay,0)+NVL(airline_delay,0)+NVL(late_aircraft_delay,0)+NVL(weather_delay,0) <> arrival_delay;

-- R4. Average-delay spot check for three airlines (compare to reconciliation_report.md)
SELECT airline_code, COUNT(*) completed, ROUND(AVG(arrival_delay),2) avg_arr_delay
FROM fact_flight WHERE is_completed=1 AND airline_code IN ('WN','DL','MQ') GROUP BY airline_code ORDER BY airline_code;
