# AlpineWatch AI

Webkarte zu Landschaftsveränderungen nach alpinen Naturereignissen.
**Fall 1: Blatten (VS), Gletscherabbruch und Felssturz vom 28. Mai 2025.**
**Fall 2: Fontana (Val Bavona TI), Murgang vom 30. Juni 2024** (Viewer: `?fall=fontana`). Hier wird getestet, ob
das ML-Modell aus Blatten auch an einem Ereignis funktioniert, das es nie gesehen hat.
**Fall 3: Sorte / Lostallo (Misox GR), Unwetter vom 21. Juni 2024** (Viewer: `?fall=misox`). Test für das Modell
aus Blatten und Fontana an einem dritten, ungesehenen Ereignis.
**Fall 4 bis 6: weitere ungesehene Ereignisse** für den Modelltest: Val Roseg GR, Fels-Eis-Lawine vom 14.04.2024
(`?fall=roseg`), Val Lavizzara TI, Murgänge vom 30.06.2024 (`?fall=lavizzara`), und Brienz/Brinzauls GR, Schuttstrom
vom 15./16.06.2023 (`?fall=brienz`). Daten: `pipeline/build_weitere_faelle.py <fall>`.

Der Viewer vergleicht die swisstopo-Befliegungen vom 19.05.2025 (vorher) und 30.05.2025 (nachher):

- Orthofotos vorher / nachher, mit Swipe-Regler
- Höhendifferenz der Oberflächenmodelle (DSM) mit einstellbarer Rauschschwelle (Standard ±2 m)
- Abdeckung der Vorher-Modelle: Wo das DSM vom 19.05. fehlt (Nordhälfte), wird mit swissSURFACE3D 2021 verglichen
- Untersuchungsgebiet Talboden und 5 Beobachtungen
- **Referenz zeichnen:** Werkzeug, um den Umriss der Ablagerung von Hand einzuzeichnen und als GeoJSON
  herunterzuladen (Anleitung: [referenz/README.md](referenz/README.md))
- **Methodenvergleich:** Ergebnisse der drei Methoden als Ebene (richtig / Fehlalarm / verpasst) mit Kennzahlen

## Methodenvergleich

`pipeline/compare_methods.py` misst Erkennungsmethoden an der handgezeichneten Referenz
(Talboden-AOI, 1-m-Raster): IoU, Precision, Recall, F1 und Flächen.

| Methode | Idee | Parameter |
|---|---|---|
| `dsm_diff` | Oberfläche ist um mindestens 2 m höher geworden | 2 m = rund 2× Rauschen in stabilen Flächen, vorab festgelegt |
| `ortho_change` | Farbe hat sich stark verändert (Lab-Farbraum, je Datum an den Hängen ausserhalb des Talbodens normiert) | Schwelle automatisch (Otsu), ohne Referenz |

| `ml` | Gradient Boosting auf Farbe beider Daten, Farbänderung, Textur, Neigung, Höhendifferenz | trainiert an der Referenz, bewertet mit räumlicher Kreuzvalidierung (250-m-Blöcke, 5 Folds) |

Alle Masken werden gleich bereinigt (Öffnung r = 2 m, Flecken und Löcher unter 500 m² entfernt).

**Vorsicht beim ML-Ergebnis:** Die Referenz wurde auf demselben Orthofoto gezeichnet, aus dem das Modell
lernt. Es lernt also vor allem, die Zeichnung nachzumachen (grauer Schutt statt Wiese und Wald). Das ist
nützlich, beweist aber noch nicht, dass es Ablagerungen allgemein erkennt. Mit 1-km- statt 250-m-Blöcken
sinkt die IoU im ganzen Bildgebiet nur leicht (0.86 → 0.83). Der eigentliche Test ist die Übertragung
auf ein zweites Ereignis.

