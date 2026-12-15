"""Builds notebooks/03_consolidate_load.ipynb (Task 3: Consolidation and Loading)."""
import nbformat as nbf
from pathlib import Path

C = []
md = lambda s: C.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: C.append(nbf.v4.new_code_cell(s.strip()))

md(r"""
# Task 3: Data Consolidation and Loading (L)
Input: the four cleaned source tables from Task 2 (`staging/clean_*.pkl`). They already share the same 49 columns, units, timestamp format and category labels.

Steps:
1. Combine all sources into **one consolidated DataFrame**.
2. Check that column names, data types, units and categories are consistent.
3. **Match the same earthquake across catalogues.** USGS, EMSC, Kaggle and NOAA often report the same physical event, so cross-source duplicates are linked and one master record per real earthquake is kept. NOAA's deaths and damage are merged onto that record.
4. Verify accuracy and completeness.
5. **Load** into a SQLite database (`database/earthquakes.db`).
6. **Retrieve** with SQL to prove the load worked.
7. Save the final dataset as **CSV and Parquet**.
""")
code(r"""
import sqlite3
import numpy as np
import pandas as pd
from pathlib import Path

pd.set_option("display.max_columns", 40)
pd.set_option("display.width", 200)

BASE = Path(r"D:\PROJECTS\BDA_CCP")
STAGING = BASE / "staging"
DB_DIR, OUT = BASE / "database", BASE / "outputs" / "consolidated"
DB_DIR.mkdir(exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)

clean = {s: pd.read_pickle(STAGING / f"clean_{s}.pkl") for s in ["usgs", "kaggle", "emsc", "noaa"]}
for s, d in clean.items():
    print(f"{s:7s} {d.shape}")
""")

md(r"""
## 1. Combine all sources into one DataFrame
""")
code(r"""
same_cols = all(list(d.columns) == list(clean["usgs"].columns) for d in clean.values())
same_types = all((d.dtypes.astype(str) == clean["usgs"].dtypes.astype(str)).all() for d in clean.values())
print("Same column names in all sources:", same_cols, "| same data types:", same_types)

records = pd.concat(clean.values(), ignore_index=True)
records.insert(0, "record_id", np.arange(1, len(records) + 1))
print("Consolidated source records:", records.shape)
records["source"].value_counts()
""")

md(r"""
## 2. Consistency check: units and categories
""")
code(r"""
display(records.groupby("source")[["depth_km", "magnitude"]].agg(["min", "max"]).round(1))
for col in ["magnitude_type", "event_type", "review_status", "time_precision", "magnitude_class", "depth_class"]:
    print(f"{col:16s}", sorted(records[col].dropna().unique()))
print("Timezone of event_time_utc:", records["event_time_utc"].dt.tz)
""")

