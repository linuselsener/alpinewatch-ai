# Referenz-Umriss Blatten: Kartieranleitung

Die Referenz ist die „Wahrheit“, an der alle Erkennungsmethoden gemessen werden. Sie wird **von Hand** gezeichnet,
und zwar **bevor** man sich die Ergebnisse der Methoden anschaut. Sonst passt man die Referenz unbewusst an eine
Methode an, und der Vergleich ist geschönt.

## Regeln (vor dem Zeichnen festlegen, danach nicht mehr ändern)

**Ablagerung** ist, was am 30.05.2025 von frischem Material des Ereignisses bedeckt ist und am 19.05. noch nicht:
Fels- und Eisschutt, Schlamm, verschüttete Häuser und Bäume.

- Die Grenze liegt an der **äusseren Kante des Schutts**, so wie sie im Orthofoto vom 30.05. zu sehen ist.
- Ganz verschüttete Gebäude und Waldstücke gehören zur Ablagerung.
- **Nicht** dazu gehören:
  - der aufgestaute See (Wasserfläche). Er ist eine Folge, aber keine Ablagerung;
  - umgeknickter oder weggerissener Wald **ohne** Schuttdecke;
  - Schnee, Schatten, Baustellen und Strassen, die nur anders aussehen.
- **Unsicher** markierst du Stellen, die du nicht klar zuordnen kannst, zum Beispiel einen dünnen Staubbelag, nasse
  Ränder am See oder Schatten. Diese Flächen werden bei der Auswertung ausgelassen, für alle Methoden gleich.
  Nimm „unsicher“ sparsam: Je mehr ausgelassen wird, desto weniger sagt der Vergleich.
- Stehengebliebene Inseln (Häuser, Waldstücke) unter etwa 500 m² musst du nicht aussparen. Grössere Inseln
  schneidest du mit einer Einbuchtung aus dem Umriss aus.

Bewertet wird nur **innerhalb des Untersuchungsgebiets** (gelbe Linie, Talboden, 1.83 km²), weil nur dort beide
Befliegungen vollständige Daten haben. Du darfst darüber hinaus zeichnen, das wird aber nicht mitgezählt.

## Im Viewer zeichnen (empfohlen)

1. https://linuselsener.github.io/alpinewatch-ai/ öffnen.
2. Im Panel unter **Referenz-Umriss** auf **Referenz zeichnen** klicken. Die Höhendifferenz wird dabei ausgeblendet,
   damit die DSM-Methode deine Referenz nicht beeinflusst.
3. Oben **Nachher** wählen. Mit **Vergleich** und dem Regler kannst du jederzeit gegen den 19.05. prüfen.
4. Auf Zoomstufe 16 bis 18 arbeiten (etwa 1 cm Bildschirm = 10 bis 40 m). Alle 10 bis 30 m einen Punkt setzen.
   - Klick: Punkt setzen
   - Doppelklick, Enter oder Klick auf den gelben Startpunkt: Fläche schliessen
   - Rücktaste: letzten Punkt zurücknehmen, Esc: Fläche abbrechen
   - Punkte fertiger Flächen kann man ziehen, Rechtsklick löscht einen Punkt
5. Lieber mehrere kleinere Flächen als eine riesige. In der Liste kannst du eine Fläche anklicken (Zoom),
   ihre Klasse wechseln oder sie löschen.
6. Deinen Namen bei **Gezeichnet von** eintragen und **GeoJSON herunterladen**.
7. Die Datei `blatten_referenz.geojson` in diesen Ordner legen (`referenz/blatten_referenz.geojson`) oder im
   Projekt-Chat hochladen.

Alles wird laufend im Browser gespeichert. Du kannst also aufhören und später weiterzeichnen
(gleicher Browser, gleiche Adresse). Mit **Datei laden** holst du eine gespeicherte Datei wieder hinein.

**Tipp:** Zeichne nach ein paar Tagen ein zweites Mal, ohne die erste Version anzuschauen. Der Unterschied zwischen
deinen beiden Umrissen zeigt, wie genau eine Referenz überhaupt sein kann. Eine Methode, die so nah an deiner
Referenz liegt wie deine zweite Zeichnung, ist praktisch perfekt.

## Alternative: QGIS

