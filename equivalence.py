"""Compare layer output including duplicate counts, disregarding unspecified order of ties."""

from collections import Counter

import psycopg2
from bench import layers, query

base = layers("/bench/base.mml")
patch = layers("project.mml")
for db in ["pa", "cph", "osm"]:
    conn = psycopg2.connect(dbname=db)
    cur = conn.cursor()
    cur.execute("SELECT pg_get_viewdef('cyclosm_bicycle_routes'::regclass)")
    definition = cur.fetchone()[0]
    # Test every single-valued bicycle and MTB line and direct local route in each extract.
    cur.execute("""CREATE TEMP TABLE planet_osm_line AS
                  SELECT * FROM planet_osm_line WHERE
                    (route IN ('bicycle','mtb') AND (tags->'network' LIKE '%;%') IS NOT TRUE)
                    OR (highway IS NOT NULL AND tags->'lcn' NOT IN ('none','no'))""")
    if db == "osm":
        cur.execute("""INSERT INTO planet_osm_line SELECT * FROM public.planet_osm_line
                       WHERE osm_id=-1541998""")
        cur.execute("""UPDATE planet_osm_line SET route='bicycle', tags=tags||hstore('network','rcn')
                       WHERE osm_id=-1541998""")
        assert cur.rowcount == 8
    cur.execute("CREATE TEMP VIEW cyclosm_bicycle_routes AS " + definition)

    def fetch(queries):
        outputs = {}
        for layer, sql in queries.items():
            cur.execute(query(sql, 0, 0, 2))
            outputs[layer] = Counter(cur.fetchall())
        return outputs

    expected = fetch(base)
    if db == "osm":
        cur.execute("""UPDATE planet_osm_line SET route='bicycle;foot', tags=tags||hstore('network','rcn;rwn')
                       WHERE osm_id=-1541998""")
    observed = fetch(patch)
    for key in expected:
        assert observed[key] == expected[key], (db, key)
        print(db, key, sum(expected[key].values()), "rows equal")
    conn.rollback()
    conn.close()