md(r"""
## 3. Matching the same earthquake across catalogues
Two records from **different** sources are treated as the same earthquake when all of these hold:

| Check | Tolerance |
|---|---|
| origin time | within 120 s (1 hour if NOAA gives only the hour, 1 day if only the date) |
| epicentre distance | within 100 km (haversine) |
| magnitude difference | at most 1.0 (when both have a magnitude) |

Linked records are grouped with a union-find structure, so A = B and B = C put A, B and C in one group. Each group becomes **one event**. The master record comes from the most detailed catalogue, in priority order **USGS â†’ EMSC â†’ Kaggle â†’ NOAA**, and NOAA's impact columns (deaths, injuries, damage, houses, tsunami) are merged onto it.
""")
code(r"""
TOL = {"second": 120, "minute": 120, "hour": 3600, "day": 86400}

def haversine_km(lat1, lon1, lat2, lon2):
    p1, p2 = np.radians(lat1), np.radians(lat2)
    a = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(np.radians(lon2 - lon1) / 2) ** 2
    return 6371.0088 * 2 * np.arcsin(np.sqrt(a))

r = records.sort_values("event_time_utc").reset_index(drop=True)
t = r["event_time_utc"].astype("int64").values / 1e9
tol = r["time_precision"].map(TOL).values
lat, lon, mag, src = r["latitude"].values, r["longitude"].values, r["magnitude"].values, r["source"].values

parent = np.arange(len(r))
def find(i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]; i = parent[i]
    return i

links, MAX_TOL = 0, max(TOL.values())
for i in range(len(r)):
    j = i + 1
    while j < len(r) and t[j] - t[i] <= MAX_TOL:
        if src[i] != src[j] and t[j] - t[i] <= max(tol[i], tol[j]) \
           and haversine_km(lat[i], lon[i], lat[j], lon[j]) <= 100 \
           and (np.isnan(mag[i]) or np.isnan(mag[j]) or abs(mag[i] - mag[j]) <= 1.0):
            a, b = find(i), find(j)
            if a != b: parent[b] = a; links += 1
        j += 1

r["event_group"] = [find(i) for i in range(len(r))]
group_ids = {g: k + 1 for k, g in enumerate(pd.unique(r["event_group"]))}
r["event_id"] = r["event_group"].map(group_ids)
r = r.drop(columns="event_group")

grp = r.groupby("event_id")["source"]
r["n_sources"] = r["event_id"].map(grp.nunique())
print(f"Cross-source links made: {links:,}")
print(f"Source records: {len(r):,}  ->  unique earthquakes: {r['event_id'].nunique():,}")
r.groupby("event_id")["source"].agg(lambda s: "+".join(sorted(set(s)))).value_counts().head(10).to_frame("events")
""")
code(r"""
# Example: one earthquake reported by several catalogues (2005 Kashmir earthquake)
kashmir = r[(r["event_time_utc"].dt.date == pd.Timestamp("2005-10-08").date()) & (r["magnitude"] >= 7)]["event_id"].iloc[0]
r[r["event_id"] == kashmir][["event_id", "source", "source_event_id", "event_time_iso", "latitude", "longitude",
                             "depth_km", "magnitude", "magnitude_type", "deaths"]]
""")

md(r"""
### Build one master record per earthquake
""")
code(r"""
PRIORITY = {"USGS": 1, "EMSC": 2, "Kaggle": 3, "NOAA": 4}
IMPACT = ["deaths", "injuries", "damage_musd", "houses_destroyed", "houses_damaged", "damage_level", "casualties"]

r["source_priority"] = r["source"].map(PRIORITY)
master = (r.sort_values(["event_id", "source_priority"])
            .drop_duplicates("event_id", keep="first").set_index("event_id"))

noaa_impact = (r[r["source"] == "NOAA"].sort_values("event_id")
                 .drop_duplicates("event_id").set_index("event_id")[IMPACT + ["tsunami", "mmi"]])
master[IMPACT] = noaa_impact[IMPACT].reindex(master.index)
master["tsunami"] = noaa_impact["tsunami"].reindex(master.index).fillna(master["tsunami"])
master["mmi"] = master["mmi"].fillna(noaa_impact["mmi"].reindex(master.index))
master["has_impact_data"] = master.index.isin(noaa_impact.index)
master["sources"] = r.groupby("event_id")["source"].agg(lambda s: "+".join(sorted(set(s))))
master["source_ids"] = r.groupby("event_id")["source_event_id"].agg(lambda s: "|".join(s))
master["primary_source"] = master.pop("source")
master = master.drop(columns=["record_id", "source_priority", "source_event_id"]).reset_index()

FINAL_COLS = ["event_id", "event_time_utc", "event_time_iso", "time_precision", "year", "month", "hour_utc",
              "decade", "season", "latitude", "longitude", "depth_km", "depth_class", "magnitude", "magnitude_type",
              "magnitude_class", "energy_joules", "magnitude_scaled", "depth_scaled", "event_type", "review_status",
              "in_study_region", "nearest_city", "province", "country_code", "city_population",
              "distance_to_city_km", "place_raw", "has_impact_data", "deaths", "injuries", "casualties",
              "damage_musd", "houses_destroyed", "houses_damaged", "damage_level", "tsunami", "mmi",
              "primary_source", "sources", "n_sources", "source_ids", "quality_ok"]
events = master[FINAL_COLS].sort_values("event_time_utc").reset_index(drop=True)
print("Consolidated earthquake dataset:", events.shape)
events.head()
""")

