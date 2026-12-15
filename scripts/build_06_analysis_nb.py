"""Builds notebooks/06_analysis_trends.ipynb (Task 5: Analysis of Trends and Patterns)."""
import nbformat as nbf
from pathlib import Path

C = []
md = lambda s: C.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: C.append(nbf.v4.new_code_cell(s.strip()))

md(r"""
# Task 5: Analysis of Trends and Patterns
Input: the consolidated dataset (`outputs/consolidated/earthquakes_consolidated.parquet`), with one row per real earthquake.

Most of the analysis covers the **study region (latitude 23–37°N, longitude 60–78°E) from 2000 to 2025**. Over that period the regional catalogues (USGS and EMSC) are complete down to about magnitude 4, so the years can be compared fairly. The global Kaggle and NOAA records are used for the long-term impact view.
""")
code(r"""
import numpy as np
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt
from pathlib import Path

BASE = Path(r"D:\PROJECTS\BDA_CCP")
FIG = BASE / "outputs" / "figures"; FIG.mkdir(parents=True, exist_ok=True)

# one consistent, colour-blind-safe style for every chart
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({
    "font.family": "Times New Roman", "font.size": 11, "axes.titlesize": 13, "axes.titleweight": "bold",
    "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 110, "savefig.dpi": 200,
    "savefig.bbox": "tight", "legend.frameon": False})

ev = pd.read_parquet(BASE / "outputs" / "consolidated" / "earthquakes_consolidated.parquet")
eq = ev[ev["event_type"] == "earthquake"]
reg = eq[eq["in_study_region"] & (eq["year"] >= 2000)]
print("All earthquakes:", len(eq), "| study region 2000-2025:", len(reg))
""")

# ---------------- Trend 1
md(r"""
## Trend 1: Earthquake activity over time in the study region
""")
code(r"""
yearly = reg.groupby("year").agg(events=("event_id", "count"),
                                 m5=("magnitude", lambda m: (m >= 5).sum())).reindex(range(2000, 2026), fill_value=0)

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6.2), sharex=True, gridspec_kw={"height_ratios": [3, 2], "hspace": 0.25})
ax1.bar(yearly.index, yearly["events"], color=BLUE, width=0.75)
ax1.set_ylabel("Earthquakes (all, M3+)")
ax1.set_title("Earthquakes per year in the Pakistan region, 2000–2025")
for yr, label in [(2005, "2005 Kashmir M7.6\n+ aftershocks"), (2008, "2008 Ziarat M6.4"), (2013, "2013 Awaran M7.7")]:
    ax1.annotate(label, (yr, yearly.loc[yr, "events"]), xytext=(0, 6), textcoords="offset points",
                 ha="center", fontsize=9, color=INK)
ax1.set_ylim(0, yearly["events"].max() * 1.2)
ax2.bar(yearly.index, yearly["m5"], color=ORANGE, width=0.75)
ax2.set_ylabel("Earthquakes M5+")
ax2.set_xlabel("Year")
ax2.set_xticks(range(2000, 2026, 2))
fig.savefig(FIG / "fig1_yearly_trend.png")
plt.show()

base = yearly.drop([2005, 2008])
print(f"Typical year (excluding 2005 and 2008): {base['events'].median():.0f} earthquakes, {base['m5'].median():.0f} of M5+")
print(f"2005: {yearly.loc[2005,'events']} events ({yearly.loc[2005,'events']/base['events'].median():.1f}x a typical year)")
""")
md(r"""
**Interpretation:** a typical year has about 240 recorded earthquakes (M3+) in the region, and about 16 of them reach M5 or more. The rate stays steady over 25 years, apart from sharp spikes after the largest events. The 2005 Kashmir earthquake was followed by months of aftershocks, which made 2005 about 3.6 times busier than a normal year (874 events). The 2008 Ziarat and 2013 Awaran sequences show the same pattern. Earthquakes cluster in time: a large shock is followed by a long tail of smaller ones.
""")

