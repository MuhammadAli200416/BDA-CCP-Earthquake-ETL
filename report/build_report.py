"""Builds report/BDA_CCP_Report.docx. Re-run after each task; sections are added as tasks finish.
Styling follows Ali's sample report: Times New Roman body, bold headings, teal header tables with
light-blue banded rows, Arial info box on page 2. No page border (Ali adds it himself).
"""
from pathlib import Path
from docx import Document
from docx.shared import Pt, Cm, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BASE = Path(r"D:\PROJECTS\BDA_CCP")
ASSETS = BASE / "report" / "assets"
SHOTS = BASE / "report" / "screenshots"
OUT = BASE / "report" / "BDA_CCP_Report.docx"

HEAD_FILL, BAND_FILL = "1B5E80", "C4E3F2"
BODY = "Times New Roman"

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)          # A4, as the brief requires
for side in ("left_margin", "right_margin"):
    setattr(sec, side, Cm(2.54))
sec.top_margin, sec.bottom_margin = Cm(2.54), Cm(2.54)

st = doc.styles["Normal"]
st.font.name, st.font.size = BODY, Pt(11)
st.element.rPr.rFonts.set(qn("w:eastAsia"), BODY)
st.paragraph_format.space_after = Pt(6)
st.paragraph_format.line_spacing = 1.08

for name, size in (("Heading 1", 14), ("Heading 2", 12), ("Heading 3", 11)):
    h = doc.styles[name]
    h.font.name, h.font.size, h.font.bold, h.font.italic = BODY, Pt(size), True, False
    h.font.color.rgb = RGBColor(0, 0, 0)
    rpr = h.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts"); rpr.append(rf)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rf.set(qn(a), BODY)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        rf.attrib.pop(qn(a), None)
    h.paragraph_format.space_before = Pt(12 if size == 14 else 8)
    h.paragraph_format.space_after = Pt(6)
    h.paragraph_format.keep_with_next = True

# ---------- helpers
def para(text="", bold=False, size=None, align=None, font=None, after=None, italic=False):
    p = doc.add_paragraph()
    if text:
        add_runs(p, text, bold=bold, size=size, font=font, italic=italic)
    if align: p.alignment = align
    if after is not None: p.paragraph_format.space_after = Pt(after)
    return p

def add_runs(p, text, bold=False, size=None, font=None, italic=False):
    """**bold** segments inside text are rendered bold."""
    parts = text.split("**")
    for i, part in enumerate(parts):
        if not part: continue
        r = p.add_run(part)
        r.bold = bold or (i % 2 == 1)
        r.italic = italic
        if size: r.font.size = Pt(size)
        if font:
            r.font.name = font
            r._element.rPr.rFonts.set(qn("w:eastAsia"), font)
    return p

def bullet(text, level=0):
    p = doc.add_paragraph(style="List Bullet" if level == 0 else "List Bullet 2")
    add_runs(p, text)
    p.paragraph_format.space_after = Pt(3)
    return p

def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), fill)
    tcPr.append(shd)

def table(headers, rows, widths_cm, first_col_bold=True, size=10):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]
        c.text = ""
        r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(size)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        shade(c, HEAD_FILL)
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for ci, val in enumerate(row):
            cells[ci].text = ""
            p = cells[ci].paragraphs[0]
            add_runs(p, str(val), bold=(first_col_bold and ci == 0), size=size)
            p.paragraph_format.space_after = Pt(0)
            if ri % 2 == 0: shade(cells[ci], BAND_FILL)
    for row in t.rows:
        for i, w in enumerate(widths_cm):
            row.cells[i].width = Cm(w)
    # repeat header row on new pages
    trPr = t.rows[0]._tr.get_or_add_trPr(); h = OxmlElement("w:tblHeader"); h.set(qn("w:val"), "true"); trPr.append(h)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t

FIG = [0]
def figure(image_name, caption, width_cm=16.0):
    path = Path(image_name) if Path(image_name).is_absolute() else SHOTS / image_name
    if path.exists():
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if not Path(image_name).is_absolute():   # notebook screenshot: show at about real size, at most the text width
            from PIL import Image
            px = Image.open(path).width / 1.5          # captured at 1.5x
            width_cm = min(width_cm, px / 37.8 * 0.85)
        p.add_run().add_picture(str(path), width=Cm(width_cm))
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.space_after = Pt(2)
    else:
        placeholder(caption)
        return
    FIG[0] += 1
    para(f"Figure {FIG[0]}: {caption}", italic=True, size=10, align=WD_ALIGN_PARAGRAPH.CENTER, after=10)

def placeholder(what):
    """A clearly marked spot where Ali pastes a screenshot."""
    t = doc.add_table(rows=1, cols=1); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = t.rows[0].cells[0]; c.width = Cm(16)
    c.text = ""
    p = c.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(f"[ INSERT SCREENSHOT HERE: {what} ]"); r.bold = True; r.font.color.rgb = RGBColor(0xC0, 0, 0)
    for _ in range(3): c.add_paragraph()
    trPr = t.rows[0]._tr.get_or_add_trPr(); cs = OxmlElement("w:cantSplit"); trPr.append(cs)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)

def code_block(text):
    for line in text.strip("\n").split("\n"):
        p = doc.add_paragraph()
        r = p.add_run(line if line else " "); r.font.name = "Consolas"; r.font.size = Pt(9)
        r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
        p.paragraph_format.space_after = Pt(0); p.paragraph_format.left_indent = Cm(0.5)
        pPr = p._p.get_or_add_pPr(); shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), "F2F2F2"); pPr.append(shd)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)

def rule(p):
    pPr = p._p.get_or_add_pPr(); b = OxmlElement("w:pBdr")
    for side in ("top", "bottom"):
        e = OxmlElement(f"w:{side}"); e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "12")
        e.set(qn("w:space"), "6"); e.set(qn("w:color"), "000000"); b.append(e)
    pPr.append(b)

def page_break():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

# ======================================================= TITLE PAGE (copied from sample)
for _ in range(2): para(after=0)
p = para(align=WD_ALIGN_PARAGRAPH.CENTER, after=24)
p.add_run().add_picture(str(ASSETS / "bahria_logo.png"), width=Cm(7.6))
para("Big Data Analytics", bold=True, size=36, align=WD_ALIGN_PARAGRAPH.CENTER, after=12)
para("(CSC – 488)", bold=True, size=36, align=WD_ALIGN_PARAGRAPH.CENTER, after=18)
para("CCP", bold=True, size=24, align=WD_ALIGN_PARAGRAPH.CENTER, after=18)
para("Submitted To Miss Kubra Bashir", bold=True, size=20, align=WD_ALIGN_PARAGRAPH.CENTER, after=18)
for line in ("Syed Muhammad Ali", "02-134232-062", "BSCS – 7A"):
    para(line, bold=True, size=14, align=WD_ALIGN_PARAGRAPH.CENTER, after=6)
page_break()

