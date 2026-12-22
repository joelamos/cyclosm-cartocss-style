import psycopg2
from render import load_map, render

cases = [
    (-75.19555, 39.979, 14),
    (-75.1922, 40.0002, 15),
    (-75.208, 40.0147, 14),
    (-75.2315, 40.031, 15),
    (-75.208, 40.01, 12),
]
base = load_map("/bench/base.xml", "osm", 560, 410)
patch = load_map("/bench/patch.xml", "osm", 560, 410)
conn = psycopg2.connect(dbname="osm")
conn.autocommit = True
c = conn.cursor()
for num, (route, network) in enumerate(
    [("bicycle", "rcn"), ("bicycle;foot", "rcn;rwn")]
):
    c.execute(
        "UPDATE planet_osm_line SET route=%s,tags=tags||hstore('network',%s) WHERE osm_id=-1541998",
        (route, network),
    )
    assert c.rowcount == 8
    for i, (lon, lat, z) in enumerate(cases):
        if num == 0:
            render(base, lon, lat, z).save(f"/bench/out/srt{i}-control.png", "png")
        else:
            render(base, lon, lat, z).save(f"/bench/out/srt{i}-base.png", "png")
            render(patch, lon, lat, z).save(f"/bench/out/srt{i}-patch.png", "png")
