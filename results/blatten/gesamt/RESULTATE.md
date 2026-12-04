# Methodenvergleich Blatten 2025

Referenz: `referenz/blatten_referenz.geojson` (erstellt: 2026-12-04 21:29:22+00:00). Gebiet: **ganzes Bildgebiet 5 × 5 km** (12.29 km² bewertet) auf einem 2-m-Raster.

Im Norden fehlt das DSM vom 19.05.; dort wird gegen swissSURFACE3D 2021 verglichen (6% der Referenzfläche). Veränderungen zwischen 2021 und Mai 2025 mischen sich dort ein.

- Referenzfläche (Ablagerung) im Gebiet: **217.1 ha**

| Methode | IoU | Precision | Recall | F1 | erkannt (ha) | Referenz (ha) |
|---|---|---|---|---|---|---|
| DSM-Differenz ≥ +2 m | 0.22 | 0.33 | 0.39 | 0.35 | 258.6 | 217.1 |
| Orthofoto-Farbänderung (Otsu) | 0.34 | 0.40 | 0.69 | 0.50 | 377.9 | 217.1 |
| ML (Gradient Boosting, räumliche CV) | 0.86 | 0.97 | 0.88 | 0.93 | 197.2 | 217.1 |

**Lesehilfe:** Precision = welcher Anteil der erkannten Fläche wirklich Ablagerung ist. Recall = welcher Anteil der Ablagerung gefunden wurde. IoU = Überlappung geteilt durch Vereinigung.

**ML:** Jedes Pixel wird von einem Modell vorhergesagt, das seinen 250-m-Block nie gesehen hat (räumliche Kreuzvalidierung, 5 Folds). Merkmale: Farbe beider Daten, Farbänderung, Textur, Neigung, Höhendifferenz; bewusst keine absolute Höhe oder Lage. Benachbarte Blöcke sind sich ähnlich, deshalb ist der Wert eher etwas optimistisch.

## Empfindlichkeit der DSM-Schwelle

Nur zur Einordnung. Die Schwelle von 2 m ist vorab aus dem Rauschen festgelegt und wird **nicht** an der Referenz optimiert, sonst wäre der Vergleich geschönt.

| Schwelle (m) | IoU | Precision | Recall |
|---|---|---|---|
| 0.5 | 0.20 | 0.25 | 0.49 |
| 1 | 0.21 | 0.28 | 0.45 |
| 1.5 | 0.21 | 0.31 | 0.41 |
| 2 | 0.22 | 0.33 | 0.39 |
| 3 | 0.22 | 0.36 | 0.35 |
| 4 | 0.21 | 0.38 | 0.32 |
| 5 | 0.20 | 0.39 | 0.29 |
| 6 | 0.19 | 0.40 | 0.26 |
| 8 | 0.16 | 0.41 | 0.21 |
| 10 | 0.13 | 0.41 | 0.16 |

![Vergleich](vergleich.png)

## Änderungen an den Methoden

- 2026-12-04, nach dem ersten Lauf: Die Farbmethode normiert jedes Bild jetzt an den Flächen *ausserhalb* des Talbodens (überwiegend unveränderte Hänge). Vorher wurde im Talboden normiert; weil dieser nach dem Ereignis fast ganz aus Schutt besteht, wurde der Schutt selbst zur „Normalfarbe“ (IoU 0.06). Diese Änderung erfolgte nach Kenntnis der Referenz.

Daten: © swisstopo (Rapid Mapping Blatten 2025), OGD-Bedingungen.
