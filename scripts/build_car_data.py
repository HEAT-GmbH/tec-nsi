#!/usr/bin/env python3
"""Rebuild tool/nsi_tool/data/tipping/cars.json: electric share of new cars, and the pace seen in other countries.

Usage: python3 scripts/build_car_data.py ev.json
ev.json is the public data file of the HEAT EV transition map. It holds only sources whose terms allow reuse with
attribution (Eurostat, KBA, INEGI, JPJ and others). Do not add a country from any other source before its terms are checked.
All figures are calendar years. Pace, setbacks and the back test use every country in the file."""
import datetime
import json
import math
import statistics
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "tool" / "nsi_tool" / "data" / "tipping" / "cars.json"
SHOW = {"MNE": "Eurostat", "DEU": "KBA and Eurostat", "DNK": "Eurostat", "NOR": "Eurostat", "SWE": "Eurostat", "MEX": "INEGI", "MYS": "JPJ via data.gov.my"}
BANDS = [(0.3, 2), (2, 5), (5, 10), (10, 20), (20, 35), (35, 80)]
logit = lambda s: math.log(s / (100 - s))
expit = lambda x: 100 / (1 + math.exp(-x))


def steps(series, skip=None):
    found = {b: [] for b in BANDS}
    for c, t in series.items():
        for (y0, a), (y1, b) in zip(t, t[1:]):
            band = next((k for k in BANDS if k[0] <= a < k[1]), None)
            if c != skip and band and y1 == y0 + 1 and 0 < b < 100:
                found[band].append(logit(b) - logit(a))
    return found


def crossing(t, level):
    """Index of the first year at or above the level, only if the year before is on file and below it."""
    return next((i for i in range(1, len(t)) if t[i][1] >= level > t[i - 1][1] and t[i][0] == t[i - 1][0] + 1), None)


def after(t, i, years):
    part = t[i:i + years + 1]
    return part if len(part) == years + 1 and part[-1][0] == part[0][0] + years else None


def project(share, q, k, years):
    for _ in range(years):
        share = expit(logit(share) + q[next((b for b in BANDS if share < b[1]), BANDS[-1])][k])
    return share


def main(path):
    raw = json.loads(Path(path).read_text(encoding="utf-8"))["countries"]
    series = {k: [[a[0], a[1]] for a in v["annual"] if a[1] is not None] for k, v in raw.items()}
    bands = [{"from": b[0], "to": b[1], "n": len(v), **dict(zip(("slow", "mid", "fast"), (round(x, 3) for x in statistics.quantiles(v, n=4))))} for b, v in steps(series).items()]
    setbacks = []
    for level in (5, 10, 25, 50):
        n = down = 0
        for t in series.values():
            i = crossing(t, level)
            part = i is not None and after(t, i, 2)
            if part:
                n, down = n + 1, down + any(s < 0.9 * max(p[1] for p in part[:k + 1]) for k, (_, s) in enumerate(part))
        setbacks.append({"level": level, "countries": n, "fell_back": down})
    n = inside = below = above = 0
    for c, t in series.items():  # each country is tested with the pace of the others only
        i = crossing(t, 5)
        part = i is not None and after(t, i, 3)
        if part:
            q = {b: statistics.quantiles(v, n=4) for b, v in steps(series, c).items()}
            low, high, real = project(part[0][1], q, 0, 3), project(part[0][1], q, 2, 3), part[3][1]
            n, inside, below, above = n + 1, inside + (low <= real <= high), below + (real < low), above + (real > high)
    OUT.write_text(json.dumps({
        "source": "Eurostat (road_eqr_carpda), KBA, INEGI and JPJ via data.gov.my, shares calculated by HEAT", "url": "https://ec.europa.eu/eurostat/databrowser/view/road_eqr_carpda/default/table",
        "licence": "Reuse with attribution under the terms of each source; shares are calculated from registration counts", "accessed": datetime.date.today().isoformat(),
        "unit": "% of new cars in the calendar year", "by_country": {raw[k]["name"]: s for k, s in SHOW.items()},
        "series": {raw[k]["name"]: [p for p in series[k] if p[0] >= 2013] for k in SHOW},
        "pace": {"countries": len(series), "bands": bands, "setbacks": setbacks, "backtest": {"start": 5, "years": 3, "countries": n, "inside": inside, "below": below, "above": above}}},
        ensure_ascii=False, indent=1).replace("[\n    ", "[").replace("\n    ]", "]"), encoding="utf-8")
    print(json.dumps({"countries": len(series), "bands": bands, "setbacks": setbacks, "test": [n, inside, below, above]}))


if __name__ == "__main__":
    main(sys.argv[1])
