-- 01_ddl.sql  |  Oracle 19c+  |  Airline Delay & Cancellation star schema
-- Run as the project schema owner (e.g. AIRLINE_DW).

BEGIN
  FOR t IN (SELECT table_name FROM user_tables
            WHERE table_name IN ('FACT_FLIGHT','DIM_AIRLINE','DIM_AIRPORT','DIM_DATE','DIM_CANCEL_REASON')) LOOP
    EXECUTE IMMEDIATE 'DROP TABLE ' || t.table_name || ' CASCADE CONSTRAINTS PURGE';
  END LOOP;
END;
/

CREATE TABLE dim_airline (
  airline_code  VARCHAR2(3)   CONSTRAINT pk_dim_airline PRIMARY KEY,
  airline_name  VARCHAR2(80)  NOT NULL
);

CREATE TABLE dim_airport (
  airport_code  VARCHAR2(4)   CONSTRAINT pk_dim_airport PRIMARY KEY,
  airport_name  VARCHAR2(120) NOT NULL,
  city          VARCHAR2(60),
  state         VARCHAR2(2),
  latitude      NUMBER(8,5),
  longitude     NUMBER(8,5)
);

CREATE TABLE dim_date (
  date_key         NUMBER(8)    CONSTRAINT pk_dim_date PRIMARY KEY,   -- YYYYMMDD
  flight_date      DATE         NOT NULL,
  year             NUMBER(4)    NOT NULL,
  quarter          NUMBER(1)    NOT NULL,
  month_num        NUMBER(2)    NOT NULL,
  month_name       VARCHAR2(3)  NOT NULL,
  day_of_month     NUMBER(2)    NOT NULL,
  day_of_week_num  NUMBER(1)    NOT NULL,                              -- 1 = Mon
  day_name         VARCHAR2(3)  NOT NULL,
  is_weekend       NUMBER(1)    NOT NULL CONSTRAINT ck_dd_wkend CHECK (is_weekend IN (0,1))
);

CREATE TABLE dim_cancel_reason (
  reason_code  VARCHAR2(1)  CONSTRAINT pk_dim_cancel PRIMARY KEY,
  reason_desc  VARCHAR2(30) NOT NULL
);

CREATE TABLE fact_flight (
  flight_id            NUMBER(10)   CONSTRAINT pk_fact_flight PRIMARY KEY,
  date_key             NUMBER(8)    NOT NULL CONSTRAINT fk_ff_date    REFERENCES dim_date(date_key),
  airline_code         VARCHAR2(3)  NOT NULL CONSTRAINT fk_ff_airline REFERENCES dim_airline(airline_code),
  flight_number        NUMBER(5),
  tail_number          VARCHAR2(10),
  origin_code          VARCHAR2(4)  NOT NULL CONSTRAINT fk_ff_origin  REFERENCES dim_airport(airport_code),
  dest_code            VARCHAR2(4)  NOT NULL CONSTRAINT fk_ff_dest    REFERENCES dim_airport(airport_code),
  route                VARCHAR2(9)  NOT NULL,
  scheduled_departure  NUMBER(4),
  departure_time       NUMBER(4),
  departure_delay      NUMBER(5),
  scheduled_time       NUMBER(5),
  scheduled_arrival    NUMBER(4),
  arrival_time         NUMBER(4),
  arrival_delay        NUMBER(5),
  distance             NUMBER(5),
  distance_band        VARCHAR2(10),
  dep_hour             NUMBER(2),
  cancelled            NUMBER(1)    NOT NULL CONSTRAINT ck_ff_canc CHECK (cancelled IN (0,1)),
  diverted             NUMBER(1)    NOT NULL CONSTRAINT ck_ff_div  CHECK (diverted  IN (0,1)),
  reason_code          VARCHAR2(1)  CONSTRAINT fk_ff_reason REFERENCES dim_cancel_reason(reason_code),
  is_completed         NUMBER(1)    NOT NULL CONSTRAINT ck_ff_comp CHECK (is_completed IN (0,1)),
  is_arr_delayed_15    NUMBER(1),
  is_dep_delayed_15    NUMBER(1),
  is_overnight         NUMBER(1)    NOT NULL,
  air_system_delay     NUMBER(5),
  security_delay       NUMBER(5),
  airline_delay        NUMBER(5),
  late_aircraft_delay  NUMBER(5),
  weather_delay        NUMBER(5),
  CONSTRAINT ck_ff_route_diff CHECK (origin_code <> dest_code),
  CONSTRAINT ck_ff_canc_reason CHECK ((cancelled = 1 AND reason_code IS NOT NULL) OR cancelled = 0)
);

CREATE INDEX ix_ff_date    ON fact_flight(date_key);
CREATE INDEX ix_ff_airline ON fact_flight(airline_code);
CREATE INDEX ix_ff_origin  ON fact_flight(origin_code);
CREATE INDEX ix_ff_route   ON fact_flight(route);