# ---------------- Trend 2
md(r"""
## Trend 2: Where earthquakes happen, and how deep
""")
code(r"""
cities = pd.DataFrame({"city": ["Karachi", "Lahore", "Islamabad", "Peshawar", "Quetta", "Kabul", "Gilgit"],
                       "lat": [24.86, 31.55, 33.69, 34.01, 30.18, 34.53, 35.92],
                       "lon": [67.01, 74.34, 73.05, 71.58, 67.00, 69.17, 74.31]})
fig, ax = plt.subplots(figsize=(9.5, 7.6))
depth_groups = [("Shallow (<70 km)", "#9ec5f4", "Shallow (<70 km)"), ("Intermediate (70-300 km)", BLUE, "Intermediate (70–300 km)"),
                ("Deep (>300 km)", "#0b3c78", "Deep (>300 km)")]
for cls, colour, label in depth_groups:
    d = reg[reg["depth_class"] == cls]
    ax.scatter(d["longitude"], d["latitude"], s=(d["magnitude"] - 2.5) ** 2.6, color=colour, alpha=0.6,
               linewidths=0.3, edgecolors="white", label=f"{label}: {len(d):,}")
big = reg[reg["magnitude"] >= 7]
ax.scatter(big["longitude"], big["latitude"], s=160, facecolors="none", edgecolors=ORANGE, linewidths=1.6, label="M7+ earthquakes")
ax.scatter(cities["lon"], cities["lat"], marker="s", s=22, color=INK, zorder=5)
for _, c in cities.iterrows():
    ax.annotate(c["city"], (c["lon"], c["lat"]), xytext=(5, -3), textcoords="offset points", fontsize=9, color=INK)
ax.set_xlim(60, 78); ax.set_ylim(23, 37); ax.set_aspect("equal")
ax.set_xlabel("Longitude (°E)"); ax.set_ylabel("Latitude (°N)")
ax.set_title("Epicentres 2000–2025 (marker size = magnitude, colour = depth)")
ax.legend(loc="lower right", fontsize=9, markerscale=0.8)
fig.savefig(FIG / "fig2_epicentre_map.png")
plt.show()
""")
code(r"""
countries = {"PK": "Pakistan", "AF": "Afghanistan", "IN": "India"}
sub = reg[reg["country_code"].isin(countries)]
fig, ax = plt.subplots(figsize=(9, 4.2))
bins = np.arange(0, 330, 10)
for (code_, name), colour in zip(countries.items(), [BLUE, ORANGE, AQUA]):
    d = sub[sub["country_code"] == code_]["depth_km"].dropna()
    ax.hist(d, bins=bins, histtype="step", linewidth=2, color=colour,
            label=f"{name} (median {d.median():.0f} km, n={len(d):,})")
ax.set_xlabel("Focal depth (km)"); ax.set_ylabel("Earthquakes")
ax.set_title("Depth of earthquakes by country, 2000–2025")
ax.legend()
fig.savefig(FIG / "fig3_depth_by_country.png")
plt.show()

share = sub.groupby("country_code")["depth_class"].value_counts(normalize=True).unstack().mul(100).round(1)
share.rename(index=countries)
""")
md(r"""
**Interpretation:** the activity falls into two very different zones. Northern Afghanistan (the **Hindu Kush, Badakhshan**) produces the most earthquakes, but 80 % of them are **intermediate-depth (median 141 km)**, so the energy is absorbed before it reaches the surface. In Pakistan, **92 % of earthquakes are shallow (median 10 km)**. They lie along the Chaman fault, the Makran coast, the Kirthar–Sulaiman ranges and the northern Himalayan front, including the cities of Quetta, Peshawar and the Kashmir region. Shallow earthquakes of the same magnitude shake the ground far harder, which explains why Pakistan, with fewer earthquakes than Afghanistan, has far more deaths.
""")

