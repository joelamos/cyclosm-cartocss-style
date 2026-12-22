# Mixed cycling routes in CyclOSM

Comparison of [upstream 844dc7d](https://github.com/cyclosm/cyclosm-cartocss-style/commit/844dc7d73aa0865acec605f8c81a0882c765006e) with [7f8351a](https://github.com/joelamos/cyclosm-cartocss-style/commit/7f8351aa801e70978fce01eae7f92b7e761e0962). The [SQL plans, individual timings and renders](out) live on this separate branch so they don't ship with the style.

## Mapnik renders

The first two rows use unmodified OSM extracts. The last row is a **local simulation** using the eight imported geometries of the [Schuylkill River Trail](https://www.openstreetmap.org/relation/1541998). Both columns in that row have the same simulated tags. No data was uploaded to OpenStreetMap.

| Location and tags | Upstream | Patch |
| --- | --- | --- |
| [Maratonringen, Denmark](https://www.openstreetmap.org/relation/3278018) · z16 · 55.6617, 12.2618 · `bicycle;hiking` / `lcn` | ![Road without the cycling overlay](out/green-base.png) | ![Cycling overlay and route name near Hakkemosen](out/green-patch.png) |
| [Main Loop, Pennsylvania](https://www.openstreetmap.org/relation/18022517) · z15 · 41.49877, −79.76510 · `mtb;hiking` / `lwn;lcn` | ![Trails without the MTB overlay](out/main-base.png) | ![MTB overlay on the same trails](out/main-patch.png) |
| Manayunk, Pennsylvania · z15 · 40.031, −75.2315 · `bicycle;foot` / `rcn;rwn` | ![No SRT shield](out/srt3-base.png) | ![The SRT shield appears by Ivy Ridge](out/srt3-patch.png) |

Map style © [CyclOSM contributors](https://github.com/cyclosm/cyclosm-cartocss-style), data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under ODbL. Extracts via Geofabrik and BBBike.

[Manayunk with the original tags](out/srt3-control.png) shows the same route. Overlapping shields can land in different positions because the label query has no tie-breaker. [Row comparisons](out/equality.txt) use multisets, including duplicate counts, for all six layers. They cover single-valued cycling routes and directly tagged local ways, plus the Schuylkill substitution in the Philadelphia extract. The unmodified Philadelphia control in the Pennsylvania extract [before](out/philadelphia-base.png) and [after](out/philadelphia-patch.png) rendered byte-identical PNGs in this run.

## Measurements

Debian bookworm on ARM64 in Docker, PostgreSQL 15.20, PostGIS 3.3.2, osm2pgsql 1.8.0 with `-c -G --hstore`, Carto 1.2.0 and Mapnik 3.1.0. All measurements are local, warm-cache comparisons on extracts. They do not measure planet-scale concurrency, replication or tile-server latency.

### Rendering time in milliseconds

Five warmups and 40 timed draws per style and location, alternating which style ran first. [The timer](map_times.py) includes viewport setup, image creation, database access and drawing. It excludes XML loading and PNG encoding. Both styles used the same 67 enabled PostGIS layers, 560 × 410 pixels, Noto and DejaVu fonts. For these inland windows the style's land fill replaced the two external coastline shapefiles. Disabled layers stayed off. Both styles produced the same Carto warnings and 18,833 rules. XML size went from 7,627,205 to 7,626,267 bytes.

| Window | Upstream median | Patch median | Difference | Upstream p95 | Patch p95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Philadelphia control](out/philadelphia-render.json) · z15 · 39.9529, −75.1825 | 303.56 | 304.78 | +0.4% | 359.27 | 315.20 |
| [Main Loop](out/main-render.json) · z15 | 28.94 | 29.77 | +2.9% | 32.28 | 37.25 |
| [Maratonringen](out/green-render.json) · z16 | 40.41 | 41.82 | +3.5% | 42.09 | 43.39 |

The p95 values use the nearest rank. With 40 runs they are especially sensitive to outliers.

I repeated the experiment from scratch with [run.sh](run.sh) in a second container. [The repeat run](repeat) returned the same row counts and used both partial route indexes in all 18 patched plans. Its render medians were 310.54 → 309.78 ms in Philadelphia (−0.2%), 29.17 → 29.88 ms at Main Loop (+2.4%) and 40.57 → 42.36 ms at Maratonringen (+4.4%).

### PostgreSQL queries

[bench.py](bench.py) reads the six layer subqueries from each project, substitutes the pixel width and an 8 × 8 tile bounding box centered on each location, and applies the outer geometry filter. Each pair runs in alternating order, with five warmups followed by 100 samples per version using `EXPLAIN (ANALYZE, BUFFERS, TIMING OFF, FORMAT JSON)`. The two versions use the same tables. The old index and both new indexes coexist so PostgreSQL can choose freely. The saved plans show the original partial GiST index for upstream and both new partial GiST indexes for the patch. Both versions also use the general geometry index for the directly tagged ways.

All times below are in milliseconds, upstream → patch. Each linked JSON contains the first measured plans, buffer counts, all execution samples and separate planning samples, with upstream first. The last column is the median of the sum for each observation.

| Window | Layer | Zoom | Rows | Execution median | Planning + execution median |
| --- | --- | ---: | ---: | ---: | ---: |
| [Philadelphia](out/philadelphia-sql.json) | `gen0` | 4 | 0 → 0 | 1.373 → 1.224 | 1.431 → 1.380 |
| [Philadelphia](out/philadelphia-sql.json) | `gen1` | 7 | 217 → 217 | 3.054 → 2.737 | 3.122 → 2.906 |
| [Philadelphia](out/philadelphia-sql.json) | `gen2` | 10 | 195 → 195 | 2.391 → 2.151 | 2.490 → 2.360 |
| [Philadelphia](out/philadelphia-sql.json) | `bicycle_gen3` | 15 | 156 → 156 | 7.408 → 7.475 | 7.548 → 7.739 |
| [Philadelphia](out/philadelphia-sql.json) | `mtb_gen3` | 15 | 0 → 0 | 0.028 → 0.028 | 0.076 → 0.161 |
| [Philadelphia](out/philadelphia-sql.json) | `labels` | 15 | 71 → 71 | 0.100 → 0.093 | 0.162 → 0.243 |
| [Main Loop](out/main-sql.json) | `gen0` | 4 | 0 → 0 | 1.317 → 1.190 | 1.375 → 1.333 |
| [Main Loop](out/main-sql.json) | `gen1` | 7 | 217 → 217 | 3.013 → 2.717 | 3.079 → 2.875 |
| [Main Loop](out/main-sql.json) | `gen2` | 10 | 154 → 154 | 1.904 → 1.712 | 2.000 → 1.922 |
| [Main Loop](out/main-sql.json) | `bicycle_gen3` | 15 | 0 → 0 | 0.134 → 0.168 | 0.231 → 0.357 |
| [Main Loop](out/main-sql.json) | `mtb_gen3` | 15 | 0 → 9 | 0.010 → 0.079 | 0.057 → 0.211 |
| [Main Loop](out/main-sql.json) | `labels` | 15 | 0 → 9 | 0.008 → 0.074 | 0.069 → 0.221 |
| [Maratonringen](out/green-sql.json) | `gen0` | 4 | 22 → 22 | 0.347 → 0.366 | 0.401 → 0.498 |
| [Maratonringen](out/green-sql.json) | `gen1` | 7 | 59 → 59 | 0.524 → 0.511 | 0.578 → 0.645 |
| [Maratonringen](out/green-sql.json) | `gen2` | 10 | 274 → 274 | 1.547 → 1.365 | 1.614 → 1.518 |
| [Maratonringen](out/green-sql.json) | `bicycle_gen3` | 15 | 6 → 18 | 1.128 → 1.190 | 1.212 → 1.360 |
| [Maratonringen](out/green-sql.json) | `mtb_gen3` | 15 | 0 → 0 | 0.015 → 0.071 | 0.056 → 0.189 |
| [Maratonringen](out/green-sql.json) | `labels` | 15 | 6 → 18 | 0.030 → 0.125 | 0.085 → 0.259 |

### Index cost and coverage

The Pennsylvania import had 2,110,722 line rows. The first index covered 1,821 ordinary cycle route geometries. The second covered just 17 candidate rows, of which 11 geometries from nine relations matched cycling tokens. Six walking or horse geometries were excluded. Copenhagen had 208,673 lines, 469 ordinary cycle geometries and 12 additional cycling geometries.

On Pennsylvania the two indexes together occupied 88 KiB versus 80 KiB for the old one. Median build time across [seven alternating trials](out/pa-builds.json) was 692 ms for both versus 255 ms for the old one. Each entry holds milliseconds and bytes. These were ordinary local builds. Concurrent production builds can take considerably longer. There is an extra scan during setup and a second predicate to maintain during updates. Rerun `views.sql` and create both indexes before using the new style on a large database.

## Reproduction

Use a fresh clone with Git, Docker, npm and a POSIX shell. The runner creates disposable PostgreSQL databases inside its own container. It writes results to a new directory next to the scripts and removes the container on exit. The benchmark modifies its disposable imports, including the Philadelphia test substitution. Only run the individual setup and substitution scripts on scratch databases.

```sh
git clone https://github.com/joelamos/cyclosm-cartocss-style.git style
cd style
git switch --detach 7f8351aa801e70978fce01eae7f92b7e761e0962
mkdir ../bench
git archive origin/route-render-evidence | tar -x -C ../bench
curl -fL https://download.geofabrik.de/north-america/us/pennsylvania/pennsylvania-261221.osm.pbf -o ../bench/Pennsylvania.osm.pbf
for area in Copenhagen Philadelphia; do
    curl -fL "https://download.bbbike.org/osm/bbbike/$area/$area.osm.pbf" -o "../bench/$area.osm.pbf"
done
sh ../bench/run.sh
```

Extracts change over time. If the pinned Pennsylvania file expires, use [the current extract](https://download.geofabrik.de/north-america/us/pennsylvania.html). The BBBike links roll forward, so counts, tag values and visible features may differ. The local Schuylkill check expects eight geometries for relation 1541998 in the Philadelphia snapshot. The SQL regression test in the patch uses fixed fixtures.

| Source | Snapshot | SHA-256 |
| --- | --- | --- |
| Geofabrik Pennsylvania | 2026-12-21 | `37a12fb1904388d49e4acc90c84c077b72e39d09c244b6e410356d760ec3cfc8` |
| BBBike Copenhagen | 2026-12-19 | `4332addf69f3ec117bf27ca16f1b75ca9ee4bb716d4eab86d8aeaa23c80d03b0` |
| BBBike Philadelphia | 2026-12-19 | `0273a54c57f6e7c34e273f9530672a0932ae12d729aa08011e637e25be77d40e` |
