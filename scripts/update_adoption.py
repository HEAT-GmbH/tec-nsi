#!/usr/bin/env python3
"""Rebuild tool/nsi_tool/data/tipping/adoption.json from the Our World in Data energy file (CC BY).

Usage: python3 scripts/update_adoption.py [owid-energy-data.csv]
Without a file it downloads the current one. To add a country, extend COUNTRIES. To add a technology with
an OWID column, extend COLUMNS and give it the same id in technologies.json."""
import csv
import datetime
import io
import json
import sys
import urllib.request
from pathlib import Path

URL = "https://raw.githubusercontent.com/owid/energy-data/master/owid-energy-data.csv"
OUT = Path(__file__).resolve().parent.parent / "tool" / "nsi_tool" / "data" / "tipping" / "adoption.json"
COUNTRIES = ["Chile", "Montenegro", "North Macedonia", "South Africa", "Uruguay", "World"]
COLUMNS = {"solar_pv": "solar_share_elec", "wind_power": "wind_share_elec"}
FIRST_YEAR = 2010


def build(text):
    series = {tech: {c: [] for c in COUNTRIES} for tech in COLUMNS}
    for row in csv.DictReader(io.StringIO(text)):
        if row["country"] not in COUNTRIES or int(row["year"]) < FIRST_YEAR:
            continue
        for tech, col in COLUMNS.items():
            if row[col] != "":
                series[tech][row["country"]].append([int(row["year"]), round(float(row[col]), 2)])
    for tech in series:
        for c, points in series[tech].items():
            points.sort()
            if not points:
                raise SystemExit(f"no data for {tech} / {c}: check the source file")
    return series


if __name__ == "__main__":
    if len(sys.argv) > 1:
        raw = Path(sys.argv[1]).read_text(encoding="utf-8")
    else:
        with urllib.request.urlopen(URL, timeout=60) as r:
            raw = r.read().decode("utf-8")
    OUT.write_text(json.dumps({
        "source": "Our World in Data energy dataset, based on Ember (2026) and Energy Institute (2025)",
        "url": "https://github.com/owid/energy-data", "licence": "CC BY 4.0 for Our World in Data work; Ember and Energy Institute terms apply to their data",
        "accessed": datetime.date.today().isoformat(), "unit": "% of electricity generated in the country",
        "series": build(raw)}, indent=0), encoding="utf-8")
    print(f"Wrote {OUT}")
