"""Builds notebooks/05_hadoop_hdfs_mapreduce_yarn.ipynb (HDFS, MapReduce and YARN demonstration)."""
import nbformat as nbf
from pathlib import Path

C = []
md = lambda s: C.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: C.append(nbf.v4.new_code_cell(s.strip()))

md(r"""
# Hadoop Ecosystem: HDFS, MapReduce and YARN
This notebook demonstrates the three core Hadoop components on the consolidated earthquake data. Hadoop 3.3.6 runs in pseudo-distributed mode (all daemons on one machine).

| Component | Role | Daemons / ports |
|---|---|---|
| **HDFS** | distributed file system that stores files as replicated blocks | NameNode (9000, web UI 9870), DataNode (9864) |
| **YARN** | resource manager that allocates CPU and memory containers to jobs | ResourceManager (web UI 8088), NodeManager (8042) |
| **MapReduce** | batch programming model: *map* emits key-value pairs, *shuffle* groups them by key, *reduce* aggregates each group | runs inside YARN containers |

Every command below is a normal Hadoop CLI command, run from Python with `subprocess` so its real output appears in the notebook.
""")
code(r"""
import os, subprocess, json, urllib.request
from pathlib import Path
import pandas as pd

os.environ["JAVA_HOME"] = r"C:\Java\jdk"
os.environ["HADOOP_HOME"] = r"C:\hadoop-3.3.6"
os.environ["PATH"] = r"C:\Java\jdk\bin;C:\hadoop-3.3.6\bin;" + os.environ["PATH"]
BASE = Path(r"D:\PROJECTS\BDA_CCP")
PY = (BASE / ".venv" / "Scripts" / "python.exe").as_posix()

def run(cmd, show=True, tail=None, grep=None):
    # runs a command; prints it and its output (optionally only the last lines, or lines containing a word)
    r = subprocess.run(cmd, shell=isinstance(cmd, str), capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (r.stdout + ("\n" + r.stderr if r.returncode else "")).strip()
    if not show:   # caller filters the lines itself; Hadoop writes its job log to stderr
        return r.returncode, (r.stdout + "\n" + r.stderr).strip()
    lines = out.splitlines()
    if grep: lines = [l for l in lines if any(g in l for g in grep)]
    if tail: lines = lines[-tail:]
    print("> " + (cmd if isinstance(cmd, str) else " ".join(cmd)) + "\n" + "\n".join(lines))
""")

# ---------------- HDFS
md(r"""
## 1. HDFS: the Hadoop Distributed File System
### 1.1 Cluster status (NameNode and DataNode)
""")
code(r"""
run("hdfs dfsadmin -report", grep=("Configured Capacity", "DFS Used", "DFS Remaining", "Live datanodes", "Name:", "Num of Blocks", "Missing blocks:"))
""")
md("### 1.2 Create directories and upload the data")
code(r"""
run("hdfs dfs -mkdir -p /bda_ccp/raw /bda_ccp/consolidated /bda_ccp/mapreduce/input")
run(rf'hdfs dfs -put -f "{BASE}\raw_data\query.json" "{BASE}\raw_data\Significant_Earthquakes_1965to2016.csv" /bda_ccp/raw/')
run(rf'hdfs dfs -put -f "{BASE}\outputs\consolidated\earthquakes_consolidated.csv" /bda_ccp/consolidated/')
# store the source-records file with a small 4 MB block size so HDFS block splitting is visible
run(rf'hdfs dfs -D dfs.blocksize=4194304 -put -f "{BASE}\outputs\consolidated\source_records.csv" /bda_ccp/consolidated/')
run("hdfs dfs -ls -R /bda_ccp/raw /bda_ccp/consolidated")
""")
md(r"""
### 1.3 Blocks and replication
HDFS splits each file into fixed-size **blocks** (128 MB by default; 4 MB was used for `source_records.csv` to make the splitting visible) and stores **replicas** of each block on DataNodes. This cluster has one DataNode, so the replication factor is 1. On a real cluster it is usually 3, so a block survives the failure of a node.
""")
code(r"""
run("hdfs fsck /bda_ccp/consolidated/source_records.csv -files -blocks -locations",
    grep=("bytes, replicated", "blk_", "Total blocks", "is HEALTHY"))
""")
code(r"""
run("hdfs dfs -du -h /bda_ccp")
""")
md("### 1.4 Reading a file back from HDFS")
code(r"""
rc, out = run("hdfs dfs -cat /bda_ccp/consolidated/earthquakes_consolidated.csv", show=False)
lines = out.splitlines()
print(f"{len(lines):,} lines read from HDFS; first 3 lines:")
print("\n".join(l[:160] for l in lines[:3]))
""")

