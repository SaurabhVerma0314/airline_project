-- sqlldr userid=airline_dw/***@//host:1521/PDB control=02_load_dim_airline.ctl log=dim_airline.log
OPTIONS (SKIP=1)
LOAD DATA INFILE '../data/clean/dim_airline.csv' APPEND INTO TABLE dim_airline
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' TRAILING NULLCOLS
(airline_code, airline_name)
