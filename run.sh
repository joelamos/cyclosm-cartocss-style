#!/bin/sh
# Run from the root of the patched CyclOSM checkout. This directory holds
# the supporting scripts, extracts, generated XML and benchmark output.
set -eu
bench=$(CDPATH='' cd "$(dirname "$0")" && pwd)
test -f project.mml
for area in Pennsylvania Copenhagen Philadelphia; do
    test -s "$bench/$area.osm.pbf" || { echo "Missing $area.osm.pbf" >&2; exit 1; }
done
git archive 844dc7d -- '*.mss' | tar -x -C "$bench"
git show 844dc7d:project.mml > "$bench/base.mml"
git show 844dc7d:views.sql > "$bench/base.sql"
npm install --prefix "$bench" --no-audit --no-fund carto@1.2.0
"$bench/node_modules/.bin/carto" "$bench/base.mml" -f "$bench/base.xml"
"$bench/node_modules/.bin/carto" project.mml -f "$bench/patch.xml"

mkdir -p "$bench/out"
output=$(mktemp -d "$bench/results.XXXXXX")
echo "Saving results in $output"
container=$(docker run -d --shm-size=512m -v "$PWD:/style:ro" -v "$bench:/bench:ro" -v "$output:/bench/out" -w /style debian:bookworm-slim sleep infinity)
trap 'docker rm -f "$container" >/dev/null' EXIT
docker exec -e DEBIAN_FRONTEND=noninteractive "$container" sh -ec '
    apt-get update
    apt-get install -y --no-install-recommends postgresql-15-postgis-3 postgresql-15 osm2pgsql python3-mapnik python3-psycopg2 python3-yaml fonts-noto-core fonts-dejavu-core python3-lxml
    pg_ctlcluster 15 main start
    chown postgres /bench/out'
docker exec -u postgres "$container" sh -ec '
    sh /bench/import.sh pa Pennsylvania
    sh /bench/import.sh cph Copenhagen
    sh /bench/import.sh osm Philadelphia
    python3 /bench/setup.py
    PGDATABASE=pa python3 scripts/test/test_bicycle_routes.py
    python3 /bench/bench.py pa /bench/base.mml project.mml 100 /bench/out/philadelphia-sql.json -75.1825 39.9529
    python3 /bench/bench.py pa /bench/base.mml project.mml 100 /bench/out/main-sql.json -79.76510 41.49877
    python3 /bench/bench.py cph /bench/base.mml project.mml 100 /bench/out/green-sql.json 12.2618 55.6617
    python3 /bench/map_times.py
    python3 /bench/srt_render.py
    python3 /bench/equivalence.py > /bench/out/equality.txt
    cat /bench/out/equality.txt'
docker exec "$container" chown -R "$(id -u):$(id -g)" /bench/out
