"""OSM vektorska podloga za web mapu: ulice, zgrade, zelenilo, mjesta -> kompaktan JSON."""
import os, json
from osgeo import ogr, gdal, osr
gdal.SetConfigOption("OSM_USE_CUSTOM_INDEXING", "NO")
ogr.UseExceptions()
DIR = r"C:\Users\User\OneDrive\QGIS_projekti\budva"
ds = ogr.Open(os.path.join(DIR, "podaci", "osm_raw", "budva_podloga.osm"))
# granica opstine (prosirena 300 m) za odsijecanje
opds = ogr.Open(os.path.join(DIR, "podaci", "budva.gpkg")); op = opds.GetLayerByName("opstina_budva")
feat0 = op.GetNextFeature(); g = feat0.GetGeometryRef().Clone().Buffer(300)
src = osr.SpatialReference(); src.ImportFromEPSG(32634)
dst = osr.SpatialReference(); dst.ImportFromEPSG(4326); dst.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
src.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
g.Transform(osr.CoordinateTransformation(src, dst))
clip = g


def rnd(c):
    if isinstance(c[0], (int, float)):
        return [round(c[0], 5), round(c[1], 5)]
    return [rnd(x) for x in c]


def geo(geom, tol):
    if tol:
        geom = geom.SimplifyPreserveTopology(tol)
    if geom is None or geom.IsEmpty():
        return None
    j = json.loads(geom.ExportToJson())
    if j["type"] == "GeometryCollection":
        polys = []
        for p in j["geometries"]:
            if p["type"] == "Polygon": polys.append(p["coordinates"])
            elif p["type"] == "MultiPolygon": polys += p["coordinates"]
        if not polys: return None
        j = {"type": "MultiPolygon", "coordinates": polys}
    return {"type": j["type"], "coordinates": rnd(j["coordinates"])}


out = {"r": [], "b": [], "g": [], "p": []}
ROAD = {"motorway": 1, "trunk": 1, "primary": 1, "secondary": 2, "tertiary": 2, "unclassified": 3,
        "residential": 3, "living_street": 3, "pedestrian": 4, "service": 4, "footway": 5, "path": 5,
        "steps": 5, "track": 5}
for f in ds.GetLayerByName("lines"):
    k = ROAD.get(f.GetField("highway"))
    gg = f.GetGeometryRef()
    if k and gg and gg.Intersects(clip):
        x = geo(gg, 0.00001)
        if x: out["r"].append([k, x])
GREEN = {"forest": "f", "wood": "f", "scrub": "s", "grass": "g", "meadow": "g", "park": "g", "farmland": "a",
         "orchard": "a", "residential": "u", "water": "w", "marina": "w"}
mp = ds.GetLayerByName("multipolygons")
for f in mp:
    gg = f.GetGeometryRef()
    if not gg or not gg.Intersects(clip):
        continue
    if f.GetField("building"):
        x = geo(gg, 0.000008)
        if x: out["b"].append(x)
        continue
    t = None
    for fld in ("landuse", "natural", "leisure"):
        t = t or GREEN.get(f.GetField(fld))
    if t:
        gg = gg.Intersection(clip) if t != "w" else gg
        x = geo(gg, 0.00002)
        if x: out["g"].append([t, x])
for f in ds.GetLayerByName("points"):
    pl = f.GetField("place")
    if pl and f.GetField("name"):
        gg = f.GetGeometryRef()
        if gg.Intersects(clip):
            out["p"].append([f.GetField("name"), pl, round(gg.GetX(), 5), round(gg.GetY(), 5)])
os.makedirs(os.path.join(DIR, "web"), exist_ok=True)
p = os.path.join(DIR, "web", "podloga.json")
with open(p, "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
print({k: len(v) for k, v in out.items()}, os.path.getsize(p))