# ---------------- YARN
md(r"""
## 2. YARN: resource management
The ResourceManager tracks the cluster's resources, and the NodeManager offers this machine's CPU and memory as **containers**. Every MapReduce job asks YARN for containers and runs its map and reduce tasks inside them.
""")
code(r"""
run("yarn node -list")
m = json.load(urllib.request.urlopen("http://localhost:8088/ws/v1/cluster/metrics"))["clusterMetrics"]
print({k: m[k] for k in ["activeNodes", "totalMB", "totalVirtualCores", "appsCompleted", "appsRunning"]})
""")

# ---------------- MapReduce
md(r"""
## 3. MapReduce: earthquakes per year, run on YARN
**Question:** for every year, how many earthquakes were recorded, how many were magnitude 5 or more, what was the strongest, the average magnitude and the total deaths?

* **Map** (`mapreduce/mapper.py`): reads each CSV line of the consolidated dataset and emits `year → (magnitude, deaths)` for every earthquake.
* **Shuffle and sort** (done by Hadoop): groups all values with the same year together.
* **Reduce** (`mapreduce/reducer.py`): for each year computes the count, the count of M5 or more, the maximum, the average magnitude and the total deaths.

The job is written in Python and run with **Hadoop Streaming**, which passes the data through the scripts via standard input and output.
""")
code(r"""
print(open(BASE / "mapreduce" / "mapper.py", encoding="utf-8").read())
""")
code(r"""
print(open(BASE / "mapreduce" / "reducer.py", encoding="utf-8").read())
""")
code(r"""
run(rf'hdfs dfs -put -f "{BASE}\outputs\consolidated\earthquakes_consolidated.csv" /bda_ccp/mapreduce/input/')
run("hdfs dfs -rm -r -f /bda_ccp/mapreduce/output_by_year", show=False)
files = f"file:///{(BASE/'mapreduce'/'mapper.py').as_posix()},file:///{(BASE/'mapreduce'/'reducer.py').as_posix()}"
cmd = (r'hadoop jar C:\hadoop-3.3.6\share\hadoop\tools\lib\hadoop-streaming-3.3.6.jar '
       f'-D mapreduce.job.name=earthquakes_per_year -files "{files}" '
       f'-mapper "{PY} mapper.py" -reducer "{PY} reducer.py" '
       '-input /bda_ccp/mapreduce/input/earthquakes_consolidated.csv -output /bda_ccp/mapreduce/output_by_year')
rc, out = run(cmd, show=False)
keep = ("Submitting tokens", "Running job", "map 0%", "map 100%", "reduce 100%", "completed successfully",
        "Map input records", "Map output records", "Reduce input groups", "Reduce output records",
        "Launched map tasks", "Launched reduce tasks", "Output directory")
print("\n".join(l.strip() for l in out.splitlines() if any(k in l for k in keep)))
print("Exit code:", rc)
""")
code(r"""
run("hdfs dfs -ls /bda_ccp/mapreduce/output_by_year")
rc, out = run("hdfs dfs -cat /bda_ccp/mapreduce/output_by_year/part-00000", show=False)
mr = pd.DataFrame([l.split("\t") for l in out.strip().splitlines()],
                  columns=["year", "earthquakes", "m5_plus", "max_magnitude", "avg_magnitude", "total_deaths"]).astype(
                  {"year": int, "earthquakes": int, "m5_plus": int, "max_magnitude": float, "avg_magnitude": float, "total_deaths": int})
mr.tail(12)
""")
md("### 3.1 Checking the MapReduce result against pandas")
code(r"""
d = pd.read_csv(BASE / "outputs" / "consolidated" / "earthquakes_consolidated.csv")
d = d[d["event_type"] == "earthquake"]
pdres = d.groupby("year").agg(earthquakes=("event_id", "count"), max_magnitude=("magnitude", "max"),
                              total_deaths=("deaths", "sum")).reset_index()
cmp = mr.merge(pdres, on="year", suffixes=("_mapreduce", "_pandas"))
print("Years compared:", len(cmp))
print("Counts identical:", (cmp["earthquakes_mapreduce"] == cmp["earthquakes_pandas"]).all())
print("Max magnitude identical:", (cmp["max_magnitude_mapreduce"] == cmp["max_magnitude_pandas"]).all())
print("Deaths identical:", (cmp["total_deaths_mapreduce"] == cmp["total_deaths_pandas"].astype(int)).all())
mr.to_csv(BASE / "outputs" / "mapreduce_earthquakes_per_year.csv", index=False)
""")
md("### 3.2 The job in YARN's application list")
code(r"""
run("yarn application -list -appStates FINISHED", grep=("Application-Id", "earthquakes_per_year"))
""")

nb = nbf.v4.new_notebook()
nb["cells"] = C
nb["metadata"]["kernelspec"] = {"name": "bda_ccp", "display_name": "Python (BDA_CCP)", "language": "python"}
out = Path(r"D:\PROJECTS\BDA_CCP\notebooks\05_hadoop_hdfs_mapreduce_yarn.ipynb")
nbf.write(nb, out)
print("wrote", out)
