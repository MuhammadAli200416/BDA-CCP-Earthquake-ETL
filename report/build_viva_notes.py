"""Builds report/BDA_CCP_Viva_Notes.docx (then exported to PDF): a short, task-by-task explanation for viva preparation."""
from pathlib import Path
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT = Path(r"D:\PROJECTS\BDA_CCP\report\BDA_CCP_Viva_Notes.docx")
BODY, HEAD_FILL, BAND_FILL = "Times New Roman", "1B5E80", "C4E3F2"

doc = Document()
s = doc.sections[0]
s.page_width, s.page_height = Cm(21.0), Cm(29.7)
s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Cm(2.2)
st = doc.styles["Normal"]; st.font.name, st.font.size = BODY, Pt(11)
st.element.rPr.rFonts.set(qn("w:eastAsia"), BODY); st.paragraph_format.space_after = Pt(4)
for name, size in (("Title", 18), ("Heading 1", 14), ("Heading 2", 12)):
    h = doc.styles[name]; h.font.name, h.font.size, h.font.bold = BODY, Pt(size), True
    h.font.color.rgb = RGBColor(0, 0, 0)
    rf = h.element.get_or_add_rPr().find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts"); h.element.get_or_add_rPr().append(rf)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"): rf.set(qn(a), BODY)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"): rf.attrib.pop(qn(a), None)
    h.paragraph_format.space_before = Pt(10); h.paragraph_format.space_after = Pt(4)
    h.paragraph_format.keep_with_next = True

def runs(p, text):
    for i, part in enumerate(text.split("**")):
        if part: p.add_run(part).bold = (i % 2 == 1)
    return p

def para(text): return runs(doc.add_paragraph(), text)

def bullet(text):
    p = runs(doc.add_paragraph(style="List Bullet"), text); p.paragraph_format.space_after = Pt(2)

def shade(c, fill):
    shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), fill)
    c._tc.get_or_add_tcPr().append(shd)

def table(headers, rows, widths):
    t = doc.add_table(rows=1, cols=len(headers)); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]; r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(10)
        r.font.color.rgb = RGBColor(255, 255, 255); shade(c, HEAD_FILL)
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for ci, v in enumerate(row):
            p = cells[ci].paragraphs[0]; runs(p, str(v))
            for r in p.runs: r.font.size = Pt(10); r.bold = r.bold or ci == 0
            p.paragraph_format.space_after = Pt(0)
            if ri % 2 == 0: shade(cells[ci], BAND_FILL)
    for row in t.rows:
        for i, w in enumerate(widths): row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)

def qa(q, a):
    p = doc.add_paragraph(); r = p.add_run("Q: " + q); r.bold = True; p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.keep_with_next = True
    runs(doc.add_paragraph(), "A: " + a)

# ------------------------------------------------------------------ content
t = doc.add_paragraph(style="Title"); t.add_run("BDA CCP: Viva Preparation Notes")
para("Earthquake ETL pipeline for Pakistan and the surrounding region. For each task: what was done, how, and the "
     "numbers to remember. Likely viva questions are at the end.")

doc.add_heading("The project in one paragraph", 1)
para("Five earthquake-related sources in five different formats were **extracted** (Task 1), **cleaned and converted to one "
     "common 49-column format** (Task 2), then the four earthquake sources were **stacked and de-duplicated across sources** "
     "into 31,753 unique earthquakes and **loaded into SQLite**, CSV and Parquet (Task 3). The result was put in **HDFS** and "
     "processed with **PySpark** (Task 4) and with a **MapReduce job on YARN** (Hadoop demo), and finally analysed for "
     "**trends** with charts (Task 5).")
