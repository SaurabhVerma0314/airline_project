OPTIONS (SKIP=1, ROWS=50000, DIRECT=FALSE)
-- sqlldr userid=airline_dw/***@//host:1521/PDB control=06_load_fact_flight.ctl log=fact_flight.log bad=fact_flight.bad
LOAD DATA INFILE '../data/clean/fact_flight.csv' APPEND INTO TABLE fact_flight
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' TRAILING NULLCOLS
(flight_id, date_key, airline_code, flight_number, tail_number, origin_code, dest_code, route,
 scheduled_departure, departure_time, departure_delay, scheduled_time, scheduled_arrival, arrival_time,
 arrival_delay, distance, distance_band, dep_hour, cancelled, diverted, reason_code, is_completed,
 is_arr_delayed_15, is_dep_delayed_15, is_overnight, air_system_delay, security_delay, airline_delay,
 late_aircraft_delay, weather_delay)