# ======================================================= PAGE 2: info box (same style as sample)
for _ in range(3): para(after=0)
box = doc.add_table(rows=1, cols=1); box.style = "Table Grid"; box.alignment = WD_TABLE_ALIGNMENT.CENTER
bc = box.rows[0].cells[0]; bc.width = Cm(8.5); bc.text = ""
for i, line in enumerate(("CCP (Assignment No. 03)", "Submission Due Date: 18 December 2026",
                          "Marks 10 CLO2,PLO4,BT:C3 | CLO3,PLO3,BT:C4")):
    bp = bc.paragraphs[0] if i == 0 else bc.add_paragraph()
    bp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_runs(bp, line, bold=True, size=11, font="Arial")
    bp.paragraph_format.space_before = Pt(6); bp.paragraph_format.space_after = Pt(6)
para(after=18)
p = para("ANY ASSIGNMENT FOUND COPIED, WILL BE MARKED AS ZERO", bold=True, size=10, font="Arial", after=12)
rule(p)
para("Instructions", bold=True, size=9, font="Arial", after=6)
for line in ("Students will perform this assignment individually.",
             "Assignment should be done only on A4 size paper and will also be uploaded on LMS.",
             "The deadline will not be extended for any reason.",
             "Copied assignments would have zero marks.",
             "The name, class, section, department, and roll number on the sheets must be mentioned correctly.",
             "Make a single PDF file as both soft and hard copies are mandatory."):
    b = doc.add_paragraph(style="List Bullet"); add_runs(b, line, bold=True, size=9, font="Arial")
    b.paragraph_format.left_indent = Cm(1.5); b.paragraph_format.space_after = Pt(4)
page_break()

# ======================================================= 1. INTRODUCTION
doc.add_heading("1. Selected Domain and Problem Statement", 1)
para("**Domain: Seismic hazard analytics (earthquakes), focusing on Pakistan and the surrounding region.**")
para("Pakistan lies where the Indian and Eurasian tectonic plates meet, and it has a long record of damaging "
     "earthquakes (for example Kashmir 2005 and Awaran 2013). Earthquake information is spread across several "
     "independent organisations. Each publishes it in its own format, with different units, timestamp styles "
     "and identifiers. This project builds an ETL (Extract, Transform, Load) pipeline that pulls earthquake "
     "catalogues, impact records and geographic reference data from five different sources and turns them into one "
     "consistent dataset. That dataset is stored in a database and analysed with Apache Spark to find trends in "
     "earthquake frequency, magnitude, depth and impact.")

doc.add_heading("2. Working Environment and Tools", 1)
para("All work was done locally on a Windows 11 PC. The table lists the tools and versions used.")
table(["Tool", "Version", "Used for"], [
    ("Python", "3.11.9 (project virtual environment .venv)", "All extraction and transformation code"),
    ("pandas / NumPy", "2.2.3 / 1.26.4", "Reading and transforming the source data"),
    ("Jupyter (VS Code)", "kernel \"Python (BDA_CCP)\"", "Notebooks for each task"),
    ("SQLite (sqlite3)", "built into Python", "SQL source database and target database"),
    ("openpyxl", "latest", "Reading the Excel (spreadsheet) source"),
    ("Apache Hadoop", "3.3.6 (single-node, pseudo-distributed)", "HDFS storage, YARN resource manager, MapReduce"),
    ("Apache Spark / PySpark", "3.5.9 / 3.5.10", "Big Data processing and Spark SQL"),
    ("Java", "JDK 8 (1.8.0_411)", "Runtime required by Hadoop and Spark"),
], [3.6, 5.4, 7.0])

# ======================================================= 3. DATA SOURCES
doc.add_heading("3. Data Sources and Links", 1)
para("Five independent sources were selected. Each has a different format and is reached in a different way "
     "(web API, flat file, XML, SQL database and spreadsheet), as Task 1 requires.")
table(["#", "Source (provider)", "Format", "Link"], [
    ("1", "USGS Earthquake Catalog, FDSN Event Web Service (U.S. Geological Survey)", "GeoJSON (REST API)",
     "https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&starttime=2000-01-01&endtime=2026-01-01"
     "&minlatitude=23&maxlatitude=37&minlongitude=60&maxlongitude=78&minmagnitude=3&orderby=time-asc&limit=20000"),
    ("2", "Significant Earthquakes, 1965–2016 (Kaggle, compiled from the USGS National Earthquake Information Center)",
     "CSV", "https://www.kaggle.com/datasets/usgs/earthquake-database"),
    ("3", "EMSC (European-Mediterranean Seismological Centre) FDSN Event Service, two exports",
     "QuakeML XML", "https://www.seismicportal.eu/fdsnws/event/1/query?format=xml&minlatitude=23&maxlatitude=37"
     "&minlongitude=60&maxlongitude=78 (service: https://www.seismicportal.eu/fdsn-wsevent.html)"),
    ("4", "GeoNames geographical database: cities and first-level administrative regions",
     "Tab-separated text loaded into SQLite", "https://download.geonames.org/export/dump/ "
     "(cities file and admin1CodesASCII.txt)"),
    ("5", "NOAA NCEI/WDS Global Significant Earthquake Database (doi:10.7289/V5TD9V7K)",
     "TSV export saved as Excel (.xlsx)", "https://www.ngdc.noaa.gov/hazel/view/hazards/earthquake/search"),
], [0.8, 5.6, 3.0, 6.6], size=9)

# ======================================================= TASK 1
doc.add_heading("4. Task 1: Data Extraction (E)", 1)
para("**Notebook:** notebooks/01_extraction.ipynb. **Method:** each source is read with the Python library that "
     "fits its format. The data is kept exactly as received, so that all cleaning happens visibly in Task 2. "
     "The extracted tables are saved unchanged in a staging folder (staging/*.pkl), and Task 2 starts from them.")

doc.add_heading("4.1 Source 1: USGS Earthquake Catalog (REST API, GeoJSON)", 2)
para("**Purpose and relevance:** USGS is the main global authority for earthquake detection. The file is the "
     "response of the USGS FDSN event web service for every earthquake of magnitude 3 or more between 2000 and 2025 "
     "inside the study box (latitude 23°–37°N, longitude 60°–78°E). The box covers Pakistan, Afghanistan, eastern Iran and "
     "north-west India. It is the main event catalogue for the region.")
para("**Extraction method:** the JSON response is loaded with Python's json module. The nested \"features\" list "
     "is flattened into a table with pandas.json_normalize. The coordinate array [longitude, latitude, depth] "
     "is split into three columns. The request URL is printed from the file's own metadata as proof of the API call.")
code_block('''with open(RAW / "query.json", encoding="utf-8") as f:
    usgs_raw = json.load(f)
usgs = pd.json_normalize(usgs_raw["features"])''')
para("**Result:** 7,217 records × 32 attributes. Time is stored as Unix epoch milliseconds (UTC), and depth is in kilometres.")
figure("task1_cell03.png", "USGS data extracted from the REST API response (first 5 records)")

