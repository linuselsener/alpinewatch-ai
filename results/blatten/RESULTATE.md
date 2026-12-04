# Methodenvergleich Blatten 2025

Referenz: `referenz/blatten_referenz.geojson` (erstellt: 2026-12-04 21:29:22+00:00). Ausgewertet im Talboden-AOI (1.83 km²) auf einem 1-m-Raster.

- Referenzfläche (Ablagerung) im AOI: **137.7 ha**
- Referenzfläche ausserhalb des AOI (nicht bewertet): 157.4 ha

| Methode | IoU | Precision | Recall | F1 | erkannt (ha) | Referenz (ha) |
|---|---|---|---|---|---|---|
| DSM-Differenz ≥ +2 m | 0.47 | 0.93 | 0.49 | 0.64 | 71.9 | 137.7 |
| Orthofoto-Farbänderung (Otsu) | 0.06 | 0.24 | 0.07 | 0.10 | 37.9 | 137.7 |

**Lesehilfe:** Precision = welcher Anteil der erkannten Fläche wirklich Ablagerung ist. Recall = welcher Anteil der Ablagerung gefunden wurde. IoU = Überlappung geteilt durch Vereinigung.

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

Daten: © swisstopo (Rapid Mapping Blatten 2025), OGD-Bedingungen.
