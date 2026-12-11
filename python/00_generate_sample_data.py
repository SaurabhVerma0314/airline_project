"""
00_generate_sample_data.py
--------------------------
Generates a SYNTHETIC flight-delay dataset that mirrors the column layout of the
public "2015 Flight Delays and Cancellations" (US DOT / Kaggle) file, so the rest
of the pipeline can be built and tested offline.

To use the REAL dataset instead: download flights.csv, airlines.csv, airports.csv
from Kaggle (usdot/flight-delays) and drop them in data/raw/ with the same names.
Nothing else in the pipeline needs to change.

Deliberately injected problems (so the cleaning step has something real to catch):
  * cancelled flights with no departure/arrival times      (natural, ~1.5 %)
  * diverted flights with no arrival delay                  (natural, ~0.25 %)
  * early departures/arrivals -> negative delays            (natural, valid)
  * overnight flights (arrival clock time < departure)      (natural)
  * exact duplicate rows                                    (injected, 0.3 %)
  * missing AIRLINE code                                    (injected, 0.05 %)
  * impossible delay values (> 1,500 min)                   (injected, 0.02 %)
  * non-cancelled flight with missing ARRIVAL_DELAY         (injected, 0.1 %)
  * ORIGIN == DESTINATION                                   (injected, 0.03 %)
  * time value 2400 (invalid HHMM)                          (injected, 0.05 %)
  * delay column that disagrees with the clock times        (injected, 0.1 %)
"""
import numpy as np
import pandas as pd
from pathlib import Path

RNG = np.random.default_rng(42)
OUT = Path(__file__).resolve().parents[1] / "data" / "raw"
OUT.mkdir(parents=True, exist_ok=True)
N = 250_000

# ---- reference data (real IATA codes / names; statistics below are synthetic) ----
airlines = pd.DataFrame({
    "IATA_CODE": ["AA", "AS", "B6", "DL", "EV", "F9", "HA", "MQ", "NK", "OO", "UA", "US", "VX", "WN"],
    "AIRLINE": ["American Airlines Inc.", "Alaska Airlines Inc.", "JetBlue Airways", "Delta Air Lines Inc.",
                "Atlantic Southeast Airlines", "Frontier Airlines Inc.", "Hawaiian Airlines Inc.",
                "American Eagle Airlines Inc.", "Spirit Air Lines", "Skywest Airlines Inc.",
                "United Air Lines Inc.", "US Airways Inc.", "Virgin America", "Southwest Airlines Co."],
})
# (share of flights, mean-delay shift in min, extra cancel prob)
air_par = {"AA": (.09, 1, .004), "AS": (.03, -3, .000), "B6": (.05, 5, .004), "DL": (.14, -2, .000),
           "EV": (.09, 3, .012), "F9": (.01, 6, .003), "HA": (.01, -5, .000), "MQ": (.05, 5, .025),
           "NK": (.02, 5, .002), "OO": (.10, 1, .006), "UA": (.09, 3, .005), "US": (.07, -1, .002),
           "VX": (.01, 1, .001), "WN": (.24, 0, .003)}

