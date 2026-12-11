OPTIONS (SKIP=1, ROWS=50000, DIRECT=FALSE)
-- sqlldr userid=airline_dw/***@//host:1521/PDB control=04_load_dim_date.ctl log=dim_date.log bad=dim_date.bad
LOAD DATA INFILE '../data/clean/dim_date.csv' APPEND INTO TABLE dim_date
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' TRAILING NULLCOLS
(flight_date DATE "YYYY-MM-DD", date_key, year, quarter, month_num, month_name, day_of_month, day_of_week_num, day_name, is_weekend)