1. Neues Projekt, KBS **EPSG:2056** (LV95).
2. Hintergrund: Orthofoto 30.05. als Rasterlayer per URL laden (*Layer → Layer hinzufügen → Rasterlayer*,
   Quelle „HTTP(S)“):
   `https://data.geo.admin.ch/ch.swisstopo.spezialbefliegungen/ram-2025-05-30t08090000/ram-2025-05-30t08090000-rgb-mosaic.tif`
   (für den 19.05.: `ram-2025-05-19t12570000/ram-2025-05-19t12570000-qdop-rgb-mosaic.tif`)
3. `aoi_talboden.gpkg` aus dem Projektordner als Orientierung laden.
4. *Layer → Layer erstellen → Neuer GeoPackage-Layer*, Geometrie **Polygon**, KBS EPSG:2056,
   ein Textfeld `klasse` anlegen. Werte: `ablagerung` oder `unsicher`.
5. Bearbeitungsmodus (Stift), *Polygonobjekt hinzufügen*, zeichnen, mit Rechtsklick abschliessen.
6. Speichern. Das Skript liest GeoPackage und GeoJSON direkt, in jedem Koordinatensystem.
   (Zum Laden in den Viewer: als GeoJSON in **EPSG:4326** exportieren.)

## Auswerten

```bash
cd pipeline
pip install -r requirements.txt
python compare_methods.py                    # Talboden-AOI, 1 m
python compare_methods.py --gebiet gesamt    # ganzes Bildgebiet, 2 m
```

Das lädt beim ersten Mal die nötigen Ausschnitte bei swisstopo (rund 1 Minute) und schreibt nach
`results/blatten/talboden/` (mit `--gebiet gesamt`: ganzes Bildgebiet nach `results/blatten/gesamt/`): `RESULTATE.md` (Tabelle), `vergleich.png` (Karte: richtig / Fehlalarm / verpasst),
`metrics.json`, die erkannten Flächen als GeoJSON und GeoTIFF und eine Tabelle zur DSM-Schwelle.

## Versionen der Referenz

- **v1** (04.12.2026, Linus): 293 ha, mit der Sturzbahn am Hang.
- **v2** (04.12.2026): Die Sturzbahn ist auf Linus' Entscheid entfernt, weil sie eher Abtrag als Ablagerung ist.
  Geschnitten wurde gerade am Rand des Talbodens. Es bleiben 217 ha. Der Talboden selbst ist unverändert.

# Fall 2: Fontana (Val Bavona TI), Murgang vom 30.06.2024

Gleiche Regeln wie oben, mit diesen Angaben:

- **Vorher / nachher:** SWISSIMAGE 2021 / SWISSIMAGE 2024. Das Bild 2024 entstand einige Wochen nach dem Murgang
  (die neue Piste über den Kegel ist schon gebaut). Ein Höhenmodell nach dem Ereignis gibt es nicht.
- **Ablagerung** ist frischer Schutt des Murgangs: der Kegel bei Fontana, die Seitenrinne entlang der Strasse und das
  aufgefüllte Bachbett der Bavona unterhalb. Das alte Bachbett zählt dazu, wo es vom Schutt bedeckt ist.
- **Nicht** dazu: das unveränderte Bachbett oberhalb des Kegels, Felsplatten am Talrand, Waldinseln über 500 m².
- **Unsicher:** die enge Rinne oberhalb des Kegelhalses (Erosion und Schutt gemischt, wie die Sturzbahn in Blatten).
- **Untersuchungsgebiet:** Rechteck LV95 2687500/1134350 bis 2688500/1135200 (0.85 km²), festgelegt bevor eine Methode
  auf diesen Fall angewendet wurde.

Datei: `fontana_referenz.geojson`. Im Viewer (`?fall=fontana`) ist sie als Entwurf geladen und kann dort korrigiert werden.

## Versionen der Referenz Fontana

- **Entwurf** (04.12.2026): von Claude (KI-Assistent) aus dem Orthofoto 2024 digitalisiert, ohne Methodenergebnisse,
  15.3 ha Ablagerung, 0.5 ha unsicher. Von Linus am 08.12.2026 geprüft und unverändert übernommen.

# Fall 3: Sorte / Lostallo (Misox GR), Unwetter vom 21.06.2024

Dieser Fall ist der Test an einem **ungesehenen** Ereignis: Das Modell, das an Blatten und Fontana gelernt hat, wird
hier ohne weiteres Training angewendet. Deshalb die Referenz zeichnen, **ohne** vorher Methodenergebnisse für Misox
anzuschauen (es gibt noch keine).

