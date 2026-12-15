"""Builds notebooks/01_extraction.ipynb (Task 1: Data Extraction)."""
import nbformat as nbf
from pathlib import Path

nb = nbf.v4.new_notebook()
C = []
md = lambda s: C.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: C.append(nbf.v4.new_code_cell(s.strip()))

md(r"""
# Task 1: Data Extraction (E), Multiple Data Sources
**Domain:** Seismic hazard analytics (earthquakes), with a focus on Pakistan and the surrounding region.

This notebook pulls raw earthquake and location data from **five different sources**, each in a different format and accessed in a different way:

| # | Source | Format | Access method |
|---|--------|--------|---------------|
| 1 | USGS Earthquake Catalog (FDSN web service) | GeoJSON (`query.json`) | REST API response, parsed with `json` and `pandas.json_normalize` |
| 2 | Kaggle: *Significant Earthquakes 1965–2016* | CSV | `pandas.read_csv` |
| 3 | EMSC: European-Mediterranean Seismological Centre (FDSN) | QuakeML XML (2 files) | `xml.etree.ElementTree` |
| 4 | GeoNames: cities and admin-1 regions | Tab-separated text loaded into a **SQLite** database | SQL queries through `sqlite3` |
| 5 | NOAA NCEI Significant Earthquake Database | Spreadsheet (`.xlsx`, exported from the NOAA TSV) | `pandas.read_excel` |

For every source the notebook shows: the first 5 records, the number of records and attributes, and the purpose of the source. The last section lists the common attributes and relationships between the sources.
""")

code(r"""
import json, sqlite3
import xml.etree.ElementTree as ET
from pathlib import Path
import pandas as pd

pd.set_option("display.max_columns", 40)
pd.set_option("display.width", 200)

BASE = Path(r"D:\PROJECTS\BDA_CCP")
RAW = BASE / "raw_data"
STAGING = BASE / "staging"          # raw extracted tables, saved unchanged for Task 2
STAGING.mkdir(exist_ok=True)

def describe(name, df):
    print(f"{name}: {df.shape[0]:,} records x {df.shape[1]} attributes")
""")

# ---------------- Source 1
md(r"""
## Source 1: USGS Earthquake Catalog (REST API, GeoJSON)
**Purpose and relevance:** USGS is the main global authority for earthquake detection. This file is the response of the USGS FDSN event web service (the request URL is stored in the file's `metadata`): every M ≥ 3 earthquake from 2000-01-01 to 2026-01-01 inside the box **lat 23–37°N, lon 60–78°E** (Pakistan, Afghanistan, eastern Iran and north-west India). It is the main event catalogue for the study region.

**Format notes:** nested GeoJSON. Coordinates sit in `geometry.coordinates = [lon, lat, depth_km]`, and time is **Unix epoch in milliseconds (UTC)**.
""")
code(r"""
with open(RAW / "query.json", encoding="utf-8") as f:
    usgs_raw = json.load(f)

print("API request URL:", usgs_raw["metadata"]["url"])
usgs = pd.json_normalize(usgs_raw["features"])
# split the [lon, lat, depth] array into separate columns (still raw values, no conversion)
coords = pd.DataFrame(usgs.pop("geometry.coordinates").tolist(),
                      columns=["geometry.lon", "geometry.lat", "geometry.depth_km"])
usgs = pd.concat([usgs, coords], axis=1)

describe("USGS", usgs)
usgs.head(5)
""")
code(r"""
usgs.dtypes.to_frame("dtype").T
""")

# ---------------- Source 2
md(r"""
## Source 2: Kaggle *Significant Earthquakes, 1965–2016* (CSV)
**Purpose and relevance:** a global historical catalogue of M ≥ 5.5 earthquakes compiled from the USGS National Earthquake Information Center. It gives the long-term (50-year) baseline that the regional USGS file (which starts in 2000) does not cover.

**Format notes:** a flat CSV. Date (`MM/DD/YYYY`) and time (`HH:MM:SS`) are in **separate text columns**, depth is in km, and it has its own `ID` scheme (for example `ISCGEM860706`).
""")
code(r"""
kaggle = pd.read_csv(RAW / "Significant_Earthquakes_1965to2016.csv")
describe("Kaggle", kaggle)
kaggle.head(5)
""")

