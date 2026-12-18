"""Keeps a Spark session open so the Spark Web UI (http://localhost:4040) can be shown in a demo.
Reads the consolidated Parquet from HDFS, runs the Task 4 aggregation and Spark SQL query, then waits.
Needs Hadoop running (start_demo.cmd). Close this window (or press Ctrl+C) to stop Spark."""
import os, sys, time, webbrowser
os.environ["JAVA_HOME"] = r"C:\Java\jdk"; os.environ["HADOOP_HOME"] = r"C:\hadoop-3.3.6"
os.environ["PYSPARK_PYTHON"] = os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable
os.environ["PATH"] = r"C:\Java\jdk\bin;C:\hadoop-3.3.6\bin;" + os.environ["PATH"]
from pyspark.sql import SparkSession, functions as F

spark = (SparkSession.builder.master("local[*]").appName("BDA_CCP_Earthquakes")
         .config("spark.sql.session.timeZone", "UTC").config("spark.ui.port", "4040").getOrCreate())
spark.sparkContext.setLogLevel("ERROR")
df = spark.read.parquet("hdfs://localhost:9000/bda_ccp/input/earthquakes_consolidated.parquet")
df.createOrReplaceTempView("earthquakes")
print(f"Loaded {df.count():,} earthquakes from HDFS")
df.filter("in_study_region").groupBy("country_code").agg(
    F.count("*").alias("events"), F.round(F.avg("magnitude"), 2).alias("avg_magnitude"),
    F.round(F.avg("depth_km"), 1).alias("avg_depth_km"), F.sum("deaths").alias("total_deaths")
).orderBy(F.desc("events")).show()
spark.sql("""SELECT province, COUNT(*) AS events, ROUND(AVG(magnitude),2) AS avg_magnitude,
                    MAX(magnitude) AS max_magnitude, SUM(COALESCE(deaths,0)) AS total_deaths
             FROM earthquakes WHERE country_code='PK' AND in_study_region
             GROUP BY province ORDER BY events DESC""").show()
url = spark.sparkContext.uiWebUrl or "http://localhost:4040"
print("Spark UI is open at", url, "- close this window to stop Spark.")
webbrowser.open("http://localhost:4040/jobs/")
try:
    while True:
        time.sleep(3600)
except KeyboardInterrupt:
    spark.stop()
