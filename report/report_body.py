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
     "different units, time formats and identifiers, and the same earthquake is often reported by several of them. No "
     "single source answers the questions that matter for planning: where earthquakes happen, how often strong ones "
     "occur, and which ones kill people. This project builds an ETL pipeline that combines five sources into one "
     "consistent dataset, stores it in a database, processes it with Apache Spark and Hadoop, and analyses the trends.")
doc.add_heading("1.1 Tools", 2)
table(["Tool", "Version", "Used for"], [
    ("Python, pandas, NumPy", "3.11.9, 2.2.3, 1.26.4", "extraction, transformation, analysis"),
    ("Jupyter", "kernel \"Python (BDA_CCP)\"", "one notebook per task"),
    ("SQLite", "built into Python", "source database (GeoNames) and target database"),
    ("Apache Hadoop", "3.3.6, single node", "HDFS storage, YARN, MapReduce"),
    ("Apache Spark / PySpark", "3.5.9 / 3.5.10", "big data processing and Spark SQL"),
    ("matplotlib", "3.11", "charts for Task 5"),
], [4.5, 4.5, 7.0])
para("The work is split into six notebooks, one per task plus one for Hadoop. Each was run from top to bottom with "
     "the project's own Python environment, so every table and number in this report comes from an executed cell.")
figure("ui_jupyter_all.png", "The six notebooks executed in Jupyter with the Python (BDA_CCP) kernel "
       "(Tasks 1–5 and the Hadoop notebook)")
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

h = doc.add_heading("1.3 Pipeline overview", 2); h.paragraph_format.page_break_before = True
para("The diagram shows how the data moves through the project, from the five raw sources to the final analysis. "
     "Each dark band is one task and has its own notebook.")
figure(str(BASE / "report" / "screenshots" / "pipeline.png"), "End-to-end ETL and big data pipeline of the project", 12.5)
bullet("**Extract (Task 1):** each source is read with a method suited to its format, and the raw tables are saved unchanged.")
bullet("**Transform (Task 2):** the four earthquake sources are cleaned and converted to one 49-column schema. "
       "GeoNames is used as a lookup to add the nearest city and province.")
bullet("**Consolidate and load (Task 3):** records of the same earthquake from different sources are matched and merged, "
       "and the result is stored in SQLite and saved as CSV and Parquet.")
bullet("**Process (Task 4 and Hadoop):** the files are copied into HDFS, processed in parallel by Spark and by a MapReduce "
       "job that YARN runs, and both results are checked against pandas.")
bullet("**Analyse (Task 5):** trends and patterns are charted and turned into recommendations.")

# ======================================================= TASK 1
doc.add_heading("2. Task 1: Data Extraction", 1)
para("**Notebook:** notebooks/01_extraction.ipynb. The five sources differ in format and in how they are reached "
     "(a web API, a flat file, XML, a SQL database and a spreadsheet), so each needs its own reader. Nothing is cleaned "
     "at this stage: every table is saved exactly as received, so that each correction made later is visible and can "
     "be justified in Task 2.")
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
figure("task1_cell08.png", "EMSC QuakeML parsed into a table")
para("QuakeML is XML with namespaces, so every element has to be looked up with its namespace prefix. The parser walks "
     "each <event> and reads its time, position, depth and magnitude into one row. The output shows two things that Task 2 "
     "must handle: depth is given in **metres** (33000 = 33 km), and the two EMSC exports overlap, so **93 events appear "
     "in both files**.")
figure("task1_cell13.png", "GeoNames read from SQLite with a SQL JOIN of cities and provinces")
para("GeoNames is the SQL source. The city table stores only a province code, so the JOIN with the admin1 table "
     "(country_code + \".\" + admin1_code) turns it into a province name. The query returns 579 Pakistani cities, "
     "largest first, which confirms the relationship between the two tables before it is used to place earthquakes.")
