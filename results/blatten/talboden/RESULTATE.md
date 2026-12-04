# Methodenvergleich Blatten 2025

Referenz: `referenz/blatten_referenz.geojson` (erstellt: 2026-12-04 21:29:22+00:00). Gebiet: **Talboden-AOI** (1.82 km² bewertet) auf einem 1-m-Raster.

- Referenzfläche (Ablagerung) im Gebiet: **137.7 ha**
- Referenzfläche ausserhalb (nicht bewertet): 79.4 ha

| Methode | IoU | Precision | Recall | F1 | erkannt (ha) | Referenz (ha) |
|---|---|---|---|---|---|---|
| DSM-Differenz ≥ +2 m | 0.47 | 0.93 | 0.49 | 0.64 | 71.9 | 137.7 |
| Orthofoto-Farbänderung (Otsu) | 0.53 | 0.87 | 0.57 | 0.69 | 90.4 | 137.7 |
| ML (Gradient Boosting, räumliche CV) | 0.95 | 0.98 | 0.97 | 0.98 | 136.2 | 137.7 |

**Lesehilfe:** Precision = welcher Anteil der erkannten Fläche wirklich Ablagerung ist. Recall = welcher Anteil der Ablagerung gefunden wurde. IoU = Überlappung geteilt durch Vereinigung.

**ML:** Jedes Pixel wird von einem Modell vorhergesagt, das seinen 250-m-Block nie gesehen hat (räumliche Kreuzvalidierung, 5 Folds). Merkmale: Farbe beider Daten, Farbänderung, Textur, Neigung, Höhendifferenz; bewusst keine absolute Höhe oder Lage. Benachbarte Blöcke sind sich ähnlich, deshalb ist der Wert eher etwas optimistisch.

## Empfindlichkeit der DSM-Schwelle

Nur zur Einordnung. Die Schwelle von 2 m ist vorab aus dem Rauschen festgelegt und wird **nicht** an der Referenz optimiert, sonst wäre der Vergleich geschönt.

| Schwelle (m) | IoU | Precision | Recall |
|---|---|---|---|
| 0.5 | 0.54 | 0.86 | 0.59 |
| 1 | 0.52 | 0.90 | 0.55 |
| 1.5 | 0.49 | 0.92 | 0.51 |
| 2 | 0.47 | 0.93 | 0.49 |
| 3 | 0.43 | 0.94 | 0.44 |
| 4 | 0.40 | 0.95 | 0.41 |
| 5 | 0.37 | 0.96 | 0.37 |
| 6 | 0.33 | 0.96 | 0.34 |
| 8 | 0.27 | 0.96 | 0.28 |
| 10 | 0.21 | 0.96 | 0.21 |

![Vergleich](vergleich.png)

## Änderungen an den Methoden

- 2026-12-04, nach dem ersten Lauf: Die Farbmethode normiert jedes Bild jetzt an den Flächen *ausserhalb* des Talbodens (überwiegend unveränderte Hänge). Vorher wurde im Talboden normiert; weil dieser nach dem Ereignis fast ganz aus Schutt besteht, wurde der Schutt selbst zur „Normalfarbe“ (IoU 0.06). Diese Änderung erfolgte nach Kenntnis der Referenz.

Daten: © swisstopo (Rapid Mapping Blatten 2025), OGD-Bedingungen.
