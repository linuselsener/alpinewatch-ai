// The events ("Fälle") the viewer can show. Selected with ?fall=<id> in the URL; default Blatten.
import { OBSERVATIONS, type Observation } from './observations';

export type CaseId = 'blatten' | 'fontana' | 'misox';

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
};

const param = new URLSearchParams(window.location.search).get('fall');
export const CASE: Case = CASES[(param && param in CASES ? param : 'blatten') as CaseId];
