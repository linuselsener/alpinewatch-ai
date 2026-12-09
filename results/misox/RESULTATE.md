# Test an einem dritten, ungesehenen Ereignis: Misox 2024

Erkennt ein Modell, das an Blatten 2025 und Fontana 2024 gelernt hat, die Ablagerungen eines Ereignisses, das es nie gesehen hat?

- **Test:** Unwetter Sorte / Lostallo (Misox GR), 21.06.2024. Vorher SWISSIMAGE 2022, nachher Rapid-Mapping-Orthofoto vom 22.06.2024. Untersuchungsgebiet Talboden, 3.65 km² bewertet, Referenz `referenz/misox_referenz.geojson` (24.4 ha Ablagerung, 8.3 ha „unsicher“ ausgelassen), 2-m-Raster.
- **Lernen:** Blatten (ganzes Bildgebiet) und Fontana (Untersuchungsgebiet), je 150 000 Pixel. Nichts von Misox wird zum Lernen oder Einstellen verwendet.
- **Vorab festgelegt:** Merkmale nur aus den Bildern (wie im Übertragungstest), Modell, Schwelle 0.5, Bereinigung. Alles gleich wie in `zwei_ereignisse.py`.

| Methode | IoU | Precision | Recall | F1 | erkannt (ha) | Referenz (ha) |
|---|---|---|---|---|---|---|
| ML aus Blatten + Fontana | 0.20 | 0.26 | 0.45 | 0.33 | 42.6 | 24.4 |
| ML nur aus Blatten | 0.10 | 0.14 | 0.28 | 0.18 | 50.0 | 24.4 |
| ML nur aus Fontana | 0.04 | 0.27 | 0.05 | 0.08 | 4.2 | 24.4 |
| Farbänderung (Otsu), ohne Training | 0.21 | 0.25 | 0.56 | 0.34 | 54.3 | 24.4 |

![Vergleich](vergleich.png)

## Was der Test zeigt

- Das Modell aus zwei Ereignissen ist am ungesehenen Ereignis doppelt so gut wie das Modell nur aus Blatten (IoU 0.20 statt 0.10). Das zweite Ereignis hilft also.
- Es ist aber nicht besser als die einfache Farbmethode ohne Training (IoU 0.21). Beide finden etwa die Hälfte der Ablagerung und melden mehr Fehlalarm als richtige Fläche.
- Die Werte in den beiden Kreuzvalidierungen (Blatten 0.83, Fontana 0.70) sagen also wenig darüber, wie gut das Modell bei einem neuen Ereignis ist.

## Warum

Median der Merkmale, Ablagerung / Rest (normierte Werte, Neigung in Grad):

| Merkmal | Blatten | Fontana | Misox |
|---|---|---|---|
| L_nachher | 0.47 / -0.05 | 2.13 / 0.08 | 0.65 / 0.05 |
| dL | 1.00 / -0.01 | 1.79 / -0.37 | 0.21 / -0.07 |
| farbaenderung | 2.80 / 1.33 | 2.29 / 1.39 | 1.65 / 0.62 |
| a_vorher | -2.36 / -0.02 | 0.35 / -0.30 | -0.68 / 0.03 |
| neigung_vorher | 27.70 / 37.44 | 37.52 / 47.42 | 2.96 / 22.41 |

- **Schwächere Farbänderung:** In Misox ist viel Ablagerung feiner Schlamm und Sand. Er ist kaum heller als der Boden vorher (dL 0.21 statt 1.0 bis 1.8), und die Farbänderung ist schwächer als bei Blatten und Fontana.
- **Fehlalarme auf Wiesen und Feldern:** Von 32 ha Fehlalarm des Modells aus zwei Ereignissen waren 89% vorher grün und 95% flach (unter 10°). Zwischen 2022 und Juni 2024 wurden viele Felder gemäht, umgepflügt oder anders bebaut. Das wertet das Modell als Ablagerung, weil es in Blatten gelernt hat: „vorher Wiese, jetzt anders = Ablagerung“.
- **Flacher Talboden:** Die Ablagerungen in Misox liegen fast flach (Median 3°). In Blatten und Fontana lagen sie auf 28° bzw. 38° (gemessen am Oberflächenmodell vorher, mit Bäumen). Diese Kombination hat das Modell nie gesehen.
- **Verpasst:** vor allem der graue Murgangschutt bei Sorte und der Seitenbach beim Hallenplatz.

Daten: © swisstopo (SWISSIMAGE, swissSURFACE3D, Rapid Mapping), OGD-Bedingungen.