# ---------------- Source 3
md(r"""
## Source 3: EMSC catalogue (QuakeML XML, two files)
**Purpose and relevance:** an independent second catalogue from the European-Mediterranean Seismological Centre for the same region. It lets us cross-check USGS locations and magnitudes. It was downloaded as two QuakeML exports (`query.xml` for the earlier years and `query_2018to2025.xml`).

**Format notes:** hierarchical XML with namespaces. Each `<event>` holds `<origin>` (time, lat, lon, depth) and `<magnitude>` children. **Depth is in metres** (other sources use km), and time is an ISO 8601 string ending in `Z` (UTC).
""")
code(r"""
NS = {"q": "http://quakeml.org/xmlns/quakeml/1.2", "b": "http://quakeml.org/xmlns/bed/1.2"}

def txt(node, path):
    el = node.find(path, NS)
    return el.text if el is not None else None

def parse_quakeml(path):
    rows = []
    for ev in ET.parse(path).getroot().iter("{http://quakeml.org/xmlns/bed/1.2}event"):
        rows.append({
            "event_public_id": ev.get("publicID"),
            "region":          txt(ev, "b:description/b:text"),
            "origin_time":     txt(ev, "b:origin/b:time/b:value"),
            "latitude":        txt(ev, "b:origin/b:latitude/b:value"),
            "longitude":       txt(ev, "b:origin/b:longitude/b:value"),
            "depth_m":         txt(ev, "b:origin/b:depth/b:value"),
            "depth_type":      txt(ev, "b:origin/b:depthType"),
            "evaluation_mode": txt(ev, "b:origin/b:evaluationMode"),
            "used_station_count": txt(ev, "b:origin/b:quality/b:usedStationCount"),
            "magnitude":       txt(ev, "b:magnitude/b:mag/b:value"),
            "magnitude_type":  txt(ev, "b:magnitude/b:type"),
            "source_file":     path.name,
        })
    return pd.DataFrame(rows)

emsc_a = parse_quakeml(RAW / "query.xml")
emsc_b = parse_quakeml(RAW / "query_2018to2025.xml")
describe("EMSC query.xml", emsc_a)
describe("EMSC query_2018to2025.xml", emsc_b)

emsc = pd.concat([emsc_a, emsc_b], ignore_index=True)
overlap = set(emsc_a.event_public_id) & set(emsc_b.event_public_id)
print(f"Events present in BOTH files (duplicates to handle in Task 2): {len(overlap)}")
describe("EMSC combined (before de-duplication)", emsc)
emsc.head(5)
""")

# ---------------- Source 4
md(r"""
## Source 4: GeoNames reference data (SQL database, SQLite)
**Purpose and relevance:** earthquake catalogues only give coordinates. GeoNames gives **cities (with population)** and **admin-1 regions (provinces)**, so each earthquake can be linked to the nearest populated place and province. That supports exposure and impact analysis.

**Source preparation:** GeoNames publishes headerless tab-separated dumps (`cities.txt`, `admin1CodesASCII.txt`). They are loaded once, unchanged, into the SQLite database `raw_data/geonames.db` (tables `cities`, `admin1_codes`). The data is then **extracted from the database with SQL**, the way you would read an operational SQL source.

*Note:* everything is read as text with `keep_default_na=False`. Otherwise pandas would turn Namibia's country code `NA` into a missing value.
""")
code(r"""
DB = RAW / "geonames.db"
CITY_COLS = ["geonameid", "name", "asciiname", "alternatenames", "latitude", "longitude",
             "feature_class", "feature_code", "country_code", "cc2", "admin1_code",
             "admin2_code", "admin3_code", "admin4_code", "population", "elevation",
             "dem", "timezone", "modification_date"]
ADMIN1_COLS = ["code", "name", "name_ascii", "geonameid"]

# one-time load of the raw dumps into SQLite (skipped if the tables already exist)
with sqlite3.connect(DB) as con:
    existing = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if not {"cities", "admin1_codes"} <= existing:
        read = lambda f, cols: pd.read_csv(RAW / f, sep="\t", header=None, names=cols, dtype=str,
                                           keep_default_na=False, quoting=3, encoding="utf-8")
        read("cities.txt", CITY_COLS).to_sql("cities", con, if_exists="replace", index=False)
        read("admin1CodesASCII.txt", ADMIN1_COLS).to_sql("admin1_codes", con, if_exists="replace", index=False)
        print("Loaded GeoNames dumps into", DB)
    else:
        print("GeoNames tables already in", DB)
""")
code(r"""
con = sqlite3.connect(DB)
print(pd.read_sql("SELECT name AS table_name FROM sqlite_master WHERE type='table'", con))

cities = pd.read_sql("SELECT * FROM cities", con)
describe("GeoNames cities", cities)
cities.head(5)
""")
code(r"""
admin1 = pd.read_sql("SELECT * FROM admin1_codes", con)
describe("GeoNames admin1_codes", admin1)
admin1.head(5)
""")
code(r"""
# Relationship inside the database: cities.country_code || '.' || cities.admin1_code = admin1_codes.code
pk_cities = pd.read_sql('''
    SELECT c.geonameid, c.name AS city, c.country_code, a.name_ascii AS province,
           CAST(c.latitude AS REAL) AS latitude, CAST(c.longitude AS REAL) AS longitude,
           CAST(c.population AS INTEGER) AS population
    FROM cities c
    LEFT JOIN admin1_codes a ON a.code = c.country_code || '.' || c.admin1_code
    WHERE c.country_code = 'PK'
    ORDER BY population DESC
''', con)
con.close()
describe("SQL join: Pakistani cities with province", pk_cities)
pk_cities.head(5)
""")

