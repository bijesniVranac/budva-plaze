"""Budva: zona 500 m oko plaza, brojanje hotela i restorana (PyQGIS, samostalno)."""
import os, sys
from osgeo import gdal
gdal.SetConfigOption("OSM_USE_CUSTOM_INDEXING", "NO")

from qgis.core import (QgsApplication, QgsVectorLayer, QgsCoordinateReferenceSystem,
                       QgsProcessingFeedback)
QgsApplication.setPrefixPath(r"C:\Program Files\QGIS 3.44.15\apps\qgis-ltr", True)
app = QgsApplication([], False)
app.initQgis()
sys.path.append(r"C:\Program Files\QGIS 3.44.15\apps\qgis-ltr\python\plugins")
import processing
from processing.core.Processing import Processing
Processing.initialize()

DIR = r"C:\Users\User\OneDrive\QGIS_projekti\budva"
OSM = os.path.join(DIR, "podaci", "osm_raw", "budva.osm")
GPKG = os.path.join(DIR, "podaci", "budva.gpkg")
if os.path.exists(GPKG):
    os.remove(GPKG)
CRS = "EPSG:32634"
fb = QgsProcessingFeedback()
first = [True]


def run(alg, params):
    return processing.run(alg, params, feedback=fb)["OUTPUT"]


def save(layer, name):
    opts = "-nln %s" % name
    params = {"INPUT": layer, "OUTPUT": "ogr:dbname='%s' table=\"%s\" (geom)" % (GPKG, name)}
    out = processing.run("native:savefeatures", {"INPUT": layer, "OUTPUT": GPKG,
                         "LAYER_NAME": name, "ACTION_ON_EXISTING_FILE": 0 if first[0] else 1})
    first[0] = False
    return "%s|layername=%s" % (GPKG, name)


tag = lambda k: "map_get(hstore_to_map(\"other_tags\"), '%s')" % k


def clean_points(points_expr, poly_expr, extra):
    """Tacke + centroidi poligona -> jedan sloj tacaka u EPSG:32634 s ociscenim poljima."""
    pts = run("native:extractbyexpression", {"INPUT": OSM + "|layername=points",
              "EXPRESSION": points_expr, "OUTPUT": "memory:"})
    polys = run("native:extractbyexpression", {"INPUT": OSM + "|layername=multipolygons",
                "EXPRESSION": poly_expr, "OUTPUT": "memory:"})
    cent = run("native:pointonsurface", {"INPUT": polys, "ALL_PARTS": False, "OUTPUT": "memory:"})
    fields = [{"expression": "coalesce(\"osm_id\", \"osm_way_id\")", "length": 20, "name": "osm_id", "precision": 0, "type": 10},
              {"expression": "coalesce(\"name\", 'bez imena')", "length": 120, "name": "naziv", "precision": 0, "type": 10}]
    fields += extra
    out = []
    for lyr, idexpr in ((pts, "'n' || \"osm_id\""), (cent, "if(\"osm_id\" is null, 'w' || \"osm_way_id\", 'r' || \"osm_id\")")):
        fields[0]["expression"] = idexpr
        out.append(run("native:refactorfields", {"INPUT": lyr, "FIELDS_MAPPING": fields, "OUTPUT": "memory:"}))
    merged = run("native:mergevectorlayers", {"LAYERS": out, "CRS": CRS, "OUTPUT": "memory:"})
    merged = run("native:retainfields", {"INPUT": merged, "FIELDS": ["osm_id", "naziv"] + [f["name"] for f in extra], "OUTPUT": "memory:"})
    return merged


# 1) Ucitavanje i ciscenje
opstina = run("native:extractbyexpression", {"INPUT": OSM + "|layername=multipolygons",
              "EXPRESSION": "\"admin_level\"='6'", "OUTPUT": "memory:"})
opstina = run("native:reprojectlayer", {"INPUT": opstina, "TARGET_CRS": CRS, "OUTPUT": "memory:"})
opstina = run("native:refactorfields", {"INPUT": opstina, "FIELDS_MAPPING": [
    {"expression": "'Budva'", "length": 50, "name": "naziv", "precision": 0, "type": 10}], "OUTPUT": "memory:"})
save(opstina, "opstina_budva")

plaze = run("native:extractbyexpression", {"INPUT": OSM + "|layername=multipolygons",
            "EXPRESSION": "\"natural\"='beach'", "OUTPUT": "memory:"})
# 2) Reprojekcija u metricki CRS (UTM 34N) -> metri umjesto stepeni
plaze = run("native:reprojectlayer", {"INPUT": plaze, "TARGET_CRS": CRS, "OUTPUT": "memory:"})
plaze = run("native:fixgeometries", {"INPUT": plaze, "OUTPUT": "memory:"})
plaze = run("native:refactorfields", {"INPUT": plaze, "FIELDS_MAPPING": [
    {"expression": "if(\"osm_id\" is null, 'w' || \"osm_way_id\", 'r' || \"osm_id\")", "length": 20, "name": "osm_id", "precision": 0, "type": 10},
    {"expression": "coalesce(map_get(hstore_to_map(\"other_tags\"), 'name:sr-Latn'), if(\"name\" ~ '[А-я]', map_get(hstore_to_map(\"other_tags\"), 'name:en'), \"name\"), \"name\", 'Plaža bez imena')", "length": 120, "name": "naziv", "precision": 0, "type": 10},
    {"expression": tag("surface"), "length": 40, "name": "podloga", "precision": 0, "type": 10},
], "OUTPUT": "memory:"})
plaze_path = save(plaze, "plaze")

hoteli = clean_points(tag("tourism") + " = 'hotel'", "\"tourism\" = 'hotel'", [
    {"expression": tag("stars"), "length": 5, "name": "zvjezdice", "precision": 0, "type": 10}])