table(["Source", "Format", "Read with", "Role in the pipeline"], [
    ("USGS", "JSON from a REST API", "json + pandas.json_normalize", "earthquake records (main catalogue, 2000–2025)"),
    ("Kaggle", "CSV file", "pandas.read_csv", "earthquake records (global M5.5+, 1965–2016)"),
    ("EMSC", "QuakeML (XML), 2 files", "xml.etree.ElementTree", "earthquake records (second regional catalogue)"),
    ("GeoNames", "SQLite database", "sqlite3 + SQL queries", "lookup only: city, country and province names"),
    ("NOAA", "Excel workbook", "pandas.read_excel", "earthquake records with deaths, injuries and damage"),
], [2.2, 3.4, 4.3, 6.6])
para("**Key point:** four sources (USGS, Kaggle, EMSC, NOAA) describe earthquakes, so they were **merged**. GeoNames "
     "describes places, so it was **not merged as rows**. It was used to **enrich** each earthquake with its nearest city, "
     "country and province.")

doc.add_heading("Task 1: Data Extraction (notebook 01)", 1)
bullet("**USGS:** the API response is nested JSON. json_normalize flattened the \"features\" list, and the coordinates "
       "array [lon, lat, depth] was split into three columns. 7,217 records × 32 attributes.")
bullet("**Kaggle:** a plain CSV read with read_csv. 23,412 × 21. Date and time are in separate text columns, and 3 rows "
       "use a different (ISO) date format.")
bullet("**EMSC:** XML with namespaces. ElementTree walked every <event> and read time, latitude, longitude, depth, "
       "magnitude and region. Two files gave 3,506 records, and **93 events appeared in both files**.")
bullet("**GeoNames:** the tab-separated dumps were loaded into SQLite (geonames.db) and then **read back with SQL**, "
       "including a JOIN of cities with provinces. Cities 172,415 × 19 and provinces 3,865 × 4.")
bullet("**NOAA:** the search export was saved as Excel and read with read_excel. The first row (search parameters) was "
       "dropped. 2,525 × 38. Date is split over six columns (year, month, day, hour, minute, second).")
para("Nothing was cleaned in Task 1: the raw tables were saved unchanged (staging/*.pkl) so that every fix is visible in Task 2. "
     "Relationships were shown with evidence, for example 94 Kaggle IDs also appear in USGS.")

doc.add_heading("Task 2: Data Transformation (notebook 02)", 1)
para("Each earthquake source was converted to **the same 49 columns with the same data types**.")
bullet("**Missing values:** measured per column. Mostly-empty columns were not carried over. Missing NOAA hour or "
       "minute was filled with 0 and the precision recorded. Missing magnitude or depth was left empty and flagged, "
       "not invented. Missing deaths mean \"unknown\", not 0.")
bullet("**Duplicates:** the 93 EMSC events present in both files were removed (3,506 → 3,413).")
bullet("**Timestamps:** USGS epoch milliseconds, Kaggle MM/DD/YYYY + time, EMSC ISO text, NOAA six numbers: all "
       "converted to **UTC** and stored as ISO 8601 text as well.")
bullet("**Units:** EMSC depth was in **metres**, so it was divided by 1000 to give km like the others.")
bullet("**Categories:** 24 different spellings of magnitude type (mw, Mww, MB, mb, ...) were mapped to 6 labels "
       "(Mw, mb, Ms, ML, Md, Other/Unknown). The values were not converted between scales, because that needs "
       "region-specific formulas.")
bullet("**Validation:** latitude, longitude, time, depth and magnitude ranges were checked. Bad values were flagged "
       "or set to missing (3 negative Kaggle depths set to 0). **0 records had to be removed.**")
bullet("**Zero depths:** a depth of exactly 0 km usually means the agency could not determine the depth, so these "
       "records were kept but flagged (flag_zero_depth) as uncertain instead of being treated as real surface events.")
bullet("**Feature engineering:** year, month, hour, decade, season, magnitude class, depth class (shallow <70 km, "
       "intermediate 70–300, deep >300), energy in joules (log10E = 1.5M + 4.8), in_study_region, and min-max scaled "
       "magnitude and depth.")
bullet("**GeoNames enrichment:** each earthquake got its nearest city (population ≥ 1,000). Lat/lon were turned into "
       "3-D unit vectors so the nearest city is the largest dot product, then the haversine formula gave the distance in km. "
       "The city's province came from the GeoNames admin1 table.")
