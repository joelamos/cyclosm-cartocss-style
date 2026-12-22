"""Alternate the two compiled styles in the same Mapnik process, after warmup."""

import json
import statistics
import time
from pathlib import Path

from render import load_map, render

for db, lon, lat, z, name in [
    ("pa", -75.1825, 39.9529, 15, "philadelphia"),
    ("pa", -79.76510, 41.49877, 15, "main"),
    ("cph", 12.2618, 55.6617, 16, "green"),
]:
    versions = ["base", "patch"]
    maps = [
        load_map("/bench/" + version + ".xml", db, 560, 410) for version in versions
    ]
    assert len(maps[0].layers) == len(maps[1].layers) == 67
    times = [[], []]
    for i in range(-5, 40):
        for j in [i % 2, 1 - i % 2]:
            start = time.perf_counter()
            im = render(maps[j], lon, lat, z)
            ms = (time.perf_counter() - start) * 1000
            if i == 0:
                im.save("/bench/out/" + name + "-" + versions[j] + ".png", "png")
            if i >= 0:
                times[j].append(round(ms, 3))
    print(name, [statistics.median(a) for a in times], flush=True)
    Path("/bench/out/" + name + "-render.json").write_text(
        json.dumps(times, indent=2) + "\n"
    )
