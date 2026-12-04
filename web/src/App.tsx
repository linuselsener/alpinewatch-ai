import { useEffect, useRef, useState, useCallback } from 'react';
import * as maplibregl from 'maplibre-gl';
import type { Map as MlMap, Marker, GeoJSONSource, MapMouseEvent } from 'maplibre-gl';
import { Protocol } from 'pmtiles';
// MapLibre 6 loads its worker next to its own module file; after bundling we point it to Vite's copy
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url';
import { buildStyle, dhColorRamp, DATA_BOUNDS, ORTHO, type Epoch } from './style';
import type { Observation } from './observations';
import { CASE, CASES } from './cases';
import ReferencePanel from './ReferencePanel';
import MethodsPanel, { type Method } from './MethodsPanel';
import {
  draftGeoJSON,
  hasStored,
  importFile,
  loadStored,
  newId,
  polysToGeoJSON,
  store,
  verticesGeoJSON,
  type Klasse,
  type LngLat,
  type RefPolygon,
} from './reference';

maplibregl.setWorkerUrl(workerUrl);
const protocol = new Protocol();
maplibregl.addProtocol('pmtiles', protocol.tile);
const loadedMaps = new WeakSet<MlMap>();
const OBSERVATIONS = CASE.observations;
const PRE_TAG = `${CASE.ortho.pre.label} · vorher`;
document.title = `AlpineWatch AI – ${CASE.nav}`;
const POST_TAG = `${CASE.ortho.post.label} · nachher`;

/** show/hide a layer if this case has it */
function setVis(m: MlMap, id: string, on: boolean) {
  if (m.getLayer(id)) m.setLayoutProperty(id, 'visibility', on ? 'visible' : 'none');
}

type Mode = 'pre' | 'swipe' | 'post';

function markerEl(o: Observation) {
  const el = document.createElement('button');
  el.className = 'obs-marker';
  el.textContent = String(o.id);
  el.title = o.title;
  el.setAttribute('aria-label', `Beobachtung ${o.id}: ${o.title}`);
  return el;
}

