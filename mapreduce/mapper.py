#!/usr/bin/env python
"""MapReduce mapper: reads consolidated earthquake CSV lines and emits  year <TAB> magnitude <TAB> deaths.
Key = year, so the reducer receives all earthquakes of one year together."""
import sys, csv

for row in csv.reader(sys.stdin):
    if not row or row[0] == "event_id":          # skip the header line
        continue
    try:
        year = int(row[4])                        # column 'year'
        magnitude = row[13]                       # column 'magnitude' (may be empty)
        deaths = row[29] or "0"                   # column 'deaths' (empty = unknown -> 0 for the sum)
    except (IndexError, ValueError):
        continue                                  # skip malformed lines
    if row[19] != "earthquake":                   # column 'event_type'
        continue
    print(f"{year}\t{magnitude}\t{deaths}")