hoteli_path = save(hoteli, "hoteli")
restorani = clean_points(tag("amenity") + " = 'restaurant'", "\"amenity\" = 'restaurant'", [
    {"expression": tag("cuisine"), "length": 255, "name": "kuhinja", "precision": 0, "type": 10}])
restorani_path = save(restorani, "restorani")

# 3) BUFFER 500 m oko svake plaze
buf = run("native:buffer", {"INPUT": plaze_path, "DISTANCE": 500, "SEGMENTS": 16,
          "END_CAP_STYLE": 0, "JOIN_STYLE": 0, "MITER_LIMIT": 2, "DISSOLVE": False, "OUTPUT": "memory:"})
# zona = svi bufferi spojeni (dissolve), pa odsjecena na kopno opstine? Ne - more ostaje, nema tamo tacaka.
zona = run("native:dissolve", {"INPUT": buf, "FIELD": [], "OUTPUT": "memory:"})
# Odsijecanje (clip) na kopno opstine: more nas ne zanima za gustinu po km2
opst_path = "%s|layername=opstina_budva" % GPKG
buf = run("native:clip", {"INPUT": buf, "OVERLAY": opst_path, "OUTPUT": "memory:"})
zona = run("native:clip", {"INPUT": zona, "OVERLAY": opst_path, "OUTPUT": "memory:"})
zona = run("native:refactorfields", {"INPUT": zona, "FIELDS_MAPPING": [
    {"expression": "'Zona 500 m od plaža'", "length": 50, "name": "naziv", "precision": 0, "type": 10}], "OUTPUT": "memory:"})

# 4) Brojanje tacaka u poligonima (count points in polygon)
buf = run("native:countpointsinpolygon", {"POLYGONS": buf, "POINTS": hoteli_path, "FIELD": "br_hotela", "OUTPUT": "memory:"})
buf = run("native:countpointsinpolygon", {"POLYGONS": buf, "POINTS": restorani_path, "FIELD": "br_restorana", "OUTPUT": "memory:"})
zona = run("native:countpointsinpolygon", {"POLYGONS": zona, "POINTS": hoteli_path, "FIELD": "br_hotela", "OUTPUT": "memory:"})
zona = run("native:countpointsinpolygon", {"POLYGONS": zona, "POINTS": restorani_path, "FIELD": "br_restorana", "OUTPUT": "memory:"})

# 5) FIELD CALCULATOR: povrsina, ukupno, gustina
for name, lyr in (("plaze_buffer_500m", buf), ("zona_500m", zona)):
    lyr = run("native:fieldcalculator", {"INPUT": lyr, "FIELD_NAME": "povrsina_km2", "FIELD_TYPE": 0,
              "FIELD_LENGTH": 10, "FIELD_PRECISION": 3, "FORMULA": "round($area / 1000000, 3)", "OUTPUT": "memory:"})
    lyr = run("native:fieldcalculator", {"INPUT": lyr, "FIELD_NAME": "ukupno", "FIELD_TYPE": 1,
              "FIELD_LENGTH": 10, "FIELD_PRECISION": 0, "FORMULA": "\"br_hotela\" + \"br_restorana\"", "OUTPUT": "memory:"})
    lyr = run("native:fieldcalculator", {"INPUT": lyr, "FIELD_NAME": "gustina_km2", "FIELD_TYPE": 0,
              "FIELD_LENGTH": 10, "FIELD_PRECISION": 1, "FORMULA": "round(\"ukupno\" / \"povrsina_km2\", 1)", "OUTPUT": "memory:"})
    save(lyr, name)
zona_path = "%s|layername=zona_500m" % GPKG

# 6) SELEKCIJA PO LOKACIJI: koji hoteli/restorani su unutar zone -> polje u_zoni (1/0)
for name, path in (("hoteli", hoteli_path), ("restorani", restorani_path)):
    lyr = QgsVectorLayer(path, name, "ogr")
    processing.run("native:selectbylocation", {"INPUT": lyr, "PREDICATE": [6], "INTERSECT": zona_path, "METHOD": 0})
    # 6 = 'are within'
    sel = {f.id() for f in lyr.selectedFeatures()}
    idx = lyr.fields().indexOf("u_zoni")
    lyr.startEditing()
    from qgis.core import QgsField
    from qgis.PyQt.QtCore import QMetaType
    if idx < 0:
        lyr.addAttribute(QgsField("u_zoni", QMetaType.Type.Int))
        lyr.updateFields()
        idx = lyr.fields().indexOf("u_zoni")
    for f in lyr.getFeatures():
        lyr.changeAttributeValue(f.id(), idx, 1 if f.id() in sel else 0)
    lyr.commitChanges()
    print(name, "ukupno:", lyr.featureCount(), "u zoni:", len(sel))

z = QgsVectorLayer(zona_path, "z", "ogr")
for f in z.getFeatures():
    print("ZONA", {k: f[k] for k in ("br_hotela", "br_restorana", "ukupno", "povrsina_km2", "gustina_km2")})
b = QgsVectorLayer("%s|layername=plaze_buffer_500m" % GPKG, "b", "ogr")
rows = sorted(b.getFeatures(), key=lambda f: -f["ukupno"])
for f in rows[:12]:
    print("BUF", f["naziv"], f["br_hotela"], f["br_restorana"], f["gustina_km2"])
print("plaze:", b.featureCount())
o = QgsVectorLayer("%s|layername=opstina_budva" % GPKG, "o", "ogr")
print("opstina km2", [round(f.geometry().area()/1e6,1) for f in o.getFeatures()])
app.exitQgis()

