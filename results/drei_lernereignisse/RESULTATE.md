# Brienz als drittes Lern-Ereignis

Mit dem Mustervergleich ([muster_merkmal/RESULTATE.md](../muster_merkmal/RESULTATE.md)) meldete das Modell aus Blatten + Fontana in Brienz kaum noch alten Schutt, verpasste aber auch den neuen Schutt, der auf altem Schutt liegt. Dieser Fall kommt in Blatten (1 % der Referenz) und Fontana (15 %) kaum vor, in Brienz macht er 80 % aus. Deshalb lernt das Modell hier auch an Brienz und wird an den drei übrigen Ereignissen getestet.

**Kurz:** Das hilft nicht. Im Mittel über Misox, Val Roseg und Lavizzara fällt die IoU von 0.27 auf 0.22 (ohne Mustervergleich) bzw. von 0.28 auf 0.22 (mit). Das Modell wird vorsichtiger: weniger Fehlalarm überall, aber auch weniger Treffer. In Misox findet es fast nichts mehr.

Vor dem ersten Lauf festgelegt (Skript in eigenem Commit): je 150 000 Lernpixel aus Blatten, Fontana und Brienz (Brienz: Untersuchungsgebiet ohne „unsicher“), sonst alles wie in `muster_merkmal.py`. Die Testereignisse wurden schon in `neue_ereignisse.py` und `muster_merkmal.py` getestet, aber nie zum Lernen oder Einstellen verwendet. Die Modelle aus Blatten + Fontana ergeben exakt die Werte von `muster_merkmal.py`.

## IoU

| Modell | Misox | Val Roseg | Lavizzara | **Mittel** |
|---|---|---|---|---|
| Blatten + Fontana | 0.20 | 0.13 | 0.48 | **0.27** |
| Blatten + Fontana, mit Mustervergleich | 0.21 | 0.13 | 0.51 | **0.28** |
| Blatten + Fontana + Brienz | 0.05 | 0.16 | 0.47 | **0.22** |
| Blatten + Fontana + Brienz, mit Mustervergleich | 0.05 | 0.16 | 0.46 | **0.22** |

Mit Mustervergleich, ohne → mit Brienz:

| Ereignis | Precision | Recall | Fehlalarm (ha) |
|---|---|---|---|
| Misox 2024 | 0.29 → 0.60 | 0.41 → 0.05 | 24.0 → 0.8 |
| Val Roseg 2024 | 0.19 → 0.27 | 0.31 → 0.29 | 186.0 → 110.3 |
| Val Lavizzara 2024 | 0.75 → 0.88 | 0.62 → 0.49 | 7.3 → 2.4 |

## Was der Test zeigt

- **Misox bricht ein** (Recall 0.41 → 0.05). Die Ablagerung dort ist feiner Schlamm auf Wiesen, mässig hell (L nachher im Median 0.65) mit deutlicher Farbänderung (1.65). Die Ablagerung in Brienz ist sehr hell (2.51) bei kleiner Farbänderung (0.73). Mit Brienz im Lernsatz gilt für das Modell offenbar „sehr hell“ mehr als „verändert“, und der Misox-Schlamm ist dafür zu wenig hell. Das ist eine Deutung aus den Medianen, nicht einzeln nachgewiesen.
- **Val Roseg wird etwas besser** (0.13 → 0.16), aber nur durch weniger Fehlalarm auf den braunen Alpweiden (186 → 110 ha). Den grauen Sturzschutt auf Gletscher und Vorfeld, also neuen Schutt auf altem, findet das Modell weiterhin nicht (Recall auf vorher nicht grünen Flächen 0.01). Brienz bringt dem Modell diesen Fall also nicht bei: der Brienzer Schutt ist hell auf grau, der Roseg-Schutt grau auf grau.
- **Lavizzara** verliert leicht (0.51 → 0.46): weniger Fehlalarm, aber auch weniger Treffer.
- Insgesamt bleibt das Bild aus den früheren Tests: Jedes Lern-Ereignis bringt seine eigene Art Ablagerung mit, und ein Modell, das jedes Pixel einzeln nach Farbe und Muster beurteilt, überträgt sich nur auf Ereignisse, die einem gelernten gleichen. Ein drittes Lern-Ereignis verschiebt den Kompromiss, statt ihn zu lösen.

Karten (mit Mustervergleich, ohne / mit Brienz): [Misox](vergleich_misox.png), [Val Roseg](vergleich_roseg.png), [Lavizzara](vergleich_lavizzara.png).

Skript: `pipeline/drei_lernereignisse.py`. Zahlen: [metrics.json](metrics.json).

Daten: © swisstopo (SWISSIMAGE, swissSURFACE3D, Rapid Mapping), OGD-Bedingungen.
