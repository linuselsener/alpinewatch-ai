# Zwei Ereignisse: hilft es, an mehr als einem Ereignis zu lernen?

ML-Modell mit nur Bildmerkmalen (wie im Übertragungstest), 2-m-Raster, Schwelle 0.5. Alles vorab festgelegt, nichts an einer Referenz eingestellt.

| Versuch | IoU | Precision | Recall |
|---|---|---|---|
| 1. an Blatten gelernt, an **Fontana** getestet | 0.00 | 0.00 | 0.00 |
| 2. an Fontana gelernt, an **Blatten** getestet | 0.04 | 0.17 | 0.05 |
| 3. an beiden gelernt, **Blatten** (Kreuzvalidierung) | 0.83 | 0.97 | 0.85 |
| 3. an beiden gelernt, **Fontana** (Kreuzvalidierung) | 0.70 | 0.86 | 0.80 |
| 4. nur an Fontana gelernt, **Fontana** (Kreuzvalidierung, zum Vergleich mit 3) | 0.68 | 0.84 | 0.79 |

**Wie lesen:** Versuche 1 und 2 sind echte Tests auf einem Ereignis, das das Modell nie gesehen hat. Versuch 3 zeigt, ob *ein* Modell beide Arten von Schutt lernen kann, wenn es beide gesehen hat. Getestet wird dort auf Blöcken, die beim Lernen fehlten, aber im selben Gebiet liegen. Das ist kein Test auf einem neuen Ereignis und eher etwas optimistisch, in Fontana besonders: Das Gebiet ist klein, die 250-m-Blöcke liegen alle am selben Kegel.

Jedes Ereignis trägt gleich viele Lernpixel bei (150 000), damit Blatten mit seiner viel grösseren Fläche Fontana nicht überdeckt. Fontana liefert Lernpixel nur aus dem Untersuchungsgebiet (0.84 km²), weil nur dort eine Referenz existiert.

![Vergleich](vergleich.png)

Daten: © swisstopo (SWISSIMAGE, swissSURFACE3D, Rapid Mapping Blatten 2025), OGD-Bedingungen.
