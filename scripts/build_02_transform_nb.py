"""Builds notebooks/02_transform.ipynb (Task 2: Data Transformation)."""
import nbformat as nbf
from pathlib import Path

C = []
md = lambda s: C.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: C.append(nbf.v4.new_code_cell(s.strip()))

md(r"""
# Task 2: Data Transformation (T), Cleaning and Processing
This notebook starts from the raw tables that Task 1 saved in `staging/` (exactly as extracted) and turns every source into the **same clean, standardised structure**.

| Step | What is done |
|---|---|
| A. Data cleaning | missing values, duplicates, incomplete/incorrect records, invalid values |
| B. Normalisation | one common schema, snake_case column names, consistent data types, min-max scaling |
| E. Units | all depths in **km**, damage in **USD millions**, magnitudes on the magnitude scale |
| F. Timestamps | every source converted to **ISO 8601 in UTC** |
| G. Categories | magnitude types, event types and review status mapped to standard labels |
| H. Validation | range checks; bad records flagged or removed |
| D. Feature engineering | magnitude/depth classes, energy, decade, season, nearest city and province |
| C / I. Aggregation | GeoNames merge, summary statistics and grouped totals, averages, minimums and maximums |

The cleaned tables are saved to `staging/clean_*.pkl` for Task 3 (consolidation and loading).
""")

code(r"""
import numpy as np
import pandas as pd
from pathlib import Path

pd.set_option("display.max_columns", 40)
pd.set_option("display.width", 200)

BASE = Path(r"D:\PROJECTS\BDA_CCP")
STAGING = BASE / "staging"
OUT = BASE / "outputs" / "task2"
OUT.mkdir(parents=True, exist_ok=True)

usgs   = pd.read_pickle(STAGING / "usgs_raw.pkl")
kaggle = pd.read_pickle(STAGING / "kaggle_raw.pkl")
emsc   = pd.read_pickle(STAGING / "emsc_raw.pkl")
noaa   = pd.read_pickle(STAGING / "noaa_raw.pkl")
cities = pd.read_pickle(STAGING / "geonames_cities_raw.pkl")
admin1 = pd.read_pickle(STAGING / "geonames_admin1_raw.pkl")

for n, d in [("usgs", usgs), ("kaggle", kaggle), ("emsc", emsc), ("noaa", noaa), ("cities", cities), ("admin1", admin1)]:
    print(f"{n:7s} {d.shape}")
""")

# ---------------------------------------------------------------- A. CLEANING
md(r"""
## A. Data cleaning
### A1. Missing values: identify
The share of missing values per column shows which attributes are usable. Columns that are mostly empty (for example Kaggle's error columns, or NOAA's *Missing* columns) cannot support analysis.
""")
code(r"""
def missing_report(df, name, top=10):
    m = df.isna().mean().mul(100).round(1)
    m = m[m > 0].sort_values(ascending=False)
    print(f"{name}: {len(m)} of {df.shape[1]} columns have missing values")
    return m.head(top).to_frame("% missing")

display(missing_report(kaggle, "Kaggle"))
display(missing_report(emsc, "EMSC"))
display(missing_report(noaa, "NOAA", top=15))
print("USGS core columns missing:", usgs[["id","properties.time","properties.mag","geometry.lat","geometry.lon","geometry.depth_km"]].isna().sum().sum())
""")
md(r"""
**How missing values are handled**

| Case | Decision | Reason |
|---|---|---|
| Columns more than 80 % empty (Kaggle error/station columns, NOAA *Missing*, *Vol*) | not carried into the common schema | too sparse to analyse |
| Kaggle `Magnitude Type` (3 rows) | label `Unknown` | the magnitude value itself is present |
| NOAA `Hr/Mn/Sec` missing | filled with 0, and `time_precision` records whether the time is exact to the second, hour or day | keeps the event without inventing accuracy |
| NOAA `Mag` (11) / depth (41) missing | left empty (NaN) and flagged | imputing a magnitude would distort the analysis |
| NOAA deaths, injuries, damage missing | left empty, **not** 0 | in NOAA, missing means *unknown*, not *none* |
| EMSC `used_station_count` missing | left empty | quality metadata only |
""")

