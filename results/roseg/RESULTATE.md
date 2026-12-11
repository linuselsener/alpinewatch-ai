# Test an einem ungesehenen Ereignis: Val Roseg 2024

Erkennt ein Modell, das an Blatten 2025 und Fontana 2024 gelernt hat, die Ablagerungen eines Ereignisses, das es nie gesehen hat? Alle ungesehenen Ereignisse im Vergleich: [neue_ereignisse/RESULTATE.md](../neue_ereignisse/RESULTATE.md).

- **Ereignis:** Fels-Eis-Lawine vom Piz Scerscen, 14.04.2024. Vorher / nachher: SWISSIMAGE 2022 / SWISSIMAGE 2025.
- **Bewertet:** Untersuchungsgebiet, 7.87 km², Referenz `referenz/roseg_referenz.geojson` (139.2 ha Ablagerung, 29.8 ha „unsicher“ ausgelassen), 2-m-Raster.
- **Lernen:** nur Blatten und Fontana, je 150 000 Pixel; Merkmale, Modell, Schwelle 0.5 und Bereinigung wie in `drittes_ereignis.py`, vor dem ersten Lauf festgelegt. Nichts von diesem Ereignis wird zum Lernen oder Einstellen verwendet.

| Methode | IoU | Precision | Recall | F1 | erkannt (ha) | Referenz (ha) |
|---|---|---|---|---|---|---|
| ML aus Blatten + Fontana | 0.13 | 0.20 | 0.30 | 0.24 | 211.0 | 139.2 |
| ML nur aus Blatten | 0.15 | 0.25 | 0.29 | 0.27 | 165.8 | 139.2 |
| ML nur aus Fontana | 0.00 | 0.03 | 0.00 | 0.01 | 15.2 | 139.2 |
| Farbänderung (Otsu), ohne Training | 0.07 | 0.11 | 0.17 | 0.13 | 216.6 | 139.2 |

![Vergleich](vergleich.png)

## Was der Test zeigt

- Das Modell findet den Teil der Ablagerung, der im Talboden auf Wiesen liegt (Recall 0.91 dort, wo es vorher grün war). Den Sturzschutt auf der Gletscherzunge und im Tschierva-Vorfeld verpasst es fast ganz (Recall 0.01).
- Dort liegt grauer Sturzschutt auf grauem Moränen- und Gletscherschutt. Die Farbe hat sich auf der verpassten Ablagerung weniger verändert (Median 0.77) als auf der Fläche ohne Ablagerung (1.68). Mit Farbmerkmalen allein ist dieser Teil kaum zu finden.
- Fehlalarm 170 ha, davon 96 % vorher grün. Alpweiden und Zwergsträucher sind im Bild 2022 grün und im Bild 2025 braun; das Bild 2025 wurde offenbar später im Jahr aufgenommen (auch die Schatten sind länger). Dazu kommen verschobene Rinnen und Kiesbänke im Flussbett. Die Farbmethode ohne Training hat dasselbe Problem (193 ha Fehlalarm).
- Das Modell nur aus Blatten ist hier etwas besser (IoU 0.15), das Modell nur aus Fontana findet fast nichts (0.00).

## Wo Treffer und Fehlalarme liegen

„Vorher grün“: normierter a*-Wert im Bild vorher unter −0.5 (Wiese, Wald, Gebüsch). „Vorher hell, nicht grün“: nicht grün und normierter L*-Wert vorher über 0.5 (meist Schutt, Fels, Kies; auch Strassen und Dächer).

| Methode | Referenz vorher grün | Recall dort | Recall sonst | Treffer vorher hell, nicht grün | Fehlalarm (ha) | davon vorher grün | davon vorher hell, nicht grün | davon flach (< 10°) |
|---|---|---|---|---|---|---|---|---|
| ML aus Blatten + Fontana | 32% | 0.91 | 0.01 | 0% | 169.5 | 96% | 3% | 30% |
| ML nur aus Blatten | 32% | 0.88 | 0.02 | 0% | 125.2 | 98% | 0% | 31% |
| ML nur aus Fontana | 32% | 0.00 | 0.00 | 1% | 14.6 | 18% | 73% | 63% |
| Farbänderung (Otsu), ohne Training | 32% | 0.52 | 0.00 | 0% | 193.3 | 97% | 1% | 15% |

Median der Farbänderung beim Modell aus Blatten + Fontana: Treffer 2.76, verpasst 0.77, Fehlalarm 3.00; ganze Fläche ohne Ablagerung 1.68.

## Merkmale

Median, Ablagerung / Rest (normierte Werte, Neigung in Grad):

| Merkmal | Blatten | Fontana | Val Roseg 2024 |
|---|---|---|---|
| L_vorher | -0.62 / 0.03 | 0.13 / 0.47 | -0.10 / -1.11 |
| a_vorher | -2.36 / -0.02 | 0.35 / -0.30 | 0.26 / -2.66 |
| L_nachher | 0.47 / -0.05 | 2.13 / 0.08 | 0.31 / -0.42 |
| dL | 1.00 / -0.01 | 1.79 / -0.37 | 0.38 / 0.56 |
| farbaenderung | 2.80 / 1.33 | 2.29 / 1.39 | 0.96 / 1.68 |
| textur_nachher | 0.03 / 0.05 | 0.10 / 0.11 | 0.05 / 0.11 |
| neigung_vorher | 27.70 / 37.44 | 37.52 / 47.42 | 16.35 / 30.82 |

Daten: © swisstopo (SWISSIMAGE, swissSURFACE3D), OGD-Bedingungen.
