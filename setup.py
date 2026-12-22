"""Build and time both index configurations on the throwaway imports."""

import json
import time
from pathlib import Path

import psycopg2

ddl = (
    Path("docs/INSTALL.md")
    .read_text()
    .split("### Database indexes")[1]
    .split("```sql\n")[1]
    .split("```")[0]
    .strip()
    .split(";\n\n")
)
legacy = "CREATE INDEX planet_osm_bicycle_routes ON planet_osm_line USING gist(way) WHERE route='bicycle' OR route='mtb'"
for db in ["pa", "cph", "osm"]:
    conn = psycopg2.connect(dbname=db)
    conn.autocommit = True
    c = conn.cursor()
    c.execute(Path("views.sql").read_text())
    results = []
    for i in range(7 if db == "pa" else 1):
        timings = {}
        for statement in [legacy] + ddl if i % 2 == 0 else ddl + [legacy]:
            index = statement.split()[2]
            c.execute("DROP INDEX IF EXISTS " + index)
            t = time.perf_counter()
            c.execute(statement)
            ms = round((time.perf_counter() - t) * 1000, 1)
            c.execute("SELECT pg_relation_size(%s)", (index,))
            timings[index] = [ms, c.fetchone()[0]]
        results.append(timings)
        print(db, i, timings, flush=True)
    Path("/bench/out/" + db + "-builds.json").write_text(
        json.dumps(results, indent=2) + "\n"
    )
    conn.close()