md(r"""
### A2. Duplicate records
""")
code(r"""
print("USGS duplicate ids         :", usgs["id"].duplicated().sum())
print("Kaggle duplicate IDs       :", kaggle["ID"].duplicated().sum(), "| fully identical rows:", kaggle.duplicated().sum())
print("NOAA fully identical rows  :", noaa.duplicated().sum())
dup_emsc = emsc["event_public_id"].duplicated(keep="first")
print("EMSC duplicate event ids   :", dup_emsc.sum(),
      "| identical apart from source file:", emsc.drop(columns="source_file").duplicated().sum())

emsc = emsc[~dup_emsc].reset_index(drop=True)
print("EMSC after removing duplicates:", emsc.shape)
""")
md(r"""
The two EMSC downloads overlap during 2018, so **93 events were exported twice**. These rows are identical except for the file name, so the second copy is dropped. The other sources have no duplicates inside themselves. Duplicates *between* catalogues (the same earthquake reported by USGS, EMSC and Kaggle) are a matching problem, which is handled during consolidation in Task 3.
""")

# ---------------------------------------------------------------- B/E/F: common schema
md(r"""
## B, E, F. Normalisation to a common schema, unit standardisation and timestamp standardisation
Each source is mapped onto the **same columns with the same names, types and units**:

| Column | Type | Unit / format |
|---|---|---|
| `source`, `source_event_id` | text | |
| `event_time_utc` | datetime (UTC) | ISO 8601 `YYYY-MM-DDTHH:MM:SS.sssZ` in `event_time_iso` |
| `time_precision` | text | `second` / `minute` / `hour` / `day` |
| `latitude`, `longitude` | float | decimal degrees |
| `depth_km` | float | **kilometres** (EMSC metres Ã· 1000) |
| `magnitude`, `magnitude_type_raw` | float, text | |
| `event_type_raw`, `review_status_raw`, `place_raw` | text | |
| `deaths`, `injuries`, `damage_musd`, `houses_destroyed`, `houses_damaged`, `tsunami`, `mmi`, `damage_level` | numeric | NOAA only (USD millions, counts) |

**Timestamp conversions:**
* USGS: Unix epoch **milliseconds**, converted with `pd.to_datetime(unit="ms", utc=True)`
* Kaggle: `MM/DD/YYYY` + `HH:MM:SS` in two columns. The 3 rows that hold a full ISO string are parsed separately.
* EMSC: ISO 8601 with `Z`, parsed directly as UTC
* NOAA: six numeric columns (`Yearâ€¦Sec`) assembled into one timestamp, with missing parts set to 0 and recorded in `time_precision`
""")
code(r"""
COLUMNS = ["source", "source_event_id", "event_time_utc", "time_precision", "latitude", "longitude",
           "depth_km", "magnitude", "magnitude_type_raw", "event_type_raw", "review_status_raw", "place_raw",
           "deaths", "injuries", "damage_musd", "houses_destroyed", "houses_damaged", "tsunami", "mmi", "damage_level"]

def to_schema(df):
    for c in COLUMNS:
        if c not in df: df[c] = np.nan
    df = df[COLUMNS].copy()
    num = ["latitude", "longitude", "depth_km", "magnitude", "deaths", "injuries", "damage_musd",
           "houses_destroyed", "houses_damaged", "tsunami", "mmi", "damage_level"]
    df[num] = df[num].astype("float64")                       # same numeric type in every source
    txt = [c for c in COLUMNS if c not in num + ["event_time_utc"]]
    df[txt] = df[txt].astype(object)                           # same text type in every source
    return df

# ---- USGS (epoch ms -> UTC)
u = pd.DataFrame({
    "source": "USGS",
    "source_event_id": usgs["id"],
    "event_time_utc": pd.to_datetime(usgs["properties.time"], unit="ms", utc=True),
    "time_precision": "second",
    "latitude": usgs["geometry.lat"], "longitude": usgs["geometry.lon"],
    "depth_km": usgs["geometry.depth_km"],                       # already km
    "magnitude": usgs["properties.mag"], "magnitude_type_raw": usgs["properties.magType"],
    "event_type_raw": usgs["properties.type"], "review_status_raw": usgs["properties.status"],
    "place_raw": usgs["properties.place"],
    "tsunami": usgs["properties.tsunami"], "mmi": usgs["properties.mmi"],
})

# ---- Kaggle (MM/DD/YYYY + HH:MM:SS, plus 3 ISO rows)
iso_rows = kaggle["Date"].str.contains("T")
k_time = pd.to_datetime(kaggle["Date"] + " " + kaggle["Time"], format="%m/%d/%Y %H:%M:%S", errors="coerce", utc=True)
k_time[iso_rows] = pd.to_datetime(kaggle.loc[iso_rows, "Date"], utc=True)
k = pd.DataFrame({
    "source": "Kaggle",
    "source_event_id": kaggle["ID"],
    "event_time_utc": k_time, "time_precision": "second",
    "latitude": kaggle["Latitude"], "longitude": kaggle["Longitude"],
    "depth_km": kaggle["Depth"],                                  # already km
    "magnitude": kaggle["Magnitude"], "magnitude_type_raw": kaggle["Magnitude Type"].fillna("Unknown"),
    "event_type_raw": kaggle["Type"], "review_status_raw": kaggle["Status"], "place_raw": np.nan,
})
print("Kaggle timestamps that failed to parse:", k["event_time_utc"].isna().sum(), "| ISO rows fixed:", iso_rows.sum())

# ---- EMSC (ISO 8601 Z, depth metres -> km, text -> numbers)
e = pd.DataFrame({
    "source": "EMSC",
    "source_event_id": emsc["event_public_id"].str.replace("quakeml:eu.emsc/event/", "", regex=False),
    "event_time_utc": pd.to_datetime(emsc["origin_time"], utc=True, format="ISO8601"),
    "time_precision": "second",
    "latitude": pd.to_numeric(emsc["latitude"]), "longitude": pd.to_numeric(emsc["longitude"]),
    "depth_km": pd.to_numeric(emsc["depth_m"]) / 1000.0,       # metres -> km
    "magnitude": pd.to_numeric(emsc["magnitude"]), "magnitude_type_raw": emsc["magnitude_type"],
    "event_type_raw": "earthquake", "review_status_raw": emsc["evaluation_mode"],
    "place_raw": emsc["region"],
})

# ---- NOAA (6 columns -> one timestamp, with precision)
prec = np.select([noaa["Hr"].isna(), noaa["Mn"].isna(), noaa["Sec"].isna()], ["day", "hour", "minute"], "second")
sec = noaa["Sec"].fillna(0)
n_time = pd.to_datetime(dict(year=noaa["Year"], month=noaa["Mo"], day=noaa["Dy"],
                             hour=noaa["Hr"].fillna(0), minute=noaa["Mn"].fillna(0),
                             second=sec.astype(int)), utc=True) + pd.to_timedelta((sec % 1).round(3), unit="s")
n = pd.DataFrame({
    "source": "NOAA",
    "source_event_id": "NOAA-" + noaa.index.astype(str),      # NOAA export has no id
    "event_time_utc": n_time, "time_precision": prec,
    "latitude": noaa["Latitude"], "longitude": noaa["Longitude"],
    "depth_km": noaa["Focal Depth (km)"],
    "magnitude": noaa["Mag"], "magnitude_type_raw": "Unknown",
    "event_type_raw": "earthquake", "review_status_raw": "reviewed",
    "place_raw": noaa["Location Name"],
    "deaths": noaa["Total Deaths"].fillna(noaa["Deaths"]),
    "injuries": noaa["Total Injuries"].fillna(noaa["Injuries"]),
    "damage_musd": noaa["Total Damage ($Mil)"].fillna(noaa["Damage ($Mil)"]),
    "houses_destroyed": noaa["Total Houses Destroyed"].fillna(noaa["Houses Destroyed"]),
    "houses_damaged": noaa["Total Houses Damaged"].fillna(noaa["Houses Damaged"]),
    "tsunami": noaa["Tsu"].notna().astype(int), "mmi": noaa["MMI Int"],
    "damage_level": noaa["Total Damage Description"].fillna(noaa["Damage Description"]),
})
print("NOAA time precision:", pd.Series(prec).value_counts().to_dict())

frames = {name: to_schema(d) for name, d in [("usgs", u), ("kaggle", k), ("emsc", e), ("noaa", n)]}
for name, d in frames.items():
    d["event_time_iso"] = d["event_time_utc"].dt.strftime("%Y-%m-%dT%H:%M:%S.%f").str[:-3] + "Z"
frames["kaggle"].head(3)
""")
md(r"""
**Effect:** four structurally different sources (nested JSON, flat CSV, hierarchical XML and a spreadsheet with split dates) now share identical column names, data types and units. Every timestamp is a timezone-aware UTC value with an ISO 8601 text form. For example, EMSC depth `33000` (metres) becomes `33.0` km, which matches the other sources.
""")
code(r"""
pd.DataFrame({name: d.dtypes.astype(str) for name, d in frames.items()}).loc[
    ["event_time_utc", "latitude", "longitude", "depth_km", "magnitude", "deaths", "damage_musd"]]
""")
code(r"""
# Unit check: depth distribution per source after conversion (all km now)
pd.DataFrame({name: d["depth_km"].describe().round(1) for name, d in frames.items()})
""")