- **Vorher / nachher:** SWISSIMAGE 2022 / Quick-Orthofoto von swisstopo (Rapid Mapping) vom 22.06.2024, einen Tag
  nach dem Ereignis. Das Nachher-Bild deckt nur den Talboden ab. Zwischen 2022 und 2024 hat sich auch sonst einiges
  verändert (Baustellen, Felder, Jahreszeit). Das ist kein Ereignis und gehört nicht in die Referenz.
- **Ablagerung** ist frisches Material vom 21.06.2024: Murgangschutt (z. B. bei Sorte und an den Seitenbächen),
  Sand, Kies und Schlamm, den die Moesa auf Wiesen, Strassen und Wald abgelagert hat, und neue Kiesbänke, wo vorher
  Wiese oder Wald war.
- **Nicht** dazu: Wasserflächen, das Bachbett der Moesa, wo es schon 2022 Kies war, umgeknickter Wald ohne Schutt,
  frisch gemähte oder gepflügte Felder, Baustellen und Kiesgruben.
- **Unsicher:** Stellen, die man nicht klar zuordnen kann, zum Beispiel nasse, dunkle Wiesen ohne sichtbaren Belag,
  Schatten am Talrand oder ein Bachbett, das sich nur verlagert hat.
- **Untersuchungsgebiet:** Rechteck LV95 2733700/1128700 bis 2736700/1132000, beschnitten auf die Fläche des
  Nachher-Bildes (30 m innerhalb seines Randes), 3.73 km². Festgelegt, bevor eine Methode auf diesen Fall angewendet
  wurde.

Datei: `misox_referenz.geojson`. Im Viewer: `?fall=misox`.

## Versionen der Referenz Misox

- **Entwurf** (09.12.2026): von Claude (KI-Assistent) aus den Orthofotos 2022 und 22.06.2024 digitalisiert, ohne
  Methodenergebnisse (auf Misox ist noch keine Methode gelaufen), 24.5 ha Ablagerung, 8.3 ha unsicher.

# Fall 4: Val Roseg (GR), Fels-Eis-Lawine vom Piz Scerscen, 14.04.2024

Wie Misox ein **ungesehenes** Ereignis für den Modelltest. Die Referenz zeichnen, ohne vorher Methodenergebnisse für
Val Roseg anzuschauen (es gibt noch keine).

- **Vorher / nachher:** SWISSIMAGE 2022 / SWISSIMAGE 2025. Das ist das erste schneefreie Bild nach dem Sturz, gut ein
  Jahr danach. swisstopo ist am 07.06.2024 auch eine Rapid-Mapping-Befliegung geflogen (Orthofoto und
  Oberflächenmodell, `ram-2024-06-07t10200000`), damals lag aber noch Schnee. Sie ist im Viewer nicht eingebaut.
- **Ablagerung** ist der Fels- und Eisschutt des Sturzes: die graue, glatte Schuttdecke auf der Zunge des
  Tschiervagletschers, im Gletschervorfeld und im Talboden des Val Roseg.
- **Nicht** dazu: der Gletscherrückgang zwischen 2022 und 2025 (blankes Eis, das zu Moräne wird), das Kiesbett des
  Bachs, wo es schon 2022 Kies war, Schneeflecken und Schatten.
- **Unsicher:** Stellen, an denen man Sturzschutt nicht von alter Moräne oder Bachkies unterscheiden kann, Schutt
  auf dem Gletscher, der seit dem Sturz mit dem Eis gewandert sein kann, und frisches Kies- oder Schuttbett von Bächen,
  wo 2022 Wiese war (vom Bach verfrachteter Sturzschutt oder ein eigener Murgang).
- **Untersuchungsgebiet:** Polygon entlang Gletschervorfeld und Talboden, von der Zunge des Tschiervagletschers bis
  ans nördliche Ende der Sturzbahn, 8.16 km² (Eckpunkte in `pipeline/build_weitere_faelle.py`). Festgelegt, bevor eine
  Methode auf diesen Fall angewendet wurde.

Datei: `roseg_referenz.geojson`. Im Viewer (`?fall=roseg`) ist sie als Entwurf geladen und kann dort korrigiert werden.

## Versionen der Referenz Val Roseg

- **Entwurf** (10.12.2026): von Claude (KI-Assistent) aus SWISSIMAGE 2022 und 2025 digitalisiert, das Rapid-Mapping-Bild
  vom 07.06.2024 als Hilfe für den Rand der Ablagerung, ohne Methodenergebnisse (auf Val Roseg ist noch keine Methode
  gelaufen), 165.7 ha Ablagerung, 22.4 ha unsicher.
