OPTIONS (SKIP=1, ROWS=50000, DIRECT=FALSE)
-- sqlldr userid=airline_dw/***@//host:1521/PDB control=03_load_dim_airport.ctl log=dim_airport.log bad=dim_airport.bad
LOAD DATA INFILE '../data/clean/dim_airport.csv' APPEND INTO TABLE dim_airport
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' TRAILING NULLCOLS
(airport_code, airport_name, city, state, latitude, longitude)