```bash
cd pipeline
python build_fontana_data.py                # Fall 2: Orthofotos 2021/2024 als Kartenkacheln
python compare_methods.py                    # Talboden, 1 m -> results/blatten/talboden/
python compare_methods.py --gebiet gesamt    # ganzes Bildgebiet, 2 m -> results/blatten/gesamt/
python export_viewer_results.py              # Ergebnisse als Kartenebenen nach web/public/data/
python -m pytest test_metrics.py                                             # Tests der Metriken
```

## Übertragungstest Fontana

`pipeline/transfer_fontana.py` trainiert das ML-Modell an Blatten und wendet es ohne Anpassung auf Fontana an.
Weil es für Fontana nach dem Ereignis kein Höhenmodell gibt, nutzt es nur Bildmerkmale (Farbe, Farbänderung,
Textur, Neigung vorher). Ergebnis ([results/fontana/RESULTATE.md](results/fontana/RESULTATE.md)):

| Methode | IoU Fontana |
|---|---|
| ML aus Blatten, übertragen | 0.00 |
| Farbänderung (ohne Training) | 0.32 |
| zum Vergleich: dasselbe Modell in Blatten (räumliche CV) | 0.85 |

Das Modell hat die Merkmale des einen Ereignisses gelernt (mittelgrauer Schutt auf grünen Wiesen), nicht
„Ablagerung“ allgemein. Der fast weisse Schutt in Fontana liegt ausserhalb von allem, was es in Blatten gesehen hat.

```bash
cd pipeline
python build_fontana_data.py    # einmal: Orthofotos und Oberflächenmodell in den Cache
python transfer_fontana.py      # -> results/fontana/
```

## Zwei Ereignisse

`pipeline/zwei_ereignisse.py` prüft, ob es hilft, an beiden Ereignissen zu lernen
([results/zwei_ereignisse/RESULTATE.md](results/zwei_ereignisse/RESULTATE.md)):

| Versuch | IoU |
|---|---|
| an Blatten gelernt, an Fontana getestet | 0.00 |
| an Fontana gelernt, an Blatten getestet | 0.04 |
| an beiden gelernt, Kreuzvalidierung: Blatten / Fontana | 0.83 / 0.70 |
| nur an Fontana gelernt, Kreuzvalidierung: Fontana | 0.68 |

Ein Ereignis allein reicht in keiner Richtung. Ein Modell, das beide Arten von Schutt gesehen hat, kommt mit beiden
zurecht. Blatten wird dabei kaum schlechter (0.85 allein, 0.83 gemeinsam). Ob es damit auch ein *drittes*, unbekanntes Ereignis erkennt, ist
offen: Dafür braucht es ein weiteres Ereignis als Test.

## Drittes Ereignis: Misox 2024

`pipeline/drittes_ereignis.py` lernt an Blatten und Fontana und wendet das Modell ohne weiteres Training auf Misox an
([results/misox/RESULTATE.md](results/misox/RESULTATE.md)):

| Methode | IoU Misox |
|---|---|
| ML aus Blatten + Fontana | 0.20 |
| ML nur aus Blatten | 0.10 |
| ML nur aus Fontana | 0.04 |
| Farbänderung (Otsu), ohne Training | 0.21 |

Das zweite Ereignis hilft (0.20 statt 0.10), aber das Modell ist am neuen Ereignis nicht besser als die einfache
Farbmethode. Die hohen Werte der Kreuzvalidierung (0.83 / 0.70) übertragen sich nicht. In Misox ist die Ablagerung
oft feiner Schlamm auf flachen Wiesen, und viele Felder haben sich zwischen 2022 und 2024 auch ohne Unwetter verändert.

## Drei weitere ungesehene Ereignisse

`pipeline/neue_ereignisse.py` wendet dasselbe Modell, wieder ohne weiteres Training, auf Val Roseg 2024
(Fels-Eis-Lawine), Val Lavizzara 2024 (Murgänge) und Brienz/Brinzauls 2023 (Schuttstrom) an
([results/neue_ereignisse/RESULTATE.md](results/neue_ereignisse/RESULTATE.md)):