# ---------------- Trend 3
md(r"""
## Trend 3: The magnitude–frequency law (Gutenberg–Richter)
Seismology predicts that each step of one magnitude unit should be about **10 times rarer**: log₁₀ N(≥M) = a − b·M, with b ≈ 1. Checking this law tests whether the consolidated catalogue behaves like a real earthquake catalogue. It also tells planners how often large earthquakes should be expected.
""")
code(r"""
mags = reg["magnitude"].dropna()
grid = np.round(np.arange(3.0, 7.8, 0.1), 1)
N = np.array([(mags >= m - 1e-9).sum() for m in grid])
fit = (grid >= 4.2) & (grid <= 6.5) & (N > 0)
b, a = np.polyfit(grid[fit], np.log10(N[fit]), 1)
b = -b
years = 26
rate = lambda m: 10 ** (a - b * m) / years
print(f"b-value = {b:.2f}  (a = {a:.2f})")
print(f"Expected M6+ per year: {rate(6):.2f}  -> about one every {1/rate(6):.1f} years")
print(f"Expected M7+ per year: {rate(7):.3f} -> about one every {1/rate(7):.0f} years")

fig, ax = plt.subplots(figsize=(8.5, 4.8))
ax.semilogy(grid, np.where(N > 0, N, np.nan), "o", color=BLUE, markersize=5, label="Observed: earthquakes ≥ M")
ax.semilogy(grid[grid >= 4.0], 10 ** (a - b * grid[grid >= 4.0]), color=ORANGE, linewidth=2,
            label=f"Gutenberg–Richter fit, b = {b:.2f}")
ax.axvline(4.2, color=MUTED, linestyle=":", linewidth=1)
ax.annotate("catalogue complete\nabove about M4.2", (4.2, 3), xytext=(6, 0), textcoords="offset points", fontsize=9, color=MUTED)
ax.set_xlabel("Magnitude M"); ax.set_ylabel("Number of earthquakes ≥ M (log scale)")
ax.set_title("Magnitude–frequency distribution, study region 2000–2025")
ax.legend()
fig.savefig(FIG / "fig4_gutenberg_richter.png")
plt.show()
""")
md(r"""
**Interpretation:** above about M4.2 the counts fall on a straight line on the log scale, with a **b-value close to 1**, which is what seismology expects. This confirms that the merged catalogue is consistent. Below M4.2 the curve flattens because small earthquakes are not all detected (the catalogue is incomplete there). The fitted law gives the recurrence rates used for planning: about **1.7 M6+ earthquakes per year** (the record has 48 in 26 years, which matches) and one **M7+ earthquake about every 7 years**. The record actually has 7 M7+ events in 26 years (2001, 2002, 2005, 2011, two in 2013, 2015), more than the law predicts. Large earthquakes are rare, so 26 years is too short to pin down their rate, and planning should not assume the long gap the fit suggests.
""")