ap = [  # code, name, city, state, lat, lon, weight, congestion
    ("ATL", "Hartsfield-Jackson Atlanta International Airport", "Atlanta", "GA", 33.64, -84.43, 10, 1.0),
    ("ORD", "Chicago O'Hare International Airport", "Chicago", "IL", 41.98, -87.90, 9, 2.4),
    ("DFW", "Dallas/Fort Worth International Airport", "Dallas-Fort Worth", "TX", 32.90, -97.04, 8, 1.2),
    ("DEN", "Denver International Airport", "Denver", "CO", 39.86, -104.67, 7, 1.4),
    ("LAX", "Los Angeles International Airport", "Los Angeles", "CA", 33.94, -118.41, 8, 1.0),
    ("SFO", "San Francisco International Airport", "San Francisco", "CA", 37.62, -122.38, 5, 2.0),
    ("PHX", "Phoenix Sky Harbor International Airport", "Phoenix", "AZ", 33.43, -112.01, 5, 0.6),
    ("IAH", "George Bush Intercontinental Airport", "Houston", "TX", 29.98, -95.34, 5, 1.1),
    ("LAS", "McCarran International Airport", "Las Vegas", "NV", 36.08, -115.15, 5, 0.8),
    ("MSP", "Minneapolis-Saint Paul International Airport", "Minneapolis", "MN", 44.88, -93.22, 4, 0.9),
    ("DTW", "Detroit Metropolitan Airport", "Detroit", "MI", 42.21, -83.35, 4, 1.0),
    ("BOS", "Gen. Edward Lawrence Logan International Airport", "Boston", "MA", 42.36, -71.01, 4, 1.8),
    ("EWR", "Newark Liberty International Airport", "Newark", "NJ", 40.69, -74.17, 4, 3.0),
    ("JFK", "John F. Kennedy International Airport", "New York", "NY", 40.64, -73.78, 4, 2.6),
    ("LGA", "LaGuardia Airport", "New York", "NY", 40.78, -73.87, 4, 2.8),
    ("PHL", "Philadelphia International Airport", "Philadelphia", "PA", 39.87, -75.24, 3, 1.9),
    ("CLT", "Charlotte Douglas International Airport", "Charlotte", "NC", 35.21, -80.94, 4, 0.9),
    ("MCO", "Orlando International Airport", "Orlando", "FL", 28.43, -81.31, 4, 0.9),
    ("MIA", "Miami International Airport", "Miami", "FL", 25.79, -80.29, 3, 1.1),
    ("SEA", "Seattle-Tacoma International Airport", "Seattle", "WA", 47.45, -122.31, 4, 0.9),
    ("SLC", "Salt Lake City International Airport", "Salt Lake City", "UT", 40.79, -111.98, 3, 0.4),
    ("BWI", "Baltimore/Washington International Airport", "Baltimore", "MD", 39.18, -76.67, 3, 0.8),
    ("DCA", "Ronald Reagan Washington National Airport", "Washington", "DC", 38.85, -77.04, 3, 1.3),
    ("SAN", "San Diego International Airport", "San Diego", "CA", 32.73, -117.19, 3, 0.7),
    ("HNL", "Honolulu International Airport", "Honolulu", "HI", 21.32, -157.92, 2, 0.2),
    ("ANC", "Ted Stevens Anchorage International Airport", "Anchorage", "AK", 61.17, -150.00, 1, 0.2),
    ("PDX", "Portland International Airport", "Portland", "OR", 45.59, -122.60, 2, 0.8),
    ("STL", "Lambert-St. Louis International Airport", "St. Louis", "MO", 38.75, -90.37, 2, 0.8),
    ("MDW", "Chicago Midway International Airport", "Chicago", "IL", 41.79, -87.75, 3, 1.7),
    ("TPA", "Tampa International Airport", "Tampa", "FL", 27.98, -82.53, 3, 0.7),
]
airports = pd.DataFrame(ap, columns=["IATA_CODE", "AIRPORT", "CITY", "STATE", "LATITUDE", "LONGITUDE", "W", "C"])
codes = airports.IATA_CODE.to_numpy()
w = airports.W.to_numpy(float); w /= w.sum()
cong = dict(zip(airports.IATA_CODE, airports.C))
lat = dict(zip(airports.IATA_CODE, airports.LATITUDE)); lon = dict(zip(airports.IATA_CODE, airports.LONGITUDE))


def hav(a, b):
    la1, lo1, la2, lo2 = map(np.radians, [lat[a], lon[a], lat[b], lon[b]])
    d = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
    return 3959 * 2 * np.arcsin(np.sqrt(d))


# ---- flights ----
al = RNG.choice(airlines.IATA_CODE, N, p=np.array([air_par[a][0] for a in airlines.IATA_CODE]) / sum(v[0] for v in air_par.values()))
orig = RNG.choice(codes, N, p=w)
dest = RNG.choice(codes, N, p=w)
same = orig == dest
while same.any():
    dest[same] = RNG.choice(codes, same.sum(), p=w)
    same = orig == dest

# dates: full year 2015, slightly lower volume on Saturdays
days = pd.date_range("2015-01-01", "2015-12-31")
dw = np.where(days.dayofweek == 5, .85, 1.0)
d = RNG.choice(days, N, p=dw / dw.sum())
dt = pd.DatetimeIndex(d)
month = dt.month.to_numpy()

pair_dist = {}
dist = np.empty(N, int)
for i, (o, de) in enumerate(zip(orig, dest)):
    k = (o, de)
    if k not in pair_dist:
        pair_dist[k] = int(round(hav(o, de)))
    dist[i] = pair_dist[k]

hour = RNG.choice(np.arange(5, 23), N, p=(lambda a: a / a.sum())(np.array([2, 7, 8, 8, 7, 7, 7, 7, 7, 7, 7, 7, 6, 5, 4, 3, 2, 1.5])))
minute = RNG.integers(0, 60, N)
sched_dep_min = hour * 60 + minute
elapsed = (dist / 7.6 + 32 + RNG.normal(0, 4, N)).round().astype(int).clip(35)
sched_arr_min = (sched_dep_min + elapsed) % 1440
overnight_true = (sched_dep_min + elapsed) >= 1440

# delay model
season = np.where(np.isin(month, [6, 7, 8]), 5, np.where(np.isin(month, [12, 1, 2]), 3, 0))
shift = np.array([air_par[a][1] for a in al]) + season + np.array([cong[o] for o in orig]) * 2.2 + (hour - 12).clip(0) * 0.9
is_late = RNG.random(N) < (0.20 + 0.012 * shift.clip(-5, 25))
dep_delay = np.where(is_late, RNG.exponential(32, N) + 8, RNG.normal(-4, 5, N)).round().astype(int)
dep_delay = np.where(RNG.random(N) < 0.003, dep_delay + RNG.integers(300, 900, N), dep_delay)  # rare long delays
arr_delay = (dep_delay + RNG.normal(-4, 9, N)).round().astype(int)

