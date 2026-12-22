set -eu
createdb "$1"
psql -X -v ON_ERROR_STOP=1 -d "$1" -c 'CREATE EXTENSION postgis; CREATE EXTENSION hstore;'
osm2pgsql -c -G --hstore -d "$1" "/bench/$2.osm.pbf"
psql -X -v ON_ERROR_STOP=1 -d "$1" -f /bench/base.sql
psql -X -v ON_ERROR_STOP=1 -d "$1" -c "CREATE INDEX planet_osm_bicycle_routes ON planet_osm_line USING gist(way) WHERE route='bicycle' OR route='mtb'; ANALYZE planet_osm_line;"
psql -X -d "$1" -c "SELECT count(*) AS lines,count(route) AS routes, count(*) filter(where route IN ('bicycle','mtb')) AS cycle, count(*) filter(where position(';' in route)>0) AS multi FROM planet_osm_line; SELECT osm_id, route, tags->'network', name, ref, count(*) FROM planet_osm_line WHERE route like '%;%' OR (route in ('bicycle','mtb') AND tags->'network' LIKE '%;%') OR osm_id IN (-1541998,-3278018) GROUP BY 1,2,3,4,5 LIMIT 40;"