# ---------------- Source 5
md(r"""
## Source 5: NOAA NCEI Significant Earthquake Database (spreadsheet)
**Purpose and relevance:** the only source with **impact data**: deaths, injuries, damage in USD millions, houses destroyed, and tsunami flags. It turns physical events into human and economic consequences.

**Source preparation:** NOAA's search export is a tab-separated file. It is saved once as an Excel workbook (`raw_data/noaa_significant_earthquakes.xlsx`, the spreadsheet source) and then extracted with `pandas.read_excel`.

**Format notes:** the **first data row is not an earthquake**. It holds the search parameters (`1965 <= Year >= 2024`) in a `Search Parameters` column, so that row and column are removed on extraction. The date and time are split across 6 columns (`Year, Mo, Dy, Hr, Mn, Sec`), and damage is in **millions of USD**.
""")
code(r"""
XLSX = RAW / "noaa_significant_earthquakes.xlsx"
if not XLSX.exists():
    pd.read_csv(RAW / "noaa_significant_earthquakes.tsv", sep="\t").to_excel(XLSX, index=False, sheet_name="NOAA")
    print("Created", XLSX.name)

noaa_sheet = pd.read_excel(XLSX, sheet_name="NOAA")
print("Search-parameter row found in the sheet:", noaa_sheet.loc[0, "Search Parameters"])
noaa = (noaa_sheet[noaa_sheet["Search Parameters"].isna()]   # keep only earthquake rows
        .drop(columns="Search Parameters")
        .reset_index(drop=True))
describe("NOAA", noaa)
noaa.head(5)
""")

# ---------------- Summary
md(r"""
## Summary: records and attributes per source
""")
code(r"""
summary = pd.DataFrame([
    ("1. USGS API",             "GeoJSON / REST", "query.json",                              *usgs.shape),
    ("2. Kaggle",               "CSV",            "Significant_Earthquakes_1965to2016.csv",  *kaggle.shape),
    ("3. EMSC",                 "QuakeML XML",    "query.xml + query_2018to2025.xml",        *emsc.shape),
    ("4a. GeoNames cities",     "SQLite (SQL)",   "geonames.db / cities",                    *cities.shape),
    ("4b. GeoNames admin1",     "SQLite (SQL)",   "geonames.db / admin1_codes",              *admin1.shape),
    ("5. NOAA",                 "Excel",          "noaa_significant_earthquakes.xlsx",       *noaa.shape),
], columns=["source", "format", "file / table", "records", "attributes"])
summary
""")

