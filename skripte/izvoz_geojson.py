import os, json
from osgeo import gdal
gdal.UseExceptions()
DIR = r"C:\Users\User\OneDrive\QGIS_projekti\budva"
GPKG = os.path.join(DIR, "podaci", "budva.gpkg")
OUT = os.path.join(DIR, "web", "data")
os.makedirs(OUT, exist_ok=True)
data = {}
for t, simp in (("opstina_budva", 0.00005), ("zona_500m", 0.00002), ("plaze_buffer_500m", 0.00002),
                ("plaze", 0), ("hoteli", 0), ("restorani", 0)):
    p = os.path.join(OUT, t + ".geojson")
    opts = ["-t_srs", "EPSG:4326", "-lco", "COORDINATE_PRECISION=6", "-lco", "RFC7946=YES"]
    if simp:
        opts += ["-simplify", str(simp)]
    gdal.VectorTranslate(p, GPKG, options=gdal.VectorTranslateOptions(
        options=opts + [t], format="GeoJSON"))
    with open(p, encoding="utf-8") as f:
        data[t] = json.load(f)
    print(t, len(data[t]["features"]), os.path.getsize(p))
with open(os.path.join(OUT, "sve.json"), "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
print("sve", os.path.getsize(os.path.join(OUT, "sve.json")))
