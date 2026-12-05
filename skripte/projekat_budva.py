"""Pravi QGIS projekat budva_plaze.qgz sa stilizovanim slojevima."""
import os
from qgis.core import (QgsApplication, QgsProject, QgsVectorLayer, QgsRasterLayer,
                       QgsCoordinateReferenceSystem, QgsFillSymbol, QgsMarkerSymbol,
                       QgsCategorizedSymbolRenderer, QgsRendererCategory, QgsGraduatedSymbolRenderer,
                       QgsPalLayerSettings, QgsTextFormat, QgsTextBufferSettings,
                       QgsVectorLayerSimpleLabeling, QgsClassificationJenks, QgsGradientColorRamp)
from qgis.PyQt.QtGui import QColor, QFont

QgsApplication.setPrefixPath(r"C:\Program Files\QGIS 3.44.15\apps\qgis-ltr", True)
app = QgsApplication([], False)
app.initQgis()

DIR = r"C:\Users\User\OneDrive\QGIS_projekti\budva"
GPKG = os.path.join(DIR, "podaci", "budva.gpkg")
prj = QgsProject.instance()
prj.setCrs(QgsCoordinateReferenceSystem("EPSG:32634"))
prj.setTitle("Šta je blizu plaže u Budvi")
from qgis.core import Qgis; prj.setFilePathStorage(Qgis.FilePathType.Relative)  # relativne putanje (Qgis.FilePathType.Relative)


def vl(table, name):
    l = QgsVectorLayer("%s|layername=%s" % (GPKG, table), name, "ogr")
    assert l.isValid(), table
    return l


osm = QgsRasterLayer("type=xyz&url=https://tile.openstreetmap.org/{z}/{x}/{y}.png&zmax=19&zmin=0",
                     "OpenStreetMap", "wms")
prj.addMapLayer(osm)

op = vl("opstina_budva", "Opština Budva")
op.renderer().setSymbol((QgsFillSymbol.createSimple(
    {"color": "0,0,0,0", "outline_color": "#6a3d9a", "outline_width": "0.6", "outline_style": "dash"})))
prj.addMapLayer(op)

zona = vl("zona_500m", "Zona 500 m od plaža (kopno)")
zona.renderer().setSymbol(QgsFillSymbol.createSimple(
    {"color": "255,140,0,60", "outline_color": "#e66b00", "outline_width": "0.5"}))
prj.addMapLayer(zona)

buf = vl("plaze_buffer_500m", "Buffer 500 m po plaži (gustina)")
rend = QgsGraduatedSymbolRenderer("gustina_km2")
rend.setClassificationMethod(QgsClassificationJenks())
rend.setSourceSymbol(QgsFillSymbol.createSimple({"outline_color": "#555555", "outline_width": "0.2"}))
rend.setSourceColorRamp(QgsGradientColorRamp(QColor("#fff5eb"), QColor("#a63603")))
rend.updateClasses(buf, 5)
buf.setRenderer(rend)
buf.setOpacity(0.6)
prj.addMapLayer(buf)

pl = vl("plaze", "Plaže")
pl.renderer().setSymbol(QgsFillSymbol.createSimple(
    {"color": "#f6d55c", "outline_color": "#c99a00", "outline_width": "0.3"}))
lab = QgsPalLayerSettings()
lab.fieldName = "naziv"
fmt = QgsTextFormat(); fmt.setFont(QFont("Segoe UI", 8)); fmt.setSize(8)
b = QgsTextBufferSettings(); b.setEnabled(True); b.setSize(1); b.setColor(QColor("white"))
fmt.setBuffer(b); lab.setFormat(fmt)
pl.setLabeling(QgsVectorLayerSimpleLabeling(lab)); pl.setLabelsEnabled(True)
prj.addMapLayer(pl)


def cat_points(table, name, col_in, shape):
    l = vl(table, name)
    cats = []
    for val, col, size, label in ((1, col_in, "3", "u zoni 500 m"), (0, "#9e9e9e", "2.2", "van zone")):
        s = QgsMarkerSymbol.createSimple({"name": shape, "color": col, "outline_color": "white",
                                          "outline_width": "0.3", "size": size})
        cats.append(QgsRendererCategory(val, s, label))
    l.setRenderer(QgsCategorizedSymbolRenderer("u_zoni", cats))
    prj.addMapLayer(l)
    return l


cat_points("restorani", "Restorani", "#d7301f", "circle")
cat_points("hoteli", "Hoteli", "#1f5fbf", "square")

# redoslijed: tacke gore, podloga dolje
root = prj.layerTreeRoot()
order = [l.id() for l in prj.mapLayers().values()]
names = ["Hoteli", "Restorani", "Plaže", "Buffer 500 m po plaži (gustina)", "Zona 500 m od plaža (kopno)", "Opština Budva", "OpenStreetMap"]
layers = [prj.mapLayersByName(n)[0] for n in names]
root.setHasCustomLayerOrder(True)
root.setCustomLayerOrder(layers)
for n in names:
    node = root.findLayer(prj.mapLayersByName(n)[0].id())
    clone = node.clone(); root.insertChildNode(names.index(n), clone); node.parent().removeChildNode(node)
root.findLayer(prj.mapLayersByName("Buffer 500 m po plaži (gustina)")[0].id()).setItemVisibilityChecked(False)

# pocetni pogled na zonu
from qgis.core import QgsReferencedRectangle
ext = zona.extent(); ext.grow(800)
prj.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(ext, prj.crs()))
out = os.path.join(DIR, "budva_plaze.qgz")
print("save", prj.write(out), out)
app.exitQgis()
