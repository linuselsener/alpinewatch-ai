import { useEffect, useRef, useState, useCallback } from 'react';
import * as maplibregl from 'maplibre-gl';
import type { Map as MlMap, Marker } from 'maplibre-gl';
import { Protocol } from 'pmtiles';
// MapLibre 6 loads its worker next to its own module file; after bundling we point it to Vite's copy
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url';
import { buildStyle, dhColorRamp, DATA_BOUNDS, ORTHO, type Epoch } from './style';
import { OBSERVATIONS, type Observation } from './observations';

maplibregl.setWorkerUrl(workerUrl);
const protocol = new Protocol();
maplibregl.addProtocol('pmtiles', protocol.tile);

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

  // create both maps once
  useEffect(() => {
    const opts = (container: HTMLDivElement, epoch: Epoch) =>
      new maplibregl.Map({
        container,
        style: buildStyle(epoch, 2),
        bounds: DATA_BOUNDS,
        fitBoundsOptions: { padding: 20 },
        maxBounds: [7.70, 46.34, 7.95, 46.48],
        minZoom: 11,
        maxZoom: 20,
        attributionControl: epoch === 'post' ? { compact: true } : false,
      });
    const pre = opts(preRef.current!, 'pre');
    const post = opts(postRef.current!, 'post');
    post.addControl(new maplibregl.NavigationControl({ visualizePitch: false }), 'top-right');
    post.addControl(new maplibregl.ScaleControl({ unit: 'metric' }), 'bottom-right');
    maps.current = { pre, post };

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
    return () => {
      markers.forEach((mk) => mk.remove());
      pre.remove();
      post.remove();
    };
  }, []);

  // apply layer state to both maps
  const apply = useCallback((fn: (m: MlMap) => void) => {
    for (const m of [maps.current.pre, maps.current.post]) {
      if (!m) continue;
      if (m.isStyleLoaded()) fn(m);
      else m.once('load', () => fn(m));
    }
  }, []);

  useEffect(() => apply((m) => m.setLayoutProperty('dh', 'visibility', showDh ? 'visible' : 'none')), [showDh, apply]);
  useEffect(() => apply((m) => m.setPaintProperty('dh', 'color-relief-opacity', dhOpacity)), [dhOpacity, apply]);
  useEffect(() => apply((m) => m.setPaintProperty('dh', 'color-relief-color', dhColorRamp(threshold))), [threshold, apply]);
  useEffect(
    () =>
      apply((m) => {
        for (const id of ['dhsrc-2021', 'dhsrc-line']) m.setLayoutProperty(id, 'visibility', showSrc ? 'visible' : 'none');
      }),
    [showSrc, apply],
  );
  useEffect(() => apply((m) => m.setLayoutProperty('aoi', 'visibility', showAoi ? 'visible' : 'none')), [showAoi, apply]);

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
          <p className="eyebrow">AlpineWatch AI · Fall 1</p>
          <h1>Blatten, 28. Mai 2025</h1>
          <p className="lead">
            Der Abbruch des Birchgletschers hat das Dorf Blatten im Lötschental verschüttet. Die Karte vergleicht die
            swisstopo-Befliegungen vom 19. Mai (vorher) und 30. Mai 2025 (nachher).
          </p>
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
              ? 'Links 19.05., rechts 30.05. Den Regler in der Karte ziehen.'
              : mode === 'pre'
                ? `${ORTHO.pre.label}: ${ORTHO.pre.note}`
                : `${ORTHO.post.label}: ${ORTHO.post.note}`}
          </p>
        </section>

        <section>
          <label className="check">
            <input type="checkbox" checked={showDh} onChange={(e) => setShowDh(e.target.checked)} />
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
          <label className="check">
            <input type="checkbox" checked={showAoi} onChange={(e) => setShowAoi(e.target.checked)} />
            <span>
              <strong>Untersuchungsgebiet Talboden</strong>
              <br />
              <small>1.83 km², gelb</small>
            </span>
          </label>
        </section>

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

        <footer>
          <p>
            Daten: © <a href="https://www.swisstopo.admin.ch/de/dienstleistung-rapid-mapping">swisstopo</a> Rapid Mapping
            Blatten 2025 und swissSURFACE3D, <a href="https://www.swisstopo.admin.ch/ogd-conditions">OGD-Bedingungen</a>.
            Ein DSM zeigt die Oberfläche mit Gebäuden und Bäumen, nicht das Gelände.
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
            <div className="tag left">19.05.2025 · vorher</div>
            <div className="tag right">30.05.2025 · nachher</div>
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
        {mode !== 'swipe' && <div className="tag single">{mode === 'pre' ? '19.05.2025 · vorher' : '30.05.2025 · nachher'}</div>}
      </main>
    </div>
  );
}
