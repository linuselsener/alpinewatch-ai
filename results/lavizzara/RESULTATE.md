# Test an einem ungesehenen Ereignis: Val Lavizzara 2024

Erkennt ein Modell, das an Blatten 2025 und Fontana 2024 gelernt hat, die Ablagerungen eines Ereignisses, das es nie gesehen hat? Alle ungesehenen Ereignisse im Vergleich: [neue_ereignisse/RESULTATE.md](../neue_ereignisse/RESULTATE.md).

- **Ereignis:** Murgänge und Hochwasser, 30.06.2024. Vorher / nachher: SWISSIMAGE 2021 / SWISSIMAGE 2024.
- **Bewertet:** Untersuchungsgebiet, 6.78 km², Referenz `referenz/lavizzara_referenz.geojson` (35.0 ha Ablagerung, 12.6 ha „unsicher“ ausgelassen), 2-m-Raster.
- **Lernen:** nur Blatten und Fontana, je 150 000 Pixel; Merkmale, Modell, Schwelle 0.5 und Bereinigung wie in `drittes_ereignis.py`, vor dem ersten Lauf festgelegt. Nichts von diesem Ereignis wird zum Lernen oder Einstellen verwendet.

| Methode | IoU | Precision | Recall | F1 | erkannt (ha) | Referenz (ha) |
|---|---|---|---|---|---|---|
| ML aus Blatten + Fontana | 0.48 | 0.65 | 0.64 | 0.65 | 34.6 | 35.0 |
| ML nur aus Blatten | 0.00 | 0.02 | 0.01 | 0.01 | 8.9 | 35.0 |
| ML nur aus Fontana | 0.48 | 0.73 | 0.58 | 0.65 | 27.8 | 35.0 |
| Farbänderung (Otsu), ohne Training | 0.21 | 0.23 | 0.71 | 0.35 | 107.4 | 35.0 |

![Vergleich](vergleich.png)

## Was der Test zeigt

- Der beste der neuen Tests. Lavizzara lag im selben Unwetter wie Fontana (30.06.2024), die Ablagerung ist wie dort heller, frischer Murgangschutt (Median L_nachher 1.47, in Fontana 2.13). Das Modell nur aus Fontana ist gleich gut (IoU 0.48).
- Das Modell nur aus Blatten findet fast nichts (IoU 0.00). Die Ablagerung in Blatten war viel weniger hell (Median L_nachher 0.47).
- Verpasst wird vor allem Schutt, der sich weniger vom Boden vorher abhebt (Median der Farbänderung 1.07, bei den Treffern 2.01).
- Fehlalarm 12 ha in kleinen Flecken, der grösste 0.5 ha. Die Farbmethode ohne Training meldet 83 ha Fehlalarm.

## Wo Treffer und Fehlalarme liegen

„Vorher grün“: normierter a*-Wert im Bild vorher unter −0.5 (Wiese, Wald, Gebüsch). „Vorher hell, nicht grün“: nicht grün und normierter L*-Wert vorher über 0.5 (meist Schutt, Fels, Kies; auch Strassen und Dächer).

| Methode | Referenz vorher grün | Recall dort | Recall sonst | Treffer vorher hell, nicht grün | Fehlalarm (ha) | davon vorher grün | davon vorher hell, nicht grün | davon flach (< 10°) |
|---|---|---|---|---|---|---|---|---|
| ML aus Blatten + Fontana | 31% | 0.70 | 0.62 | 11% | 12.1 | 57% | 26% | 41% |
| ML nur aus Blatten | 31% | 0.01 | 0.00 | 0% | 8.7 | 71% | 0% | 46% |
| ML nur aus Fontana | 31% | 0.58 | 0.59 | 13% | 7.4 | 19% | 65% | 39% |
| Farbänderung (Otsu), ohne Training | 31% | 0.85 | 0.64 | 6% | 82.7 | 54% | 3% | 23% |

Median der Farbänderung beim Modell aus Blatten + Fontana: Treffer 2.01, verpasst 1.07, Fehlalarm 1.63; ganze Fläche ohne Ablagerung 0.48.

## Merkmale

Median, Ablagerung / Rest (normierte Werte, Neigung in Grad):

| Merkmal | Blatten | Fontana | Val Lavizzara 2024 |
|---|---|---|---|
| L_vorher | -0.62 / 0.03 | 0.13 / 0.47 | 0.12 / 0.06 |
| a_vorher | -2.36 / -0.02 | 0.35 / -0.30 | -0.19 / -0.43 |
| L_nachher | 0.47 / -0.05 | 2.13 / 0.08 | 1.47 / -0.04 |
| dL | 1.00 / -0.01 | 1.79 / -0.37 | 1.24 / -0.06 |
| farbaenderung | 2.80 / 1.33 | 2.29 / 1.39 | 1.79 / 0.48 |
| textur_nachher | 0.03 / 0.05 | 0.10 / 0.11 | 0.15 / 0.09 |
| neigung_vorher | 27.70 / 37.44 | 37.52 / 47.42 | 42.46 / 48.30 |

Daten: © swisstopo (SWISSIMAGE, swissSURFACE3D), OGD-Bedingungen.