doc.add_heading("2.1 Common attributes and relationships", 2)
table(["Concept", "USGS", "Kaggle", "EMSC", "NOAA"], [
    ("Time", "epoch milliseconds", "date + time text", "ISO 8601 text", "6 separate columns"),
    ("Depth", "km", "km", "metres", "km"),
    ("Magnitude", "mag + magType", "Magnitude + Type", "mag + type", "Mag (no type)"),
    ("Event ID", "id + alias ids", "ID", "publicID", "none"),
], [2.6, 3.4, 3.4, 3.2, 3.4], size=9)
bullet("**The four catalogues describe the same earthquakes:** they share time, location and magnitude, so the same "
       "event can be matched across them. There is also a direct key link: 94 Kaggle IDs appear among the USGS alias IDs.")
bullet("**Earthquakes to GeoNames:** a spatial link from each epicentre to the nearest city and its province.")
bullet("**NOAA to the catalogues:** NOAA has no event ID, so it can only be joined on date and location. This is what "
       "adds deaths and damage to the other sources' events.")

# ======================================================= TASK 2
doc.add_heading("3. Task 2: Data Transformation", 1)
para("**Notebook:** notebooks/02_transform.ipynb. The goal is that the four earthquake sources end with **the same 49 "
     "columns, the same data types and the same units**, so they can simply be stacked in Task 3. GeoNames is not "
     "turned into earthquake rows; it is used to enrich them.")
