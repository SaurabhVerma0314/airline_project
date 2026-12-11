OPTIONS (SKIP=1, ROWS=50000, DIRECT=FALSE)
-- sqlldr userid=airline_dw/***@//host:1521/PDB control=05_load_dim_cancel_reason.ctl log=dim_cancel_reason.log bad=dim_cancel_reason.bad
LOAD DATA INFILE '../data/clean/dim_cancel_reason.csv' APPEND INTO TABLE dim_cancel_reason
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' TRAILING NULLCOLS
(reason_code, reason_desc)
