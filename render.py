"""Render the compiled style against an inland extract using the style's land fill."""

import math
import sys
import time

import mapnik
from lxml import etree as ET


def load_map(path, db, width, height):
    xml = ET.parse(str(path)).getroot()
    xml.set(
        "background-color",
        xml.find("Style[@name='land-high']/Rule/PolygonSymbolizer").get("fill"),
    )
    for layer in xml.findall("Layer"):
        if (
            layer.get("name") in ("land-high", "land-low")
            or layer.get("status") == "off"
        ):
            xml.remove(layer)
            continue
        params = layer.find("Datasource")
        params.find("Parameter[@name='dbname']").text = db
    m = mapnik.Map(width, height)
    mapnik.load_map_from_string(
        m, ET.tostring(xml, encoding="unicode"), False, "/style/"
    )
    return m


def render(m, lon, lat, z):
    r = 6378137
    res = math.pi * 2 * r / (256 * 2**z)
    x = r * math.radians(lon)
    y = r * math.asinh(math.tan(math.radians(lat)))
    w, h = res * m.width / 2, res * m.height / 2
    m.zoom_to_box(mapnik.Box2d(x - w, y - h, x + w, y + h))
    im = mapnik.Image(m.width, m.height)
    mapnik.render(m, im)
    return im


if __name__ == "__main__":
    db, lon, lat, z, name = sys.argv[1:6]
    for version in ["base", "patch"]:
        m = load_map("/bench/" + version + ".xml", db, 560, 410)
        start = time.monotonic()
        im = render(m, float(lon), float(lat), int(z))
        print(
            db,
            name,
            version,
            len(m.layers),
            round((time.monotonic() - start) * 1000, 1),
        )
        im.save("/bench/out/" + name + "-" + version + ".png", "png")