doc.add_heading("4.2 Source 2: Kaggle Significant Earthquakes 1965–2016 (CSV)", 2)
para("**Purpose and relevance:** a global historical catalogue of earthquakes of magnitude 5.5 or more, compiled from the USGS "
     "National Earthquake Information Center. It provides a 50-year baseline that the regional USGS file "
     "(which starts in 2000) does not cover.")
para("**Extraction method:** pandas.read_csv. **Result:** 23,412 records × 21 attributes. Date (MM/DD/YYYY) "
     "and time are stored in separate text columns. Three rows hold a full ISO timestamp instead, which is a "
     "timestamp inconsistency fixed in Task 2.")
figure("task1_cell06.png", "Kaggle CSV extracted with pandas (first 5 records)")

doc.add_heading("4.3 Source 3: EMSC catalogue (QuakeML XML)", 2)
para("**Purpose and relevance:** an independent second catalogue from the European-Mediterranean Seismological "
     "Centre for the same region. It is used to cross-check USGS locations and magnitudes. It was downloaded as two "
     "QuakeML exports (2000–2018 and 2018–2024).")
para("**Extraction method:** the XML is parsed with xml.etree.ElementTree. QuakeML uses XML namespaces, so a "
     "namespace map is used. For every <event> the origin time, latitude, longitude, depth, magnitude, magnitude "
     "type and Flinn-Engdahl region are read, and the two files are combined into one table.")
code_block('''NS = {"b": "http://quakeml.org/xmlns/bed/1.2"}
for ev in ET.parse(path).getroot().iter("{http://quakeml.org/xmlns/bed/1.2}event"):
    origin_time = ev.find("b:origin/b:time/b:value", NS).text
    depth_m     = ev.find("b:origin/b:depth/b:value", NS).text''')
para("**Result:** 1,999 + 1,507 = 3,506 records × 12 attributes. The two files overlap during 2018, and **93 events "
     "appear in both** (duplicates removed in Task 2). Depth is in **metres**, unlike the other sources.")
figure("task1_cell08.png", "EMSC QuakeML parsed into a table, showing the 93 overlapping events")

doc.add_heading("4.4 Source 4: GeoNames reference data (SQL database, SQLite)", 2)
para("**Purpose and relevance:** earthquake catalogues only give coordinates. GeoNames provides cities with "
     "their population, and first-level administrative regions (provinces). With these, each earthquake can be "
     "linked to the nearest populated place and province, which supports exposure and impact analysis.")
para("**Extraction method:** the GeoNames dumps are headerless tab-separated files. They were loaded once, "
     "unchanged, into a SQLite database (raw_data/geonames.db, tables cities and admin1_codes). The data was "
     "then extracted from the database with SQL queries through Python's sqlite3 module and pandas.read_sql. "
     "A SQL JOIN shows the relationship between the two tables. Values were read as text with "
     "keep_default_na=False, because otherwise pandas would turn Namibia's country code \"NA\" into a missing value.")
code_block('''SELECT c.name AS city, a.name_ascii AS province, c.population
FROM cities c
LEFT JOIN admin1_codes a ON a.code = c.country_code || '.' || c.admin1_code
WHERE c.country_code = 'PK' ORDER BY population DESC''')
para("**Result:** cities 172,415 records × 19 attributes; admin1_codes 3,865 records × 4 attributes. The SQL join "
     "returned 579 Pakistani cities with their province.")
figure("task1_cell11.png", "GeoNames cities table extracted from SQLite with SQL")
figure("task1_cell13.png", "SQL JOIN of cities and provinces (Pakistan, largest cities first)")

doc.add_heading("4.5 Source 5: NOAA Significant Earthquake Database (spreadsheet)", 2)
para("**Purpose and relevance:** the only source with impact data. It records deaths, injuries, damage (in millions of USD), "
     "houses destroyed and tsunami flags, which turns physical events into human and economic consequences.")
para("**Extraction method:** NOAA's search export (TSV) was saved as an Excel workbook and read with "
     "pandas.read_excel. The first row of the export is not an earthquake. It holds the search parameters "
     "(1965 <= Year >= 2024) in an extra \"Search Parameters\" column, so that row and column are dropped. "
     "**Result:** 2,525 records × 38 attributes. Date and time are split across six columns (Year, Mo, Dy, Hr, Mn, Sec).")
figure("task1_cell15.png", "NOAA data extracted from the Excel workbook (first 5 records)")

doc.add_heading("4.6 Number of records and attributes", 2)
table(["Source", "Format", "Records", "Attributes"], [
    ("1. USGS", "GeoJSON (REST API)", "7,217", "32"),
    ("2. Kaggle", "CSV", "23,412", "21"),
    ("3. EMSC (2 files)", "QuakeML XML", "3,506", "12"),
    ("4a. GeoNames cities", "SQLite", "172,415", "19"),
    ("4b. GeoNames admin1", "SQLite", "3,865", "4"),
    ("5. NOAA", "Excel", "2,525", "38"),
], [4.5, 4.5, 3.5, 3.5])

doc.add_heading("4.7 Common attributes and relationships", 2)
para("The sources describe the same real-world events with different names, units and formats. Task 2 must "
     "resolve the differences shown below.")
table(["Concept", "USGS", "Kaggle", "EMSC", "NOAA", "Difference"], [
    ("Event time", "epoch ms (UTC)", "Date + Time text", "ISO 8601 \"Z\"", "6 separate columns", "convert to ISO 8601 UTC"),
    ("Location", "lat / lon", "Latitude / Longitude", "lat / lon (text)", "Latitude / Longitude", "numeric decimal degrees"),
    ("Depth", "km", "km", "metres", "km", "convert EMSC to km"),
    ("Magnitude", "mag + magType", "Magnitude + Type", "mag + type", "Mag (no type)", "standardise type labels"),
    ("Event ID", "id + alias ids", "ID", "publicID", "none", "cross-catalogue matching"),
    ("Place", "free text", "none", "region name", "\"COUNTRY: AREA\"", "nearest GeoNames city"),
], [2.4, 2.4, 2.8, 2.6, 2.8, 3.0], size=9)
bullet("**Catalogue to catalogue (USGS, Kaggle, EMSC, NOAA):** the same earthquake appears in several catalogues. "
       "Records can be matched on time (within seconds), location (within a few km) and magnitude. There is also a "
       "direct key link: **94 Kaggle IDs appear among the USGS alias IDs**.")
bullet("**Earthquakes to GeoNames:** a spatial relationship. Each event's latitude and longitude is linked to the "
       "nearest city, and from there to its province and country.")
bullet("**Inside GeoNames:** cities.country_code + \".\" + cities.admin1_code = admin1_codes.code (foreign key).")
bullet("**NOAA to catalogues:** NOAA has no event ID, so it is joined on date and location. This adds deaths and damage "
       "to the matched events.")
para("Inside the study region (latitude 23°–37°N, longitude 60°–78°E) the sources hold 7,217 (USGS), 267 (Kaggle), "
     "3,506 (EMSC) and 108 (NOAA) events.")
figure("task1_cell19.png", "Evidence of relationships: shared IDs, time ranges and records in the study region")