# cancellations
p_cancel = np.array([air_par[a][2] for a in al]) + np.where(np.isin(month, [1, 2]), .018, .004) \
           + np.array([cong[o] for o in orig]) * .002
cancelled = RNG.random(N) < p_cancel
diverted = (~cancelled) & (RNG.random(N) < .0025)
reason = np.where(cancelled, RNG.choice(["A", "B", "C", "D"], N, p=[.30, .50, .19, .01]), None)
reason = np.where(cancelled & np.isin(month, [1, 2]), RNG.choice(["A", "B", "C"], N, p=[.12, .82, .06]), reason)

# clock times (HHMM)
def hhmm(m):
    m = np.asarray(m) % 1440
    return (m // 60) * 100 + (m % 60)

dep_act = (sched_dep_min + dep_delay) % 1440
arr_act = (sched_arr_min + arr_delay) % 1440

df = pd.DataFrame({
    "YEAR": 2015, "MONTH": month, "DAY": dt.day, "DAY_OF_WEEK": dt.dayofweek + 1,
    "AIRLINE": al, "FLIGHT_NUMBER": RNG.integers(1, 7000, N),
    "TAIL_NUMBER": ["N" + str(x) for x in RNG.integers(100, 999, N)],
    "ORIGIN_AIRPORT": orig, "DESTINATION_AIRPORT": dest,
    "SCHEDULED_DEPARTURE": hhmm(sched_dep_min), "DEPARTURE_TIME": hhmm(dep_act).astype(float),
    "DEPARTURE_DELAY": dep_delay.astype(float),
    "SCHEDULED_TIME": elapsed.astype(float),
    "SCHEDULED_ARRIVAL": hhmm(sched_arr_min), "ARRIVAL_TIME": hhmm(arr_act).astype(float),
    "ARRIVAL_DELAY": arr_delay.astype(float),
    "DISTANCE": dist, "DIVERTED": diverted.astype(int), "CANCELLED": cancelled.astype(int),
    "CANCELLATION_REASON": reason,
})

# cause split for delays >= 15 min (DOT only records causes for arrivals >= 15 min late)
causes = ["AIR_SYSTEM_DELAY", "SECURITY_DELAY", "AIRLINE_DELAY", "LATE_AIRCRAFT_DELAY", "WEATHER_DELAY"]
for c in causes:
    df[c] = np.nan
late = (df.ARRIVAL_DELAY >= 15) & (df.CANCELLED == 0) & (df.DIVERTED == 0)
nl = late.sum()
props = RNG.dirichlet([2.0, 0.05, 3.0, 3.5, 0.8], nl)
vals = (props * df.loc[late, "ARRIVAL_DELAY"].to_numpy()[:, None]).round()
vals[:, 2] += df.loc[late, "ARRIVAL_DELAY"].to_numpy() - vals.sum(axis=1)  # keep exact sum
for j, c in enumerate(causes):
    df.loc[late, c] = vals[:, j]

# cancelled / diverted rows: blank out actuals
cn = df.CANCELLED == 1
df.loc[cn, ["DEPARTURE_TIME", "DEPARTURE_DELAY", "ARRIVAL_TIME", "ARRIVAL_DELAY"]] = np.nan
dv = df.DIVERTED == 1
df.loc[dv, ["ARRIVAL_TIME", "ARRIVAL_DELAY"]] = np.nan

# ---- inject quality problems ----
def pick(frac, mask=None):
    idx = df.index if mask is None else df.index[mask]
    return RNG.choice(idx, max(1, int(N * frac)), replace=False)

df.loc[pick(.0005), "AIRLINE"] = np.nan
i = pick(.0002, (df.CANCELLED == 0) & (df.DIVERTED == 0)); df.loc[i, "ARRIVAL_DELAY"] = RNG.integers(1600, 2400, len(i))
i = pick(.001, (df.CANCELLED == 0) & (df.DIVERTED == 0)); df.loc[i, "ARRIVAL_DELAY"] = np.nan
i = pick(.0003); df.loc[i, "DESTINATION_AIRPORT"] = df.loc[i, "ORIGIN_AIRPORT"]
i = pick(.0005, (df.CANCELLED == 0) & (df.DIVERTED == 0)); df.loc[i, "ARRIVAL_TIME"] = 2400
i = pick(.001, (df.CANCELLED == 0) & (df.DIVERTED == 0)); df.loc[i, "ARRIVAL_TIME"] = (df.loc[i, "ARRIVAL_TIME"] + 300) % 2400 // 1
dups = df.sample(int(N * .003), random_state=1)
df = pd.concat([df, dups], ignore_index=True).sample(frac=1, random_state=7).reset_index(drop=True)

df.to_csv(OUT / "flights.csv", index=False)
airlines.to_csv(OUT / "airlines.csv", index=False)
airports.drop(columns=["W", "C"]).to_csv(OUT / "airports.csv", index=False)
print(f"flights.csv : {len(df):,} rows | airlines.csv : {len(airlines)} | airports.csv : {len(airports)}")