# ---------------------------------------------------------------- G. categories
md(r"""
## G. Standardising category labels
The same idea is written in many different ways across the sources. The magnitude type alone has 24 different spellings, for example `mb`, `Mb`, `MB`, `mww`, `MWW`, `mwc` and `m`.

| Standard label | Raw labels mapped to it | Meaning |
|---|---|---|
| `Mw` | mw, mww, mwc, mwb, mwr (any case) | moment magnitude, the most reliable for large events |
| `mb` | mb, Mb, MB, mblg | body-wave magnitude |
| `Ms` | ms, Ms, MS | surface-wave magnitude |
| `ML` | ml, ML | local (Richter) magnitude |
| `Md` | md, MD | duration magnitude |
| `Other` | mh | other scales |
| `Unknown` | m, missing, NOAA (no type given) | type not stated |

Event types are mapped to `earthquake`, `nuclear_explosion`, `explosion` and `rock_burst`. Review status is mapped as follows: USGS `reviewed` / Kaggle `Reviewed` / EMSC `manual` become `reviewed`, and `automatic` / `Automatic` become `automatic`.
""")
code(r"""
def std_mag_type(x):
    s = str(x).strip().lower()
    if s.startswith("mw"): return "Mw"
    if s in ("mb", "mblg"): return "mb"
    if s == "ms": return "Ms"
    if s == "ml": return "ML"
    if s == "md": return "Md"
    if s == "mh": return "Other"
    return "Unknown"

EVENT_TYPE = {"earthquake": "earthquake", "nuclear explosion": "nuclear_explosion",
              "explosion": "explosion", "rock burst": "rock_burst"}
STATUS = {"reviewed": "reviewed", "manual": "reviewed", "automatic": "automatic"}

all_raw_types = pd.concat([d["magnitude_type_raw"] for d in frames.values()])
print("Distinct raw magnitude-type labels:", all_raw_types.nunique())

for d in frames.values():
    d["magnitude_type"] = d["magnitude_type_raw"].map(std_mag_type)
    d["event_type"] = d["event_type_raw"].str.lower().map(EVENT_TYPE).fillna("other")
    d["review_status"] = d["review_status_raw"].str.lower().map(STATUS).fillna("unknown")

mapping = (pd.concat(frames.values())
             .groupby(["magnitude_type", "magnitude_type_raw"]).size()
             .rename("records").reset_index())
mapping.pivot_table(index="magnitude_type", values="magnitude_type_raw", aggfunc=lambda s: ", ".join(sorted(set(s)))).join(
    mapping.groupby("magnitude_type")["records"].sum())
""")