export default function App() {
  const preRef = useRef<HTMLDivElement>(null);
  const postRef = useRef<HTMLDivElement>(null);
  const wrapRef = useRef<HTMLDivElement>(null);
  const maps = useRef<{ pre?: MlMap; post?: MlMap }>({});

  const [mode, setMode] = useState<Mode>('swipe');
  const [swipe, setSwipe] = useState(0.5);
  const [showDh, setShowDh] = useState(false);
  const [dhOpacity, setDhOpacity] = useState(0.75);
  const [threshold, setThreshold] = useState(2);
  const [showSrc, setShowSrc] = useState(false);
  const [showAoi, setShowAoi] = useState(true);
  const [active, setActive] = useState<number | null>(null);
  const [panelOpen, setPanelOpen] = useState(true);

  // reference outline (drawn by hand)
  const [refPolys, setRefPolys] = useState<RefPolygon[]>(() => loadStored().polys);
  const [autor, setAutor] = useState(() => loadStored().autor);
  const [drawing, setDrawing] = useState(false);
  const [drawKlasse, setDrawKlasse] = useState<Klasse>('ablagerung');
  const [draft, setDraft] = useState<LngLat[]>([]);
  const [cursor, setCursor] = useState<LngLat | null>(null);
  const [showRef, setShowRef] = useState(true);
  const [method, setMethod] = useState<Method>('none');
  const live = useRef({ drawing, draft, drawKlasse });
  live.current = { drawing, draft, drawKlasse };
  const suppressClick = useRef(false);

  // a case may ship a draft outline: load it once, as long as nothing was stored for this case
  useEffect(() => {
    if (!CASE.ref.draft || hasStored()) return;
    fetch(new URL(`data/${CASE.ref.draft}`, document.baseURI).href)
      .then((r) => r.text())
      .then((t) => {
        const polys = importFile(t);
        if (polys.length) setRefPolys((old) => (old.length ? old : polys));
      })
      .catch(() => undefined);
  }, []);

  const finishDraft = useCallback(() => {
    const { draft: d, drawKlasse: k } = live.current;
    // a double click also fires two clicks: drop vertices that sit on top of each other
    const ring = d.filter((c, i) => i === 0 || Math.hypot(c[0] - d[i - 1][0], c[1] - d[i - 1][1]) > 2e-6);
    if (ring.length >= 3) setRefPolys((ps) => [...ps, { id: newId(), klasse: k, ring }]);
    setDraft([]);
    setCursor(null);
  }, []);

  // create both maps once
  useEffect(() => {
    const opts = (container: HTMLDivElement, epoch: Epoch) =>
      new maplibregl.Map({
        container,
        style: buildStyle(epoch, 2),
        bounds: DATA_BOUNDS,
        fitBoundsOptions: { padding: 20 },
        maxBounds: CASE.maxBounds,
        minZoom: 11,
        maxZoom: 20,
        attributionControl: epoch === 'post' ? { compact: true } : false,
      });
    const pre = opts(preRef.current!, 'pre');
    const post = opts(postRef.current!, 'post');
    post.addControl(new maplibregl.NavigationControl({ visualizePitch: false }), 'top-right');
    post.addControl(new maplibregl.ScaleControl({ unit: 'metric' }), 'bottom-right');
    maps.current = { pre, post };
    for (const m of [pre, post]) m.once('load', () => loadedMaps.add(m));

    // keep cameras in sync
    let syncing = false;
    const sync = (from: MlMap, to: MlMap) => () => {
      if (syncing) return;
      syncing = true;
      to.jumpTo({ center: from.getCenter(), zoom: from.getZoom(), bearing: from.getBearing(), pitch: from.getPitch() });
      syncing = false;
    };
    pre.on('move', sync(pre, post));
    post.on('move', sync(post, pre));

    // numbered markers on both maps (each map is clipped separately)
    const markers: Marker[] = [];
    for (const m of [pre, post]) {
      for (const o of OBSERVATIONS) {
        const el = markerEl(o);
        el.addEventListener('click', (e) => {
          e.stopPropagation();
          setActive(o.id);
        });
        markers.push(new maplibregl.Marker({ element: el }).setLngLat(o.lngLat).addTo(m));
      }
    }
    // drawing the reference outline (both maps: in swipe mode each one gets the clicks on its side)
    const ll = (e: MapMouseEvent): LngLat => [e.lngLat.lng, e.lngLat.lat];
    for (const m of [pre, post]) {
      m.on('click', (e) => {
        const s = live.current;
        if (!s.drawing || suppressClick.current) return;
        if (s.draft.length >= 3) {
          const p0 = m.project(s.draft[0] as [number, number]);
          if (Math.hypot(p0.x - e.point.x, p0.y - e.point.y) < 10) return finishDraft();
        }
        setDraft((d) => [...d, ll(e)]);
      });
      m.on('dblclick', (e) => {
        if (!live.current.drawing) return;
        e.preventDefault();
        finishDraft();
      });
      m.on('mousemove', (e) => {
        if (live.current.drawing && live.current.draft.length) setCursor(ll(e));
      });
      // drag vertices of finished polygons
      m.on('mousedown', 'ref-vertices', (e) => {
        if (!live.current.drawing || live.current.draft.length) return;
        const f = e.features?.[0];
        if (!f) return;
        e.preventDefault();
        const { id, idx } = f.properties as { id: string; idx: number };
        m.getCanvas().style.cursor = 'grabbing';
        const move = (ev: MapMouseEvent) =>
          setRefPolys((ps) => ps.map((p) => (p.id === id ? { ...p, ring: p.ring.map((c, i) => (i === idx ? ll(ev) : c)) } : p)));
        m.on('mousemove', move);
        m.once('mouseup', () => {
          m.off('mousemove', move);
          m.getCanvas().style.cursor = 'crosshair';
          suppressClick.current = true;
          setTimeout(() => (suppressClick.current = false), 0);
        });
      });
      m.on('contextmenu', 'ref-vertices', (e) => {
        if (!live.current.drawing) return;
        const f = e.features?.[0];
        if (!f) return;
        e.preventDefault();
        const { id, idx } = f.properties as { id: string; idx: number };
        setRefPolys((ps) => ps.map((p) => (p.id === id && p.ring.length > 3 ? { ...p, ring: p.ring.filter((_, i) => i !== idx) } : p)));
      });
      m.on('mouseenter', 'ref-vertices', () => live.current.drawing && (m.getCanvas().style.cursor = 'grab'));
      m.on('mouseleave', 'ref-vertices', () => live.current.drawing && (m.getCanvas().style.cursor = 'crosshair'));
    }

    return () => {
      markers.forEach((mk) => mk.remove());
      pre.remove();
      post.remove();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // apply layer state to both maps
  const apply = useCallback((fn: (m: MlMap) => void) => {
    for (const m of [maps.current.pre, maps.current.post]) {
      if (!m) continue;
      // isStyleLoaded() is also false while tiles are loading, and 'load' fires only once: track it ourselves
      if (loadedMaps.has(m)) fn(m);
      else m.once('load', () => fn(m));
    }
  }, []);

  useEffect(() => apply((m) => setVis(m, 'dh', showDh)), [showDh, apply]);
  useEffect(() => apply((m) => m.getLayer('dh') && m.setPaintProperty('dh', 'color-relief-opacity', dhOpacity)), [dhOpacity, apply]);
  useEffect(
    () => apply((m) => m.getLayer('dh') && m.setPaintProperty('dh', 'color-relief-color', dhColorRamp(threshold))),
    [threshold, apply],
  );
  useEffect(
    () =>
      apply((m) => {
        for (const id of ['dhsrc-2021', 'dhsrc-line']) setVis(m, id, showSrc);
      }),
    [showSrc, apply],
  );
  useEffect(() => apply((m) => setVis(m, 'aoi', showAoi)), [showAoi, apply]);

  // reference outline -> map sources
  const setData = useCallback(
    (src: string, data: GeoJSON.FeatureCollection) => apply((m) => (m.getSource(src) as GeoJSONSource | undefined)?.setData(data)),
    [apply],
  );
  useEffect(() => {
    setData('ref', polysToGeoJSON(refPolys));
    setData('ref-vertices', verticesGeoJSON(refPolys));
    store(refPolys, autor);
  }, [refPolys, autor, setData]);
  useEffect(() => setData('ref-draft', draftGeoJSON(draft, cursor)), [draft, cursor, setData]);
  useEffect(
    () =>
      apply((m) => {
        const vis = showRef || drawing ? 'visible' : 'none';
        m.setLayoutProperty('ref-fill', 'visibility', vis);
        m.setLayoutProperty('ref-line', 'visibility', vis);
        m.setLayoutProperty('ref-vertices', 'visibility', drawing ? 'visible' : 'none');
        m.getCanvas().style.cursor = drawing ? 'crosshair' : '';
        if (drawing) m.doubleClickZoom.disable();
        else m.doubleClickZoom.enable();
      }),
    [drawing, showRef, apply],
  );
  // method comparison layer (hidden while drawing, so it cannot steer the reference)
  useEffect(
    () =>
      apply((m) => {
        const on = method !== 'none' && !drawing;
        setVis(m, 'meth-fill', on);
        setVis(m, 'referenz-line', on);
        if (on && m.getLayer('meth-fill')) m.setFilter('meth-fill', ['==', ['get', 'methode'], method]);
      }),
    [method, drawing, apply],
  );

  // entering draw mode: hide the DSM difference (keeps the reference independent of the DSM method)
  useEffect(() => {
    if (drawing) {
      setShowDh(false);
      setActive(null);
    } else {
      setDraft([]);
      setCursor(null);
    }
  }, [drawing]);
  useEffect(() => {
    if (!drawing) return;
    const onKey = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement)?.closest('input, textarea')) return;
      if (e.key === 'Enter') finishDraft();
      else if (e.key === 'Escape') {
        setDraft([]);
        setCursor(null);
      } else if (e.key === 'Backspace' || (e.key === 'z' && (e.ctrlKey || e.metaKey))) {
        e.preventDefault();
        setDraft((d) => d.slice(0, -1));
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [drawing, finishDraft]);

  const zoomTo = (p: RefPolygon) => {
    const xs = p.ring.map((c) => c[0]);
    const ys = p.ring.map((c) => c[1]);
    maps.current.post?.fitBounds([Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)], { padding: 60, maxZoom: 18 });
  };

  // fly to active observation (its text is shown in a card that is not clipped by the swipe)
  useEffect(() => {
    const post = maps.current.post;
    if (!post || active == null) return;
    const o = OBSERVATIONS.find((x) => x.id === active)!;
    post.flyTo({ center: o.lngLat, zoom: o.zoom, essential: true });
    if (o.id === 5) setShowSrc(true);
    else if (!showDh) setShowDh(true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [active]);

  // resize maps when the panel toggles
  useEffect(() => {
    const t = setTimeout(() => {
      maps.current.pre?.resize();
      maps.current.post?.resize();
    }, 220);
    return () => clearTimeout(t);
  }, [panelOpen]);

  // swipe handle dragging
  const dragging = useRef(false);
  const onPointer = (e: React.PointerEvent) => {
    if (!dragging.current || !wrapRef.current) return;
    const r = wrapRef.current.getBoundingClientRect();
    setSwipe(Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)));
  };

  const activeObs = OBSERVATIONS.find((o) => o.id === active);

  const clip =
    mode === 'pre' ? 'inset(0 0 0 100%)' : mode === 'post' ? 'none' : `inset(0 0 0 ${(swipe * 100).toFixed(3)}%)`;

  return (
    <div className={`app ${panelOpen ? '' : 'panel-closed'}`}>
      <aside className="panel" aria-label="Steuerung">
        <header>
          <nav className="cases" aria-label="Fall wählen">
            {Object.values(CASES).map((c) => (
              <a key={c.id} href={`?fall=${c.id}`} aria-current={c.id === CASE.id ? 'page' : undefined} className={c.id === CASE.id ? 'on' : ''}>
                {c.nav}
              </a>
            ))}
          </nav>
          <p className="eyebrow">{CASE.eyebrow}</p>
          <h1>{CASE.title}</h1>
          <p className="lead">{CASE.lead}</p>
        </header>

        <section>
          <h2>Orthofoto</h2>
          <div className="seg" role="radiogroup" aria-label="Orthofoto">
            {(
              [
                ['pre', 'Vorher'],
                ['swipe', 'Vergleich'],
                ['post', 'Nachher'],
              ] as [Mode, string][]
            ).map(([k, l]) => (
              <button key={k} role="radio" aria-checked={mode === k} className={mode === k ? 'on' : ''} onClick={() => setMode(k)}>
                {l}
              </button>
            ))}
          </div>
          <p className="hint">
            {mode === 'swipe'
              ? `Links ${ORTHO.pre.label}, rechts ${ORTHO.post.label}. Den Regler in der Karte ziehen.`
              : mode === 'pre'
                ? `${ORTHO.pre.label}: ${ORTHO.pre.note}`
                : `${ORTHO.post.label}: ${ORTHO.post.note}`}
          </p>
        </section>

        <section>
          {CASE.hasDh && (
          <>
          <label className="check">
            <input type="checkbox" checked={showDh} disabled={drawing} onChange={(e) => setShowDh(e.target.checked)} />
            <span>
              <strong>Höhendifferenz (DSM)</strong>
              <br />
              <small>30.05. minus 19.05. (Norden: minus 2021)</small>
            </span>
          </label>
          {showDh && (
            <div className="sub">
              <div className="legend" aria-hidden="true">
                <div className="ramp" />
                <div className="ticks">
                  <span>−30</span>
                  <span>−10</span>
                  <span>0</span>
                  <span>+10</span>
                  <span>+30 m</span>
                </div>
                <div className="ticks names">
                  <span>tiefer (Abtrag, Waldverlust)</span>
                  <span>höher (Ablagerung, See)</span>
                </div>
              </div>
              <label className="slider">
                <span>
                  Ausblenden unter ±{threshold.toFixed(1)} m
                </span>
                <input type="range" min={0} max={8} step={0.5} value={threshold} onChange={(e) => setThreshold(+e.target.value)} />
              </label>
              <p className="hint">Unter etwa 2 m ist die Differenz Rauschen (Streuung in stabilen Flächen: 1.0 m).</p>
              <label className="slider">
                <span>Deckkraft {Math.round(dhOpacity * 100)} %</span>
                <input type="range" min={0.1} max={1} step={0.05} value={dhOpacity} onChange={(e) => setDhOpacity(+e.target.value)} />
              </label>
            </div>
          )}
          <label className="check">
            <input type="checkbox" checked={showSrc} onChange={(e) => setShowSrc(e.target.checked)} />
            <span>
              <strong>Abdeckung Vorher-DSM</strong>
              <br />
              <small>Gestrichelt: DSM 19.05.; grau: nur swissSURFACE3D 2021</small>
            </span>
          </label>
          </>
          )}
          <label className="check">
            <input type="checkbox" checked={showAoi} onChange={(e) => setShowAoi(e.target.checked)} />
            <span>
              <strong>{CASE.aoi.label}</strong>
              <br />
              <small>{CASE.aoi.note}</small>
            </span>
          </label>
        </section>

        {CASE.hasMethods && <MethodsPanel method={method} setMethod={setMethod} disabled={drawing} />}

        <ReferencePanel
          polys={refPolys}
          setPolys={setRefPolys}
          drawing={drawing}
          setDrawing={setDrawing}
          klasse={drawKlasse}
          setKlasse={setDrawKlasse}
          draftLen={draft.length}
          onFinish={finishDraft}
          autor={autor}
          setAutor={setAutor}
          showRef={showRef}
          setShowRef={setShowRef}
          onZoom={zoomTo}
        />

        {OBSERVATIONS.length > 0 && (
        <section>
          <h2>Beobachtungen</h2>
          <ol className="obs">
            {OBSERVATIONS.map((o) => (
              <li key={o.id}>
                <button className={active === o.id ? 'on' : ''} onClick={() => setActive(o.id)}>
                  <span className="num">{o.id}</span>
                  <span>{o.title}</span>
                </button>
              </li>
            ))}
          </ol>
        </section>
        )}

        <footer>
          <p>
            Daten: © <a href="https://www.swisstopo.admin.ch/">swisstopo</a> {CASE.footer},{' '}
            <a href="https://www.swisstopo.admin.ch/ogd-conditions">OGD-Bedingungen</a>.
            {CASE.hasDh && ' Ein DSM zeigt die Oberfläche mit Gebäuden und Bäumen, nicht das Gelände.'}
          </p>
        </footer>
      </aside>

      <button className="panel-toggle" onClick={() => setPanelOpen((v) => !v)} aria-expanded={panelOpen}>
        {panelOpen ? '‹ Panel' : '› Panel'}
      </button>

      <main
        className="maps"
        ref={wrapRef}
        onPointerMove={onPointer}
        onPointerUp={() => (dragging.current = false)}
        onPointerLeave={() => (dragging.current = false)}
      >
        <div ref={preRef} className="map" />
        <div ref={postRef} className="map top" style={{ clipPath: clip }} />
        {mode === 'swipe' && (
          <>
            <div
              className="swipe"
              style={{ left: `${swipe * 100}%` }}
              onPointerDown={(e) => {
                dragging.current = true;
                (e.target as HTMLElement).setPointerCapture?.(e.pointerId);
              }}
              onPointerMove={onPointer}
              onPointerUp={() => (dragging.current = false)}
              role="slider"
              aria-label="Vergleichsregler"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={Math.round(swipe * 100)}
              tabIndex={0}
              onKeyDown={(e) => {
                if (e.key === 'ArrowLeft') setSwipe((s) => Math.max(0, s - 0.02));
                if (e.key === 'ArrowRight') setSwipe((s) => Math.min(1, s + 0.02));
              }}
            >
              <div className="knob">⇔</div>
            </div>
            <div className="tag left">{PRE_TAG}</div>
            <div className="tag right">{POST_TAG}</div>
          </>
        )}
        {activeObs && (
          <div className="obs-card" role="dialog" aria-label={activeObs.title}>
            <button className="close" onClick={() => setActive(null)} aria-label="Schliessen">
              ×
            </button>
            <h3>
              <span className="num">{activeObs.id}</span> {activeObs.title}
            </h3>
            <p>{activeObs.text}</p>
            <div className="nav">
              <button disabled={activeObs.id === 1} onClick={() => setActive(activeObs.id - 1)}>‹ Zurück</button>
              <span>
                {activeObs.id} / {OBSERVATIONS.length}
              </span>
              <button disabled={activeObs.id === OBSERVATIONS.length} onClick={() => setActive(activeObs.id + 1)}>Weiter ›</button>
            </div>
          </div>
        )}
        {mode !== 'swipe' && <div className="tag single">{mode === 'pre' ? PRE_TAG : POST_TAG}</div>}
      </main>
    </div>
  );
}