# ---------------- Trend 4
md(r"""
## Trend 4: Human impact: what makes an earthquake deadly?
""")
code(r"""
imp = eq[eq["has_impact_data"] & eq["deaths"].notna() & (eq["deaths"] > 0) & eq["magnitude"].notna()]
# nearest-town attribution can put border events in the wrong country, so events USGS places in Afghanistan are excluded
pk_dead = (eq[(eq["country_code"] == "PK") & eq["in_study_region"] & (eq["deaths"] > 0)
              & ~eq["place_raw"].fillna("").str.contains("Afghanistan")]
           .sort_values("deaths", ascending=False).head(8))
# label each event with NOAA's own location name (first place after "PAKISTAN:"), taken from the source records
src = pd.read_csv(BASE / "outputs" / "consolidated" / "source_records.csv", usecols=["event_id", "source", "place_raw"])
noaa_place = src[src["source"] == "NOAA"].drop_duplicates("event_id").set_index("event_id")["place_raw"]
def short(place):
    part = str(place).split(":", 1)[-1].split(",")[0].strip()
    return part.title() if part else "?"
labels = [f"{r.event_time_utc.year} {short(noaa_place.get(r.event_id, r.nearest_city))} (M{r.magnitude:.1f})"
          for r in pk_dead.itertuples()]

fig, ax = plt.subplots(figsize=(9, 4.4))
ax.barh(labels[::-1], pk_dead["deaths"].values[::-1], color=BLUE, height=0.65)
ax.set_xscale("log")
for y, v in enumerate(pk_dead["deaths"].values[::-1]):
    ax.annotate(f"{int(v):,}", (v, y), xytext=(4, 0), textcoords="offset points", va="center", fontsize=9, color=INK)
ax.set_xlabel("Deaths (log scale)")
ax.set_title("Deadliest earthquakes located in Pakistan, 1965–2024 (NOAA)")
ax.grid(axis="y", visible=False)
fig.savefig(FIG / "fig5_pakistan_deadliest.png")
plt.show()
pk_dead[["event_time_iso", "magnitude", "depth_km", "nearest_city", "province", "deaths", "damage_musd"]]
""")
code(r"""
# Does depth matter? Share of damaging earthquakes (M6-7) that killed 100+ people, by depth class, worldwide
m67 = eq[eq["magnitude"].between(6, 7, inclusive="left") & eq["year"].between(1965, 2016)]
tbl = m67.groupby("depth_class").agg(earthquakes=("event_id", "count"),
                                     deadly_100plus=("deaths", lambda d: (d >= 100).sum()))
tbl["% deadly"] = (tbl["deadly_100plus"] / tbl["earthquakes"] * 100).round(2)
tbl.loc[["Shallow (<70 km)", "Intermediate (70-300 km)", "Deep (>300 km)"]]
""")
code(r"""
dec = eq[eq["has_impact_data"]].groupby("decade").agg(deaths=("deaths", "sum"), events=("event_id", "count"),
                                                         damage=("damage_musd", "sum"))
fig, ax = plt.subplots(figsize=(9, 4))
ax.bar(dec.index, dec["deaths"] / 1000, color=ORANGE, width=0.65)
for x, v in zip(dec.index, dec["deaths"] / 1000):
    ax.annotate(f"{v:,.0f}k", (x, v), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=9, color=INK)
ax.set_ylabel("Deaths (thousands)")
ax.set_title("Worldwide earthquake deaths per decade, 1965–2024 (NOAA)")
ax.set_ylim(0, dec["deaths"].max() / 1000 * 1.15)
ax.grid(axis="x", visible=False)
fig.savefig(FIG / "fig6_deaths_by_decade.png")
plt.show()
dec
""")
md(r"""
**Interpretation:** death tolls are extremely uneven. A single earthquake, **Kashmir 2005 (M7.6, 76,213 deaths)**, accounts for about 92 % of all earthquake deaths recorded in Pakistan since 1965. The next deadliest, Balakot–Pattan 1974 (M6.2), was smaller but shallow and struck a densely populated valley. Among comparable M6–7 earthquakes worldwide, **shallow events are about four times more likely to kill 100 or more people** than intermediate-depth ones (1.48 % compared with 0.34 %), and none of the deep ones did. Worldwide, deaths per decade are dominated by a few catastrophes (for example 1976 Tangshan, 2004 Sumatra and 2010 Haiti), not by steady growth, while recorded economic damage keeps rising as exposed cities grow.
""")

md(r"""
## Supporting decision-making
* **Building codes and retrofitting:** shallow seismicity is concentrated along the Quetta–Chaman, Makran and northern Khyber Pakhtunkhwa/Kashmir belts. Strict seismic codes and the retrofitting of schools and hospitals should be prioritised there.
* **Emergency preparedness:** the Gutenberg–Richter rates (about one M6+ a year, about one M7+ a decade) give a planning basis for stockpiles, search-and-rescue capacity and insurance.
* **Aftershock response:** Trend 1 shows that large events are followed by months of aftershocks. Relief camps and inspection teams should plan for continued shaking, not a single event.
* **Risk communication:** magnitude alone is a poor guide to danger. Depth and distance to population should be used in public alerts, which the dataset now provides through `depth_class`, `nearest_city` and `distance_to_city_km`.

## Limitations
* **Catalogue completeness:** small earthquakes (below about M4.2) are under-recorded, and the regional catalogues start in 2000, so long-term regional trends use only the M5.5+ Kaggle data.
* **Different magnitude scales:** mb, Mw and ML are not identical. They were standardised as labels, but not converted to one scale.
* **Nearest-city attribution:** the province is that of the nearest town. Border earthquakes can be attributed to the neighbouring country (for example the 2022 Paktika earthquake), and the 2005 Kashmir epicentre falls nearest to a Khyber Pakhtunkhwa town.
* **Impact data:** NOAA lists only damaging earthquakes. Missing deaths mean *unknown*, so impact totals are lower bounds.
* **Cross-catalogue matching** uses fixed tolerances (120 s, 100 km). A few close-in-time aftershocks could be merged or left unmerged by mistake.
""")

nb = nbf.v4.new_notebook()
nb["cells"] = C
nb["metadata"]["kernelspec"] = {"name": "bda_ccp", "display_name": "Python (BDA_CCP)", "language": "python"}
out = Path(r"D:\PROJECTS\BDA_CCP\notebooks\06_analysis_trends.ipynb")
nbf.write(nb, out)
print("wrote", out)
