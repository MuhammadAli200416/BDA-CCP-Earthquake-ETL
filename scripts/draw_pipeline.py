"""Draws the end-to-end ETL pipeline diagram used in the report: report/screenshots/pipeline.png"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = Path(__file__).resolve().parents[1] / "report" / "screenshots" / "pipeline.png"
DARK, LIGHT, PALE, INK, GREY = "#1B5E80", "#C4E3F2", "#EEF6FA", "#1a1a1a", "#555555"
plt.rcParams["font.family"] = "Times New Roman"

fig, ax = plt.subplots(figsize=(10, 12.6))
ax.set_xlim(0, 100); ax.set_ylim(0, 126); ax.axis("off")


def box(x, y, w, h, title, sub="", fill=LIGHT, tc=INK, fs=11, sfs=8.6):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=1.2",
                                fc=fill, ec=DARK, lw=1.2))
    if sub:
        ax.text(x + w / 2, y + h * 0.68, title, ha="center", va="center", fontsize=fs, weight="bold", color=tc)
        ax.text(x + w / 2, y + h * 0.30, sub, ha="center", va="center", fontsize=sfs, color=tc, linespacing=1.25)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=fs, weight="bold", color=tc)


def arrow(x1, y1, x2, y2):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=14, lw=1.3, color=GREY))


def stage(y, h, label, title, detail):
    ax.add_patch(FancyBboxPatch((2, y), 96, h, boxstyle="round,pad=0.3,rounding_size=1.5", fc=DARK, ec=DARK))
    ax.text(5, y + h / 2, label, ha="left", va="center", fontsize=10.5, weight="bold", color="white")
    ax.text(55, y + h * 0.72, title, ha="center", va="center", fontsize=12, weight="bold", color="white")
    ax.text(55, y + h * 0.27, detail, ha="center", va="center", fontsize=8.8, color="white", linespacing=1.3)


# ---- sources
ax.text(50, 124, "Five sources in five formats", ha="center", fontsize=12, weight="bold", color=DARK)
src = [("USGS", "REST API\nJSON"), ("Kaggle", "CSV file"), ("EMSC", "QuakeML\nXML (2 files)"),
       ("GeoNames", "SQLite\ndatabase"), ("NOAA", "Excel\n(.xlsx)")]
xs = [2, 21.8, 41.6, 61.4, 81.2]
for (t, s), x in zip(src, xs):
    box(x, 108, 16.8, 13, t, s, fill=PALE)
    arrow(x + 8.4, 107.6, x + 8.4, 102.4)

# ---- stages 1-3
stage(93, 9, "TASK 1", "Extract", "a reader per format: json_normalize, read_csv, ElementTree, SQL JOIN, read_excel\nraw tables saved unchanged")
arrow(50, 92.6, 50, 88.4)
stage(79, 9, "TASK 2", "Transform and clean", "one 49-column schema · UTC timestamps · metres → km · categories\nvalidation · new features · nearest city and province from GeoNames")
arrow(50, 78.6, 50, 74.4)
stage(65, 9, "TASK 3", "Consolidate and load", "stack 36,567 records · match the same earthquake (≤120 s, ≤100 km, ≤1.0 mag) · union-find\n→ 31,753 unique earthquakes, all checks passed")

# ---- storage
for x in (17, 50, 83):
    arrow(50, 64.6, x, 59.4)
box(3, 50, 28, 9, "SQLite database", "earthquake_events + source_records", fill=LIGHT)
box(36, 50, 28, 9, "CSV", "10.3 MB, readable everywhere", fill=LIGHT)
box(69, 50, 28, 9, "Parquet", "2.4 MB, typed, for Spark", fill=LIGHT)

# ---- HDFS
arrow(50, 49.6, 50, 45.4); arrow(83, 49.6, 70, 45.4)
box(20, 37, 60, 8.2, "HDFS (Hadoop storage)", "files split into blocks · NameNode + DataNode", fill=PALE)

# ---- processing
arrow(35, 36.6, 25, 31.4); arrow(65, 36.6, 75, 31.4)
box(3, 21, 44, 10.2, "TASK 4: Apache Spark", "DataFrames: filter, groupBy, agg · Spark SQL\nresults to Parquet · matches pandas", fill=LIGHT)
box(53, 21, 44, 10.2, "MapReduce on YARN", "Hadoop Streaming (Python mapper + reducer)\nearthquakes per year · matches pandas", fill=LIGHT)

# ---- analysis
arrow(25, 20.6, 40, 15.4); arrow(75, 20.6, 60, 15.4)
stage(6, 9, "TASK 5", "Analyse trends and patterns", "activity over time · where and how deep · Gutenberg–Richter law · deadliest earthquakes")
ax.text(50, 2.2, "Output: 6 charts, findings and recommendations for building codes, preparedness and alerts",
        ha="center", fontsize=9.5, color=DARK, weight="bold")

OUT.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT, dpi=200, bbox_inches="tight", facecolor="white")
print("saved", OUT)