# Placeholder for VS Code evidence screenshot (Ali)
para("**Execution evidence (VS Code):**")
placeholder("Task 1 notebook open in VS Code after Run All, kernel \"Python (BDA_CCP)\" visible")

# ======================================================= TASK 2
page_break()
doc.add_heading("5. Task 2: Data Transformation (T)", 1)
para("**Notebook:** notebooks/02_transform.ipynb. **Input:** the raw tables saved by Task 1. **Output:** one cleaned "
     "table per source (staging/clean_*.pkl), each with exactly the same 49 columns, plus summary tables in "
     "outputs/task2/. Every step below explains what was done and how it improves data quality.")

doc.add_heading("5.1 A. Data cleaning", 2)
para("**Missing values.** The share of missing values in every column was measured first.")
table(["Case", "Decision", "Reason"], [
    ("Columns more than 80% empty (Kaggle error columns, NOAA \"Missing\", \"Vol\")", "Not carried into the common schema", "Too sparse to analyse"),
    ("Kaggle Magnitude Type (3 rows)", "Labelled \"Unknown\"", "The magnitude value itself is present"),
    ("NOAA hour / minute / second missing (25 rows)", "Filled with 0; time_precision records day / hour / minute", "Keeps the event without inventing accuracy"),
    ("NOAA magnitude (11) and depth (41) missing", "Left empty and flagged", "Imputing a magnitude would distort the analysis"),
    ("NOAA deaths, injuries, damage missing", "Left empty, not 0", "In NOAA, missing means unknown, not none"),
], [5.5, 5.5, 5.0], size=9)
para("**Duplicates.** No source had duplicate rows inside itself, except EMSC. Its two downloads overlap during 2018, "
     "so **93 events were exported twice** with identical values. The second copy was dropped (3,506 → 3,413). The same earthquake "
     "reported by different catalogues is a matching problem, which is handled during consolidation in Task 3.")
figure("task2_cell06.png", "Duplicate check; 93 duplicated EMSC events removed")

doc.add_heading("5.2 B, E, F. Normalisation, measurement units and timestamps", 2)
para("All four earthquake sources were mapped onto one common schema with snake_case column names and identical data "
     "types: source, source_event_id, event_time_utc, event_time_iso, time_precision, latitude, longitude, depth_km, "
     "magnitude, magnitude_type, event_type, review_status, place_raw and the NOAA impact fields (deaths, "
     "injuries, damage_musd, houses_destroyed, houses_damaged, tsunami, mmi).")
table(["Source", "Original timestamp", "Conversion to ISO 8601 UTC", "Depth unit"], [
    ("USGS", "Unix epoch in milliseconds", "pd.to_datetime(unit=\"ms\", utc=True)", "km (unchanged)"),
    ("Kaggle", "MM/DD/YYYY + HH:MM:SS in two columns; 3 rows in ISO", "explicit format; the 3 ISO rows parsed separately", "km (unchanged)"),
    ("EMSC", "ISO 8601 text ending in Z", "parsed directly as UTC", "metres → km (÷ 1000)"),
    ("NOAA", "six numeric columns Year…Sec", "assembled into one timestamp; missing parts recorded in time_precision", "km (unchanged)"),
], [2.0, 4.6, 6.0, 3.4], size=9)
para("Every timestamp is stored as a timezone-aware UTC value and as ISO 8601 text, for example "
     "2000-01-01T05:24:35.290Z. Damage is kept in USD millions, and EMSC depth was converted from metres to "
     "kilometres, so 33000 m became 33.0 km. As a normalisation technique, magnitude and depth were also min-max scaled "
     "to 0–1 (magnitude_scaled, depth_scaled) so the two measures can be compared directly.")
figure("task2_cell12.png", "Depth distribution per source after unit standardisation (all in km)")

doc.add_heading("5.3 G. Standardising categories", 2)
para("The magnitude type was written in **24 different ways** (for example mb, Mb, MB, mww, MWW, mwc, m). These were "
     "mapped to six standard labels. Event types were mapped to earthquake, nuclear_explosion, explosion and "
     "rock_burst. Review status was mapped to reviewed or automatic (EMSC \"manual\" = reviewed).")
table(["Standard label", "Raw labels mapped to it", "Records"], [
    ("Mw (moment)", "MW, MWB, MWC, MWR, MWW, mw, mwb, mwc, mwr, mww", "18,360"),
    ("mb (body-wave)", "MB, Mb, mb, mblg", "13,657"),
    ("Ms (surface-wave)", "MS, Ms, ms", "1,714"),
    ("ML (local)", "ML, ml", "167"),
    ("Md (duration)", "MD, md", "7"),
    ("Other / Unknown", "MH / m, missing, NOAA (no type)", "5 / 2,657"),
], [3.8, 9.2, 3.0], size=9)

doc.add_heading("5.4 H. Data validation", 2)
para("Each record was checked against physical limits. Records that cannot be placed in space or time would be "
     "removed. Records with a correctable problem were fixed and flagged, so they can be excluded later with the "
     "quality_ok column.")
table(["Rule", "Valid range", "Action", "Records affected"], [
    ("Latitude / longitude", "−90…90 / −180…180", "Remove", "0"),
    ("Event time", "present, not future, after 1900", "Remove", "0"),
    ("Negative depth", "depth ≥ 0 km", "Set to 0 km and flag", "3 (Kaggle)"),
    ("Depth exactly 0", "", "Flag (depth not determined)", "170 Kaggle, 1 EMSC, 10 NOAA"),
    ("Depth over 700 km", "≤ 700 km", "Set to missing and flag", "0"),
    ("Magnitude", "0…10", "Set to missing and flag", "0 invalid; 11 missing (NOAA)"),
    ("Partial timestamp", "time to the second", "Flag", "25 (NOAA)"),
], [3.6, 4.0, 4.4, 4.0], size=9)
figure("task2_cell16.png", "Validation log per source")

doc.add_heading("5.5 D. Feature engineering", 2)
table(["New attribute", "Derived from", "Purpose"], [
    ("year, month, hour_utc, decade, season", "event_time_utc", "Trends over time and seasonality"),
    ("magnitude_class", "Minor <4, Light 4–4.9, Moderate 5–5.9, Strong 6–6.9, Major 7–7.9, Great 8+", "Groups events by severity"),
    ("depth_class", "Shallow <70 km, Intermediate 70–300 km, Deep >300 km", "Shallow earthquakes cause more surface damage"),
    ("energy_joules", "Gutenberg–Richter: log10 E = 1.5·M + 4.8", "Energy can be summed; it grows about 32× per magnitude unit"),
    ("in_study_region", "latitude 23–37°N, longitude 60–78°E", "Selects the Pakistan region from global sources"),
    ("nearest_city, province, country_code, city_population, distance_to_city_km", "nearest GeoNames city (great-circle distance) + admin1 join", "Places each event and supports exposure analysis"),
    ("casualties", "deaths + injuries (NOAA)", "One human-impact measure"),
    ("magnitude_scaled, depth_scaled", "min-max normalisation", "Comparable 0–1 scale"),
], [4.6, 6.4, 5.0], size=9)
para("**Merging with GeoNames.** Each earthquake was matched to its nearest city among 149,428 GeoNames cities with a "
     "population of at least 1,000. Coordinates were turned into 3-D unit vectors, so the nearest city is the one with the largest "
     "dot product, and the haversine formula gives the distance in km. The city's country and admin-1 code were then joined to "
     "the province table. For example, the first USGS event (M5.1, 1 January 2000) is 29.9 km from Rustaq in Takhar, "
     "Afghanistan.")