table(["Step", "What was done", "Effect on quality"], [
    ("A. Cleaning", "missing values measured per column; mostly-empty columns dropped; missing NOAA hour/minute set to 0 "
     "with the precision recorded; missing magnitude, depth and deaths left empty; 93 duplicated EMSC events removed "
     "(3,506 → 3,413)", "no invented values, no double counting"),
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
doc.add_heading("3.1 Reasoning behind the main decisions", 2)
bullet("**Missing values were not filled or deleted.** Deleting a record with no depth would lose a real earthquake, and "
       "inventing a magnitude would distort every statistic built on it. In NOAA a blank death count means \"unknown\", "
       "not zero, so it stays blank and impact totals are reported as lower bounds.")
bullet("**Partial NOAA times keep their precision.** 25 old NOAA events give their time only to the minute, hour or day. The missing parts "
       "were set to 0 so the event has a timestamp, and a time_precision column records how exact it is. Task 3 uses "
       "this to allow a wider matching window for those events.")
bullet("**Everything is converted to UTC.** The sources use four different time formats. One time zone and one format "
       "make times directly comparable, which the cross-source matching in Task 3 depends on.")
bullet("**Zero depths are flagged, not changed.** A depth of exactly 0 km usually "
       "means the depth could not be determined, so it is marked as uncertain rather than treated as a real surface event.")
bullet("**Magnitude labels are standardised but not converted.** mb, Mw and ML measure different things, and converting "
       "between them needs region-specific formulas, so only the spellings were unified.")
figure("task2_cell21.png", "Nearest city, province and country added to each earthquake")
para("To place each earthquake, its coordinates were compared with the 149,428 GeoNames cities that have at least 1,000 "
     "people. Latitude and longitude were turned into 3-D unit vectors, so the nearest city is the one with the largest "
     "dot product; this is exact on a sphere and fast enough for 36,000 earthquakes. The haversine formula then gives the "
     "distance in km, and the province comes from the GeoNames admin1 table. The output shows the median distance to the "
     "nearest city: about 33 km for the regional sources, but 116 km for Kaggle, because its global catalogue includes "
     "many earthquakes under the ocean.")

# ======================================================= TASK 3
doc.add_heading("4. Task 3: Consolidation and Loading", 1)
para("**Notebook:** notebooks/03_consolidate_load.ipynb. After Task 2 the four earthquake tables have identical columns, "
     "so they were stacked into one table of **36,567 source records**. Stacking alone would count a large earthquake "
     "several times, because USGS, EMSC, Kaggle and NOAA often report the same event. The main work of Task 3 is to "
     "recognise these duplicates across sources and merge them.")
doc.add_heading("4.1 Matching the same earthquake across sources", 2)
para("Two records from different sources were treated as the same earthquake when all three conditions held:")
table(["Rule", "Threshold", "Why this value"], [
    ("Origin time", "within 120 s (1 hour or 1 day for NOAA's partial times)", "agencies' times for the same event differ "
     "by a few seconds; two separate earthquakes within 2 minutes and 100 km are rare"),
    ("Epicentre distance", "within 100 km (haversine)", "agencies place the same epicentre up to tens of km apart"),
    ("Magnitude", "difference of 1.0 or less", "agencies use different magnitude scales (mb, Mw), which can differ by "
     "several tenths"),
], [3.0, 5.0, 8.0], size=9)
para("Matching pairs were grouped with a **union-find** algorithm. It makes the grouping transitive: if USGS matches EMSC "
     "and EMSC matches Kaggle, all three join one event even if USGS and Kaggle fall just outside the tolerance. Each group "
     "became one event. Its values come from the most detailed source (USGS, then EMSC, Kaggle, NOAA), and NOAA's deaths, "
     "injuries and damage are copied onto it, so impact data is not lost when NOAA is not the main source.")
table(["Result", "Value"], [
    ("Source records combined", "36,567"), ("Cross-source links", "4,814"),
    ("**Unique earthquakes**", "**31,753**"), ("Reported by both EMSC and USGS", "2,960"),
    ("Kaggle events matched to NOAA impact data", "1,506"), ("In all four catalogues", "21"),
], [10.0, 6.0])
figure("task3_cell08.png", "The 2005 Kashmir earthquake: four source records merged into one event")
para("The Kashmir earthquake shows the matching on a real case. EMSC, NOAA, USGS and Kaggle all report it, with origin "
     "times within about 5 seconds of each other, epicentres within about 15 km and the same magnitude, 7.6. Their depths "
     "differ (10 to 26 km), which is normal between agencies. The four records become one event that keeps USGS's location "
     "and NOAA's death toll of 76,213.")
doc.add_heading("4.2 Verifying, loading and saving", 2)
para("Automatic checks confirmed that every source record belongs to exactly one event, event IDs are unique, no record "
     "was lost, all values are in range and every time is in UTC; all passed. The data was then loaded into a **SQLite** "
     "database, chosen because it is a full SQL database in a single file that needs no server and can be read from Python, "
     "Spark or any SQL tool. It has two tables: **earthquake_events** (31,753 rows, one per real earthquake, primary key "
     "event_id) and **source_records** (36,567 rows, with event_id as a foreign key). Keeping the source records means "
     "every merged event can be traced back to what each agency reported. The final dataset was also saved as CSV (10.3 MB) "
     "and Parquet (2.4 MB). Parquet is compressed and keeps the data types, which makes it the input for Spark.")
figure("task3_cell20.png", "Data read back from SQLite with SQL: the strongest earthquakes in Pakistan")
para("Reading the data back with SQL verifies the load. The query lists the strongest earthquakes in Pakistan with their "
     "depth, nearest city, province, deaths and contributing sources. The M7.7 Awaran (2013) and M7.6 Kashmir (2005) "
     "earthquakes are at the top, and their sources column shows they were merged from several catalogues.")

# ======================================================= TASK 4
doc.add_heading("5. Task 4: Big Data Processing with Apache Spark", 1)
para("**Notebook:** notebooks/04_spark_processing.ipynb. The Parquet dataset was copied into HDFS and read by PySpark "
     "from hdfs://localhost:9000, so the processing reads from distributed storage, as it would on a cluster.")
table(["Operation", "Result"], [
    ("Load and schema", "31,753 rows × 43 typed columns read from Parquet (printSchema)"),
    ("Filter", "626 M5+ earthquakes in the study region; shallow M6+ earthquakes in Pakistan"),
    ("groupBy, agg, orderBy", "events, average and maximum magnitude, depth, energy and deaths per country and decade"),
    ("Spark SQL", "yearly trend, ranking of Pakistani provinces, strongest earthquake per country (ROW_NUMBER window)"),
    ("Save", "5 result tables written as Parquet to HDFS and outputs/spark"),
], [4.0, 12.0], size=10)
para("The country aggregation already shows the main pattern of the project: Afghanistan has the most earthquakes "
     "(4,472) but they are deep (average 138 km), while Pakistan's 2,217 are shallow (average 27 km) and caused "
     "84,184 deaths, by far the most in the region.")
figure("task4_cell16.png", "Spark SQL: Pakistani provinces ranked by number of earthquakes")
para("The same data registered as a view can be queried with ordinary SQL. Khyber Pakhtunkhwa has the most earthquakes "
     "and the most deaths (the 2005 Kashmir earthquake is assigned to it by its nearest town). Balochistan has almost as "
     "many earthquakes and the strongest one (M7.7, Awaran 2013).")
figure("ui_spark_jobs.png", "Spark Web UI: the jobs created by the DataFrame and SQL operations")
para("Spark is lazy: transformations only build a plan, and a job runs when an action such as show() needs a result. "
     "The Spark UI lists those jobs. Job 0 reads the Parquet file from HDFS and the later jobs are the aggregation and "
     "the SQL query, each finishing in a few seconds or less.")
figure("ui_spark_dag_crop.png", "Spark Web UI: physical plan of the province query", 7.0)
para("The plan of the province query shows how Spark executes it: scan the Parquet file (31,753 rows), filter to "
     "Pakistan (2,217 rows), aggregate within each partition, exchange (shuffle) the partial results by province, "
     "and aggregate again to 7 rows. This two-step aggregation is what lets the same query run in parallel on a cluster.")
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
    ("Time on this data (31,753 rows), one run", "18 ms", "1,445 ms (mostly scheduling overhead)"),
], [4.5, 5.5, 6.0], size=9)
para("Both gave identical results. Pandas is faster here because the data is small and Spark spends most of its time "
     "planning and scheduling. Spark's advantage appears when the data no longer fits on one machine, and the same code "
     "then runs unchanged on a cluster.")

