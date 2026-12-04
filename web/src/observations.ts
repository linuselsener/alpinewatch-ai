// Beobachtungen für den Fall Blatten. Werte = Median der Höhendifferenz in
// einem 50 x 50 m Fenster um den Punkt (aus pipeline/build_viewer_data.py).
// Koordinaten: WGS84 (lon, lat); LV95 in Klammern zum Nachprüfen.

export interface Observation {
  id: number;
  title: string;
  text: string;
  lngLat: [number, number];
  zoom: number;
  lv95: [number, number];
}

export const OBSERVATIONS: Observation[] = [
  {
    id: 1,
    title: 'Ablagerung im Talboden',
    text:
      'Im südwestlichen Talboden liegt die Oberfläche am 30.05. rund 10 bis 18 m höher als am 19.05. Hier ist die Ablagerung deutlich erkennbar, weit über der Schwelle von 2 m.',
    lngLat: [7.79823, 46.40944],
    zoom: 16,
    lv95: [2627650, 1139850],
  },
  {
    id: 2,
    title: 'Wenig Differenz mitten in der Ablagerung',
    text:
      'Mitten im verschütteten Gebiet zeigt die Differenz oft nur 1 bis 10 m. Häuser und Bäume vom 19.05. wurden durch Schutt ersetzt. Ein Oberflächenmodell (DSM) enthält beides, deshalb hebt sich der Effekt teilweise auf. Für echte Ablagerungsmächtigkeiten bräuchte man ein Geländemodell ohne Vegetation und Gebäude.',
    lngLat: [7.80606, 46.41301],
    zoom: 16,
    lv95: [2628250, 1140250],
  },
  {
    id: 3,
    title: 'Weggerissener Wald',
    text:
      'Am Hang südöstlich des Talbodens und am nördlichen Talrand sinkt die Oberfläche um 15 bis 28 m. Das ist kein Abtrag von Fels oder Boden, sondern vor allem Wald, der weggerissen wurde. Für die Ablagerungserkennung darf ein solcher Verlust nicht als Ablagerung oder Erosion gezählt werden.',
    lngLat: [7.81385, 46.41209],
    zoom: 16,
    lv95: [2628850, 1140150],
  },
  {
    id: 4,
    title: 'Aufgestaute Lonza',
    text:
      'Oberhalb der Ablagerung staut sich die Lonza zu einem See. Die Wasseroberfläche liegt hier rund 9 bis 13 m über der Oberfläche vom 19.05.',
    lngLat: [7.82172, 46.42061],
    zoom: 16,
    lv95: [2629450, 1141100],
  },
  {
    id: 5,
    title: 'Hier fehlt das Vorher-Modell vom 19.05.',
    text:
      'Das DSM vom 19.05. deckt nur die Südostseite des Tals ab. Ausserhalb der schwarzen Linie wird deshalb mit swissSURFACE3D (2021) verglichen. Dort mischen sich Veränderungen von 2021 bis Mai 2025 (Bauten, Wald, Schnee) in die Differenz.',
    lngLat: [7.80678, 46.42425],
    zoom: 15,
    lv95: [2628300, 1141500],
  },
];