bullet("**Aggregation:** summaries per source, per Pakistani province and per magnitude/depth class.")

doc.add_heading("Task 3: Consolidation and Loading (notebook 03)", 1)
bullet("**Combine:** because all four tables now had identical columns, they were simply stacked with pd.concat: "
       "**36,567 source records**.")
bullet("**Merge the same earthquake across sources:** big earthquakes are reported by several agencies. Two records were "
       "linked when they were within **120 seconds** (1 hour or 1 day for NOAA's partial times), **100 km** and "
       "**1.0 magnitude**. Linked records were grouped with a **union-find** algorithm: 4,814 links, **31,753 unique earthquakes**.")
bullet("**Master record:** each group keeps the best source's values in the order USGS > EMSC > Kaggle > NOAA, and "
       "NOAA's deaths, injuries and damage are copied onto it. Example: Kashmir 2005 was in all four sources and became one event.")
bullet("**Checks:** every record belongs to one event, IDs unique, nothing lost, all values in range, all times UTC: all PASS.")
bullet("**Load:** SQLite database database/earthquakes.db with two tables: earthquake_events (31,753, one per real "
       "earthquake) and source_records (36,567, linked by event_id as a foreign key), plus indexes. It was read back with "
       "SQL and matched exactly.")
bullet("**Save:** final dataset as CSV (10.3 MB) and Parquet (2.4 MB, compressed and keeps data types; used by Spark).")

doc.add_heading("Task 4: Spark Processing (notebook 04)", 1)
bullet("The Parquet file was copied into **HDFS** (hdfs dfs -put) and read by **PySpark** from hdfs://localhost:9000.")
bullet("**Schema:** printSchema() shows 43 typed columns taken from the Parquet file. show(5) shows the first rows.")
bullet("**Filter:** M5+ earthquakes in the study region = 626. Shallow strong (M6+) earthquakes in Pakistan.")
bullet("**groupBy + agg + orderBy:** count, avg, max, sum per country, per class and per decade.")
bullet("**Spark SQL:** registered a temp view and ran 4 queries: yearly trend, Pakistani provinces, strongest earthquake "
       "per country (ROW_NUMBER window function), events by hour.")
bullet("**Save:** 5 result tables written as Parquet to HDFS and to outputs/spark.")
bullet("**Pandas vs Spark:** same answer. On 31,753 rows pandas took about 20 ms and Spark about 1.5 s (varies per run), because Spark spends "
       "time planning and scheduling. Spark wins when data no longer fits on one machine.")

doc.add_heading("Hadoop: HDFS, YARN, MapReduce (notebook 05)", 1)
bullet("**HDFS** (single-node: 1 NameNode, 1 DataNode): files are split into **blocks**. source_records.csv (12.7 MB) was "
       "uploaded with a 4 MB block size, and hdfs fsck shows it as **4 blocks**, replication 1 (only one DataNode; normally 3).")
bullet("**YARN** (ResourceManager + NodeManager) allocates memory and CPU containers: 1 node, 8 GB, 8 vcores.")
bullet("**MapReduce** (Hadoop Streaming, Python): the **mapper** reads each CSV line and emits year → (magnitude, "
       "deaths). Hadoop **shuffles and sorts** by year. The **reducer** counts events and M5+ events, takes max and average "
       "magnitude and sums deaths per year. It ran with 2 map tasks and 1 reduce task and produced 61 years; the result "
       "**matches pandas exactly**.")

