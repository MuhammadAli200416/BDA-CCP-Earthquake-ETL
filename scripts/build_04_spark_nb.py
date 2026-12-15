"""Builds notebooks/04_spark_processing.ipynb (Task 4: Big Data Processing with Apache Spark)."""
import nbformat as nbf
from pathlib import Path

C = []
md = lambda s: C.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: C.append(nbf.v4.new_code_cell(s.strip()))

md(r"""
# Task 4: Big Data Processing Using Apache Spark (PySpark)
The consolidated dataset from Task 3 (`earthquakes_consolidated.parquet`) is copied into **HDFS** and processed with **PySpark 3.5**: DataFrame operations (filter, groupBy, aggregations, orderBy), Spark SQL queries, and writing the results as Parquet.
""")
code(r"""
import os, sys, subprocess
from pathlib import Path

# Environment for Spark and Hadoop on Windows (the Java on the system PATH is broken, so the right one goes first)
os.environ["JAVA_HOME"] = r"C:\Java\jdk"
os.environ["HADOOP_HOME"] = r"C:\hadoop-3.3.6"
os.environ["PYSPARK_PYTHON"] = os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable
os.environ["PATH"] = r"C:\Java\jdk\bin;C:\hadoop-3.3.6\bin;" + os.environ["PATH"]

BASE = Path(r"D:\PROJECTS\BDA_CCP")
LOCAL_PARQUET = BASE / "outputs" / "consolidated" / "earthquakes_consolidated.parquet"
LOCAL_OUT = BASE / "outputs" / "spark"
HDFS = "hdfs://localhost:9000"
HDFS_DIR = "/bda_ccp"

def hdfs(*args):
    r = subprocess.run([r"C:\hadoop-3.3.6\bin\hdfs.cmd", "dfs", *args], capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()

# Put the consolidated dataset into HDFS
hdfs("-mkdir", "-p", f"{HDFS_DIR}/input", f"{HDFS_DIR}/output")
rc, msg = hdfs("-put", "-f", str(LOCAL_PARQUET), f"{HDFS_DIR}/input/")
USE_HDFS = rc == 0
print("Copied to HDFS:" if USE_HDFS else "HDFS not available, using local file:", msg or "OK")
print(hdfs("-ls", f"{HDFS_DIR}/input")[1])
""")
code(r"""
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

spark = (SparkSession.builder
         .master("local[*]")
         .appName("BDA_CCP_Earthquakes")
         .config("spark.sql.session.timeZone", "UTC")
         .config("spark.sql.shuffle.partitions", "8")
         .config("spark.hadoop.dfs.replication", "1")      # single-node HDFS: one copy of each block
         .getOrCreate())
print("Spark version:", spark.version, "| master:", spark.sparkContext.master,
      "| cores:", spark.sparkContext.defaultParallelism)
print("Spark UI:", spark.sparkContext.uiWebUrl)
""")

md("## 1. Load the consolidated dataset into a Spark DataFrame")
code(r"""
SRC = f"{HDFS}{HDFS_DIR}/input/earthquakes_consolidated.parquet" if USE_HDFS else str(LOCAL_PARQUET)
df = spark.read.parquet(SRC)
df.cache()
print("Read from:", SRC)
print(f"Rows: {df.count():,} | Columns: {len(df.columns)} | Partitions: {df.rdd.getNumPartitions()}")
""")

md("## 2. Schema and first five records")
code("df.printSchema()")
code(r"""
df.select("event_id", "event_time_iso", "latitude", "longitude", "depth_km", "magnitude",
          "magnitude_class", "nearest_city", "country_code", "sources").show(5, truncate=False)
""")

md("## 3. Filtering")
code(r"""
# Earthquakes of magnitude 5 or more inside the Pakistan study region
region_m5 = df.filter((F.col("in_study_region")) & (F.col("magnitude") >= 5) & (F.col("event_type") == "earthquake"))
print("Study-region earthquakes M>=5:", region_m5.count())

# Shallow strong earthquakes in Pakistan (the most damaging kind)
pk_shallow_strong = df.filter((F.col("country_code") == "PK") & (F.col("depth_class") == "Shallow (<70 km)")
                              & (F.col("magnitude") >= 6))
pk_shallow_strong.select("event_time_iso", "magnitude", "depth_km", "nearest_city", "province", "deaths") \
                 .orderBy(F.desc("magnitude")).show(10, truncate=False)
""")

md("## 4–6. groupBy, aggregation (sum, count, avg) and orderBy")
code(r"""
# Earthquakes per country in the study region
by_country = (df.filter("in_study_region")
                .groupBy("country_code")
                .agg(F.count("*").alias("events"),
                     F.round(F.avg("magnitude"), 2).alias("avg_magnitude"),
                     F.max("magnitude").alias("max_magnitude"),
                     F.round(F.avg("depth_km"), 1).alias("avg_depth_km"),
                     F.sum("energy_joules").alias("total_energy_joules"),
                     F.sum("deaths").alias("total_deaths"))
                .orderBy(F.desc("events")))
by_country.show()
""")
code(r"""
# Events per magnitude class and depth class (worldwide earthquakes)
(df.filter(F.col("event_type") == "earthquake")
   .groupBy("magnitude_class", "depth_class")
   .agg(F.count("*").alias("events"), F.round(F.avg("magnitude"), 2).alias("avg_mag"))
   .orderBy("magnitude_class", F.desc("events"))
   .show(30, truncate=False))
""")
code(r"""
# Human impact by decade (events with NOAA impact data)
impact_by_decade = (df.filter("has_impact_data")
                      .groupBy("decade")
                      .agg(F.count("*").alias("damaging_events"),
                           F.sum("deaths").alias("total_deaths"),
                           F.sum("injuries").alias("total_injuries"),
                           F.round(F.sum("damage_musd"), 1).alias("total_damage_musd"),
                           F.round(F.avg("magnitude"), 2).alias("avg_magnitude"))
                      .orderBy("decade"))
impact_by_decade.show()
""")

