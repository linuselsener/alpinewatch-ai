# Übertragungstest Fontana 2024

Kann das Modell, das an Blatten 2025 gelernt hat, Ablagerungen bei einem anderen Ereignis erkennen, das es nie gesehen hat?

- **Training:** Blatten 2025, ganzes Bildgebiet 5 x 5 km, Referenz v2, 300 000 Pixel.
- **Test:** Murgang Fontana (Val Bavona TI), 30.06.2024, SWISSIMAGE 2021 / 2024, Untersuchungsgebiet 0.84 km² bewertet, Referenz `referenz/fontana_referenz.geojson` (15.4 ha), 2-m-Raster.
- **Merkmale:** nur was beide Ereignisse haben: Farbe vorher und nachher (Lab, je Bild ausserhalb des Untersuchungsgebiets normiert), Farbänderung, Textur nachher, Neigung des Vorher-Oberflächenmodells. Keine Höhendifferenz (für Fontana gibt es nach dem Ereignis kein Höhenmodell), keine absolute Höhe, keine Lage.
- **Vorab festgelegt:** Merkmale, Modell, Schwelle 0.5, Bereinigung wie im Blatten-Vergleich. Nichts wurde an der Fontana-Referenz eingestellt.

| Methode | IoU | Precision | Recall | F1 | erkannt (ha) | Referenz (ha) |
|---|---|---|---|---|---|---|
| ML aus Blatten (nur Bildmerkmale), auf Fontana angewendet | 0.00 | 0.00 | 0.00 | 0.00 | 0.9 | 15.4 |
| Farbänderung (Otsu), direkt auf Fontana | 0.32 | 0.34 | 0.81 | 0.48 | 36.1 | 15.4 |
| *Zum Vergleich: dasselbe Modell in Blatten, räumliche Kreuzvalidierung* | 0.85 | 0.97 | 0.87 | 0.92 | 195 | 217 |

Mittlere Wahrscheinlichkeit „Ablagerung“, die das Modell in Fontana vergibt: 0.009 innerhalb der Referenz, 0.071 ausserhalb.


![Vergleich](vergleich.png)

## Warum das Modell scheitert

Median der Merkmale (normierte Werte, Neigung in Grad). Die Ablagerung sieht in Fontana anders aus als in Blatten:

| Merkmal | Blatten Ablagerung | Blatten Rest | Fontana Ablagerung | Fontana Rest |
|---|---|---|---|---|
| L_vorher | -0.62 | 0.03 | 0.13 | 0.47 |
| a_vorher | -2.36 | -0.02 | 0.35 | -0.30 |
| b_vorher | 1.63 | 0.09 | -0.55 | 0.11 |
| L_nachher | 0.47 | -0.05 | 2.13 | 0.08 |
| a_nachher | -0.43 | 0.00 | 0.63 | -0.07 |
| b_nachher | 0.82 | -0.07 | -0.48 | -0.13 |
| dL | 1.00 | -0.01 | 1.79 | -0.37 |
| da | 2.09 | -0.25 | 0.19 | 0.27 |
| db | -0.92 | -0.09 | 0.11 | -0.16 |
| farbaenderung | 2.80 | 1.33 | 2.29 | 1.39 |
| textur_nachher | 0.03 | 0.05 | 0.10 | 0.11 |
| neigung_vorher | 27.70 | 37.44 | 37.52 | 47.42 |

- **Helligkeit nachher (L_nachher):** In Blatten ist der Schutt mittelgrau, in Fontana fast weiss (heller
  Gesteinsschutt). So helle Werte wie in Fontana (über 1.5) kommen in Blatten gar nicht vor. Die hellsten Flächen
  in Blatten (über 1.0, vor allem Schnee) waren zu 99 % *keine* Ablagerung. Das Modell hat gelernt:
  „sehr hell = nicht Ablagerung“.
- **Vorher-Farbe (a_vorher, b_vorher):** In Blatten lag der Schutt fast überall auf grünen Wiesen. In Fontana lag er
  auf Wald, Wiese und im Schatten des Bildes 2021. Das Modell hat gelernt: „war vorher Wiese“.
- **Neigung:** Das Vorher-Oberflächenmodell enthält Bäume. Unter dem Fontana-Kegel stand viel Wald, deshalb wirkt
  die Fläche steiler (38° statt 28° in Blatten), also wie Hang statt Talboden.

Das Modell aus Blatten hat also die Merkmale *dieses einen* Ereignisses gelernt, nicht „Ablagerung“ allgemein.
Genau das sollte der Test prüfen. Die einfache Farbmethode braucht kein Training und findet in Fontana den grössten
Teil der Ablagerung (hoher Recall), meldet aber auch viele Fehlalarme (z. B. Schatten, Bachbett oberhalb).

Daten: © swisstopo (SWISSIMAGE, swissSURFACE3D, Rapid Mapping Blatten 2025), OGD-Bedingungen.
