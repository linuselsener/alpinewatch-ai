// The events ("Fälle") the viewer can show. Selected with ?fall=<id> in the URL; default Blatten.
import { OBSERVATIONS, type Observation } from './observations';

export type CaseId = 'blatten' | 'fontana' | 'misox' | 'roseg' | 'lavizzara' | 'brienz' | 'illgraben';

interface OrthoInfo {
  file: string;
  label: string; // short date label, shown on the map
  note: string;
  source: string; // attribution text after "© swisstopo"
}

export interface Case {
  id: CaseId;
  nav: string; // short name for the case switcher
  eyebrow: string;
  title: string;
  lead: string;
  dir: string; // sub-folder of public/data
  bounds: [number, number, number, number];
  maxBounds: [number, number, number, number];
  ortho: { pre: OrthoInfo; post: OrthoInfo };
  hasDh: boolean;
  hasMethods: boolean;
  observations: Observation[];
  aoi: { label: string; note: string };
  ref: {
    store: string; // localStorage key
    file: string; // download name
    quelle: string;
    eventHint: string; // what counts as deposit, one line
    draft?: string; // GeoJSON loaded when nothing is stored yet
    draftNote?: string;
  };
  footer: string;
}

export const CASES: Record<CaseId, Case> = {
  blatten: {
    id: 'blatten',
    nav: 'Blatten 2025',
    eyebrow: 'AlpineWatch AI · Fall 1',
    title: 'Blatten, 28. Mai 2025',
    lead:
      'Der Abbruch des Birchgletschers hat das Dorf Blatten im Lötschental verschüttet. Die Karte vergleicht die swisstopo-Befliegungen vom 19. Mai (vorher) und 30. Mai 2025 (nachher).',
    dir: '',
    bounds: [7.7896, 46.3838, 7.855, 46.4286],
    maxBounds: [7.7, 46.34, 7.95, 46.48],
    ortho: {
      pre: { file: 'ortho_2025-05-19.pmtiles', label: '19.05.2025', note: 'Quick-Orthofoto, vor dem Ereignis', source: 'Rapid Mapping' },
      post: { file: 'ortho_2025-05-30.pmtiles', label: '30.05.2025', note: 'Orthofoto, nach dem Ereignis', source: 'Rapid Mapping' },
    },
    hasDh: true,
    hasMethods: true,
    observations: OBSERVATIONS,
    aoi: { label: 'Untersuchungsgebiet Talboden', note: '1.83 km², gelb' },
    ref: {
      store: 'alpinewatch.referenz.v1',
      file: 'blatten_referenz.geojson',
      quelle: 'Orthofotos 19.05./30.05.2025 © swisstopo, gezeichnet im AlpineWatch-Viewer',
      eventHint: 'frischer Schutt, Eis, Schlamm vom 28.05.',
    },
    footer: 'Rapid Mapping Blatten 2025 und swissSURFACE3D',
  },
  fontana: {
    id: 'fontana',
    nav: 'Fontana 2024',
    eyebrow: 'AlpineWatch AI · Fall 2',
    title: 'Fontana, 30. Juni 2024',
    lead:
      'Nach heftigem Gewitterregen hat ein Murgang aus dem Seitental bei Fontana (Val Bavona, TI) einen grossen Schuttkegel abgelagert und das Bachbett der Bavona aufgefüllt. Vorher: SWISSIMAGE 2021, nachher: SWISSIMAGE 2024.',
    dir: 'fontana/',
    bounds: [8.5742, 46.3542, 8.5899, 46.3629], // start view: evaluation area (data: 8.5557, 46.3424, 8.6083, 46.3699),
    maxBounds: [8.48, 46.30, 8.68, 46.41],
    ortho: {
      pre: { file: 'ortho_vorher.pmtiles', label: '2021', note: 'SWISSIMAGE 2021, vor dem Murgang', source: 'SWISSIMAGE' },
      post: {
        file: 'ortho_nachher.pmtiles',
        label: '2024',
        note: 'SWISSIMAGE 2024, einige Wochen nach dem Murgang (die neue Piste über den Kegel ist schon gebaut)',
        source: 'SWISSIMAGE',
      },
    },
    hasDh: false,
    hasMethods: false,
    observations: [],
    aoi: { label: 'Untersuchungsgebiet', note: '0.85 km², gelb: Kegel, Bachbett und Hänge rundherum' },
    ref: {
      store: 'alpinewatch.referenz.fontana.v1',
      file: 'fontana_referenz.geojson',
      quelle: 'SWISSIMAGE 2021/2024 © swisstopo, gezeichnet im AlpineWatch-Viewer',
      eventHint: 'frischer Schutt des Murgangs vom 30.06.2024',
      draft: 'fontana/referenz_entwurf.geojson',
      draftNote: 'Ein Entwurf ist schon eingezeichnet. Prüfe ihn mit „Vergleich“ und korrigiere die Punkte, wo nötig.',
    },
    footer: 'SWISSIMAGE 2021 und 2024',
  },
  misox: {
    id: 'misox',
    nav: 'Misox 2024',
    eyebrow: 'AlpineWatch AI · Fall 3',
    title: 'Sorte / Lostallo, 21. Juni 2024',
    lead:
      'Nach einem Unwetter gingen im Misox (GR) mehrere Murgänge nieder, bei Sorte wurden Häuser verschüttet, und die Moesa trat über die Ufer. Vorher: SWISSIMAGE 2022, nachher: Orthofoto von swisstopo vom 22.06.2024, einen Tag nach dem Ereignis.',
    dir: 'misox/',
    bounds: [9.1739, 46.2964, 9.2138, 46.3255], // start view: evaluation area (data: 9.1687, 46.2947, 9.2219, 46.3344)
    maxBounds: [9.08, 46.25, 9.31, 46.38],
    ortho: {
      pre: { file: 'ortho_vorher.pmtiles', label: '2022', note: 'SWISSIMAGE 2022, vor dem Unwetter', source: 'SWISSIMAGE' },
      post: {
        file: 'ortho_nachher.pmtiles',
        label: '22.06.2024',
        note: 'Quick-Orthofoto, einen Tag nach dem Unwetter (deckt nur den Talboden ab)',
        source: 'Rapid Mapping',
      },
    },
    hasDh: false,
    hasMethods: false,
    observations: [],
    aoi: { label: 'Untersuchungsgebiet Talboden', note: '3.73 km², gelb: Talboden zwischen Cabbiolo und Sorte' },
    ref: {
      store: 'alpinewatch.referenz.misox.v1',
      file: 'misox_referenz.geojson',
      quelle: 'SWISSIMAGE 2022 und Rapid Mapping 22.06.2024 © swisstopo, gezeichnet im AlpineWatch-Viewer',
      eventHint: 'frischer Schutt, Sand und Schlamm vom 21.06.2024',
      draft: 'misox/referenz_entwurf.geojson',
      draftNote: 'Ein Entwurf ist schon eingezeichnet. Prüfe ihn mit „Vergleich“ und korrigiere die Punkte, wo nötig.',
    },
    footer: 'SWISSIMAGE 2022 und Rapid Mapping Misox 2024',
  },
  roseg: {
    id: 'roseg',
    nav: 'Val Roseg 2024',
    eyebrow: 'AlpineWatch AI · Fall 4',
    title: 'Val Roseg, 14. April 2024',
    lead:
      'Vom Piz Scerscen (GR) ist eine Fels-Eis-Lawine über den Tschiervagletscher bis weit ins Val Roseg hinunter gestürzt, ein ähnliches Ereignis wie Blatten, aber ohne Siedlung. Vorher: SWISSIMAGE 2022, nachher: SWISSIMAGE 2025, das erste schneefreie Bild nach dem Sturz.',
    dir: 'roseg/',
    bounds: [9.8479, 46.3932, 9.8912, 46.444], // start view: evaluation area (data: 9.8375, 46.3887, 9.9053, 46.4502)
    maxBounds: [9.76, 46.34, 9.98, 46.50],
    ortho: {
      pre: { file: 'ortho_vorher.pmtiles', label: '2022', note: 'SWISSIMAGE 2022, vor dem Felssturz', source: 'SWISSIMAGE' },
      post: {
        file: 'ortho_nachher.pmtiles',
        label: '2025',
        note: 'SWISSIMAGE 2025, gut ein Jahr nach dem Felssturz (der Gletscher ist inzwischen weiter geschmolzen)',
        source: 'SWISSIMAGE',
      },
    },
    hasDh: false,
    hasMethods: false,
    observations: [],
    aoi: { label: 'Untersuchungsgebiet', note: '8.16 km², gelb: Gletschervorfeld und Talboden bis ans Ende der Sturzbahn' },
    ref: {
      store: 'alpinewatch.referenz.roseg.v3', // v1 empty list; v2 first draft (replaced by the redrawn draft 2)
      file: 'roseg_referenz.geojson',
      quelle: 'SWISSIMAGE 2022/2025 © swisstopo, gezeichnet im AlpineWatch-Viewer',
      eventHint: 'Fels- und Eisschutt des Sturzes vom 14.04.2024',
      draft: 'roseg/referenz_entwurf.geojson',
      draftNote: 'Ein Entwurf ist schon eingezeichnet. Prüfe ihn mit „Vergleich“ und korrigiere die Punkte, wo nötig.',
    },
    footer: 'SWISSIMAGE 2022 und 2025',
  },
  lavizzara: {
    id: 'lavizzara',
    nav: 'Lavizzara 2024',
    eyebrow: 'AlpineWatch AI · Fall 5',
    title: 'Val Lavizzara, 30. Juni 2024',
    lead:
      'Im gleichen Unwetter wie Fontana gingen auch in der Val Lavizzara (TI) Murgänge nieder. Im Val Peccia und in der Maggia zwischen Peccia und Prato-Sornico liegt frischer Schutt. Vorher: SWISSIMAGE 2021, nachher: SWISSIMAGE 2024.',
    dir: 'lavizzara/',
    bounds: [8.599, 46.3759, 8.6682, 46.4171], // start view: evaluation area (data: 8.5863, 46.3741, 8.6744, 46.4199)
    maxBounds: [8.50, 46.33, 8.76, 46.47],
    ortho: {
      pre: { file: 'ortho_vorher.pmtiles', label: '2021', note: 'SWISSIMAGE 2021, vor den Murgängen', source: 'SWISSIMAGE' },
      post: { file: 'ortho_nachher.pmtiles', label: '2024', note: 'SWISSIMAGE 2024, nach den Murgängen', source: 'SWISSIMAGE' },
    },
    hasDh: false,
    hasMethods: false,
    observations: [],
    aoi: { label: 'Untersuchungsgebiet Talboden', note: '6.90 km², gelb: Talboden, den swisstopo am 30.06.2024 beflogen hat' },
    ref: {
      store: 'alpinewatch.referenz.lavizzara.v3', // v1 empty list saved before the draft existed; v2 first draft (replaced by the redrawn draft 2)
      file: 'lavizzara_referenz.geojson',
      quelle: 'SWISSIMAGE 2021/2024 © swisstopo, gezeichnet im AlpineWatch-Viewer',
      eventHint: 'frischer Schutt der Murgänge vom 30.06.2024',
      draft: 'lavizzara/referenz_entwurf.geojson',
      draftNote: 'Ein Entwurf ist schon eingezeichnet. Prüfe ihn mit „Vergleich“ und korrigiere die Punkte, wo nötig.',
    },
    footer: 'SWISSIMAGE 2021 und 2024',
  },
  brienz: {
    id: 'brienz',
    nav: 'Brienz/Brinzauls 2023',
    eyebrow: 'AlpineWatch AI · Fall 6',
    title: 'Brienz/Brinzauls, 15./16. Juni 2023',
    lead:
      'Aus der «Insel» der Rutschung oberhalb von Brienz/Brinzauls (GR) ist nachts ein Schuttstrom von rund 1.2 Millionen m³ abgegangen. Er hat Wald, Wiesen und die Strasse nach Lenzerheide verschüttet und ist wenige Meter vor dem alten Schulhaus stehen geblieben. Vorher: SWISSIMAGE 2022, nachher: SWISSIMAGE 2025.',
    dir: 'brienz/',
    bounds: [9.5853, 46.6692, 9.6047, 46.6817], // start view: evaluation area (data: 9.5764, 46.6604, 9.6194, 46.69)
    maxBounds: [9.52, 46.63, 9.68, 46.72],
    ortho: {
      pre: { file: 'ortho_vorher.pmtiles', label: '2022', note: 'SWISSIMAGE 2022, vor dem Schuttstrom', source: 'SWISSIMAGE' },
      post: {
        file: 'ortho_nachher.pmtiles',
        label: '2025',
        note: 'SWISSIMAGE 2025, zwei Jahre nach dem Schuttstrom (die Rutschung hat sich seither weiter bewegt)',
        source: 'SWISSIMAGE',
      },
    },
    hasDh: false,
    hasMethods: false,
    observations: [],
    aoi: { label: 'Untersuchungsgebiet', note: '1.96 km², gelb: vom alten Schulhaus bis über die ganze «Insel», mit dem alten Schutt daneben' },
    ref: {
      store: 'alpinewatch.referenz.brienz.v2', // v1 first draft (replaced by the redrawn draft 2)
      file: 'brienz_referenz.geojson',
      quelle: 'SWISSIMAGE 2022/2025 © swisstopo, gezeichnet im AlpineWatch-Viewer',
      eventHint: 'Schutt des Schuttstroms vom 15./16.06.2023',
      draft: 'brienz/referenz_entwurf.geojson',
      draftNote: 'Ein Entwurf ist schon eingezeichnet. Prüfe ihn mit „Vergleich“ und korrigiere die Punkte, wo nötig.',
    },
    footer: 'SWISSIMAGE 2022 und 2025',
  },
  illgraben: {
    id: 'illgraben',
    nav: 'Illgraben 2020–2023',
    eyebrow: 'AlpineWatch AI · Fall 7',
    title: 'Illgraben, Murgänge 2020–2023',
    lead:
      'Im Illgraben bei Leuk/Susten (VS) gehen jedes Jahr mehrere Murgänge ab; die WSL misst sie an ihrer Beobachtungsstation. Der neue Schutt legt sich im Gerinne auf alten Schutt, deshalb ist dieser Fall ein Test, ob eine Methode frischen von altem Schutt trennen kann. Vorher: SWISSIMAGE 2020, nachher: SWISSIMAGE 2023.',
    dir: 'illgraben/',
    bounds: [7.6294, 46.2889, 7.6373, 46.3113], // start view: evaluation area (data: 7.6203, 46.2844, 7.6464, 46.3149)
    maxBounds: [7.57, 46.26, 7.70, 46.34],
    ortho: {
      pre: { file: 'ortho_vorher.pmtiles', label: '2020', note: 'SWISSIMAGE 2020, vor den Murgängen 2020–2023', source: 'SWISSIMAGE' },
      post: { file: 'ortho_nachher.pmtiles', label: '2023', note: 'SWISSIMAGE 2023, nach mehreren Murgängen', source: 'SWISSIMAGE' },
    },
    hasDh: false,
    hasMethods: false,
    observations: [],
    aoi: { label: 'Untersuchungsgebiet', note: 'gelb: das Murganggerinne über den Schuttkegel, vom Kegelhals bis vor die Rhone, je 80 m beidseits' },
    ref: {
      store: 'alpinewatch.referenz.illgraben.v1',
      file: 'illgraben_referenz.geojson',
      quelle: 'SWISSIMAGE 2020/2023 © swisstopo, gezeichnet im AlpineWatch-Viewer',
      eventHint: 'neuer Schutt der Murgänge 2020–2023',
      draft: 'illgraben/referenz_entwurf.geojson',
      draftNote: 'Ein Entwurf ist schon eingezeichnet. Prüfe ihn mit „Vergleich“ und korrigiere die Punkte, wo nötig.',
    },
    footer: 'SWISSIMAGE 2020 und 2023',
  },
};

const param = new URLSearchParams(window.location.search).get('fall');
export const CASE: Case = CASES[(param && param in CASES ? param : 'blatten') as CaseId];