md("## 7. Spark SQL queries")
code(r"""
df.createOrReplaceTempView("earthquakes")

# SQL query 1: yearly trend in the study region (2000 onwards, when the regional catalogues start)
yearly = spark.sql('''
    SELECT year,
           COUNT(*)                                      AS events,
           SUM(CASE WHEN magnitude >= 5 THEN 1 ELSE 0 END) AS events_m5_plus,
           ROUND(AVG(magnitude), 2)                      AS avg_magnitude,
           MAX(magnitude)                                AS max_magnitude,
           ROUND(AVG(depth_km), 1)                       AS avg_depth_km
    FROM earthquakes
    WHERE in_study_region AND year >= 2000 AND event_type = 'earthquake'
    GROUP BY year
    ORDER BY year
''')
yearly.show(30)
""")
code(r"""
# SQL query 2: Pakistani provinces ranked by number of earthquakes, with deaths and damage
provinces = spark.sql('''
    SELECT province,
           COUNT(*)                               AS events,
           ROUND(AVG(magnitude), 2)               AS avg_magnitude,
           MAX(magnitude)                         AS max_magnitude,
           ROUND(AVG(depth_km), 1)                AS avg_depth_km,
           SUM(COALESCE(deaths, 0))               AS total_deaths,
           ROUND(SUM(COALESCE(damage_musd, 0)),1) AS total_damage_musd
    FROM earthquakes
    WHERE country_code = 'PK' AND in_study_region
    GROUP BY province
    ORDER BY events DESC
''')
provinces.show(truncate=False)
""")
code(r"""
# SQL query 3: the strongest earthquake of each country in the region (window function)
spark.sql('''
    SELECT country_code, event_time_iso, magnitude, depth_km, nearest_city, deaths
    FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY country_code ORDER BY magnitude DESC, deaths DESC) AS rn
          FROM earthquakes WHERE in_study_region) t
    WHERE rn = 1
    ORDER BY magnitude DESC
''').show(truncate=False)
""")
code(r"""
# SQL query 4: hour-of-day distribution (earthquakes should be spread evenly, which is a sanity check)
hourly = spark.sql('''
    SELECT hour_utc, COUNT(*) AS events
    FROM earthquakes WHERE in_study_region AND year >= 2000
    GROUP BY hour_utc ORDER BY hour_utc
''')
hourly.show(24)
""")

md("## 8. Save the processed results in Parquet format")
code(r"""
results = {"yearly_trend_region": yearly, "pakistan_provinces": provinces, "region_by_country": by_country,
           "impact_by_decade": impact_by_decade, "region_m5_events": region_m5}
LOCAL_OUT.mkdir(parents=True, exist_ok=True)
for name, res in results.items():
    res.coalesce(1).write.mode("overwrite").parquet(str(LOCAL_OUT / f"{name}.parquet"))
    if USE_HDFS:
        res.coalesce(1).write.mode("overwrite").parquet(f"{HDFS}{HDFS_DIR}/output/{name}.parquet")
print("Saved locally to", LOCAL_OUT)
print(sorted(p.name for p in LOCAL_OUT.iterdir()))
if USE_HDFS:
    print(hdfs("-ls", f"{HDFS_DIR}/output")[1])
""")
code(r"""
# Read one result back to confirm the Parquet output
spark.read.parquet(str(LOCAL_OUT / "pakistan_provinces.parquet")).show(truncate=False)
""")

md(r"""
## Pandas compared with Spark: the same aggregation both ways
""")
code(r"""
import time, pandas as pd
pdf = pd.read_parquet(LOCAL_PARQUET)

t0 = time.time()
p_res = (pdf[pdf["in_study_region"]].groupby("country_code")
           .agg(events=("event_id", "count"), avg_magnitude=("magnitude", "mean"))
           .sort_values("events", ascending=False))
t_pandas = time.time() - t0

t0 = time.time()
s_res = (df.filter("in_study_region").groupBy("country_code")
           .agg(F.count("*").alias("events"), F.avg("magnitude").alias("avg_magnitude"))
           .orderBy(F.desc("events")).toPandas().set_index("country_code"))
t_spark = time.time() - t0

print("Same result:", p_res["events"].equals(s_res["events"].astype(p_res["events"].dtype)))
print(f"pandas: {t_pandas*1000:.0f} ms (single process, all data in memory)")
print(f"Spark : {t_spark*1000:.0f} ms (plans the job, splits it into tasks, runs them in parallel)")
""")
md(r"""
For about 32 thousand rows pandas is faster, because Spark spends time planning and scheduling the job. Spark's advantage appears when the data no longer fits in one machine's memory. The same code then runs unchanged on a cluster, in parallel across many machines.
""")
code("spark.stop()")

nb = nbf.v4.new_notebook()
nb["cells"] = C
nb["metadata"]["kernelspec"] = {"name": "bda_ccp", "display_name": "Python (BDA_CCP)", "language": "python"}
out = Path(r"D:\PROJECTS\BDA_CCP\notebooks\04_spark_processing.ipynb")
nbf.write(nb, out)
print("wrote", out)
