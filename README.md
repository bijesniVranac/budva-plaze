# Šta je blizu plaže u Budvi

GIS analiza u QGIS-u: oko svake plaže u opštini Budva nacrtana je zona od 500 m, pa su prebrojani hoteli i restorani unutar nje. Projekat služi za učenje tri osnovne GIS analize: **buffer**, **selekcija po lokaciji** i **field calculator**.

## Rezultati

| Pokazatelj | Vrijednost |
|---|---|
| Plaže (OSM `natural=beach`) | 38 |
| Hoteli u zoni od 500 m | **120 od 171 (70%)** |
| Restorani u zoni od 500 m | **171 od 208 (82%)** |
| Površina zone (samo kopno) | 13,2 km² (11% opštine) |
| Gustina u zoni | 22 objekta po km² |

Najviše objekata ima oko Slovenske plaže (47 hotela, 51 restoran), Bečićke plaže (37 / 34) i plaže Greco (26 / 37). Pojasevi susjednih plaža se preklapaju, pa se isti objekat može brojati kod više plaža; ukupne brojke iznad su iz spojene zone, bez duplikata.

## Interaktivna mapa

Mapa je **javno dostupna** preko GitHub Pages na adresi:

**https://bijesnivranac.github.io/budva-plaze/**

(adresa vodi direktno na mapu, koja je na https://bijesnivranac.github.io/budva-plaze/web/). Lokalno je možeš otvoriti i kao fajl `web/index.html`.

## Koraci analize

1. **Podaci.** Plaže, hoteli (`tourism=hotel`), restorani (`amenity=restaurant`) i granica opštine preuzeti su iz OpenStreetMap-a preko Overpass API-ja (5. 12. 2026). Hoteli i restorani ucrtani kao zgrade svedeni su na tačku (*point on surface*).
2. **Reprojekcija.** Svi slojevi su prebačeni iz WGS84 (stepeni) u **EPSG:32634 – UTM zona 34N** (metri), da bi udaljenost od 500 bila zaista 500 m.
3. **Buffer.** `Vector › Geoprocessing › Buffer` sa udaljenošću 500 m oko svake plaže. Zatim `Dissolve` spaja sve pojaseve u jednu zonu, a `Clip` sa granicom opštine odsijeca more.
4. **Selekcija po lokaciji.** `Vector › Research Tools › Select by Location`, uslov *are within* zona: izabrani hoteli i restorani dobijaju `u_zoni = 1`, ostali `0`. Za brojanje po plaži korišćen je `Count Points in Polygon`.
5. **Field calculator.** Nove kolone u slojevima zona:
   - `povrsina_km2 = round($area / 1000000, 3)`
   - `ukupno = "br_hotela" + "br_restorana"`
   - `gustina_km2 = round("ukupno" / "povrsina_km2", 1)`
6. **Web mapa.** Slojevi izvezeni u GeoJSON (WGS84) i prikazani u Leaflet-u, sa vektorskom OSM podlogom (ulice, zgrade, zelenilo, mjesta).

## Sadržaj repozitorijuma

```
budva_plaze.qgz              QGIS projekat (otvori u QGIS-u 3.44+)
podaci/budva.gpkg            GeoPackage sa svim slojevima i rezultatima (EPSG:32634)
podaci/osm_raw/              sirovi OSM podaci (Overpass)
skripte/analiza_budva.py     cijela analiza (PyQGIS / processing)
skripte/projekat_budva.py    pravi .qgz projekat sa stilovima
skripte/izvoz_geojson.py     izvoz slojeva za web
skripte/podloga.py           vektorska OSM podloga za web mapu
web/index.html               interaktivna mapa (sve ugrađeno, radi bez interneta osim fontova i Leaflet-a)
web/sablon.html              šablon mape (podaci se ubacuju na mjesto __DATA__ i __PODLOGA__)
web/data/                    GeoJSON slojevi
```

Slojevi u `budva.gpkg`: `opstina_budva`, `plaze`, `hoteli`, `restorani` (polje `u_zoni`), `plaze_buffer_500m` (brojevi i gustina po plaži), `zona_500m` (spojena zona).

## Pokretanje skripti

Skripte se pokreću QGIS-ovim Python-om, npr.:

```
"C:\Program Files\QGIS 3.44.15\bin\python-qgis-ltr.bat" skripte\analiza_budva.py
```

Putanja do foldera projekta je zapisana na vrhu svake skripte (`DIR`).

## Napomene

- OSM nije potpun popis objekata, pa su brojke donja granica.
- Gustina je računata samo na kopnenom dijelu zone.

## Izvor podataka

© OpenStreetMap saradnici, licenca [ODbL](https://www.openstreetmap.org/copyright).