- **Entwurf 2** (10./11.12.2026): von Claude genauer neu gezeichnet, in Kacheln von 450 m bei 0.5 m pro Pixel, alle
  Ränder bei 0.15 bis 0.33 m pro Pixel nachgeprüft, das Rapid-Mapping-Bild vom 07.06.2024 wieder als Hilfe, wieder
  ohne Methodenergebnisse. Grösste Änderungen: die Innenflanken der Seitenmoränen sind nicht mehr Ablagerung (die
  südwestliche ist jetzt unsicher), der Westrand im Talboden liegt bis 60 m weiter östlich am stehenden Wald, der
  Ostrand 15 bis 50 m weiter östlich, und das neue Kiesbett vor der Front ist nur noch dort unsicher, wo 2022 Wiese
  war. Danach das ganze Gebiet zur Kontrolle nochmals in 800-m-Kacheln abgesucht (eine Liste der Stellen, die 2022
  grün und 2025 grau sind, diente nur als Suchhilfe) und zwei fehlende Stellen als unsicher ergänzt: frischer Schutt
  des Bachs aus dem Vallun dal Murtel auf der Wiese bis an die Ablagerung und neues Kiesbett auf der Wiese 200 bis
  550 m vor der Sturzfront. 139.2 ha Ablagerung, 29.8 ha unsicher.

# Fall 5: Val Lavizzara (TI), Murgänge vom 30.06.2024

Gleiches Unwetter wie Fontana, aber ein anderes Tal. Auch hier die Referenz ohne Methodenergebnisse zeichnen.

- **Vorher / nachher:** SWISSIMAGE 2021 / SWISSIMAGE 2024 (nach dem Unwetter geflogen, der frische Schutt ist sichtbar).
- **Ablagerung** ist frisches Material vom 30.06.2024: Murgangschutt, Kies, Sand und Schlamm, wo 2021 Wiese, Wald,
  Strasse oder ein schmales, bewachsenes Bachbett war, an der Fiume Peccia (von Ruinee über Piano di Peccia und Peccia
  bis Sornico), an ihren Seitenbächen und an der Maggia von Sornico über Prato bis Broglio.
- **Nicht** dazu: was 2024 grün ist, Häuser, Strassen ohne Schutt darauf, Brücken, stehengebliebene Bäume, Seitenbäche,
  deren offenes Blockbett 2024 gleich breit ist wie 2021, umgeknickter Wald ohne Schutt, Felder, Baustellen und
  Kiesgruben.
- **Unsicher:** Bachbett, das 2021 schon offener Blockschutt oder Kies war (der Murgang lief hindurch, neuer und alter
  Schutt sehen gleich aus), Wasser und tiefer Schatten, wo das Bett in einem der beiden Jahre auch aufgehellt nicht
  zu sehen ist (dann lässt sich seine Breite nicht vergleichen), geräumter oder umgestalteter Boden in den Dörfern.
- Bach- und Ortsnamen nach swissNAMES3D (swisstopo).
- **Untersuchungsgebiet:** der Talboden, den swisstopo am 30.06.2024 mit Rapid Mapping beflogen hat
  (`ram-2024-06-30t17000000`, 30 m innerhalb des Bildrandes), beschnitten auf das Rechteck LV95 2688600/1136800 bis
  2694700/1141300 (Fiume Peccia ab Ruinee und Maggia vom Nordrand des Rechtecks durch Peccia, beide bis Sornico, dann
  die Maggia bis Broglio; der obere Ast der Maggia nach Mogno und Fusio liegt ausserhalb), 6.90 km².
  Festgelegt, bevor eine Methode auf diesen Fall angewendet wurde.

Datei: `lavizzara_referenz.geojson`. Im Viewer (`?fall=lavizzara`) ist sie als Entwurf geladen und kann dort korrigiert werden.

## Versionen der Referenz Val Lavizzara

- **Entwurf** (10.12.2026): von Claude (KI-Assistent) aus SWISSIMAGE 2021 und 2024 digitalisiert, ohne
  Methodenergebnisse (auf Val Lavizzara ist noch keine Methode gelaufen), 58.9 ha Ablagerung, 11.6 ha unsicher.
