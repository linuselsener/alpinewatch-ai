import type { StyleSpecification, ExpressionSpecification } from 'maplibre-gl';

export type Epoch = 'pre' | 'post';

import { CASE } from './cases';

/** URL of a file in public/data/ (shared files) */
export const geojsonUrl = (file: string) => new URL(`data/${file}`, document.baseURI).href;
/** URL of a file of the current case */
export const caseUrl = (file: string) => geojsonUrl(CASE.dir + file);
const dataUrl = (file: string) => 'pmtiles://' + caseUrl(file);

export const DATA_BOUNDS = CASE.bounds;
export const ORTHO = CASE.ortho;

export const METH_COLORS = { richtig: '#1db34d', fehlalarm: '#ff8c00', verpasst: '#d81aa6' } as const;
const EMPTY = { type: 'FeatureCollection' as const, features: [] };
const REF_COLOR: ExpressionSpecification = ['match', ['get', 'klasse'], 'unsicher', '#ff4fd8', '#00e5ff'];

const SWISSTOPO = '© <a href="https://www.swisstopo.admin.ch/" target="_blank" rel="noopener">swisstopo</a>';

/** Colour ramp for dh in metres. |dh| < threshold is transparent. */
export function dhColorRamp(threshold: number): ExpressionSpecification {
  const t = Math.max(0, threshold);
  const clear = 'rgba(0,0,0,0)';
  const neg: [number, string][] = [
    [-250, clear],
    [-249.9, '#67001f'],
    [-30, '#b2182b'],
    [-10, '#ef8a62'],
    [-2, '#fddbc7'],
  ];
  const pos: [number, string][] = [
    [2, '#d1e5f0'],
    [10, '#67a9cf'],
    [30, '#2166ac'],
    [249.9, '#053061'],
    [250, clear],
  ];
  const stops: [number, string][] = [[-32768, clear]];
  for (const [v, c] of neg) if (v < -t) stops.push([v, c]);
  if (t > 0) {
    stops.push([-t, '#fddbc7'], [-t + 0.001, clear], [t - 0.001, clear], [t, '#d1e5f0']);
  }
  for (const [v, c] of pos) if (v > t) stops.push([v, c]);
  // ensure strictly ascending inputs
  const out: (number | string)[] = [];
  let last = -Infinity;
  for (const [v, c] of stops) {
    if (v <= last) continue;
    out.push(v, c);
    last = v;
  }
  return ['interpolate', ['linear'], ['elevation'], ...out] as unknown as ExpressionSpecification;
}