# ---------------------------------------------------------------- H. validation
md(r"""
## H. Data validation: invalid and incorrect records
Each record is checked against physical limits:

| Rule | Valid range | Action if broken |
|---|---|---|
| latitude / longitude | âˆ’90â€¦90 / âˆ’180â€¦180 | **remove** (event cannot be placed) |
| event time | present, not in the future, not before 1900 | **remove** |
| depth | 0â€¦700 km (deepest recorded earthquakes â‰ˆ 700 km) | negative depth (point above sea level) is set to 0 km and **flagged**; depth over 700 km is set to missing and flagged |
| magnitude | 0â€¦10 | out of range is set to missing and **flagged**; missing magnitude is flagged |
| EMSC depth exactly 0 m | | **flagged** as a fixed or unknown depth |
""")
code(r"""
NOW = pd.Timestamp.now(tz="UTC")
validation_log = []
clean = {}
for name, d in frames.items():
    d = d.copy()
    bad_coord = ~d["latitude"].between(-90, 90) | ~d["longitude"].between(-180, 180) | d["latitude"].isna() | d["longitude"].isna()
    bad_time = d["event_time_utc"].isna() | (d["event_time_utc"] > NOW) | (d["event_time_utc"].dt.year < 1900)

    d["flag_negative_depth"] = d["depth_km"] < 0
    d["flag_depth_out_of_range"] = d["depth_km"] > 700
    d["flag_zero_depth"] = d["depth_km"] == 0
    d["flag_missing_depth"] = d["depth_km"].isna()
    d.loc[d["flag_negative_depth"], "depth_km"] = 0.0
    d.loc[d["flag_depth_out_of_range"], "depth_km"] = np.nan

    d["flag_invalid_magnitude"] = d["magnitude"].notna() & ~d["magnitude"].between(0, 10)
    d.loc[d["flag_invalid_magnitude"], "magnitude"] = np.nan
    d["flag_missing_magnitude"] = d["magnitude"].isna()
    d["flag_partial_time"] = d["time_precision"] != "second"

    flag_cols = [c for c in d if c.startswith("flag_")]
    d["quality_ok"] = ~d[flag_cols].any(axis=1)
    validation_log.append({"source": name, "records_in": len(d),
                           "removed_bad_coordinates": int(bad_coord.sum()), "removed_bad_time": int(bad_time.sum()),
                           **{c: int(d[c].sum()) for c in flag_cols}})
    clean[name] = d[~(bad_coord | bad_time)].reset_index(drop=True)

vlog = pd.DataFrame(validation_log).set_index("source")
vlog["records_out"] = [len(clean[s]) for s in vlog.index]
vlog.T
""")
md(r"""
No record had impossible coordinates or a missing timestamp, so none had to be removed. The problems found were **flagged and corrected** instead. For example, Kaggle had negative depths (the event was located above the sea-level reference), EMSC had depths of exactly 0 m (depth not determined), and NOAA had partial timestamps and missing magnitudes. Keeping these records with a flag preserves the events, and the analysis can still exclude them with `quality_ok`.
""")