- **Entwurf 2** (10./11.12.2026): von Claude genauer neu gezeichnet, Kachel für Kachel (300 m) bei 0.2 bis 0.25 m
  pro Pixel, mit Helligkeits- und Grünprofilen über die Ränder und dem Rapid-Mapping-Bild vom 30.06.2024 als Hilfe für
  Ufer im Schatten, wieder ohne Methodenergebnisse; danach das ganze Gebiet zur Kontrolle nochmals in 800-m-Kacheln
  abgesucht, Schatten auf ihren eigenen Helligkeitsbereich gestreckt. 35.0 ha Ablagerung, 12.6 ha unsicher.
  Grösste Änderungen: Die Streifen entlang Fiume Peccia und Maggia waren im ersten Entwurf zu breit; 29 ha davon sind
  nicht mehr dabei (gut 60 % davon sind 2024 grün: Wiese, Wald, Ufergehölz), 4.5 ha sind jetzt unsicher (vor allem
  Bachbett, das 2021 schon offener Blockschutt war). 9.4 ha sind neu dabei: knapp die Hälfte zwischen dem Fächer bei
  Piano di Peccia und Peccia (darunter ein Murgang aus einem Seitenbach am Westrand von Piano di Peccia), der Rest an
  den Ufern von Peccia bis Broglio (darunter der unterste Abschnitt des Ri Scudau). Drei Seitenbäche, deren Bett 2021
  im tiefen Schatten lag, sind unsicher (Ri del Draion, ein Seitenbach unter Costa, der obere Ri Scudau). Regeltext
  präzisiert und Bach- und Ortsnamen nach swissNAMES3D korrigiert, bevor eine Methode lief.

# Fall 6: Brienz/Brinzauls (GR), Schuttstrom vom 15./16.06.2023

Ein dritter Prozesstyp neben Fels-Eis-Lawine und Murgang: Aus der «Insel» der grossen Rutschung oberhalb des Dorfes
ist in der Nacht ein Schuttstrom von rund 1.2 Millionen m³ abgegangen. Er blieb wenige Meter vor dem alten Schulhaus
stehen. Auch hier die Referenz ohne Methodenergebnisse zeichnen.

- **Vorher / nachher:** SWISSIMAGE 2022 / SWISSIMAGE 2025. Für dieses Ereignis gibt es keine Rapid-Mapping-Befliegung.
  Das Nachher-Bild ist zwei Jahre alt: Die Rutschung hat sich seither weiter bewegt.
- **Ablagerung** ist der frische Schutt des Schuttstroms, wo die Oberfläche von 2022 verschwunden ist: grobe,
  bläulich-graue Blöcke auf der alten Schutthalde, östlich davon feinerer frischer Schutt bis an den Waldrand, und die
  Zunge, die 2022 noch Wald, Wiese und Strasse war.
- **Nicht** dazu: alter Schutt, der 2022 schon gleich aussah (die Schutthalden westlich und östlich), auch wenn er
  seither ein paar Meter weitergerutscht ist (das Muster von 2022 ist verschoben wiederzuerkennen), die Abbruchkante
  und der Wald darüber (auch Wald, der dort seit 2022 verschwunden ist), gefällte oder umgestürzte Bäume ohne Schutt.
- **Unsicher:** die glatte, bewegte Zone oben unter dem Wald ohne frische Blöcke (abgeglitten oder abgelagert?), die
  frisch freigelegte, bläuliche Fläche mit Rissen westlich davon, am Westrand des Blockschutts gelbe Feinanteile und
  Streifen, deren Büsche von 2022 fehlen, und helle Feinmaterial- oder Kiesflächen am Rand der Zunge.
- **Untersuchungsgebiet:** Rechteck LV95 2764250/1170950 bis 2765700/1172300, vom alten Schulhaus bis über die ganze
  «Insel», mit dem alten Schutt westlich und östlich und dem Wald auf beiden Seiten, 1.96 km². Festgelegt, bevor eine
  Methode auf diesen Fall angewendet wurde.

Datei: `brienz_referenz.geojson`. Im Viewer (`?fall=brienz`) ist sie als Entwurf geladen und kann dort korrigiert werden.

## Versionen der Referenz Brienz/Brinzauls

- **Entwurf** (10.12.2026): von Claude (KI-Assistent) aus SWISSIMAGE 2022 und 2025 digitalisiert, ohne
  Methodenergebnisse (auf Brienz/Brinzauls ist noch keine Methode gelaufen), 21.2 ha Ablagerung, 10.4 ha unsicher.