| Ereignis | ML aus Blatten + Fontana | ML nur aus Blatten | ML nur aus Fontana | Farbänderung (Otsu) |
|---|---|---|---|---|
| Misox 2024 | 0.20 | 0.10 | 0.04 | 0.21 |
| Val Roseg 2024 | 0.13 | 0.15 | 0.00 | 0.07 |
| Val Lavizzara 2024 | 0.48 | 0.00 | 0.48 | 0.21 |
| Brienz/Brinzauls 2023 | 0.40 | 0.00 | 0.44 | 0.22 |
| Mittel | 0.30 | 0.06 | 0.24 | 0.18 |

Das Modell aus beiden Ereignissen ist an drei von vier ungesehenen Ereignissen besser als die Farbmethode und nie
weit hinter dem besseren der beiden Einzelmodelle. Gut ist es aber nur, wo das neue Ereignis einem gelernten gleicht:
Lavizzara lag im selben Unwetter wie Fontana. Grauen Sturzschutt auf grauem Gletscherschutt (Val Roseg) findet es
nicht, und Weiden, die im Bild nachher braun sind, oder alten Schutt hält es für Ablagerung.

```bash
cd pipeline
python build_weitere_faelle.py roseg   # einmal je Fall (auch lavizzara, brienz): Bilder in den Cache
python neue_ereignisse.py              # -> results/roseg/, results/lavizzara/, results/brienz/, results/neue_ereignisse/
```

## Aufbau

```
pipeline/   Python: liest die swisstopo-COGs direkt per HTTP, erzeugt die Kartendaten und vergleicht die Methoden
referenz/   handgezeichnete Referenz (blatten_referenz.geojson) und Kartieranleitung
results/    Ergebnisse des Methodenvergleichs
web/        React + TypeScript + MapLibre GL JS (Vite), rein statisch
web/public/data/   erzeugte Daten (PMTiles + GeoJSON), werden mit eingecheckt
```

Die Kacheln liegen als [PMTiles](https://docs.protomaps.com/pmtiles/) vor: je eine Datei pro Ebene,
die der Browser per HTTP-Range-Request ausliest. Dafür braucht es keinen Kachelserver, jeder statische
Hoster reicht (GitHub Pages, Cloudflare Pages, Netlify).

Die Höhendifferenz ist als Terrarium-RGB kodiert (0.25-m-Stufen) und wird im Browser mit dem
MapLibre-Layer `color-relief` eingefärbt. Deshalb lässt sich die Schwelle live verschieben.

## Lokal starten

```bash
cd web
npm install
npm run dev        # http://localhost:5173
```

## Daten neu erzeugen

```bash
cd pipeline
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python build_viewer_data.py --aoi ../path/to/aoi_talboden.gpkg
```

Das dauert je nach Leitung 10 bis 30 Minuten (es werden nur die benötigten Ausschnitte geladen).

## Veröffentlichen

Bei jedem Push auf `main` baut `.github/workflows/deploy.yml` die Seite und stellt sie auf GitHub Pages.
Einmalig nötig: im Repo unter *Settings → Pages → Source* „GitHub Actions“ wählen.

## Grenzen der Methode

- Ein DSM ist eine **Oberfläche** mit Gebäuden und Bäumen, kein Gelände. Weggerissener Wald erscheint als
  starke Abnahme, verschüttete Häuser heben die Ablagerung teilweise auf.
- Änderungen unter etwa **2 m** sind Rauschen (stabile Flächen: Median 0.1 m, NMAD 1.0 m).
- Das Orthofoto vom 19.05. ist ein Quick-Orthofoto (geringere Lagegenauigkeit an steilen Hängen).
- Auf Schnee und in schattigen Waldhängen liefert die Bildkorrelation unzuverlässige Höhen.

## Daten und Lizenz

Daten: © swisstopo (Rapid Mapping Blatten 2025, swissSURFACE3D), STAC-Sammlung
`ch.swisstopo.spezialbefliegungen`. Es gelten die [OGD-Bedingungen von swisstopo](https://www.swisstopo.admin.ch/ogd-conditions);
die Quellenangabe ist Pflicht und steht in der Karte.
