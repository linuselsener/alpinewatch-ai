# Test an einem ungesehenen Ereignis: Brienz/Brinzauls 2023

Erkennt ein Modell, das an Blatten 2025 und Fontana 2024 gelernt hat, die Ablagerungen eines Ereignisses, das es nie gesehen hat? Alle ungesehenen Ereignisse im Vergleich: [neue_ereignisse/RESULTATE.md](../neue_ereignisse/RESULTATE.md).

- **Ereignis:** Schuttstrom aus der «Insel», 15./16.06.2023. Vorher / nachher: SWISSIMAGE 2022 / SWISSIMAGE 2025.
- **Bewertet:** Untersuchungsgebiet, 1.89 km², Referenz `referenz/brienz_referenz.geojson` (21.6 ha Ablagerung, 7.0 ha „unsicher“ ausgelassen), 2-m-Raster.
- **Lernen:** nur Blatten und Fontana, je 150 000 Pixel; Merkmale, Modell, Schwelle 0.5 und Bereinigung wie in `drittes_ereignis.py`, vor dem ersten Lauf festgelegt. Nichts von diesem Ereignis wird zum Lernen oder Einstellen verwendet.

| Methode | IoU | Precision | Recall | F1 | erkannt (ha) | Referenz (ha) |
|---|---|---|---|---|---|---|
| ML aus Blatten + Fontana | 0.40 | 0.42 | 0.90 | 0.57 | 46.8 | 21.6 |
| ML nur aus Blatten | 0.00 | 0.00 | 0.00 | 0.00 | 5.1 | 21.6 |
| ML nur aus Fontana | 0.44 | 0.45 | 0.97 | 0.61 | 47.0 | 21.6 |
| Farbänderung (Otsu), ohne Training | 0.22 | 0.66 | 0.25 | 0.36 | 8.1 | 21.6 |

![Vergleich](vergleich.png)

## Was der Test zeigt

- Das Modell findet 90 % der Ablagerung, meldet aber mehr Fehlalarm (27 ha) als richtig erkannte Fläche (19.5 ha), vor allem auf altem Schutt der Rutschung westlich der Ablagerung. 84 % dieser Fehlalarme waren schon 2022 hell und nicht grün, und ihre Farbe hat sich kaum verändert (Median 0.55, Fläche ohne Ablagerung 0.47).
- Auch die Treffer lagen zu 86 % auf Flächen, die schon vorher hell und nicht grün waren (Farbänderung im Median 0.70). Verpasst werden dagegen Stellen mit starker Farbänderung (Median 4.27), vor allem wo Wald und Wiese verschüttet wurden (Recall 0.55 dort, wo es vorher grün war). Das Modell erkennt hier hellen Schutt im Bild nachher, nicht die Veränderung: neuer und alter Schutt haben fast dieselbe Farbe.
- Von Auge trennt sie das Muster der Oberfläche. Auf altem Schutt ist das Muster von 2022 noch da, teils um einige Meter verschoben, auf neuem Schutt nicht. Dieses Merkmal hat das Modell nicht.
- Die Farbmethode ohne Training findet den unteren Teil, wo Wald, Wiese und Strasse verschüttet wurden (Recall 1.00 dort, wo es vorher grün war, sonst 0.14). Das Modell nur aus Blatten findet nichts (IoU 0.00): die Ablagerung in Brienz ist viel heller (Median L_nachher 2.51) als in Blatten (0.47).

## Wo Treffer und Fehlalarme liegen

„Vorher grün“: normierter a*-Wert im Bild vorher unter −0.5 (Wiese, Wald, Gebüsch). „Vorher hell, nicht grün“: nicht grün und normierter L*-Wert vorher über 0.5 (meist Schutt, Fels, Kies; auch Strassen und Dächer).

| Methode | Referenz vorher grün | Recall dort | Recall sonst | Treffer vorher hell, nicht grün | Fehlalarm (ha) | davon vorher grün | davon vorher hell, nicht grün | davon flach (< 10°) |
|---|---|---|---|---|---|---|---|---|
| ML aus Blatten + Fontana | 13% | 0.55 | 0.96 | 86% | 27.3 | 5% | 84% | 3% |
| ML nur aus Blatten | 13% | 0.00 | 0.00 | 0% | 5.1 | 42% | 0% | 11% |
| ML nur aus Fontana | 13% | 0.87 | 0.98 | 81% | 26.0 | 0% | 97% | 1% |
| Farbänderung (Otsu), ohne Training | 13% | 1.00 | 0.14 | 18% | 2.8 | 20% | 55% | 25% |

Median der Farbänderung beim Modell aus Blatten + Fontana: Treffer 0.70, verpasst 4.27, Fehlalarm 0.55; ganze Fläche ohne Ablagerung 0.47.

## Merkmale

Median, Ablagerung / Rest (normierte Werte, Neigung in Grad):

| Merkmal | Blatten | Fontana | Brienz/Brinzauls 2023 |
|---|---|---|---|
| L_vorher | -0.62 / 0.03 | 0.13 / 0.47 | 2.37 / -0.25 |
| a_vorher | -2.36 / -0.02 | 0.35 / -0.30 | 1.77 / 0.28 |
| L_nachher | 0.47 / -0.05 | 2.13 / 0.08 | 2.51 / -0.22 |
| dL | 1.00 / -0.01 | 1.79 / -0.37 | 0.25 / 0.00 |
| farbaenderung | 2.80 / 1.33 | 2.29 / 1.39 | 0.73 / 0.47 |
| textur_nachher | 0.03 / 0.05 | 0.10 / 0.11 | 0.04 / 0.12 |
| neigung_vorher | 27.70 / 37.44 | 37.52 / 47.42 | 34.18 / 48.48 |

Daten: © swisstopo (SWISSIMAGE, swissSURFACE3D), OGD-Bedingungen.