# ======================================================= HADOOP
doc.add_heading("6. Hadoop: HDFS, YARN and MapReduce", 1)
para("**Notebook:** notebooks/05_hadoop_hdfs_mapreduce_yarn.ipynb. Hadoop 3.3.6 runs as a single-node cluster: a "
     "NameNode and DataNode for HDFS, and a ResourceManager and NodeManager for YARN.")
figure("ui_hdfs_blocks.png", "HDFS file browser: block information for source_records.csv")
para("HDFS stores a file as fixed-size blocks. source_records.csv (12.7 MB) was uploaded with a 4 MB block size, so it "
     "is stored as **4 blocks**. The screenshot shows block 0: exactly 4,194,304 bytes (4 MB), stored on the one DataNode. "
     "The NameNode keeps this map of blocks to DataNodes. On a real cluster each block would have 3 copies on different "
     "machines, so the file survives the loss of a node; here the replication is 1 because there is only one DataNode.")
doc.add_heading("6.1 MapReduce job: earthquakes per year", 2)
para("The job reads the consolidated CSV from HDFS and computes, for every year, the number of earthquakes and M5+ "
     "events, the maximum and average magnitude and the total deaths. It uses Hadoop Streaming, so the mapper and "
     "reducer are Python scripts that read standard input and write standard output.")
figure("hadoop_cell14.png", "The mapper (Python)")
para("The **map** step runs on each input split in parallel. For every CSV line it skips the header and non-earthquakes "
     "and emits a key-value pair: the year as key, and the magnitude and deaths as value.")
figure("hadoop_cell15.png", "The reducer (Python)")
para("Between the two steps Hadoop **shuffles and sorts** the pairs, so all values for one year reach the reducer "
     "together and in order. The **reduce** step walks through them, keeps running totals for the current year, and "
     "writes one line per year when the key changes.")
