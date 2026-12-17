# Body of the report (everything after the title page and the instructions page).
# Executed by build_report.py, which provides doc, para, bullet, table, figure, placeholder, BASE.
# Each Heading 1 starts on a new page (set on the style in build_report.py).
FIGS = BASE / "outputs" / "figures"

# ======================================================= 1
doc.add_heading("1. Domain, Problem and Tools", 1)
para("**Domain:** seismic hazard analytics (earthquakes) for Pakistan and the surrounding region "
     "(latitude 23°–37° N, longitude 60°–78° E).")
para("**Problem:** Pakistan lies where the Indian and Eurasian plates meet and has suffered deadly earthquakes such as "
     "Kashmir 2005 and Awaran 2013. Earthquake data is published by several organisations, each in its own format, with "
     "different units, time formats and identifiers, and the same earthquake is often reported by several of them. This "
     "project builds an ETL pipeline that combines five such sources into one consistent dataset, stores it in a database, "
     "processes it with Apache Spark and Hadoop, and analyses trends in frequency, depth and human impact.")
doc.add_heading("1.1 Tools", 2)
table(["Tool", "Version", "Used for"], [
    ("Python, pandas, NumPy", "3.11.9, 2.2.3, 1.26.4", "extraction, transformation, analysis"),
    ("Jupyter", "kernel \"Python (BDA_CCP)\"", "one notebook per task"),
    ("SQLite", "built into Python", "source database (GeoNames) and target database"),
    ("Apache Hadoop", "3.3.6, single node", "HDFS storage, YARN, MapReduce"),
    ("Apache Spark / PySpark", "3.5.9 / 3.5.10", "big data processing and Spark SQL"),
    ("matplotlib", "3.11", "charts for Task 5"),
], [4.5, 4.5, 7.0])
doc.add_heading("1.2 Data sources and links", 2)
table(["#", "Source", "Format", "Link"], [
    ("1", "USGS Earthquake Catalog (FDSN Event Web Service)", "JSON (REST API)",
     "https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&starttime=2000-01-01&endtime=2026-01-01"
     "&minlatitude=23&maxlatitude=37&minlongitude=60&maxlongitude=78&minmagnitude=3"),
    ("2", "Significant Earthquakes 1965–2016 (Kaggle, from USGS NEIC)", "CSV",
     "https://www.kaggle.com/datasets/usgs/earthquake-database"),
    ("3", "EMSC FDSN Event Service (two exports)", "QuakeML (XML)",
     "https://www.seismicportal.eu/fdsn-wsevent.html"),
    ("4", "GeoNames cities and provinces", "SQLite database", "https://download.geonames.org/export/dump/"),
    ("5", "NOAA NCEI Significant Earthquake Database", "Excel (.xlsx)",
     "https://www.ngdc.noaa.gov/hazel/view/hazards/earthquake/search"),
], [0.7, 5.3, 2.8, 7.2], size=9)

# ======================================================= TASK 1
doc.add_heading("2. Task 1: Data Extraction", 1)
para("**Notebook:** notebooks/01_extraction.ipynb. Each source is read with the library that suits its format and saved "
     "unchanged, so that all cleaning is visible in Task 2.")
table(["Source", "Purpose and relevance", "Extraction method", "Records × attributes"], [
    ("USGS", "main catalogue for the region, M3+, 2000–2025", "JSON from the REST API; nested \"features\" flattened with "
     "pandas.json_normalize, coordinate array split into latitude, longitude, depth", "7,217 × 32"),
    ("Kaggle", "global M5.5+ catalogue since 1965: the long-term baseline", "pandas.read_csv", "23,412 × 21"),
    ("EMSC", "independent second catalogue to cross-check USGS", "QuakeML parsed with xml.etree.ElementTree and a "
     "namespace map; two files combined", "3,506 × 12"),
    ("GeoNames", "places each earthquake at a city and province", "tab-separated dumps loaded into SQLite, then read with "
     "SQL (sqlite3 + pandas.read_sql), including a JOIN of cities and provinces", "172,415 × 19 and 3,865 × 4"),
    ("NOAA", "the only source with deaths, injuries and damage", "pandas.read_excel; the search-parameter row dropped",
     "2,525 × 38"),
], [2.0, 4.4, 6.6, 3.0], size=9)
doc.add_heading("2.1 Common attributes and relationships", 2)
table(["Concept", "USGS", "Kaggle", "EMSC", "NOAA"], [
    ("Time", "epoch milliseconds", "date + time text", "ISO 8601 text", "6 separate columns"),
    ("Depth", "km", "km", "metres", "km"),
    ("Magnitude", "mag + magType", "Magnitude + Type", "mag + type", "Mag (no type)"),
    ("Event ID", "id + alias ids", "ID", "publicID", "none"),
], [2.6, 3.4, 3.4, 3.2, 3.4], size=9)
bullet("**The four catalogues describe the same earthquakes:** they can be matched on time, location and magnitude, and "
       "94 Kaggle IDs also appear among the USGS alias IDs.")