- **Entwurf 2** (11.12.2026): von Claude genauer neu gezeichnet, an Ausschnitten mit 3 bis 6 Pixeln pro Meter und
  5- bis 10-m-Gitter; als Lesehilfe Blockigkeit, Blau- und Gelbton und Pflanzenanteil in 2.5-m-Zellen für beide Jahre
  und eine Phasenkorrelation 2022 gegen 2025 in Fenstern von 32 bis 48 m (gleiches Muster = unverändert, verschobenes
  Muster = alter Schutt weitergerutscht, kein Muster = neue Oberfläche); wieder ohne Methodenergebnisse; danach das
  ganze Gebiet zur Kontrolle nochmals in 500-m-Kacheln abgesucht (nur ein kleiner Überlauf von 10 bis 15 m am
  Westrand der Zunge kam dazu). 21.6 ha Ablagerung, 7.0 ha unsicher. Grösste Änderungen: Der Blockschutt reicht oben bis etwa N 1171795 (der erste Entwurf
  hatte dort ein 90 m breites Stück abgeschnitten), die unveränderte Fläche in der Nordostecke ist nicht mehr dabei,
  der Westrand liegt unterhalb N 1171340 10 bis 15 m weiter westlich; das Westband ist nur noch dort unsicher, wo
  gelbe Feinanteile liegen oder die Büsche von 2022 fehlen (der Rest ist alter Schutt, der rund 7 m weitergerutscht
  ist), und die glatte Zone oben reicht bis an den Waldrand von 2022. Regeltext präzisiert, bevor eine Methode lief.

# Fall 7: Illgraben (VS), Murgänge 2020 bis 2023

Ein Fall mit neuem Schutt auf altem Schutt: Im Illgraben bei Leuk/Susten gehen jedes Jahr mehrere Murgänge ab (die
WSL misst sie an ihrer Beobachtungsstation). Jeder Murgang legt frischen Schutt auf den Schutt der früheren. Mit diesem
Fall lässt sich prüfen, ob eine Methode frischen von altem Schutt trennen kann. Auch hier die Referenz ohne
Methodenergebnisse zeichnen.

- **Vorher / nachher:** SWISSIMAGE 2020 / SWISSIMAGE 2023. Zwischen den beiden Flügen liegen mehrere Murgänge; welcher
  wie viel abgelagert hat, lässt sich aus den Bildern nicht trennen. Im Bild 2023 ist der untere Teil (bis etwa
  N 1127700) belaubt, der obere im Vorfrühling aufgenommen.
- **Ablagerung** ist das Murgangbett von 2023 zwischen seinen Ufern: frischer, grau-bläulicher Kies und Blöcke, neue
  Loben und Stellen, an denen das Bett seit 2020 über den Waldrand hinaus breiter geworden ist. Mehrere Murgänge pro
  Jahr arbeiten das ganze Bett um, deshalb zählt das ganze Bett von 2023, auch wo es 2020 schon Schutt war.
- **Nicht** dazu: Ufer, alte Seitenloben und Terrassen ausserhalb des Betts von 2023, Wege und Sperren (deren
  Schatten zählen zum Bett).
- **Unsicher:** ein dunkler, nass wirkender Streifen im Bett 2023 unterhalb der Brücke bei Susten und eine alte, helle
  Seitenlobe westlich des Betts bei N 1126870, die 2023 grauer ist.
- **Untersuchungsgebiet:** das Murganggerinne über den Schuttkegel, vom Kegelhals (N 1126500) bis vor die Strasse an
  der Rhone (N 1128800), Mittellinie von Hand aus SWISSIMAGE 2023 abgelesen, je 80 m beidseits, 0.39 km². Eine erste
  Mittellinie aus einer groben Übersicht lag bis 150 m neben dem Gerinne und wurde ersetzt, bevor eine Methode lief.

Datei: `illgraben_referenz.geojson`. Im Viewer (`?fall=illgraben`) ist sie als Entwurf geladen und kann dort korrigiert werden.

## Versionen der Referenz Illgraben

- **Entwurf** (16.12.2026): von Claude (KI-Assistent) aus SWISSIMAGE 2020 und 2023 digitalisiert, an Ausschnitten mit
  2 bis 3 Pixeln pro Meter und 10- bis 20-m-Gitter, ohne Methodenergebnisse und bewusst ohne Musterkorrelation als
  Lesehilfe (genau diesen Vergleich soll der Fall testen); danach das ganze Gebiet mit eingezeichnetem Entwurf
  nochmals geprüft (oberhalb N 1128350 das Bett um 5 bis 10 m verbreitert). 6.2 ha Ablagerung, 0.2 ha unsicher.