figure("task2_cell21.png", "Nearest city, province and country added to each event")

doc.add_heading("5.6 C / I. Aggregation and summarisation", 2)
figure("task2_cell23.png", "Summary statistics per source (count, minimum, average and maximum magnitude, depth)")
para("Grouping the USGS study-region events by province shows where earthquakes happen most often. Badakhshan "
     "(Afghanistan) has the most events (2,684), but they are deep (average 162 km). In Pakistan, Khyber Pakhtunkhwa (830) "
     "and Balochistan (679) lead. Balochistan's earthquakes are shallow (average 18.7 km) and released the most energy, "
     "including the M7.7 Awaran earthquake of 2013.")
figure("task2_cell26.png", "Earthquakes per Pakistani province (count, average and maximum magnitude, depth, total energy)")
figure("task2_cell29.png", "Magnitude class versus depth class (USGS, study region)")
para("NOAA's impact data, grouped by decade, gives total deaths, injuries and damage. Inside the study region, Pakistan "
     "has the highest recorded death toll (84,184 across 40 damaging earthquakes), most of it from the 2005 Kashmir earthquake.")
figure("task2_cell32.png", "Damaging earthquakes in the study region by country (NOAA)")

para("**How the transformation improves quality and consistency:** after Task 2, four sources with different "
     "formats, units, timestamp styles and category labels share exactly the same 49 columns. Duplicates are removed, "
     "suspect values are corrected or flagged instead of silently dropped, and every event is placed geographically. "
     "This makes the sources directly comparable and ready to consolidate in Task 3.")
para("**Execution evidence (VS Code):**")
placeholder("Task 2 notebook open in VS Code after Run All")

# ======================================================= TASK 3
page_break()
doc.add_heading("6. Task 3: Data Consolidation and Loading (L)", 1)
para("**Notebook:** notebooks/03_consolidate_load.ipynb. **Input:** the four cleaned tables from Task 2. "
     "**Output:** the SQLite database database/earthquakes.db and the final dataset in CSV and Parquet "
     "(outputs/consolidated/).")

doc.add_heading("6.1 Combining the sources", 2)
para("Because Task 2 gave every source the same 49 columns with the same data types, the four tables were simply "
     "stacked (concatenated) into one DataFrame of **36,567 source records**. The notebook first checks that column names "
     "and data types are identical in all sources, and that units and category labels now take the same values everywhere.")
figure("task3_cell03.png", "Consistency check and combined source records")

doc.add_heading("6.2 Matching the same earthquake across catalogues", 2)
para("A large earthquake is reported by several organisations, so stacking alone would count it several times. "
     "Records from different sources were linked as the same earthquake when the origin times were within 120 seconds "
     "(1 hour or 1 day when NOAA only gives the hour or the date), the epicentres were within 100 km (haversine distance) "
     "and the magnitudes differed by at most 1.0. Linked records were grouped with a union-find algorithm. Each group "
     "became one event whose master record comes from the most detailed catalogue (priority USGS → EMSC → Kaggle → NOAA). "
     "NOAA's deaths, injuries, damage and tsunami information was merged onto that master record.")
table(["Result", "Value"], [
    ("Source records combined", "36,567"),
    ("Cross-source links made", "4,814"),
    ("Unique earthquakes after matching", "31,753"),
    ("Events reported by both EMSC and USGS", "2,960"),
    ("Kaggle events matched to NOAA impact records", "1,506"),
    ("Events confirmed by all four catalogues", "21"),
], [10.0, 6.0])
para("For example, the 2005 Kashmir earthquake (M7.6) appears in EMSC, NOAA, USGS and Kaggle with origin times "
     "less than 5 seconds apart and epicentres within about 15 km. It becomes one event that carries USGS's location and NOAA's "
     "death toll of 76,213.")
figure("task3_cell08.png", "The 2005 Kashmir earthquake: four source records linked to one event")

doc.add_heading("6.3 Verifying accuracy and completeness", 2)
para("Automatic checks confirm the following: every source record belongs to exactly one event, event IDs are unique, no event was lost, "
     "every NOAA impact record was carried over, all coordinates, depths and magnitudes are within their valid ranges, and every "
     "timestamp is present and in UTC. All checks passed. The missing values that remain are expected. Impact "
     "fields exist only for the events NOAA recorded as damaging, and the place description is not provided by Kaggle.")
figure("task3_cell12.png", "Accuracy and completeness checks (all passed)")

doc.add_heading("6.4 Loading into the database", 2)
para("The consolidated dataset was loaded into a **SQLite** database (database/earthquakes.db, 17.5 MB). SQLite was "
     "chosen because it is a full SQL database stored in a single file. It needs no server, so it is easy to submit and "
     "to read again from Python, Spark or any SQL tool.")
table(["Table", "Rows", "Contents"], [
    ("earthquake_events", "31,753", "consolidated dataset, one row per real earthquake (primary key event_id), 43 columns"),
    ("source_records", "36,567", "every cleaned source record with event_id as a foreign key, so each event can be traced back to its sources"),
], [3.6, 2.0, 10.4], size=9)
para("Indexes were added on time, region (in_study_region, country_code, province) and magnitude to speed up "
     "retrieval. Timestamps are stored as ISO 8601 UTC text.")

doc.add_heading("6.5 Retrieving the data to verify the load", 2)
para("The data was read back from the database. The row counts match the DataFrames exactly (31,753 events and 36,567 "
     "source records), and a round-trip comparison shows identical numeric values and timestamps. Three SQL queries "
     "demonstrate retrieval: the strongest earthquakes in Pakistan with their impact, a JOIN back to the source records, "
     "and events per Pakistani province aggregated in SQL.")
figure("task3_cell18.png", "Row counts in the database match the DataFrames")
figure("task3_cell20.png", "SQL retrieval: strongest earthquakes in Pakistan with deaths and damage")
figure("task3_cell22.png", "SQL retrieval: earthquakes per province of Pakistan")

doc.add_heading("6.6 Saving the final dataset", 2)
para("The final consolidated dataset was saved as outputs/consolidated/earthquakes_consolidated.csv (10.3 MB) and "
     "earthquakes_consolidated.parquet (2.4 MB). Parquet is about four times smaller because it is a compressed columnar "
     "format, and it keeps the data types (for example the UTC timestamp). That makes it the input for the Spark work in Task 4.")

