# Methodenvergleich Blatten 2025

Referenz: `referenz/blatten_referenz.geojson` (erstellt: 2026-12-04 21:29:22+00:00). Gebiet: **ganzes Bildgebiet 5 × 5 km** (12.29 km² bewertet) auf einem 2-m-Raster.

Im Norden fehlt das DSM vom 19.05.; dort wird gegen swissSURFACE3D 2021 verglichen (8% der Referenzfläche). Veränderungen zwischen 2021 und Mai 2025 mischen sich dort ein.

- Referenzfläche (Ablagerung) im Gebiet: **295.1 ha**

| Methode | IoU | Precision | Recall | F1 | erkannt (ha) | Referenz (ha) |
|---|---|---|---|---|---|---|
| DSM-Differenz ≥ +2 m | 0.22 | 0.37 | 0.34 | 0.35 | 258.6 | 286.7 |
| Orthofoto-Farbänderung (Otsu) | 0.30 | 0.40 | 0.53 | 0.46 | 377.9 | 286.7 |

**Lesehilfe:** Precision = welcher Anteil der erkannten Fläche wirklich Ablagerung ist. Recall = welcher Anteil der Ablagerung gefunden wurde. IoU = Überlappung geteilt durch Vereinigung.

## Empfindlichkeit der DSM-Schwelle

Nur zur Einordnung. Die Schwelle von 2 m ist vorab aus dem Rauschen festgelegt und wird **nicht** an der Referenz optimiert, sonst wäre der Vergleich geschönt.

| Schwelle (m) | IoU | Precision | Recall |
|---|---|---|---|
| 0.5 | 0.21 | 0.30 | 0.43 |
| 1 | 0.22 | 0.33 | 0.39 |
| 1.5 | 0.22 | 0.35 | 0.36 |
| 2 | 0.22 | 0.37 | 0.34 |
| 3 | 0.21 | 0.41 | 0.30 |
| 4 | 0.20 | 0.43 | 0.27 |
| 5 | 0.19 | 0.45 | 0.25 |
| 6 | 0.18 | 0.45 | 0.22 |
| 8 | 0.15 | 0.45 | 0.18 |
| 10 | 0.12 | 0.44 | 0.14 |

![Vergleich](vergleich.png)

## Änderungen an den Methoden

- 2026-12-04, nach dem ersten Lauf: Die Farbmethode normiert jedes Bild jetzt an den Flächen *ausserhalb* des Talbodens (überwiegend unveränderte Hänge). Vorher wurde im Talboden normiert; weil dieser nach dem Ereignis fast ganz aus Schutt besteht, wurde der Schutt selbst zur „Normalfarbe“ (IoU 0.06). Diese Änderung erfolgte nach Kenntnis der Referenz.

Daten: © swisstopo (Rapid Mapping Blatten 2025), OGD-Bedingungen.