# ---------------- Common attributes
md(r"""
## Common attributes and relationships between the sources

| Concept | USGS (JSON) | Kaggle (CSV) | EMSC (XML) | GeoNames (SQL) | NOAA (Excel) | Difference to resolve in Task 2 |
|---|---|---|---|---|---|---|
| Event time | `properties.time` (epoch ms, UTC) | `Date` + `Time` (text) | `origin_time` (ISO 8601 `Z`) | n/a | `Year, Mo, Dy, Hr, Mn, Sec` | convert all to ISO 8601 UTC |
| Latitude / longitude | `geometry.lat/lon` | `Latitude/Longitude` | `latitude/longitude` (text) | `latitude/longitude` (text) | `Latitude/Longitude` | numeric, decimal degrees |
| Depth | `geometry.depth_km` (**km**) | `Depth` (**km**) | `depth_m` (**metres**) | n/a | `Focal Depth (km)` | convert to km |
| Magnitude | `properties.mag` + `magType` | `Magnitude` + `Magnitude Type` | `magnitude` + `magnitude_type` | n/a | `Mag` (no type) | standardise magnitude-type labels |
| Event ID | `id`, plus alias list `properties.ids` | `ID` | `event_public_id` | n/a | none | cross-catalogue matching |
| Place / region | `properties.place` (free text) | n/a | `region` (Flinn-Engdahl, upper case) | city, province, country | `Location Name` (`COUNTRY: AREA`) | nearest-city lookup from coordinates |

**Relationships:**
* **Catalogue ↔ catalogue (USGS, Kaggle, EMSC, NOAA):** the same physical earthquake appears in several catalogues. These records can be matched on **time (within a few seconds) + location (within a few km) + magnitude**. USGS also lists alias IDs in `properties.ids`, and some of them are Kaggle `ID`s (checked below).
* **Earthquakes ↔ GeoNames:** a spatial relationship, not a key. Each earthquake's latitude/longitude is linked to the nearest city, and from there to its province and country.
* **Inside GeoNames:** `cities.country_code + '.' + cities.admin1_code = admin1_codes.code` (a foreign key, joined with SQL above).
* **NOAA ↔ catalogues:** NOAA has no event ID, so it joins on date + location, which adds deaths and damage to the matched events.
""")
code(r"""
# Evidence 1: Kaggle IDs that also appear among USGS alias IDs (direct key relationship)
usgs_alias_ids = set()
for s in usgs["properties.ids"].dropna():
    usgs_alias_ids.update(i.lower() for i in s.strip(",").split(","))
kaggle_ids = set(kaggle["ID"].str.lower())
print("Kaggle IDs also listed as USGS alias IDs:", len(kaggle_ids & usgs_alias_ids))

# Evidence 2: overlap of the time ranges and the regional box
def rng(s): return f"{s.min()}  ->  {s.max()}"
print("USGS time range :", rng(pd.to_datetime(usgs['properties.time'], unit='ms', utc=True)))
k_year = kaggle['Date'].str.extract(r'(\d{4})')[0].astype(int)
print("Kaggle year range:", k_year.min(), "->", k_year.max())
odd_dates = kaggle[~kaggle['Date'].str.match(r'^\d{2}/\d{2}/\d{4}$')]
print(f"Kaggle rows whose Date is NOT in MM/DD/YYYY format (a timestamp issue for Task 2): {len(odd_dates)}")
print(odd_dates[['Date', 'Time', 'ID']].to_string())
print("EMSC time range :", rng(emsc['origin_time']))
print("NOAA year range :", int(noaa['Year'].min()), "->", int(noaa['Year'].max()))

box = lambda d, lat, lon: d[(d[lat].astype(float).between(23, 37)) & (d[lon].astype(float).between(60, 78))]
print("\nRecords inside the study box (lat 23-37, lon 60-78):")
print("  USGS  :", len(box(usgs, 'geometry.lat', 'geometry.lon')))
print("  Kaggle:", len(box(kaggle, 'Latitude', 'Longitude')))
print("  EMSC  :", len(box(emsc, 'latitude', 'longitude')))
print("  NOAA  :", len(box(noaa.dropna(subset=['Latitude', 'Longitude']), 'Latitude', 'Longitude')))
""")

# ---------------- Save staging
md(r"""
## Save the extracted (still raw) tables for Task 2
These are saved **unchanged**, so the transformation step starts from exactly what was extracted here.
""")
code(r"""
for name, df in {"usgs": usgs, "kaggle": kaggle, "emsc": emsc,
                 "geonames_cities": cities, "geonames_admin1": admin1, "noaa": noaa}.items():
    df.to_pickle(STAGING / f"{name}_raw.pkl")   # pickle keeps dtypes and missing values exactly
sorted(p.name for p in STAGING.glob("*.pkl"))
""")

nb["cells"] = C
nb["metadata"]["kernelspec"] = {"name": "bda_ccp", "display_name": "Python (BDA_CCP)", "language": "python"}
out = Path(r"D:\PROJECTS\BDA_CCP\notebooks\01_extraction.ipynb")
out.parent.mkdir(exist_ok=True)
nbf.write(nb, out)
print("wrote", out)