bullet("**Earthquakes to GeoNames:** a spatial link from each epicentre to the nearest city and its province.")
bullet("**Inside GeoNames:** cities.country_code + \".\" + admin1_code = admin1_codes.code (a foreign key).")
figure("task1_cell08.png", "EMSC QuakeML parsed into a table; 93 events appear in both export files")
figure("task1_cell13.png", "GeoNames extracted from SQLite with a SQL JOIN (Pakistani cities with their province)")
figure("ui_jupyter_01.png", "Task 1 notebook executed in Jupyter with the Python (BDA_CCP) kernel")

# ======================================================= TASK 2
doc.add_heading("3. Task 2: Data Transformation", 1)
para("**Notebook:** notebooks/02_transform.ipynb. Every earthquake source was converted to **the same 49 columns with "
     "the same data types**. Each step and how it improves the data:")
table(["Step", "What was done", "Effect on quality"], [
    ("A. Cleaning", "missing values measured per column; mostly-empty columns dropped; missing NOAA hour/minute set to 0 "
     "with the precision recorded; missing magnitude, depth and deaths left empty (unknown, not 0); "
     "93 duplicated EMSC events removed (3,506 → 3,413)", "no invented values, no double counting"),
    ("B. Normalisation", "one schema with snake_case names; magnitude and depth also min-max scaled to 0–1",
     "sources can be stacked and compared"),
    ("C. Aggregation", "summaries per source, per Pakistani province and per decade", "quick overview of the data"),
    ("D. Feature engineering", "year, decade, season, magnitude class, depth class (shallow < 70 km, intermediate, "
     "deep > 300 km), energy (log₁₀E = 1.5M + 4.8), study-region flag, nearest city, province and distance",
     "attributes needed for analysis"),
    ("E. Units", "EMSC depth converted from metres to km", "one unit everywhere"),
    ("F. Timestamps", "epoch ms, MM/DD/YYYY, ISO text and six split fields converted to UTC and ISO 8601",
     "times comparable and matchable"),
    ("G. Categories", "24 spellings of magnitude type mapped to 6 labels (Mw, mb, Ms, ML, Md, Other/Unknown)",
     "consistent categories"),
    ("H. Validation", "latitude, longitude, time, depth and magnitude range checks; 3 negative depths set to 0 and "
     "flagged; 0 records had to be removed", "bad values flagged, not silently dropped"),
    ("I. Summarisation", "statistics per source and province (count, min, mean, max)", "basis for the analysis"),
], [3.0, 9.0, 4.0], size=9)
para("**GeoNames enrichment:** each earthquake was matched to the nearest of 149,428 cities with at least 1,000 people. "
     "Coordinates were turned into 3-D unit vectors so the nearest city has the largest dot product, and the haversine "
     "formula gives the distance in km. The province came from the GeoNames admin1 table.")
figure("task2_cell21.png", "Nearest city, province and country added to each earthquake")
figure("task2_cell26.png", "Earthquakes per Pakistani province after transformation")
figure("ui_jupyter_02.png", "Task 2 notebook executed in Jupyter")

# ======================================================= TASK 3
doc.add_heading("4. Task 3: Consolidation and Loading", 1)
para("**Notebook:** notebooks/03_consolidate_load.ipynb.")
bullet("**Combine:** the four earthquake tables have identical columns, so they were stacked: 36,567 source records.")
bullet("**Merge the same earthquake:** records were linked when they were within **120 seconds** (1 hour or 1 day for "
       "NOAA's partial times), **100 km** and **1.0 magnitude** of each other, and grouped with a **union-find** "
       "algorithm. Each group became one event, using the values of the most detailed source (USGS, then EMSC, Kaggle, "
       "NOAA) plus NOAA's deaths, injuries and damage.")
bullet("**Verify:** every record belongs to exactly one event, nothing was lost, all values are in range and all times "
       "are in UTC. All checks passed.")
bullet("**Load:** SQLite database database/earthquakes.db with earthquake_events (31,753 rows, primary key event_id) and "
       "source_records (36,567 rows, event_id as foreign key), plus indexes. It was read back with SQL and matched exactly.")
bullet("**Save:** final dataset as CSV (10.3 MB) and Parquet (2.4 MB, compressed and typed; used by Spark).")
table(["Result", "Value"], [
    ("Source records combined", "36,567"), ("Cross-source links", "4,814"),
    ("**Unique earthquakes**", "**31,753**"), ("Reported by both EMSC and USGS", "2,960"),
    ("Kaggle events matched to NOAA impact data", "1,506"), ("In all four catalogues (e.g. Kashmir 2005)", "21"),
], [10.0, 6.0])
figure("task3_cell08.png", "The 2005 Kashmir earthquake: four source records merged into one event")
figure("task3_cell12.png", "Accuracy and completeness checks (all passed)")
figure("task3_cell20.png", "Data read back from SQLite with SQL: strongest earthquakes in Pakistan")
figure("ui_jupyter_03.png", "Task 3 notebook executed in Jupyter")