doc.add_heading("6.7 How the pipeline handles variation between the sources", 2)
table(["Variation", "Example", "How it is handled"], [
    ("Format", "nested JSON, flat CSV, namespaced XML, SQL tables, Excel", "a suitable reader per source (Task 1), then one common schema (Task 2)"),
    ("Structure", "coordinates in an array; date split over 2 or 6 columns", "flattened and assembled into the same columns"),
    ("Units", "EMSC depth in metres, the others in km", "converted to km before combining"),
    ("Timestamps", "epoch ms, MM/DD/YYYY + time, ISO \"Z\", split numeric fields", "all converted to UTC and ISO 8601; precision recorded"),
    ("Categories", "24 spellings of magnitude type", "mapped to 6 standard labels"),
    ("Same event in many sources", "USGS + EMSC + Kaggle + NOAA", "time, distance and magnitude matching; one master record"),
], [3.0, 6.0, 7.0], size=9)
para("**Execution evidence (VS Code):**")
placeholder("Task 3 notebook open in VS Code after Run All")
placeholder("database/earthquakes.db opened in a SQLite viewer (optional, e.g. DB Browser for SQLite)")

# ======================================================= TASK 4
page_break()
doc.add_heading("7. Task 4: Big Data Processing Using Apache Spark", 1)
para("**Notebook:** notebooks/04_spark_processing.ipynb. The consolidated Parquet file from Task 3 was first copied "
     "into **HDFS** (hdfs://localhost:9000/bda_ccp/input/) and then read by **PySpark 3.5** from HDFS. Spark ran in "
     "local mode with 12 cores, which the brief allows. Results were written back as Parquet both to HDFS "
     "(/bda_ccp/output/) and to the local folder outputs/spark/.")

doc.add_heading("7.1 Loading the data and showing the schema", 2)
para("spark.read.parquet() loaded all **31,753 rows × 43 columns**. Spark took the column types directly from the "
     "Parquet file (timestamp, double, integer, boolean, string), so no schema had to be declared by hand.")
code_block('''spark = SparkSession.builder.master("local[*]").appName("BDA_CCP_Earthquakes") \\
        .config("spark.sql.session.timeZone", "UTC").getOrCreate()
df = spark.read.parquet("hdfs://localhost:9000/bda_ccp/input/earthquakes_consolidated.parquet")
df.printSchema()
df.show(5)''')
figure("task4_cell01.png", "Consolidated dataset copied into HDFS")
figure("task4_cell06.png", "Spark DataFrame schema (printSchema)")
figure("task4_cell07.png", "First five records (show)")

doc.add_heading("7.2 Filtering", 2)
para("filter() was used to select the earthquakes of magnitude 5 or more inside the study region (**626 events**), and the "
     "shallow (under 70 km), strong (M6 or more) earthquakes in Pakistan, which are the most damaging kind. The two strongest are "
     "the M7.7 Awaran earthquake of 2013 (825 deaths) and the M7.6 Kashmir earthquake of 2005 (76,213 deaths).")
figure("task4_cell09.png", "Filtering: shallow strong earthquakes in Pakistan, ordered by magnitude")

doc.add_heading("7.3 groupBy, aggregation (sum, count, avg) and orderBy", 2)
para("groupBy() with count(), avg(), max() and sum() summarised the events per country of the study region, per "
     "magnitude and depth class, and per decade of impact. orderBy() sorted the results. Afghanistan has the most "
     "events (4,472), but they are deep (average 138 km). Pakistan's 2,217 events are much shallower (average 26.8 km), "
     "which is why Pakistan has by far the highest death toll in the region (84,184).")
code_block('''df.filter("in_study_region").groupBy("country_code") \\
  .agg(F.count("*").alias("events"), F.avg("magnitude"), F.max("magnitude"),
       F.avg("depth_km"), F.sum("energy_joules"), F.sum("deaths")) \\
  .orderBy(F.desc("events")).show()''')
figure("task4_cell11.png", "groupBy and aggregation per country in the study region")
figure("task4_cell13.png", "Deaths, injuries and damage per decade (sum, count, avg)")

doc.add_heading("7.4 Spark SQL queries", 2)
para("The DataFrame was registered as a temporary view (earthquakes) and queried with Spark SQL. Four queries "
     "were run: the yearly trend in the study region, a ranking of Pakistani provinces with deaths and damage, the "
     "strongest earthquake of each country (using the ROW_NUMBER() window function), and the distribution by hour of day.")
code_block('''df.createOrReplaceTempView("earthquakes")
spark.sql("""SELECT province, COUNT(*) AS events, ROUND(AVG(magnitude),2) AS avg_magnitude,
                    MAX(magnitude) AS max_magnitude, SUM(COALESCE(deaths,0)) AS total_deaths
             FROM earthquakes WHERE country_code='PK' AND in_study_region
             GROUP BY province ORDER BY events DESC""").show()''')
figure("task4_cell15.png", "Spark SQL query 1: yearly earthquake trend in the study region")
figure("task4_cell16.png", "Spark SQL query 2: Pakistani provinces ranked by number of earthquakes")
figure("task4_cell17.png", "Spark SQL query 3: strongest earthquake per country (window function)")

doc.add_heading("7.5 Saving the results in Parquet format", 2)
para("Five result tables (yearly_trend_region, pakistan_provinces, region_by_country, impact_by_decade, "
     "region_m5_events) were written with df.write.parquet() to HDFS (/bda_ccp/output/) and to outputs/spark/. "
     "One of them was read back to confirm the files are valid.")
figure("task4_cell20.png", "Results saved as Parquet locally and in HDFS")

doc.add_heading("7.6 Explanations", 2)
para("**What is Apache Spark?** Apache Spark is an open-source engine for processing large amounts of data in "
     "parallel. A program is split into many small tasks that run at the same time on the cores of one machine or on "
     "many machines in a cluster. Spark keeps intermediate data in memory wherever possible, which makes it much faster "
     "than disk-based MapReduce. It includes libraries for SQL (Spark SQL), streaming, machine learning (MLlib) and "
     "graph processing.")
para("**What is a Spark DataFrame?** A Spark DataFrame is a distributed table with named, typed columns, similar to "
     "a pandas DataFrame or a database table. The rows are split into partitions spread across the cluster. Operations "
     "on it (filter, groupBy, join) are lazy: Spark records them as a plan and only runs them when a result is needed, "
     "for example with show(), count() or write. The Catalyst optimiser can then improve the whole plan before running it.")
para("**How does Spark SQL support data processing?** Spark SQL lets the same distributed data be queried with "
     "ordinary SQL (SELECT, WHERE, GROUP BY, JOIN, window functions). A DataFrame is registered as a view, and "
     "spark.sql() returns a new DataFrame. SQL and DataFrame code compile to the same optimised execution plan, so "
     "analysts can use familiar SQL while the work still runs in parallel. Spark SQL also reads and writes structured formats "
     "such as Parquet, CSV, JSON and JDBC databases directly.")