# ---------------------------------------------------------------- D. feature engineering
md(r"""
## D. Feature engineering
| New attribute | How it is derived | Purpose |
|---|---|---|
| `year`, `month`, `hour_utc`, `decade` | from `event_time_utc` | trends over time and seasonality |
| `season` | month â†’ Winter (DJF), Spring (MAM), Summer (JJA), Autumn (SON) | seasonal comparison |
| `magnitude_class` | Minor < 4, Light 4â€“4.9, Moderate 5â€“5.9, Strong 6â€“6.9, Major 7â€“7.9, Great â‰¥ 8 (USGS classes) | groups events by severity |
| `depth_class` | Shallow < 70 km, Intermediate 70â€“300 km, Deep > 300 km | shallow quakes do more surface damage |
| `energy_joules` | Gutenbergâ€“Richter: logâ‚â‚€E = 1.5Â·M + 4.8 | shows that energy grows about 32Ã— per magnitude unit, so totals can be summed |
| `in_study_region` | latitude 23â€“37Â°N and longitude 60â€“78Â°E | selects the Pakistan region from the global sources |
| `casualties` | deaths + injuries (NOAA) | a single human-impact measure |
| `magnitude_scaled`, `depth_scaled` | min-max normalisation to 0â€“1 | puts the two measures on a comparable scale |
""")
code(r"""
MAG_BINS = [-np.inf, 4, 5, 6, 7, 8, np.inf]
MAG_LABELS = ["Minor (<4)", "Light (4-4.9)", "Moderate (5-5.9)", "Strong (6-6.9)", "Major (7-7.9)", "Great (8+)"]
DEPTH_BINS, DEPTH_LABELS = [-np.inf, 70, 300, np.inf], ["Shallow (<70 km)", "Intermediate (70-300 km)", "Deep (>300 km)"]
SEASON = {12: "Winter", 1: "Winter", 2: "Winter", 3: "Spring", 4: "Spring", 5: "Spring",
          6: "Summer", 7: "Summer", 8: "Summer", 9: "Autumn", 10: "Autumn", 11: "Autumn"}

mag_all = pd.concat([d["magnitude"] for d in clean.values()])
dep_all = pd.concat([d["depth_km"] for d in clean.values()])
for d in clean.values():
    t = d["event_time_utc"]
    d["year"], d["month"], d["hour_utc"] = t.dt.year, t.dt.month, t.dt.hour
    d["decade"] = (d["year"] // 10 * 10).astype(str) + "s"
    d["season"] = d["month"].map(SEASON)
    d["magnitude_class"] = pd.cut(d["magnitude"], MAG_BINS, labels=MAG_LABELS, right=False).astype(str).replace("nan", "Unknown")
    d["depth_class"] = pd.cut(d["depth_km"], DEPTH_BINS, labels=DEPTH_LABELS, right=False).astype(str).replace("nan", "Unknown")
    d["energy_joules"] = 10 ** (1.5 * d["magnitude"] + 4.8)
    d["in_study_region"] = d["latitude"].between(23, 37) & d["longitude"].between(60, 78)
    d["casualties"] = d[["deaths", "injuries"]].sum(axis=1, min_count=1)
    d["magnitude_scaled"] = (d["magnitude"] - mag_all.min()) / (mag_all.max() - mag_all.min())
    d["depth_scaled"] = (d["depth_km"] - dep_all.min()) / (dep_all.max() - dep_all.min())

clean["usgs"][["event_time_iso", "magnitude", "magnitude_class", "depth_km", "depth_class", "energy_joules",
               "decade", "season", "in_study_region", "magnitude_scaled"]].head()
""")

