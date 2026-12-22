"""Compare the six SQL subqueries from two CyclOSM project files on the same DB."""

import json
import math
import statistics
import sys
from pathlib import Path

import psycopg2
import yaml


def layers(path):
    with open(path) as f:
        return {
            l["id"]: l["Datasource"]["table"]
            for l in yaml.safe_load(f)["Layer"]
            if l["id"].startswith("bicycle_routes_")
        }


def query(sql, lon, lat, z):
    r = 6378137
    pixel = 2 * math.pi * r / (256 * 2**z)
    x, y = r * math.radians(lon), r * math.asinh(math.tan(math.radians(lat)))
    half = 1024 * pixel  # 8 x 8 tiles
    bbox = f"ST_MakeEnvelope({x - half},{y - half},{x + half},{y + half},3857)"
    sql = sql.replace("!bbox!", bbox).replace("!pixel_width!", str(pixel))
    return "SELECT * FROM " + sql + " WHERE way && " + bbox


def indexes(plan):
    yield from [plan["Index Name"]] if "Index Name" in plan else []
    for p in plan.get("Plans", []):
        yield from indexes(p)


def run(db, base, patch, n, name, lon, lat):
    conn = psycopg2.connect(dbname=db)
    conn.autocommit = True
    cur = conn.cursor()
    sql = [layers(base), layers(patch)]
    assert list(sql[0]) == list(sql[1]) and len(sql[0]) == 6
    zoom = [4, 7, 10, 15, 15, 15]
    results = {}
    for layer, z in zip(sql[0], zoom):
        queries = [query(s[layer], lon, lat, z) for s in sql]
        timings = [[], []]
        planning = [[], []]
        plans = []
        for i in range(-5, n):
            for j in [i % 2, 1 - i % 2]:
                cur.execute(
                    "EXPLAIN (ANALYZE, BUFFERS, TIMING OFF, FORMAT JSON) " + queries[j]
                )
                plan = cur.fetchone()[0][0]
                if i == 0:
                    plans.append(plan)
                if i >= 0:
                    timings[j].append(plan["Execution Time"])
                    planning[j].append(plan["Planning Time"])
        results[layer] = {
            "zoom": z,
            "plans": plans,
            "timings": timings,
            "planning": planning,
        }
        m = list(map(statistics.median, timings))
        print(
            f"{layer:30s} z{z:<2} {m[0]:8.3f} → {m[1]:8.3f} ms | {m[1] - m[0]:+.3f} |",
            [(p["Plan"]["Actual Rows"], list(indexes(p["Plan"]))) for p in plans],
            flush=True,
        )
    Path(name).write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    db, base, patch, n, name, lon, lat = sys.argv[1:]
    run(db, base, patch, int(n), name, float(lon), float(lat))
