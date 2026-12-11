# Vier ungesehene Ereignisse: wie gut überträgt sich das Modell?

Das Modell lernt an Blatten 2025 und Fontana 2024 und wird ohne weiteres Training auf Ereignisse angewendet, die es nie gesehen hat. Misox wurde zuerst getestet (`drittes_ereignis.py`), Val Roseg, Lavizzara und Brienz danach mit denselben, vorab festgelegten Einstellungen (`neue_ereignisse.py`). Die Referenzen wurden von Auge gezeichnet, bevor eine Methode auf dem Ereignis lief.

**Lesehilfe:** IoU = Überlappung mit der Referenz geteilt durch die Vereinigung (1 = deckungsgleich). Precision = welcher Anteil der erkannten Fläche wirklich Ablagerung ist. Recall = welcher Anteil der Ablagerung gefunden wurde.

## IoU je Ereignis und Methode

| Ereignis | Prozess | Referenz (ha) | ML aus Blatten + Fontana | ML nur aus Blatten | ML nur aus Fontana | Farbänderung (Otsu), ohne Training |
|---|---|---|---|---|---|---|
| [Misox 2024](../misox/RESULTATE.md) | Murgänge und Hochwasser | 24.4 | 0.20 | 0.10 | 0.04 | 0.21 |
| [Val Roseg 2024](../roseg/RESULTATE.md) | Fels-Eis-Lawine | 139.2 | 0.13 | 0.15 | 0.00 | 0.07 |
| [Val Lavizzara 2024](../lavizzara/RESULTATE.md) | Murgänge und Hochwasser | 35.0 | 0.48 | 0.00 | 0.48 | 0.21 |
| [Brienz/Brinzauls 2023](../brienz/RESULTATE.md) | Schuttstrom | 21.6 | 0.40 | 0.00 | 0.44 | 0.22 |
| **Mittel** | | | **0.30** | **0.06** | **0.24** | **0.18** |

## Modell aus Blatten + Fontana im Detail

| Ereignis | IoU | Precision | Recall | erkannt (ha) | Referenz (ha) |
|---|---|---|---|---|---|
| Misox 2024 | 0.20 | 0.26 | 0.45 | 42.6 | 24.4 |
| Val Roseg 2024 | 0.13 | 0.20 | 0.30 | 211.0 | 139.2 |
| Val Lavizzara 2024 | 0.48 | 0.65 | 0.64 | 34.6 | 35.0 |
| Brienz/Brinzauls 2023 | 0.40 | 0.42 | 0.90 | 46.8 | 21.6 |

## Was die Tests zeigen

- Das Modell aus beiden Ereignissen ist an drei von vier ungesehenen Ereignissen besser als die Farbmethode ohne Training (IoU im Mittel 0.30 gegenüber 0.18). In Misox sind beide etwa gleich (0.20 und 0.21).
- Es funktioniert dort, wo das neue Ereignis einem gelernten gleicht. Lavizzara lag im selben Unwetter wie Fontana, mit ähnlich hellem Murgangschutt (IoU 0.48). Wo die Ablagerung anders aussieht, findet es sie nicht, etwa den grauen Sturzschutt auf grauem Gletscherschutt im Val Roseg.
- Jedes Lern-Ereignis deckt eine andere Art von Ablagerung ab. Das Modell nur aus Blatten findet Ablagerung auf vorher grünen Flächen (Val Roseg 0.15, Misox 0.10), aber keinen hellen Schutt (Lavizzara und Brienz 0.00). Das Modell nur aus Fontana ist umgekehrt (Lavizzara 0.48, Brienz 0.44, Val Roseg 0.00, Misox 0.04). Zusammen liegt das Modell nie mehr als 0.04 hinter dem besseren der beiden und ist in Misox klar besser als beide.
- Die meisten Fehlalarme sind Flächen, die sich ohne Ereignis verändert haben oder wie frischer Schutt aussehen: Alpweiden, die im Bild 2025 braun statt grün sind (Val Roseg), gemähte oder umgepflügte Felder (Misox), alter Schutt der Rutschung (Brienz). Ein Modell, das jedes Pixel nur nach seinen Farben beurteilt, kann sie nicht von einer Ablagerung trennen.
- Die Werte aus den Kreuzvalidierungen in Blatten (0.83) und Fontana (0.70) sagen wenig darüber, wie gut das Modell an einem neuen Ereignis ist. Dort liegt es zwischen 0.13 und 0.48.

Einzelheiten und Karten: [Misox 2024](../misox/RESULTATE.md), [Val Roseg 2024](../roseg/RESULTATE.md), [Val Lavizzara 2024](../lavizzara/RESULTATE.md), [Brienz/Brinzauls 2023](../brienz/RESULTATE.md).

Daten: © swisstopo (SWISSIMAGE, swissSURFACE3D, Rapid Mapping), OGD-Bedingungen.
