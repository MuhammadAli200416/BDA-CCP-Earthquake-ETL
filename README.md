# Earthquake ETL and Big Data Analytics: Pakistan and the Surrounding Region

Complex Computing Problem (CCP), Assignment 3, Big Data Analytics (CSC-488), Bahria University.
Syed Muhammad Ali, BSCS-7A.

An ETL pipeline that combines **five earthquake-related sources in five different formats** into one clean dataset of
**31,753 unique earthquakes**. The dataset is loaded into SQLite, processed with **Apache Spark** on **HDFS** and a
**MapReduce job on YARN**, and analysed for trends in earthquake frequency, depth and human impact.

📄 **Full report:** [report/BDA_CCP_Report.pdf](report/BDA_CCP_Report.pdf) &nbsp;·&nbsp;
📝 **Short notes per task:** [report/BDA_CCP_Viva_Notes.pdf](report/BDA_CCP_Viva_Notes.pdf)

---

## Pipeline

```mermaid
flowchart LR
    subgraph Extract["Task 1: Extract"]
        A1["USGS<br/>JSON (REST API)"]
        A2["Kaggle<br/>CSV"]
        A3["EMSC<br/>QuakeML XML"]
        A4["NOAA<br/>Excel"]
        A5["GeoNames<br/>SQLite"]
    end
    subgraph Transform["Task 2: Transform"]
        T["One 49-column schema<br/>UTC times, km depths<br/>validation flags, features"]
    end
    subgraph Load["Task 3: Consolidate and load"]
        M["Cross-source matching<br/>(120 s, 100 km, ΔM ≤ 1)<br/>31,753 unique events"]
        DB[("SQLite<br/>earthquakes.db")]
        F["CSV + Parquet"]
    end
    subgraph Process["Task 4 and Hadoop"]
        H[("HDFS")]
        S["PySpark<br/>DataFrames + Spark SQL"]
        MR["MapReduce on YARN"]
    end
    R["Task 5<br/>Trends and charts"]
    A1 & A2 & A3 & A4 --> T
    A5 -. "lookup: nearest city,<br/>country, province" .-> T
    T --> M --> DB
    M --> F --> H
    H --> S & MR
    F --> R
```

## Data sources