doc.add_heading("Task 5: Trends and Patterns (notebook 06)", 1)
table(["Trend", "Finding"], [
    ("Over time", "about 244 earthquakes a year in the region, 16 of M5+. 2005 had 874 (3.6×) because of Kashmir aftershocks"),
    ("Location and depth", "Afghanistan (Hindu Kush) has the most, but 80 % are intermediate-depth, 70–300 km (median 141 km). Pakistan's are 92 % shallow (median 10 km)"),
    ("Gutenberg–Richter", "b = 1.08 (expected ≈ 1), so the merged data is consistent. About 1.7 M6+ per year, one M7+ about every 7 years"),
    ("Deaths", "Kashmir 2005 = about 92 % of Pakistan's earthquake deaths. Shallow M6–7 events are about 4× more likely to kill 100+"),
], [3.5, 13.0])
para("**Decisions supported:** building codes and retrofitting in the shallow belts (Quetta–Chaman, Makran, northern KP/Kashmir), "
     "emergency stock sized to the yearly rates, planning for aftershocks, and using depth and distance in public alerts.")

doc.add_heading("Likely viva questions", 1)
qa("Were all five datasets merged into one?",
   "No. The four earthquake sources were merged into one table of 31,753 earthquakes. GeoNames is reference data about "
   "places, so it was used as a lookup to add the nearest city, country and province to each earthquake.")
qa("How did you handle the different formats?",
   "Each format got a suitable reader in Task 1 (json_normalize, read_csv, ElementTree, SQL, read_excel). In Task 2 every "
   "source was mapped to the same 49 columns and data types, so they could simply be stacked.")
qa("How did you know two records were the same earthquake?",
   "Same time within 120 s, epicentres within 100 km and magnitudes within 1.0. Matching pairs were grouped with "
   "union-find, and the most reliable source supplied the values.")
qa("Why those thresholds (120 s, 100 km, 1.0)?",
   "Agencies report the same earthquake a few seconds and up to tens of km apart, and with different magnitude scales "
   "(mb vs Mw). Two separate earthquakes within 2 minutes and 100 km of each other are rare.")
qa("Why SQLite, and why keep the source_records table?",
   "SQLite is a full SQL database in one file, with no server, readable from Python, Spark or any SQL tool. "
   "source_records keeps every original row with event_id as a foreign key, so each merged event can be traced back.")
qa("Why UTC?", "Sources used different time formats. UTC is a single, time-zone-free standard, so times can be compared and matched.")
qa("Why did you not delete records with missing values?",
   "Deleting would lose real earthquakes. Values were flagged instead; missing deaths mean unknown, not zero.")
qa("Why Parquet instead of CSV?",
   "Parquet is columnar and compressed (2.4 MB vs 10.3 MB), keeps data types, and Spark reads only the columns it needs.")
qa("What is the difference between a Spark DataFrame and a pandas DataFrame?",
   "A pandas DataFrame lives in one machine's memory and runs immediately. A Spark DataFrame is split into partitions across "
   "machines, and its operations are lazy: Spark builds a plan, optimises it and runs it in parallel when an action is called.")
qa("Why was pandas faster than Spark here?",
   "The data is small (31,753 rows). Spark's start-up, planning and scheduling overhead dominates. Its advantage appears "
   "with data too big for one machine.")
qa("What does HDFS do with a big file?",
   "Splits it into blocks (128 MB by default; 4 MB in our demo) and stores copies of each block on several DataNodes. "
   "The NameNode keeps track of where each block is.")
qa("What are the map, shuffle and reduce steps in your job?",
   "Map: each line becomes (year, magnitude, deaths). Shuffle: Hadoop groups all values of the same year together. "
   "Reduce: per year, count events and M5+, max and average magnitude, total deaths.")
qa("Why does Pakistan have more deaths than Afghanistan, which has more earthquakes?",
   "Afghanistan's Hindu Kush earthquakes are mostly intermediate-depth (median 141 km); Pakistan's are shallow "
   "(median 10 km) and near towns. Shallow earthquakes shake the surface far harder.")
qa("What is YARN?", "Hadoop's resource manager. It gives jobs containers of memory and CPU on the cluster nodes and tracks them.")
qa("What is the b-value?",
   "The slope of the Gutenberg–Richter law. A b-value near 1 means each magnitude step is about 10 times rarer. "
   "We got 1.08, which shows the merged catalogue behaves like a real earthquake catalogue.")

OUT.parent.mkdir(exist_ok=True); doc.save(OUT); print("saved", OUT)