# ======================================================= TASK 4
doc.add_heading("5. Task 4: Big Data Processing with Apache Spark", 1)
para("**Notebook:** notebooks/04_spark_processing.ipynb. The Parquet dataset was copied into HDFS and read by PySpark "
     "from hdfs://localhost:9000 (local mode, all cores).")
table(["Operation", "Result"], [
    ("Load and schema", "31,753 rows × 43 typed columns read from Parquet (printSchema)"),
    ("Filter", "626 M5+ earthquakes in the study region; shallow M6+ earthquakes in Pakistan"),
    ("groupBy, agg, orderBy", "events, average and maximum magnitude, depth, energy and deaths per country and decade"),
    ("Spark SQL", "yearly trend, ranking of Pakistani provinces, strongest earthquake per country (ROW_NUMBER window)"),
    ("Save", "5 result tables written as Parquet to HDFS and outputs/spark"),
], [4.0, 12.0], size=10)
figure("task4_cell11.png", "groupBy and aggregation per country in the study region")
figure("task4_cell16.png", "Spark SQL: Pakistani provinces ranked by number of earthquakes")
figure("ui_spark_jobs.png", "Spark Web UI: completed jobs")
figure("ui_spark_dag_crop.png", "Spark Web UI: physical plan of the province query (scan, filter, aggregate, exchange)", 7.0)
figure("ui_jupyter_04.png", "Task 4 notebook executed in Jupyter")
doc.add_heading("5.1 Explanations", 2)
para("**Apache Spark** is an open-source engine that processes large data in parallel. A job is split into tasks that "
     "run at the same time on many cores or machines, and intermediate data is kept in memory, which makes it much faster "
     "than disk-based MapReduce.")
para("**A Spark DataFrame** is a distributed table with named, typed columns. Its rows are split into partitions across "
     "the cluster, and its operations are lazy: Spark builds a plan, optimises it with the Catalyst optimiser, and runs "
     "it only when a result is needed.")
para("**Spark SQL** lets the same distributed data be queried with ordinary SQL. SQL and DataFrame code compile to the "
     "same optimised plan, so familiar SQL still runs in parallel.")
para("**Why Spark suits large datasets:** it scales by adding machines, processes partitions in parallel, recovers lost "
     "partitions from their lineage, and works directly with HDFS and YARN.")
table(["", "Pandas", "Apache Spark"], [
    ("Runs on", "one machine, one process", "many tasks on one machine or a cluster"),
    ("Data size", "must fit in memory", "larger than memory, split into partitions"),
    ("Execution", "eager", "lazy, optimised plan"),
    ("Time on this data (31,753 rows)", "57 ms", "1,664 ms (scheduling overhead)"),
], [4.5, 5.5, 6.0], size=9)
para("Both gave identical results. Pandas is faster on small data; Spark's advantage appears when data no longer fits on one machine.")

# ======================================================= HADOOP
doc.add_heading("6. Hadoop: HDFS, YARN and MapReduce", 1)
para("**Notebook:** notebooks/05_hadoop_hdfs_mapreduce_yarn.ipynb. Hadoop 3.3.6 runs as a single-node cluster "
     "(NameNode, DataNode, ResourceManager, NodeManager).")
bullet("**HDFS** stores files as blocks. source_records.csv (12.7 MB) was uploaded with a 4 MB block size and is "
       "stored as 4 blocks with replication 1 (one DataNode; a real cluster would use 3).")
bullet("**YARN** allocates memory and CPU containers to jobs: one node with 8 GB and 8 virtual cores.")
bullet("**MapReduce** (Hadoop Streaming with Python): the mapper emits year → (magnitude, deaths) for every earthquake, "
       "Hadoop shuffles and sorts by year, and the reducer computes per year the number of earthquakes and M5+ events, the "
       "maximum and average magnitude and the total deaths. YARN ran 2 map tasks and 1 reduce task; the 61 yearly results "
       "match pandas exactly.")
figure("ui_hdfs_overview.png", "HDFS NameNode web UI: cluster overview")
figure("ui_hdfs_blocks.png", "HDFS file browser: block information for source_records.csv")
figure("hadoop_cell14.png", "The mapper (Python)")
figure("hadoop_cell15.png", "The reducer (Python)")
figure("hadoop_cell16.png", "MapReduce job submitted to YARN and completed")
figure("ui_yarn_app.png", "YARN ResourceManager web UI: the earthquakes_per_year application, FINISHED and SUCCEEDED")
figure("hadoop_cell19.png", "MapReduce result compared with pandas: identical for all 61 years")