para("**Why is Spark useful for large datasets?** It scales horizontally: more data is handled by adding machines, "
     "not by buying a bigger one. It processes partitions in parallel and caches data in memory. It is fault tolerant, "
     "because a lost partition is recomputed from its lineage. It also works with Hadoop: it reads from and writes to HDFS and can run on "
     "YARN, as this project does with HDFS.")
para("**Pandas compared with Spark.** The same aggregation (events and average magnitude per country) was run in "
     "both and gave identical results.")
table(["", "Pandas", "Apache Spark"], [
    ("Where it runs", "one process on one machine", "many tasks in parallel, on one machine or a cluster"),
    ("Data size", "must fit in the machine's memory", "larger than memory; split into partitions"),
    ("Execution", "eager: each line runs immediately", "lazy: builds a plan, optimises it, runs it when an action is called"),
    ("Speed on this data (31,753 rows)", "57 ms", "1,664 ms (job planning and scheduling overhead)"),
    ("Best for", "small to medium data, quick analysis", "big data, production pipelines, data in HDFS"),
], [4.0, 5.5, 6.5], size=9)
para("On a small dataset pandas is faster, because Spark spends time planning and scheduling the job. Spark's advantage "
     "appears when the data no longer fits on one machine. The same Spark code then runs unchanged on a cluster.")
para("**Execution evidence (VS Code):**")
placeholder("Task 4 notebook open in VS Code after Run All")
placeholder("Spark Web UI (http://localhost:4040) showing the completed jobs (take while the notebook is running)")

# ======================================================= HADOOP (HDFS, YARN, MAPREDUCE)
FIGS = BASE / "outputs" / "figures"
page_break()
doc.add_heading("8. Hadoop: HDFS Storage, YARN and a MapReduce Job", 1)
para("**Notebook:** notebooks/05_hadoop_hdfs_mapreduce_yarn.ipynb. Spark in Task 4 already read its input from HDFS. "
     "This notebook shows the Hadoop side directly: how HDFS stores the files in blocks, the YARN cluster that runs jobs, "
     "and a MapReduce job on the consolidated dataset. Hadoop 3.3.6 runs as a single-node cluster on the laptop "
     "(one NameNode, one DataNode, one ResourceManager and one NodeManager). Each command is run from Python with "
     "subprocess, so the notebook records the command and its real output.")

doc.add_heading("8.1 HDFS: storing the data in blocks", 2)
para("hdfs dfsadmin -report shows the cluster capacity and the one live DataNode. A folder structure was created "
     "(/bda_ccp/raw, /bda_ccp/consolidated, /bda_ccp/mapreduce) and the raw source files and the consolidated outputs were "
     "copied in with hdfs dfs -put. To show how HDFS splits a file, source_records.csv (12.7 MB) was uploaded with a "
     "4 MB block size, and hdfs fsck lists the **4 blocks** it was split into, the DataNode that holds each one and the "
     "replication factor. The replication factor is 1 because there is only one DataNode. On a real cluster it would be 3, "
     "so that each block survives the loss of a machine.")
code_block(r"""hdfs dfs -mkdir -p /bda_ccp/raw /bda_ccp/consolidated /bda_ccp/mapreduce/input
hdfs dfs -D dfs.blocksize=4194304 -put -f outputs\consolidated\source_records.csv /bda_ccp/consolidated/
hdfs fsck /bda_ccp/consolidated/source_records.csv -files -blocks -locations""")
figure("hadoop_cell03.png", "HDFS cluster report (capacity, one live DataNode)")
figure("hadoop_cell05.png", "Folders created in HDFS and the data files uploaded")
figure("hadoop_cell07.png", "hdfs fsck: source_records.csv stored as 4 blocks, replication 1, status HEALTHY")
figure("hadoop_cell08.png", "Space used by each HDFS folder (hdfs dfs -du -h)")
figure("hadoop_cell10.png", "Reading a file back from HDFS (hdfs dfs -cat)")

doc.add_heading("8.2 YARN: the resource manager", 2)
para("YARN schedules jobs on the cluster. yarn node -list and the ResourceManager REST API show one running node "
     "with **8 GB of memory and 8 virtual cores** available for containers. Every MapReduce task below ran in a YARN container.")
figure("hadoop_cell12.png", "YARN node list and cluster resources")

doc.add_heading("8.3 MapReduce: earthquakes per year", 2)
para("The job counts earthquakes per year from the consolidated CSV in HDFS and also computes the number of M5+ events, "
     "the strongest and average magnitude and the total deaths for each year. It uses **Hadoop Streaming**, which lets the "
     "mapper and reducer be written in Python:")
bullet("**Mapper** (mapreduce/mapper.py): reads one CSV line at a time, skips the header and anything that is not an "
       "earthquake, and emits the key-value pair year → (magnitude, deaths).")
bullet("**Shuffle and sort** (done by Hadoop): all pairs with the same year are grouped and delivered to the reducer in order.")
bullet("**Reducer** (mapreduce/reducer.py): for each year, counts the events and the M5+ events, keeps the maximum, "
       "averages the magnitudes and adds up the deaths.")
code_block(r"""hadoop jar hadoop-streaming-3.3.6.jar -D mapreduce.job.name=earthquakes_per_year
    -files mapper.py,reducer.py -mapper "python mapper.py" -reducer "python reducer.py"
    -input  /bda_ccp/mapreduce/input/earthquakes_consolidated.csv
    -output /bda_ccp/mapreduce/output_by_year""")
para("YARN ran the job with **2 map tasks and 1 reduce task**. The mappers read 31,754 lines (31,753 events plus the "
     "header) and emitted 31,573 earthquake records. The reducer produced **61 output rows, one per year**. The result was "
     "read back from HDFS and compared with the same calculation in pandas: the counts, maximum magnitudes and deaths are "
     "identical for all 61 years.")
figure("hadoop_cell14.png", "The mapper (Python, Hadoop Streaming)")
figure("hadoop_cell15.png", "The reducer (Python, Hadoop Streaming)")
figure("hadoop_cell16.png", "MapReduce job submitted to YARN and completed successfully")
figure("hadoop_cell17.png", "Job output in HDFS (part-00000) with the yearly results")
figure("hadoop_cell19.png", "MapReduce result matches pandas for all 61 years")
figure("hadoop_cell21.png", "The finished job listed by YARN (state FINISHED, SUCCEEDED)")
para("**Execution evidence (browser):**")
placeholder("HDFS NameNode web UI (http://localhost:9870), Utilities > Browse the file system > /bda_ccp")
placeholder("YARN ResourceManager web UI (http://localhost:8088) showing the earthquakes_per_year application as SUCCEEDED")

# ======================================================= TASK 5
page_break()
doc.add_heading("9. Task 5: Analysis of Trends and Patterns", 1)
para("**Notebook:** notebooks/06_analysis_trends.ipynb. The analysis uses the consolidated dataset, with one row per real "
     "earthquake. Most of it covers the **study region (latitude 23–37° N, longitude 60–78° E) from 2000 to 2025**: 7,519 "
     "earthquakes. Over that period the regional catalogues (USGS and EMSC) record nearly every earthquake of magnitude 4 "
     "or more, so years can be compared fairly. The global Kaggle and NOAA records are used for the long-term view of "
     "human impact. Charts were made with matplotlib and saved in outputs/figures/.")

