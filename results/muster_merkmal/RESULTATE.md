# Mustervergleich vorher/nachher: trennt er alten Schutt von neuer Ablagerung?

Im letzten Test ([neue_ereignisse/RESULTATE.md](../neue_ereignisse/RESULTATE.md)) erkannte das Modell in Brienz hellen Schutt im Bild nachher, nicht die Veränderung: 84 % der Fehlalarme (27 ha) lagen auf altem Schutt der Rutschung. Von Auge trennt das Muster der Oberfläche alten von neuem Schutt. Hier bekommt das Modell dafür ein eigenes Merkmal.

**Kurz:** Das Merkmal tut in Brienz, wofür es gedacht war: die grossen Fehlalarme auf dem alten Schutt westlich der Ablagerung verschwinden (27 → 7 ha). Aber das Modell aus Blatten + Fontana verpasst nun den oberen Teil der Ablagerung, der auf altem Schutt liegt (Recall 0.90 → 0.36). Im Mittel über vier Ereignisse wird es dadurch nicht besser (IoU 0.30 → 0.28). Das Modell nur aus Fontana gewinnt dagegen deutlich (0.24 → 0.28, Brienz 0.44 → 0.55). Der Grund liegt in den Lern-Ereignissen, nicht im Merkmal (siehe unten).

## Die neuen Merkmale

Alle aus den Bildern, festgelegt vor dem ersten Lauf auf einem Testereignis (Skript in einem eigenen Commit vor dem Lauf, nur an Blatten und Fontana angesehen):

- `muster_aehnlich`: Wie ähnlich ist das Muster der Oberfläche vorher und nachher? Normierte Kreuzkorrelation der Helligkeit in einem Fenster von 9 × 9 m auf einem 1-m-Raster; das Bild nachher wird dabei bis ±4 m verschoben und die beste Übereinstimmung genommen (gleicht Lagefehler zwischen den Bildjahren und langsame Bewegung aus). 1 = gleiches Muster, um 0 = Muster weg. Unempfindlich gegen Helligkeitsunterschiede zwischen den Bildern.
- `textur_vorher_fein`, `textur_nachher_fein`: wie stark die Helligkeit im selben Fenster schwankt, geteilt durch den Median ausserhalb des Untersuchungsgebiets. Zeigt dem Modell, wo der Mustervergleich etwas aussagt (auf glatten Flächen ist die Korrelation Zufall).

Alles andere wie bisher: die 12 Bildmerkmale, Gradient Boosting, 150 000 Lernpixel je Ereignis, Schwelle 0.5, Bereinigung, 2-m-Raster. Die Modelle mit und ohne neue Merkmale lernen an genau denselben Pixeln, der einzige Unterschied sind die drei Merkmale. Die Modelle ohne neue Merkmale ergeben exakt die bisherigen Werte (Misox 0.197, Val Roseg 0.135, Lavizzara 0.479, Brienz 0.399).

## IoU vorher / nachher

| Modell | Misox | Val Roseg | Lavizzara | Brienz | **Mittel** |
|---|---|---|---|---|---|
| ML aus Blatten + Fontana, bisher | 0.20 | 0.13 | 0.48 | 0.40 | **0.30** |
| ML aus Blatten + Fontana, mit Mustervergleich | 0.21 | 0.13 | 0.51 | 0.27 | **0.28** |
| ML nur aus Fontana, bisher | 0.04 | 0.00 | 0.48 | 0.44 | **0.24** |
| ML nur aus Fontana, mit Mustervergleich | 0.07 | 0.01 | 0.49 | 0.55 | **0.28** |
| ML nur aus Blatten, bisher | 0.10 | 0.15 | 0.00 | 0.00 | **0.07** |
| ML nur aus Blatten, mit Mustervergleich | 0.10 | 0.14 | 0.01 | 0.02 | **0.07** |
| Farbänderung (Otsu), ohne Training | 0.21 | 0.07 | 0.21 | 0.22 | **0.18** |

Modell aus Blatten + Fontana im Detail (bisher → mit Mustervergleich):

