#!/usr/bin/env python3
"""Build tool/nsi_tool/web/emobility-data.js from monthly car registration tables.

Input: a folder with one CSV per country in the layout of the BEV Trajectory Gallery
(period, time_interval, variant, source, BEV, ..., TOTAL). Download data/<Country>.csv from
https://github.com/LeRaffl/LeRaffl-Gallery first. Registration figures belong to the named national source.

Run: python3 scripts/build_emobility_data.py FOLDER
"""
import csv
import json
import math
import statistics
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "tool" / "nsi_tool" / "web" / "emobility-data.js"
SHOW = ["Chile", "China", "Colombia", "Denmark", "Germany", "Nepal", "Norway", "Portugal", "South Africa", "Sweden", "Thailand", "UK", "Uruguay", "Vietnam"]
SOURCES = {"Chile": "ANAC", "China": "CPCA", "Colombia": "ANDI and Fenalco (RUNT)", "Denmark": "", "Germany": "KBA", "Nepal": "Department of Customs, car imports",
           "Norway": "OFV", "Portugal": "", "South Africa": "naamsa, all new vehicles including trucks and buses", "Sweden": "SCB", "Thailand": "Thai automotive industry statistics",
           "UK": "", "Uruguay": "ACAU", "Vietnam": "VAMA, VinFast and TC Group"}
BANDS = [(0.3, 1), (1, 2), (2, 5), (5, 10), (10, 20), (20, 35), (35, 80)]
logit = lambda s: math.log(s / (100 - s))
expit = lambda x: 100 / (1 + math.exp(-x))


def read(path):
    rows = []
    with open(path, encoding="utf-8", errors="ignore") as f:
        for r in csv.DictReader(f):
            if r.get("variant") != "Whole" or not r.get("TOTAL"):
                continue
            try:
                rows.append((r["period"], float(r["BEV"] or 0), float(r["TOTAL"]), r["time_interval"], r["source"]))
            except ValueError:
                continue
    return sorted(rows)


def rolling(rows, kind, size, span):
    rows = [r for r in rows if r[3].startswith(kind)]
    out = []
    for i in range(size - 1, len(rows)):
        w = rows[i - size + 1:i + 1]
        months = [int(p[0][:4]) * 12 + int(p[0][5:7]) for p in (w[0], w[-1])]
        total = sum(r[2] for r in w)
        if months[1] - months[0] == span and total:
            out.append((w[-1][0], 100 * sum(r[1] for r in w) / total))
    return out


def steps(series, skip=None):
    found = {b: [] for b in BANDS}
    for c, t in series.items():
        if c == skip:
            continue
        for i in range(0, len(t) - 12, 12):
            a, b = t[i][1], t[i + 12][1]
            for band in BANDS:
                if band[0] <= a < band[1] and 0 < b < 100:
                    found[band].append(logit(b) - logit(a))
    return found


def project(share, q, k, years):
    for _ in range(years):
        band = next((b for b in BANDS if share < b[1]), BANDS[-1])
        share = expit(logit(share) + q[band][k])
    return share


def crossing(t, level):
    return next((i for i in range(1, len(t)) if t[i][1] >= level > t[i - 1][1]), None)


def main(folder):
    raw = {p.stem: read(p) for p in sorted(Path(folder).glob("*.csv")) if p.stem != "params"}
    series = {c: t for c, t in ((c, rolling(r, "monthly", 12, 11)) for c, r in raw.items()) if t}
    found = steps(series)
    bands = [{"from": b[0], "to": b[1], "n": len(v), "slow": q[0], "mid": q[1], "fast": q[2]}
             for b, v in found.items() for q in [[round(x, 3) for x in statistics.quantiles(v, n=4)]]]
    setbacks = []
    for level in (5, 10, 25, 50):
        n = down = 0
        for t in series.values():
            k = crossing(t, level)
            if k is None or k + 24 >= len(t):
                continue
            peak, hit = 0, False
            for _, s in t[k:k + 25]:
                peak = max(peak, s)
                hit = hit or s < 0.9 * peak
            n, down = n + 1, down + hit
        setbacks.append({"level": level, "countries": n, "fell_back": down})
    n = inside = below = above = 0
    for c, t in series.items():  # each country is tested with the pace of the others only
        k = crossing(t, 5)
        if k is None or k + 36 >= len(t):
            continue
        q = {b: statistics.quantiles(v, n=4) for b, v in steps(series, c).items()}
        low, high = project(t[k][1], q, 0, 3), project(t[k][1], q, 2, 3)
        actual = t[k + 36][1]
        n, inside, below, above = n + 1, inside + (low <= actual <= high), below + (actual < low), above + (actual > high)
    shown = {}
    for c in SHOW:
        t = series.get(c) or rolling(raw[c], "quarterly", 4, 9)
        last = t[-1][0]
        year = lambda p: int(p[:4]) + (int(p[5:7]) - 1) / 12
        pts = [t[i] for i in range(len(t) - 1, -1, -(12 if c in series else 4))][::-1]
        start = crossing(t, 5)
        since = [[round(year(p) - year(t[start][0]), 2), round(s, 2)] for p, s in t[start::3]] if start is not None else []
        shown[c] = {"source": SOURCES[c] or raw[c][-1][4], "last": last, "points": [[round(year(p), 2), round(s, 2)] for p, s in pts], "since5": since}
    data = {"built": "2026-12-30", "countries_used": len(series), "bands": bands, "setbacks": setbacks,
            "backtest": {"start": 5, "years": 3, "countries": n, "inside": inside, "below": below, "above": above}, "series": shown}
    OUT.write_text("// Built by scripts/build_emobility_data.py. Shares are battery-electric cars in new registrations, sums over 12 months.\n"
                   "const EMOB_DATA = " + json.dumps(data, ensure_ascii=False) + ";\n"
                   'if (typeof module !== "undefined") module.exports = EMOB_DATA;\n', encoding="utf-8")
    print(json.dumps({k: data[k] for k in ("countries_used", "bands", "setbacks", "backtest")}, indent=1))
    for c, s in shown.items():
        print(c, s["source"], s["last"], s["points"][-3:])


if __name__ == "__main__":
    main(sys.argv[1])