md(r"""
### Merging with GeoNames: nearest city, province and country
Earthquake records only carry coordinates. To place them, each event is matched to its **nearest GeoNames city** using great-circle distance. Coordinates are converted to 3-D unit vectors, so the nearest city is the one with the largest dot product. The distance in km comes from the haversine formula. The city's `country_code + "." + admin1_code` is then joined to `admin1_codes` to add the **province**. Only cities with a population of at least 1,000 are used.
""")
code(r"""
ct = cities.copy()
ct["latitude"], ct["longitude"] = ct["latitude"].astype(float), ct["longitude"].astype(float)
ct["population"] = pd.to_numeric(ct["population"], errors="coerce").fillna(0).astype(int)
ct = ct[ct["population"] >= 1000].reset_index(drop=True)
ct["admin1_key"] = ct["country_code"] + "." + ct["admin1_code"]
ct = ct.merge(admin1[["code", "name_ascii"]].rename(columns={"code": "admin1_key", "name_ascii": "province"}),
              on="admin1_key", how="left")
print("Cities used:", len(ct))

def unit_xyz(lat, lon):
    la, lo = np.radians(lat), np.radians(lon)
    return np.column_stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)]).astype(np.float32)

CITY_XYZ = unit_xyz(ct["latitude"].values, ct["longitude"].values)

def nearest_city(lat, lon, chunk=400):
    xyz = unit_xyz(lat, lon)
    idx = np.empty(len(xyz), dtype=np.int64)
    for s in range(0, len(xyz), chunk):
        idx[s:s + chunk] = np.argmax(xyz[s:s + chunk] @ CITY_XYZ.T, axis=1)
    return idx

def haversine_km(lat1, lon1, lat2, lon2):
    p1, p2 = np.radians(lat1), np.radians(lat2)
    a = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(np.radians(lon2 - lon1) / 2) ** 2
    return 6371.0088 * 2 * np.arcsin(np.sqrt(a))

for name, d in clean.items():
    i = nearest_city(d["latitude"].values, d["longitude"].values)
    hit = ct.iloc[i].reset_index(drop=True)
    d["nearest_city"], d["country_code"], d["province"] = hit["asciiname"], hit["country_code"], hit["province"]
    d["city_population"] = hit["population"]
    d["distance_to_city_km"] = haversine_km(d["latitude"].values, d["longitude"].values,
                                            hit["latitude"].values, hit["longitude"].values).round(1)
    print(f"{name:7s} matched {len(d):,} events, median distance {d['distance_to_city_km'].median():.1f} km")

clean["usgs"][["event_time_iso", "latitude", "longitude", "magnitude", "nearest_city", "province",
               "country_code", "distance_to_city_km"]].head()
""")

