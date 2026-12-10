// Reference outline drawn by hand in the viewer: data model, storage, GeoJSON export/import.
import type { FeatureCollection, Feature, Polygon } from 'geojson';
import { CASE } from './cases';

export type Klasse = 'ablagerung' | 'unsicher';
export type LngLat = [number, number];

export interface RefPolygon {
  id: string;
  klasse: Klasse;
  ring: LngLat[]; // open ring (first vertex not repeated)
}

export const KLASSEN: Record<Klasse, { label: string; color: string; hint: string }> = {
  ablagerung: { label: 'Ablagerung', color: '#00e5ff', hint: CASE.ref.eventHint },
  unsicher: { label: 'Unsicher', color: '#ff4fd8', hint: 'nicht eindeutig, wird nicht bewertet' },
};

const STORE = CASE.ref.store;

export const newId = () => Math.random().toString(36).slice(2, 10);

/** Whether anything was ever stored for this case (an empty list counts: the user cleared it). */
export function hasStored(): boolean {
  try {
    return localStorage.getItem(STORE) != null;
  } catch {
    return false;
  }
}

export function loadStored(): { polys: RefPolygon[]; autor: string } {
  try {
    const raw = localStorage.getItem(STORE);
    if (raw) {
      const v = JSON.parse(raw);
      if (Array.isArray(v.polys)) return { polys: v.polys, autor: v.autor ?? '' };
    }
  } catch {
    /* private mode or broken data: start empty */
  }
  return { polys: [], autor: '' };
}

export function store(polys: RefPolygon[], autor: string) {
  try {
    // Never create an empty entry on a first visit: it would count as "cleared" and hide a draft shipped later.
    if (!polys.length && !autor && localStorage.getItem(STORE) == null) return;
    localStorage.setItem(STORE, JSON.stringify({ polys, autor }));
  } catch {
    /* ignore */
  }
}

/** Area in m², local equirectangular projection (about 1 % off at this latitude; only for display). */
export function areaM2(ring: LngLat[]): number {
  if (ring.length < 3) return 0;
  const lat0 = (ring.reduce((s, p) => s + p[1], 0) / ring.length) * (Math.PI / 180);
  const kx = 111320 * Math.cos(lat0);
  const ky = 110574;
  let a = 0;
  for (let i = 0; i < ring.length; i++) {
    const [x1, y1] = ring[i];
    const [x2, y2] = ring[(i + 1) % ring.length];
    a += x1 * kx * (y2 * ky) - x2 * kx * (y1 * ky);
  }
  return Math.abs(a) / 2;
}

const closed = (ring: LngLat[]) => [...ring, ring[0]];

/** GeoJSON shown on the map. */
export function polysToGeoJSON(polys: RefPolygon[]): FeatureCollection {
  return {
    type: 'FeatureCollection',
    features: polys
      .filter((p) => p.ring.length >= 3)
      .map((p) => ({
        type: 'Feature',
        properties: { id: p.id, klasse: p.klasse },
        geometry: { type: 'Polygon', coordinates: [closed(p.ring)] },
      })),
  };
}

export function verticesGeoJSON(polys: RefPolygon[]): FeatureCollection {
  return {
    type: 'FeatureCollection',
    features: polys.flatMap((p) =>
      p.ring.map((c, i) => ({
        type: 'Feature' as const,
        properties: { id: p.id, idx: i, klasse: p.klasse },
        geometry: { type: 'Point' as const, coordinates: c },
      })),
    ),
  };
}

export function draftGeoJSON(draft: LngLat[], cursor: LngLat | null): FeatureCollection {
  const line = cursor ? [...draft, cursor] : draft;
  const feats: Feature[] = draft.map((c, i) => ({
    type: 'Feature',
    properties: { first: i === 0 },
    geometry: { type: 'Point', coordinates: c },
  }));
  if (line.length >= 2) feats.push({ type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: line } });
  return { type: 'FeatureCollection', features: feats };
}

/** File for the comparison pipeline (pipeline/compare_methods.py). WGS84 coordinates. */
export function exportFile(polys: RefPolygon[], autor: string): string {
  const erstellt = new Date().toISOString().slice(0, 19) + 'Z';
  const fc = {
    type: 'FeatureCollection',
    name: CASE.ref.file.replace('.geojson', ''),
    features: polys
      .filter((p) => p.ring.length >= 3)
      .map((p) => ({
        type: 'Feature',
        properties: {
          klasse: p.klasse,
          autor: autor || null,
          erstellt,
          flaeche_m2: Math.round(areaM2(p.ring)),
          quelle: CASE.ref.quelle,
        },
        geometry: { type: 'Polygon', coordinates: [closed(p.ring.map(([x, y]) => [+x.toFixed(7), +y.toFixed(7)] as LngLat))] },
      })),
  };
  return JSON.stringify(fc, null, 1);
}

/** Read polygons back from a GeoJSON file (our own export, or one from QGIS in WGS84). */
export function importFile(text: string): RefPolygon[] {
  const fc = JSON.parse(text);
  const feats: Feature[] = fc.type === 'FeatureCollection' ? fc.features : fc.type === 'Feature' ? [fc] : [];
  const out: RefPolygon[] = [];
  for (const f of feats) {
    const k = String((f.properties as Record<string, unknown> | null)?.klasse ?? 'ablagerung').toLowerCase();
    const klasse: Klasse = k === 'unsicher' ? 'unsicher' : 'ablagerung';
    const g = f.geometry;
    const polys: Polygon['coordinates'][] = g?.type === 'Polygon' ? [g.coordinates] : g?.type === 'MultiPolygon' ? g.coordinates : [];
    for (const coords of polys) {
      const ring = coords[0].map((c) => [c[0], c[1]] as LngLat);
      if (ring.length > 1 && ring[0][0] === ring.at(-1)![0] && ring[0][1] === ring.at(-1)![1]) ring.pop();
      if (Math.abs(ring[0]?.[0] ?? 0) > 180) throw new Error('Koordinaten sind nicht in WGS84 (Längen-/Breitengrad). In QGIS als EPSG:4326 exportieren.');
      if (ring.length >= 3) out.push({ id: newId(), klasse, ring });
    }
  }
  return out;
}