md(r"""
## 4. Verify accuracy and completeness
""")
code(r"""
checks = {
    "every source record belongs to exactly one event": r["event_id"].notna().all(),
    "event_id is unique in the final table": events["event_id"].is_unique,
    "no event lost (events == unique groups)": len(events) == r["event_id"].nunique(),
    "all NOAA impact records carried over": events["has_impact_data"].sum() == r.loc[r.source == "NOAA", "event_id"].nunique(),
    "latitude within -90..90": events["latitude"].between(-90, 90).all(),
    "longitude within -180..180": events["longitude"].between(-180, 180).all(),
    "depth within 0..700 km (or missing)": events["depth_km"].dropna().between(0, 700).all(),
    "magnitude within 0..10 (or missing)": events["magnitude"].dropna().between(0, 10).all(),
    "all timestamps UTC and not missing": str(events["event_time_utc"].dt.tz) == "UTC" and events["event_time_utc"].notna().all(),
}
for k, v in checks.items():
    print(("PASS " if v else "FAIL ") + k)
assert all(checks.values())
""")
code(r"""
completeness = (events.notna().mean() * 100).round(1)
completeness[completeness < 100].sort_values().to_frame("% filled")
""")
md(r"""
The missing values that remain are expected. Impact fields only exist for the events NOAA recorded as damaging, and `place_raw` is only provided by USGS, EMSC and NOAA.
""")

md(r"""
## 5. Load into the database (SQLite)
Two tables are created:
* **`earthquake_events`**: the consolidated dataset, one row per real earthquake (primary key `event_id`)
* **`source_records`**: every cleaned source record, with `event_id` as a foreign key, so each master record can be traced back to its sources

Timestamps are stored as ISO 8601 UTC text, booleans as 0/1. Indexes are added on time, region and magnitude for fast retrieval.
""")
code(r"""
DB = DB_DIR / "earthquakes.db"
if DB.exists(): DB.unlink()

def for_sql(df):
    out = df.copy()
    out["event_time_utc"] = out["event_time_iso"]
    for c in out.select_dtypes("bool").columns: out[c] = out[c].astype(int)
    return out

events_sql = for_sql(events)
src_cols = ["record_id", "event_id", "source", "source_event_id", "event_time_iso", "latitude", "longitude",
            "depth_km", "magnitude", "magnitude_type_raw", "magnitude_type", "review_status", "place_raw", "quality_ok"]
records_sql = for_sql(r)[src_cols]

with sqlite3.connect(DB) as con:
    cols = ", ".join(f'"{c}"' for c in events_sql.columns)
    con.execute(f'CREATE TABLE earthquake_events ({cols}, PRIMARY KEY (event_id))')
    events_sql.to_sql("earthquake_events", con, if_exists="append", index=False)
    con.execute('''CREATE TABLE source_records (record_id INTEGER PRIMARY KEY, event_id INTEGER REFERENCES earthquake_events(event_id),
                   source TEXT, source_event_id TEXT, event_time_iso TEXT, latitude REAL, longitude REAL, depth_km REAL,
                   magnitude REAL, magnitude_type_raw TEXT, magnitude_type TEXT, review_status TEXT, place_raw TEXT, quality_ok INTEGER)''')
    records_sql.to_sql("source_records", con, if_exists="append", index=False)
    con.execute("CREATE INDEX idx_events_time ON earthquake_events(event_time_utc)")
    con.execute("CREATE INDEX idx_events_region ON earthquake_events(in_study_region, country_code, province)")
    con.execute("CREATE INDEX idx_events_mag ON earthquake_events(magnitude)")
    con.execute("CREATE INDEX idx_records_event ON source_records(event_id)")
print("Loaded into", DB, f"({DB.stat().st_size/1e6:.1f} MB)")
""")