doc.add_heading("9.1 Trend 1: earthquake activity over time", 2)
figure(str(FIGS / "fig1_yearly_trend.png"), "Earthquakes per year in the study region, all events and M5+ (2000–2025)", 15.5)
para("**Interpretation:** a typical year has about **244 recorded earthquakes**, and about **16 of them reach M5** or more. "
     "The rate is steady over 25 years apart from sharp spikes after the largest events. The 2005 Kashmir earthquake was "
     "followed by months of aftershocks, which made 2005 about **3.6 times busier** than a normal year (874 events). The "
     "2008 Ziarat and 2013 Awaran sequences show the same pattern. Earthquakes cluster in time: a large shock is followed "
     "by a long tail of smaller ones.")

doc.add_heading("9.2 Trend 2: where earthquakes happen, and how deep", 2)
figure(str(FIGS / "fig2_epicentre_map.png"), "Epicentres in the study region coloured by depth class, with M7+ events ringed", 15.5)
figure(str(FIGS / "fig3_depth_by_country.png"), "Depth distribution of earthquakes in Afghanistan, Pakistan and India", 15.5)
para("**Interpretation:** the activity falls into two very different zones. Northern Afghanistan (the Hindu Kush and "
     "Badakhshan) produces the most earthquakes, but **80 % of them are intermediate-depth (median 141 km)**, so much of "
     "the energy is absorbed before it reaches the surface. In Pakistan, **92 % of earthquakes are shallow (median 10 km)**. "
     "They lie along the Chaman fault, the Makran coast, the Kirthar–Sulaiman ranges and the northern Himalayan front, "
     "close to Quetta, Peshawar and Kashmir. A shallow earthquake shakes the ground far harder than a deep one of the "
     "same magnitude, which explains why Pakistan, with fewer earthquakes than Afghanistan, has far more deaths.")

doc.add_heading("9.3 Trend 3: the magnitude–frequency law (Gutenberg–Richter)", 2)
para("Seismology predicts that each step of one magnitude unit is about **10 times rarer**: log₁₀ N(≥M) = a − b·M, with "
     "b close to 1. Checking this law tests whether the merged catalogue behaves like a real earthquake catalogue, and "
     "it gives the expected rate of large earthquakes.")
figure(str(FIGS / "fig4_gutenberg_richter.png"), "Number of earthquakes at or above each magnitude, with the fitted Gutenberg–Richter line", 14.0)
para("**Interpretation:** above about M4.2 the counts fall on a straight line with **b = 1.08**, as seismology "
     "expects, which confirms that the consolidated catalogue is consistent. Below M4.2 the curve flattens because small "
     "earthquakes are not all detected. The fitted law gives about **1.7 M6+ earthquakes per year** (the record has 48 in "
     "26 years, which matches) and one **M7+ about every 7 years**. The record actually has 7 M7+ events in 26 years, more "
     "than the law predicts: large earthquakes are rare, so 26 years is too short to pin their rate down, and planning "
     "should not assume a long quiet gap.")

doc.add_heading("9.4 Trend 4: what makes an earthquake deadly", 2)
figure(str(FIGS / "fig5_pakistan_deadliest.png"), "The deadliest earthquakes in Pakistan since 1965 (NOAA, log scale)", 15.5)
figure(str(FIGS / "fig6_deaths_by_decade.png"), "Earthquake deaths worldwide per decade (NOAA)", 15.5)
figure("task5_cell14.png", "Share of M6–7 earthquakes that killed 100 or more people, by depth class")
para("**Interpretation:** death tolls are extremely uneven. One earthquake, **Kashmir 2005 (M7.6, 76,213 deaths)**, accounts "
     "for about **92 % of all earthquake deaths recorded in Pakistan** since 1965. The next deadliest, Balakot–Pattan 1974 "
     "(M6.2), was smaller but shallow and struck a populated valley. Among comparable M6–7 earthquakes worldwide, "
     "**shallow events are about four times more likely to kill 100 or more people** than intermediate-depth ones "
     "(1.48 % compared with 0.34 %), and none of the deep ones did. Worldwide deaths per decade are driven by a few "
     "catastrophes (for example Tangshan 1976, Sumatra 2004 and Haiti 2010), not by steady growth.")

doc.add_heading("9.5 How these findings support decision-making", 2)
table(["Decision area", "Finding used", "Recommended action"], [
    ("Building codes and retrofitting", "Shallow earthquakes concentrate along Quetta–Chaman, Makran and northern KP/Kashmir",
     "enforce seismic codes and retrofit schools and hospitals in these belts first"),
    ("Emergency preparedness", "About one M6+ a year and one M7+ a decade in the region",
     "size stockpiles, search-and-rescue capacity and insurance to these rates"),
    ("Aftershock response", "Large shocks are followed by months of aftershocks (2005: 3.6× a normal year)",
     "plan relief camps and building inspections for continued shaking"),
    ("Risk communication", "Depth, not only magnitude, decides how deadly an earthquake is",
     "include depth and distance to the nearest city in public alerts (both are now in the dataset)"),
], [3.6, 6.2, 6.2], size=9)

doc.add_heading("9.6 Limitations", 2)
bullet("**Catalogue completeness:** earthquakes below about M4.2 are under-recorded, and the regional catalogues start in 2000.")
bullet("**Different magnitude scales:** mb, Mw and ML were standardised as labels but not converted to one scale.")
bullet("**Nearest-city attribution:** the province is that of the nearest town, so a border earthquake can be assigned to "
       "the neighbouring country (for example the 2022 Paktika earthquake). It was therefore left out of the Pakistan chart.")
bullet("**Impact data:** NOAA lists only damaging earthquakes, and a missing death count means unknown, so impact totals are lower bounds.")
bullet("**Cross-source matching** uses fixed tolerances (120 s, 100 km), so a few close aftershocks may be merged or left apart by mistake.")
para("**Execution evidence (VS Code):**")
placeholder("Task 5 notebook open in VS Code after Run All")

# ======================================================= CONCLUSION
doc.add_heading("10. Conclusion", 1)
para("Five earthquake sources in five formats (JSON from a REST API, CSV, QuakeML XML, a SQLite database and an Excel "
     "workbook) were extracted, standardised to one 49-column schema in UTC, validated, enriched with location and "
     "energy features, and consolidated into **31,753 unique earthquakes** by matching the same event across sources. "
     "The result was loaded into SQLite and saved as CSV and Parquet. It was then processed with Apache Spark from HDFS "
     "and with a MapReduce job on YARN, and both gave the same results as pandas. The analysis shows that the earthquake "
     "risk in Pakistan comes from shallow earthquakes near populated areas, and gives planners measurable rates and "
     "locations to act on.")

OUT.parent.mkdir(exist_ok=True)
doc.save(OUT)
print("saved", OUT)