# ---------------------------------------------------------------- C / I. aggregation
md(r"""
## C / I. Aggregation and summarisation
### Summary statistics per source
""")
code(r"""
allc = pd.concat(clean.values(), ignore_index=True)
summary = allc.groupby("source").agg(
    records=("source_event_id", "count"),
    first_event=("event_time_utc", "min"), last_event=("event_time_utc", "max"),
    mag_min=("magnitude", "min"), mag_avg=("magnitude", "mean"), mag_max=("magnitude", "max"),
    depth_avg_km=("depth_km", "mean"), depth_max_km=("depth_km", "max"),
    in_study_region=("in_study_region", "sum"))
summary["first_event"] = summary["first_event"].dt.date; summary["last_event"] = summary["last_event"].dt.date
summary.round(2)
""")
md(r"""
### Earthquakes in the study region by province (USGS, 2000â€“2025)
""")
code(r"""
reg = clean["usgs"][clean["usgs"]["in_study_region"]]
by_province = (reg.groupby(["country_code", "province"])
                  .agg(events=("source_event_id", "count"), avg_magnitude=("magnitude", "mean"),
                       max_magnitude=("magnitude", "max"), avg_depth_km=("depth_km", "mean"),
                       total_energy_joules=("energy_joules", "sum"))
                  .sort_values("events", ascending=False).round(2))
by_province.head(12)
""")
code(r"""
print("Pakistan provinces only:")
by_province.loc["PK"]
""")
md(r"""
### Events per year and magnitude class (USGS, study region)
""")
code(r"""
per_year = (reg.groupby("year")
               .agg(events=("source_event_id", "count"), avg_magnitude=("magnitude", "mean"),
                    max_magnitude=("magnitude", "max"), m5_plus=("magnitude", lambda m: (m >= 5).sum()))
               .round(2))
per_year.T
""")
code(r"""
pd.crosstab(reg["magnitude_class"], reg["depth_class"], margins=True, margins_name="Total")
""")
md(r"""
### Human and economic impact by decade (NOAA, worldwide significant earthquakes)
""")
code(r"""
impact = (clean["noaa"].groupby("decade")
            .agg(events=("source_event_id", "count"), total_deaths=("deaths", "sum"),
                 total_injuries=("injuries", "sum"), total_damage_musd=("damage_musd", "sum"),
                 avg_magnitude=("magnitude", "mean"), tsunami_events=("tsunami", "sum"))
            .round(1))
impact
""")
code(r"""
noaa_region = clean["noaa"][clean["noaa"]["in_study_region"]]
print(f"NOAA damaging earthquakes in the study region: {len(noaa_region)}")
(noaa_region.groupby("country_code")
   .agg(events=("source_event_id", "count"), total_deaths=("deaths", "sum"),
        total_damage_musd=("damage_musd", "sum"), max_magnitude=("magnitude", "max"))
   .sort_values("total_deaths", ascending=False))
""")

# ---------------------------------------------------------------- save
md(r"""
## Save the cleaned tables for Task 3
""")
code(r"""
for name, d in clean.items():
    d.to_pickle(STAGING / f"clean_{name}.pkl")
summary.to_csv(OUT / "summary_by_source.csv")
by_province.to_csv(OUT / "usgs_region_by_province.csv")
per_year.to_csv(OUT / "usgs_region_per_year.csv")
impact.to_csv(OUT / "noaa_impact_by_decade.csv")
vlog.to_csv(OUT / "validation_log.csv")
print({name: d.shape for name, d in clean.items()})
print("Common columns:", len(clean["usgs"].columns), "| identical names in all sources:",
      all(list(d.columns) == list(clean["usgs"].columns) for d in clean.values()),
      "| identical data types:", all((d.dtypes == clean["usgs"].dtypes).all() for d in clean.values()))
""")

nb = nbf.v4.new_notebook()
nb["cells"] = C
nb["metadata"]["kernelspec"] = {"name": "bda_ccp", "display_name": "Python (BDA_CCP)", "language": "python"}
out = Path(r"D:\PROJECTS\BDA_CCP\notebooks\02_transform.ipynb")
nbf.write(nb, out)
print("wrote", out)
