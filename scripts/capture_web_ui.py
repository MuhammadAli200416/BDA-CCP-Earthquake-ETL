"""Screenshots of the live web interfaces for the report, taken with Playwright driving the installed Edge browser.

  python capture_web_ui.py hadoop    HDFS NameNode (9870) and YARN ResourceManager (8088) pages
  python capture_web_ui.py spark     runs a short Spark job on the HDFS data and captures the Spark UI (4040)
  python capture_web_ui.py jupyter   opens each executed notebook in JupyterLab and captures it

Images go to report/screenshots/ui_*.png
"""
import os, sys, time, json, subprocess, urllib.request, secrets
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = Path(r"D:\PROJECTS\BDA_CCP")
OUT = BASE / "report" / "screenshots"; OUT.mkdir(parents=True, exist_ok=True)
VIEW = {"width": 1250, "height": 800}


def shot(page, name, full=False, clip_selector=None):
    path = OUT / f"ui_{name}.png"
    if clip_selector:
        page.locator(clip_selector).first.screenshot(path=str(path))
    else:
        page.screenshot(path=str(path), full_page=full)
    print("saved", path.name)


def browser(p):
    b = p.chromium.launch(channel="msedge")
    return b, b.new_page(viewport=VIEW, device_scale_factor=1.5)


def hadoop():
    with sync_playwright() as p:
        b, pg = browser(p)
        pg.goto("http://localhost:9870/dfshealth.html#tab-overview"); pg.wait_for_selector("#tab-overview table")
        time.sleep(1); shot(pg, "hdfs_overview")
        pg.goto("http://localhost:9870/dfshealth.html#tab-datanode"); pg.wait_for_selector("#table-datanodes, #tab-datanode table")
        time.sleep(1); shot(pg, "hdfs_datanodes")
        pg.goto("http://localhost:9870/explorer.html#/bda_ccp/consolidated"); pg.wait_for_selector("#table-explorer tbody tr")
        time.sleep(1); shot(pg, "hdfs_browse")
        pg.click("text=source_records.csv"); pg.wait_for_selector("#file-info-blockinfo-list, .modal-body")
        time.sleep(1.5); shot(pg, "hdfs_blocks", clip_selector=".modal-content")
        apps = json.load(urllib.request.urlopen("http://localhost:8088/ws/v1/cluster/apps"))["apps"]["app"]
        mr = sorted([a for a in apps if a["name"] == "earthquakes_per_year"], key=lambda a: a["finishedTime"])[-1]
        pg.goto("http://localhost:8088/cluster/apps"); pg.wait_for_selector("#apps tbody tr")
        time.sleep(1); shot(pg, "yarn_apps")
        pg.goto(f"http://localhost:8088/cluster/app/{mr['id']}"); pg.wait_for_load_state("networkidle")
        time.sleep(1); shot(pg, "yarn_app")
        pg.goto("http://localhost:8088/cluster/nodes"); pg.wait_for_selector("#nodes tbody tr")
        time.sleep(1); shot(pg, "yarn_nodes")
        b.close()


def spark():
    os.environ["JAVA_HOME"] = r"C:\Java\jdk"; os.environ["HADOOP_HOME"] = r"C:\hadoop-3.3.6"
    os.environ["PYSPARK_PYTHON"] = os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable
    os.environ["PATH"] = r"C:\Java\jdk\bin;C:\hadoop-3.3.6\bin;" + os.environ["PATH"]
    from pyspark.sql import SparkSession, functions as F
    spark = (SparkSession.builder.master("local[*]").appName("BDA_CCP_Earthquakes")
             .config("spark.sql.session.timeZone", "UTC").config("spark.hadoop.dfs.replication", "1")
             .config("spark.ui.port", "4040").getOrCreate())
    df = spark.read.parquet("hdfs://localhost:9000/bda_ccp/input/earthquakes_consolidated.parquet")
    df.createOrReplaceTempView("earthquakes")
    df.filter("in_study_region").groupBy("country_code").agg(F.count("*").alias("events"),
        F.avg("magnitude"), F.sum("deaths")).orderBy(F.desc("events")).show()
    spark.sql("""SELECT province, COUNT(*) AS events, ROUND(AVG(magnitude),2) AS avg_magnitude,
                        MAX(magnitude) AS max_magnitude, SUM(COALESCE(deaths,0)) AS total_deaths
                 FROM earthquakes WHERE country_code='PK' AND in_study_region
                 GROUP BY province ORDER BY events DESC""").show()
    with sync_playwright() as p:
        b, pg = browser(p)
        pg.goto("http://localhost:4040/jobs/"); pg.wait_for_selector("#completedJob-table, table")
        time.sleep(1); shot(pg, "spark_jobs")
        pg.goto("http://localhost:4040/SQL/"); pg.wait_for_selector("table")
        time.sleep(1); shot(pg, "spark_sql")
        last = json.load(urllib.request.urlopen(
            "http://localhost:4040/api/v1/applications/" + spark.sparkContext.applicationId + "/sql"))[-1]["id"]
        pg.goto(f"http://localhost:4040/SQL/execution/?id={last}"); pg.wait_for_selector("svg")
        time.sleep(2); shot(pg, "spark_dag", full=True)
        pg.goto("http://localhost:4040/executors/"); pg.wait_for_selector("table")
        time.sleep(1.5); shot(pg, "spark_executors")
        b.close()
    spark.stop()


def jupyter():
    token = secrets.token_hex(16)
    env = dict(os.environ, JAVA_HOME=r"C:\Java\jdk", PATH=r"C:\Java\jdk\bin;" + os.environ["PATH"])
    srv = subprocess.Popen([sys.executable, "-m", "jupyter", "lab", "--no-browser", "--port=8899",
                            f"--IdentityProvider.token={token}", f"--ServerApp.root_dir={BASE}"],
                           cwd=BASE, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(f"http://localhost:8899/api?token={token}"); break
            except Exception:
                time.sleep(1)
        notebooks = ["01_extraction", "02_transform", "03_consolidate_load", "04_spark_processing",
                     "05_hadoop_hdfs_mapreduce_yarn", "06_analysis_trends"]
        with sync_playwright() as p:
            b, pg = browser(p)
            for nb in notebooks:
                pg.goto(f"http://localhost:8899/doc/tree/notebooks/{nb}.ipynb?token={token}")
                pg.wait_for_selector(".jp-Notebook .jp-Cell", state="attached", timeout=60000)
                pg.wait_for_function("document.body.innerText.includes('Python (BDA_CCP)')", timeout=60000)
                time.sleep(4)
                no = pg.locator(".jp-toast-button >> text=No")       # dismiss the "Jupyter news?" prompt
                if no.count(): no.first.click(); time.sleep(1)
                shot(pg, f"jupyter_{nb[:2]}")
            b.close()
    finally:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(srv.pid)], capture_output=True)


if __name__ == "__main__":
    {"hadoop": hadoop, "spark": spark, "jupyter": jupyter}[sys.argv[1]]()