figure("hadoop_cell16.png", "The MapReduce job submitted to YARN and completed")
para("The job log shows the full life cycle: submission, map 0% to 100%, reduce to 100%, and \"completed successfully\". "
     "The counters confirm the data flow: 31,754 input lines (31,753 events plus the header), 31,573 earthquake records "
     "emitted by the mappers, and 61 output rows, one per year. When the output was read back from HDFS and compared with "
     "the same calculation in pandas, the counts, maximum magnitudes and deaths were identical for all 61 years.")
figure("ui_yarn_app.png", "YARN ResourceManager: the earthquakes_per_year application")
para("YARN ran the job: it gave the job containers of memory and CPU on the NodeManager (one node with 8 GB and 8 cores) "
     "and tracked it to the end. The application page shows the final state FINISHED with status SUCCEEDED, and the "
     "resources used (about 175,000 MB-seconds of memory and 108 vcore-seconds).")

# ======================================================= TASK 5
doc.add_heading("7. Task 5: Analysis of Trends and Patterns", 1)
para("**Notebook:** notebooks/06_analysis_trends.ipynb. Most results cover the study region from 2000 to 2025 (7,519 "
     "earthquakes), where the regional catalogues are complete above about M4, so years can be compared fairly. NOAA data "
     "gives the long-term view of human impact.")
doc.add_heading("7.1 Activity over time", 2)
figure(str(FIGS / "fig1_yearly_trend.png"), "Earthquakes per year in the study region, all events and M5+", 15.0)
para("A typical year has about **244 earthquakes, 16 of them M5+**, and this rate is steady over 25 years. The spikes "
     "follow the largest shocks: 2005 was **3.6 times** busier than normal (874 events) because of the Kashmir aftershocks, "
     "and 2008 (Ziarat) and 2013 (Awaran) show the same pattern. Earthquakes cluster in time: a large shock is followed "
     "by months of smaller ones.")
doc.add_heading("7.2 Where earthquakes happen, and how deep", 2)
figure(str(FIGS / "fig2_epicentre_map.png"), "Epicentres coloured by depth class, with M7+ events ringed", 14.0)
figure(str(FIGS / "fig3_depth_by_country.png"), "Depth distribution in Afghanistan, Pakistan and India", 14.0)
para("Afghanistan (Hindu Kush) has the most earthquakes, but **80 % are intermediate-depth (median 141 km)**. In Pakistan "
     "**92 % are shallow (median 10 km)**, along the Chaman fault, Makran coast, Kirthar–Sulaiman ranges and the northern "
     "Himalayan front. A shallow earthquake shakes the surface far harder than a deep one of the same magnitude, which is "
     "why Pakistan, with fewer earthquakes, has far more deaths.")
doc.add_heading("7.3 Magnitude–frequency law", 2)
figure(str(FIGS / "fig4_gutenberg_richter.png"), "Gutenberg–Richter distribution with the fitted line", 12.5)
para("Seismology expects each magnitude step to be about ten times rarer. Above M4.2 the counts follow a straight line "
     "with **b = 1.08** (expected about 1), which confirms that the merged catalogue is consistent. The fit predicts about "
     "**1.7 M6+ earthquakes a year** (48 observed in 26 years) and one **M7+ about every 7 years**; 7 occurred in 26 years, "
     "so planning should not assume long quiet gaps.")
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

# ======================================================= CONCLUSION
doc.add_heading("8. Conclusion", 1)
para("Five earthquake-related sources in five formats (REST API JSON, CSV, QuakeML XML, a SQLite database and Excel) "
     "were extracted, standardised to one 49-column UTC schema, validated, enriched and merged into **31,753 unique "
     "earthquakes**. The dataset was loaded into SQLite and saved as CSV and Parquet, processed with Apache Spark on HDFS "
     "and with a MapReduce job on YARN, and both matched pandas. The analysis shows that Pakistan's earthquake risk comes "
     "from shallow earthquakes near populated areas, and gives measurable rates and locations for planning.")
para("**Code and data:** https://github.com/MuhammadAli200416/BDA-CCP-Earthquake-ETL")