md(r"""
## 6. Retrieve from the database to verify the load
""")
code(r"""
con = sqlite3.connect(DB)
print(pd.read_sql("SELECT name, type FROM sqlite_master WHERE type IN ('table','index') ORDER BY type, name", con))
counts = pd.read_sql('''SELECT (SELECT COUNT(*) FROM earthquake_events) AS events_in_db,
                               (SELECT COUNT(*) FROM source_records)    AS source_records_in_db''', con)
counts["events_in_dataframe"], counts["records_in_dataframe"] = len(events), len(r)
counts
""")
code(r"""
# Round-trip check: the data read back equals the data written
back = pd.read_sql("SELECT * FROM earthquake_events ORDER BY event_id", con)
written = events_sql.sort_values("event_id").reset_index(drop=True)
numeric = ["latitude", "longitude", "depth_km", "magnitude", "deaths", "damage_musd"]
print("Same rows and columns:", back.shape == written.shape)
print("Numeric values identical:", np.allclose(back[numeric].fillna(-1), written[numeric].fillna(-1)))
print("Timestamps identical:", (back["event_time_iso"] == written["event_time_iso"]).all())
""")
code(r"""
# Retrieval query 1: strongest earthquakes in Pakistan with their impact
pd.read_sql('''
    SELECT event_time_iso, magnitude, depth_km, nearest_city, province, deaths, damage_musd, sources
    FROM earthquake_events
    WHERE country_code = 'PK' AND in_study_region = 1
    ORDER BY magnitude DESC LIMIT 8''', con)
""")
code(r"""
# Retrieval query 2: join back to the source records (traceability)
pd.read_sql('''
    SELECT e.event_id, e.event_time_iso, e.magnitude AS master_mag, s.source, s.source_event_id, s.magnitude AS source_mag
    FROM earthquake_events e JOIN source_records s ON s.event_id = e.event_id
    WHERE e.n_sources >= 3 ORDER BY e.magnitude DESC, s.source LIMIT 9''', con)
""")
code(r"""
# Retrieval query 3: events per province of Pakistan (aggregated in SQL)
pd.read_sql('''
    SELECT province, COUNT(*) AS events, ROUND(AVG(magnitude), 2) AS avg_mag, MAX(magnitude) AS max_mag,
           SUM(COALESCE(deaths, 0)) AS deaths
    FROM earthquake_events WHERE country_code = 'PK' AND in_study_region = 1
    GROUP BY province ORDER BY events DESC''', con)
""")

md(r"""
## 7. Save the final consolidated dataset (CSV and Parquet)
""")
code(r"""
con.close()
events.to_csv(OUT / "earthquakes_consolidated.csv", index=False)
events.to_parquet(OUT / "earthquakes_consolidated.parquet", index=False,
                  coerce_timestamps="us", allow_truncated_timestamps=True)   # microseconds: readable by Spark
for_sql(r).to_csv(OUT / "source_records.csv", index=False)
check = pd.read_parquet(OUT / "earthquakes_consolidated.parquet")
print("Parquet read back:", check.shape, "| dtypes kept, e.g. event_time_utc:", check["event_time_utc"].dtype)
sorted((p.name, f"{p.stat().st_size/1e6:.1f} MB") for p in OUT.iterdir())
""")

md(r"""
## How the pipeline handles variation between the sources
| Variation | Example | Handled by |
|---|---|---|
| **Format** | nested JSON, flat CSV, namespaced XML, SQL tables, Excel | a format-specific reader per source (Task 1), then one common schema (Task 2) |
| **Structure** | coordinates in an array (USGS), date split over 2 or 6 columns (Kaggle, NOAA) | flattening and assembling into the same columns |
| **Units** | EMSC depth in metres, the others in km | converted to km before combining |
| **Timestamps** | epoch ms, MM/DD/YYYY + time, ISO `Z`, split numeric fields | all converted to timezone-aware UTC and ISO 8601 text; precision recorded |
| **Categories** | 24 spellings of magnitude type | mapped to 6 standard labels |
| **Same event in many sources** | USGS + EMSC + Kaggle + NOAA for one earthquake | time, distance and magnitude matching; one master record; impact merged |
""")

nb = nbf.v4.new_notebook()
nb["cells"] = C
nb["metadata"]["kernelspec"] = {"name": "bda_ccp", "display_name": "Python (BDA_CCP)", "language": "python"}
out = Path(r"D:\PROJECTS\BDA_CCP\notebooks\03_consolidate_load.ipynb")
nbf.write(nb, out)
print("wrote", out)