| Ereignis | Precision | Recall | Fehlalarm (ha) |
|---|---|---|---|
| Misox 2024 | 0.26 → 0.29 | 0.45 → 0.41 | 31.6 → 24.0 |
| Val Roseg 2024 | 0.20 → 0.19 | 0.30 → 0.31 | 169.5 → 186.0 |
| Val Lavizzara 2024 | 0.65 → 0.75 | 0.64 → 0.62 | 12.1 → 7.3 |
| Brienz/Brinzauls 2023 | 0.42 → 0.54 | 0.90 → 0.36 | 27.3 → 6.6 |

## Was der Test zeigt

- **Fehlalarme gehen überall ausser im Val Roseg zurück** (Misox −24 %, Lavizzara −40 %, Brienz −76 %). In Brienz ist der alte Schutt westlich und südwestlich der Ablagerung fast ganz verschwunden: dort ist das Muster von 2022 noch da (Median `muster_aehnlich` 0.64 auf hellem, kahlem Boden ohne Ablagerung, 0.33 auf der Ablagerung).
- **In Brienz kostet das den oberen Teil der Ablagerung.** Dort lag der Schuttstrom auf altem, sehr glattem Schutt (Textur vorher im Median 0.22, sonstiger heller Boden 0.65). Das Modell erkennt nur noch den unteren Teil, wo Wald und Wiese verschüttet wurden.
- **Warum:** In den Lern-Ereignissen kommt neue Ablagerung auf altem Schutt kaum vor: in Blatten 1 % der Referenz (2 ha), in Fontana 15 % (2 ha), in Brienz 80 %. Dazu lernt das Modell an Blatten, dass glatte, helle Flächen vorher keine Ablagerung werden (in Blatten haben helle Flächen ohne Ablagerung eine Textur vorher von 0.16). Das Modell nur aus Fontana hat diese Lektion aus Blatten nicht und erreicht in Brienz 0.55, das beste Ergebnis bisher dort.
- **Val Roseg bleibt schwach** (0.13). Die Fehlalarme dort sind Alpweiden, die 2022 grün und 2025 braun sind; ihr Muster ändert sich mit Jahreszeit und Schatten auch, deshalb hilft der Mustervergleich nicht. Der graue Sturzschutt auf Gletscher und Vorfeld wird weiterhin verpasst (Recall auf vorher nicht grünen Flächen 0.02).
- **Lavizzara verbessert sich leicht** (0.48 → 0.51), vor allem durch weniger Fehlalarm neben dem Flussbett.

![Brienz: bisher und mit Mustervergleich](vergleich_brienz.png)

![Brienz: die neuen Merkmale](merkmale_brienz.png)

Weitere Karten: [Misox](vergleich_misox.png), [Val Roseg](vergleich_roseg.png), [Lavizzara](vergleich_lavizzara.png).

## Selbstkontrolle

- Die Einstellungen (1-m-Raster, Fenster 9 m, Verschiebung ±4 m) wurden vor dem Lauf festgelegt und nach dem Lauf nicht geändert. Das Skript ist vor dem ersten Lauf committet.
- Die Ergebnisse oben sind ein einziger Lauf. Ein Umbau nach diesem Ergebnis (zum Beispiel feineres Raster oder mehr Lernbeispiele mit Schutt auf Schutt) wäre an denselben vier Ereignissen nicht mehr unabhängig geprüft.
- Auf dem 1-m-Raster ist das Muster von Schutt nur grob zu sehen: alter wie neuer Schutt ist dort glatt, deshalb liegt `muster_aehnlich` auf dem ganzen Schuttfeld eher tief (0.3 bis 0.5) und trennt weniger scharf als von Auge im 10-cm-Bild.

Skripte: `pipeline/muster_merkmal.py` (Test), `pipeline/muster_karte.py` (Karte der Merkmale). Zahlen: [metrics.json](metrics.json).

Daten: © swisstopo (SWISSIMAGE, swissSURFACE3D, Rapid Mapping), OGD-Bedingungen.