| Source | Format | Read with | Records × attributes | Role |
|---|---|---|---|---|
| [USGS FDSN Event Web Service](https://earthquake.usgs.gov/fdsnws/event/1/) | JSON (REST API) | `json` + `pandas.json_normalize` | 7,217 × 32 | earthquakes, 2000–2025 |
| [Kaggle: Significant Earthquakes 1965–2016](https://www.kaggle.com/datasets/usgs/earthquake-database) | CSV | `pandas.read_csv` | 23,412 × 21 | earthquakes, global M5.5+ |
| [EMSC seismic portal](https://www.seismicportal.eu/fdsn-wsevent.html) | QuakeML (XML), 2 files | `xml.etree.ElementTree` | 3,506 × 12 | earthquakes, second regional catalogue |
| [GeoNames](https://download.geonames.org/export/dump/) | SQLite database | `sqlite3` + SQL | 172,415 cities, 3,865 provinces | lookup only |
| [NOAA NCEI Significant Earthquake Database](https://www.ngdc.noaa.gov/hazel/view/hazards/earthquake/search) | Excel | `pandas.read_excel` | 2,525 × 38 | deaths, injuries, damage |

The four earthquake sources are **merged**. GeoNames describes places, not earthquakes, so it is used to **enrich** each
earthquake with its nearest city, country and province.

## Results by task

### Task 1: Extraction
Each source was read with a reader suited to its format and saved unchanged, so all cleaning is visible in Task 2.
Evidence of relationships between the sources: 94 Kaggle event IDs also appear among USGS alias IDs, and 93 EMSC
events appear in both EMSC export files.

### Task 2: Transformation
| Step | What was done |
|---|---|
| Schema | every earthquake source mapped to the same 49 columns and data types |
| Timestamps | epoch ms, `MM/DD/YYYY`, ISO text and six split fields → UTC, ISO 8601 |
| Units | EMSC depth converted from metres to km |
| Categories | 24 magnitude-type spellings → 6 labels (Mw, mb, Ms, ML, Md, Other/Unknown) |
| Duplicates | 93 duplicated EMSC events removed (3,506 → 3,413) |
| Validation | range checks and flags; 3 negative depths fixed, 0 records removed |
| Features | magnitude and depth class, energy (log₁₀E = 1.5M + 4.8), decade, season, study-region flag, nearest city (haversine), province |

### Task 3: Consolidation and loading
| Result | Value |
|---|---|
| Source records combined | 36,567 |
| Cross-source links found (union-find) | 4,814 |
| **Unique earthquakes** | **31,753** |
| Events in both EMSC and USGS | 2,960 |
| Kaggle events matched to NOAA impact records | 1,506 |
| Events in all four catalogues (e.g. Kashmir 2005) | 21 |

Loaded into `database/earthquakes.db` (tables `earthquake_events` and `source_records`) and saved as
`outputs/consolidated/earthquakes_consolidated.csv` (10.3 MB) and `.parquet` (2.4 MB). All accuracy and completeness checks passed.

### Task 4: Spark (PySpark 3.5, data read from HDFS)
Earthquakes in the study region by country (Spark `groupBy` + `agg`):

| Country | Events | Avg magnitude | Max magnitude | Avg depth (km) | Deaths |
|---|---:|---:|---:|---:|---:|
| Afghanistan | 4,472 | 4.31 | 7.5 | 137.9 | 4,995 |
| Pakistan | 2,217 | 4.28 | 7.7 | 26.8 | 84,184 |
| India | 662 | 4.30 | 7.7 | 26.8 | 20,031 |
| Iran | 191 | 4.50 | 7.7 | 23.5 | 48 |
| Tajikistan | 111 | 4.25 | 6.2 | 101.8 | – |

Pakistani provinces (Spark SQL):

| Province | Events | Max magnitude | Avg depth (km) | Deaths | Damage (M USD) |
|---|---:|---:|---:|---:|---:|
| Khyber Pakhtunkhwa | 840 | 7.6 | 29.5 | 82,599 | 6,803.3 |
| Balochistan | 730 | 7.7 | 19.4 | 1,190 | 101.0 |
| Gilgit-Baltistan | 266 | 6.3 | 43.7 | 350 | 5.0 |
| Punjab | 187 | 6.5 | 33.2 | 0 | 0.0 |
| Azad Kashmir | 140 | 5.9 | 13.6 | 40 | 17.0 |
| Sindh | 52 | 5.4 | 15.1 | 2 | 0.0 |
| Islamabad | 2 | 5.1 | 13.5 | 3 | 0.0 |

Results were written as Parquet to HDFS and `outputs/spark/`. Pandas gave identical results (about 20 ms vs about 1.5 s for Spark on this small dataset; timings vary per run).

### Hadoop: HDFS, YARN and MapReduce
- HDFS stored `source_records.csv` (12.7 MB) as **4 blocks** of 4 MB; `hdfs fsck` reports it HEALTHY.
- A Hadoop Streaming job (Python mapper and reducer) computed earthquakes, M5+ events, max and average magnitude and deaths **per year**.
  YARN ran it with 2 map tasks and 1 reduce task, giving 61 yearly rows that **match pandas exactly**.

Busiest years worldwide (MapReduce output, `outputs/mapreduce_earthquakes_per_year.csv`):

| Year | Earthquakes | M5+ | Max magnitude | Deaths |
|---|---:|---:|---:|---:|
| 2005 | 1,415 | 574 | 8.6 | 78,211 |
| 2008 | 1,102 | 537 | 7.9 | 88,132 |
| 2007 | 1,014 | 628 | 8.4 | 810 |
| 2006 | 953 | 521 | 8.3 | 7,161 |
| 2011 | 882 | 733 | 9.1 | 19,565 |

## Task 5: Trends and patterns

**1. Activity over time.** A typical year has about 244 recorded earthquakes in the region, 16 of them M5+.
2005 was 3.6 times busier (874 events) because of the Kashmir aftershock sequence.

![Earthquakes per year](outputs/figures/fig1_yearly_trend.png)

**2. Where and how deep.** Afghanistan (Hindu Kush) has the most earthquakes, but 80 % are intermediate-depth (median 141 km).
In Pakistan 92 % are shallow (median 10 km), which is why Pakistan has far more deaths.

![Epicentre map](outputs/figures/fig2_epicentre_map.png)

![Depth by country](outputs/figures/fig3_depth_by_country.png)

**3. Magnitude–frequency law.** The Gutenberg–Richter fit gives b = 1.08 (seismology expects about 1), confirming the
merged catalogue is consistent. Expected: about 1.7 M6+ earthquakes a year and one M7+ about every 7 years.

![Gutenberg-Richter](outputs/figures/fig4_gutenberg_richter.png)

**4. What makes an earthquake deadly.** Kashmir 2005 accounts for about 92 % of Pakistan's recorded earthquake deaths.
Shallow M6–7 earthquakes are about four times more likely to kill 100+ people than intermediate-depth ones.

![Deadliest earthquakes in Pakistan](outputs/figures/fig5_pakistan_deadliest.png)

![Deaths per decade](outputs/figures/fig6_deaths_by_decade.png)

**Supporting decisions:** prioritise seismic building codes and retrofitting in the shallow belts (Quetta–Chaman, Makran,
northern Khyber Pakhtunkhwa and Kashmir), size emergency stocks to the yearly M6+ rate, plan for months of aftershocks,
and include depth and distance to cities in public alerts.

## Repository layout

| Path | Contents |
|---|---|
| `notebooks/` | `01_extraction`, `02_transform`, `03_consolidate_load`, `04_spark_processing`, `05_hadoop_hdfs_mapreduce_yarn`, `06_analysis_trends` |
| `scripts/` | builders that generate the notebooks, the screenshot tool, YARN NodeManager helpers |
| `mapreduce/` | `mapper.py`, `reducer.py` (Hadoop Streaming) |
| `raw_data/` | the source files as downloaded |
| `database/` | `earthquakes.db` (SQLite) |
| `outputs/` | consolidated dataset, Task 2 summaries, Spark results, MapReduce output, figures |
| `report/` | report and viva notes (PDF and Word), screenshots, report builders |

## Running it

Requirements: Python 3.11, Java 8, Hadoop 3.3.6 and Spark 3.5 on Windows.

```
python -m venv .venv
.venv\Scripts\pip install pyspark==3.5.* pandas==2.2.3 numpy==1.26.4 "pyarrow<17" jupyter ipykernel openpyxl matplotlib python-docx
```

Start Hadoop with `start_demo.cmd` (notebooks 04 and 05 need it), run the notebooks in order, and stop Hadoop with
`stop_demo.cmd`. See [DEMO_STEPS.txt](DEMO_STEPS.txt) for the web pages to show (HDFS on port 9870, YARN on 8088, Spark UI on 4040).
