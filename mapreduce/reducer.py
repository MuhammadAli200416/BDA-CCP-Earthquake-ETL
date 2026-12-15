#!/usr/bin/env python
"""MapReduce reducer: input is sorted by key (year). For each year it outputs
year <TAB> earthquakes <TAB> events_M5_plus <TAB> max_magnitude <TAB> avg_magnitude <TAB> total_deaths"""
import sys

def emit(year, n, n5, mx, s, nm, deaths):
    avg = s / nm if nm else 0.0
    print(f"{year}\t{n}\t{n5}\t{mx:.1f}\t{avg:.2f}\t{int(deaths)}")

current, n, n5, mx, s, nm, deaths = None, 0, 0, 0.0, 0.0, 0, 0.0
for line in sys.stdin:
    year, mag, d = line.rstrip("\n").split("\t")
    if year != current:
        if current is not None:
            emit(current, n, n5, mx, s, nm, deaths)
        current, n, n5, mx, s, nm, deaths = year, 0, 0, 0.0, 0.0, 0, 0.0
    n += 1
    deaths += float(d or 0)
    if mag:
        m = float(mag); s += m; nm += 1; mx = max(mx, m); n5 += m >= 5
if current is not None:
    emit(current, n, n5, mx, s, nm, deaths)