export function buildStyle(epoch: Epoch, threshold: number): StyleSpecification {
  const st: StyleSpecification = {
    version: 8,
    sources: {
      basemap: {
        type: 'raster',
        tiles: ['https://wmts.geo.admin.ch/1.0.0/ch.swisstopo.pixelkarte-grau/default/current/3857/{z}/{x}/{y}.jpeg'],
        tileSize: 256,
        maxzoom: 18,
        attribution: SWISSTOPO,
      },
      ortho: {
        type: 'raster',
        url: dataUrl(ORTHO[epoch].file),
        tileSize: 256,
        attribution: `Orthofoto ${ORTHO[epoch].label}: ${SWISSTOPO} ${ORTHO[epoch].source}`,
      },
      dh: {
        type: 'raster-dem',
        url: dataUrl('dh.pmtiles'),
        tileSize: 256,
        encoding: 'terrarium',
        attribution: `DSM: ${SWISSTOPO} Rapid Mapping, swissSURFACE3D`,
      },
      aoi: { type: 'geojson', data: caseUrl('aoi.geojson') },
      dhsrc: { type: 'geojson', data: geojsonUrl('dh_source.geojson') },
      methoden: { type: 'geojson', data: geojsonUrl('methoden.geojson') },
      referenz: { type: 'geojson', data: geojsonUrl('referenz.geojson') },
      ref: { type: 'geojson', data: EMPTY },
      'ref-vertices': { type: 'geojson', data: EMPTY },
      'ref-draft': { type: 'geojson', data: EMPTY },
    },
    layers: [
      { id: 'basemap', type: 'raster', source: 'basemap', paint: { 'raster-opacity': 0.9 } },
      { id: 'ortho', type: 'raster', source: 'ortho', paint: { 'raster-fade-duration': 0 } },
      {
        id: 'dh',
        type: 'color-relief',
        source: 'dh',
        layout: { visibility: 'none' },
        paint: { 'color-relief-color': dhColorRamp(threshold), 'color-relief-opacity': 0.75 },
      },
      {
        id: 'dhsrc-2021',
        type: 'fill',
        source: 'dhsrc',
        filter: ['==', ['get', 'source'], 'swisssurface3d_2021'],
        layout: { visibility: 'none' },
        paint: { 'fill-color': '#000', 'fill-opacity': 0.12 },
      },
      {
        id: 'dhsrc-line',
        type: 'line',
        source: 'dhsrc',
        filter: ['==', ['get', 'source'], 'dsm_2025_05_19'],
        layout: { visibility: 'none' },
        paint: { 'line-color': '#111', 'line-width': 2, 'line-dasharray': [3, 2] },
      },
      {
        id: 'aoi',
        type: 'line',
        source: 'aoi',
        paint: { 'line-color': '#ffd400', 'line-width': 2.5 },
      },
      // method comparison: correct / false alarm / missed, per method
      {
        id: 'meth-fill',
        type: 'fill',
        source: 'methoden',
        layout: { visibility: 'none' },
        filter: ['==', ['get', 'methode'], 'ml'],
        paint: {
          'fill-color': ['match', ['get', 'typ'], 'richtig', METH_COLORS.richtig, 'fehlalarm', METH_COLORS.fehlalarm, METH_COLORS.verpasst],
          'fill-opacity': 0.6,
        },
      },
      {
        id: 'referenz-line',
        type: 'line',
        source: 'referenz',
        layout: { visibility: 'none' },
        paint: { 'line-color': '#fff', 'line-width': 2, 'line-dasharray': [2, 1] },
      },
      // hand-drawn reference outline (drawing tool)
      {
        id: 'ref-fill',
        type: 'fill',
        source: 'ref',
        paint: { 'fill-color': REF_COLOR, 'fill-opacity': 0.18 },
      },
      { id: 'ref-line', type: 'line', source: 'ref', paint: { 'line-color': REF_COLOR, 'line-width': 2 } },
      {
        id: 'ref-draft-line',
        type: 'line',
        source: 'ref-draft',
        filter: ['==', ['geometry-type'], 'LineString'],
        paint: { 'line-color': '#fff', 'line-width': 2, 'line-dasharray': [2, 1.5] },
      },
      {
        id: 'ref-draft-pts',
        type: 'circle',
        source: 'ref-draft',
        filter: ['==', ['geometry-type'], 'Point'],
        paint: {
          'circle-radius': ['case', ['get', 'first'], 7, 4],
          'circle-color': ['case', ['get', 'first'], '#ffd400', '#fff'],
          'circle-stroke-color': '#000',
          'circle-stroke-width': 1,
        },
      },
      {
        id: 'ref-vertices',
        type: 'circle',
        source: 'ref-vertices',
        layout: { visibility: 'none' },
        paint: { 'circle-radius': 4.5, 'circle-color': '#fff', 'circle-stroke-color': REF_COLOR, 'circle-stroke-width': 2 },
      },
    ],
  };
  // drop what the current case does not have
  const drop = [
    ...(CASE.hasDh ? [] : ['dh', 'dhsrc', 'dhsrc-2021', 'dhsrc-line']),
    ...(CASE.hasMethods ? [] : ['methoden', 'referenz', 'meth-fill', 'referenz-line']),
  ];
  for (const id of drop) delete (st.sources as Record<string, unknown>)[id];
  st.layers = st.layers.filter((l) => !drop.includes(l.id));
  return st;
}