# ======================================================= TASK 5
doc.add_heading("7. Task 5: Analysis of Trends and Patterns", 1)
para("**Notebook:** notebooks/06_analysis_trends.ipynb. Most results cover the study region from 2000 to 2025 (7,519 "
     "earthquakes), where the regional catalogues are complete above about M4. NOAA data gives the long-term impact view.")
doc.add_heading("7.1 Activity over time", 2)
figure(str(FIGS / "fig1_yearly_trend.png"), "Earthquakes per year in the study region, all events and M5+", 15.0)
para("A typical year has about **244 earthquakes, 16 of them M5+**. Spikes follow the largest shocks: 2005 was **3.6 times** "
     "busier than normal (874 events) because of the Kashmir aftershocks, and 2008 and 2013 show the same pattern.")
doc.add_heading("7.2 Where earthquakes happen, and how deep", 2)
figure(str(FIGS / "fig2_epicentre_map.png"), "Epicentres coloured by depth class, with M7+ events ringed", 14.0)
figure(str(FIGS / "fig3_depth_by_country.png"), "Depth distribution in Afghanistan, Pakistan and India", 14.0)
para("Afghanistan (Hindu Kush) has the most earthquakes, but **80 % are intermediate-depth (median 141 km)**. In Pakistan "
     "**92 % are shallow (median 10 km)**, along the Chaman fault, Makran coast, Kirthar–Sulaiman ranges and the northern "
     "Himalayan front. Shallow earthquakes shake the surface far harder, which is why Pakistan has far more deaths.")
doc.add_heading("7.3 Magnitude–frequency law", 2)
figure(str(FIGS / "fig4_gutenberg_richter.png"), "Gutenberg–Richter distribution with the fitted line", 12.5)
para("Above M4.2 the counts follow a straight line with **b = 1.08** (seismology expects about 1), which confirms the "
     "merged catalogue is consistent. It predicts about **1.7 M6+ earthquakes a year** (48 observed in 26 years) and one "
     "**M7+ about every 7 years**; 7 occurred in 26 years, so planning should not assume long quiet gaps.")
doc.add_heading("7.4 What makes an earthquake deadly", 2)
figure(str(FIGS / "fig5_pakistan_deadliest.png"), "Deadliest earthquakes in Pakistan since 1965 (log scale)", 14.0)
figure(str(FIGS / "fig6_deaths_by_decade.png"), "Earthquake deaths worldwide per decade", 13.0)
para("Kashmir 2005 (M7.6, 76,213 deaths) accounts for about **92 % of Pakistan's recorded earthquake deaths**. Among "
     "M6–7 earthquakes, shallow ones are about **four times more likely to kill 100 or more** people than intermediate-depth "
     "ones (1.48 % vs 0.34 %). Worldwide deaths per decade are driven by a few catastrophes, not steady growth.")
doc.add_heading("7.5 Supporting decisions", 2)
table(["Decision area", "Recommended action"], [
    ("Building codes", "enforce seismic codes and retrofit schools and hospitals in the shallow belts first "
     "(Quetta–Chaman, Makran, northern Khyber Pakhtunkhwa and Kashmir)"),
    ("Preparedness", "size emergency stocks and rescue capacity to about one M6+ a year and one M7+ a decade"),
    ("Aftershocks", "plan relief camps and building inspections for months of continued shaking"),
    ("Public alerts", "include depth and distance to the nearest city, not only magnitude"),
], [3.5, 12.5], size=10)
doc.add_heading("7.6 Limitations", 2)
bullet("Earthquakes below about M4.2 are under-recorded, and regional catalogues start in 2000.")
bullet("Magnitude types (mb, Mw, ML) were standardised as labels but not converted to one scale.")
bullet("The province is that of the nearest town, so border earthquakes can be assigned to a neighbouring country.")
bullet("NOAA lists only damaging earthquakes, so impact totals are lower bounds.")
figure("ui_jupyter_06.png", "Task 5 notebook executed in Jupyter")

# ======================================================= CONCLUSION
doc.add_heading("8. Conclusion", 1)
para("Five earthquake-related sources in five formats (REST API JSON, CSV, QuakeML XML, a SQLite database and Excel) "
     "were extracted, standardised to one 49-column UTC schema, validated, enriched and merged into **31,753 unique "
     "earthquakes**. The dataset was loaded into SQLite and saved as CSV and Parquet, processed with Apache Spark on HDFS "
     "and with a MapReduce job on YARN, and both matched pandas. The analysis shows that Pakistan's earthquake risk comes "
     "from shallow earthquakes near populated areas, and gives measurable rates and locations for planning.")
para("**Code and data:** https://github.com/MuhammadAli200416/BDA-CCP-Earthquake-ETL")
