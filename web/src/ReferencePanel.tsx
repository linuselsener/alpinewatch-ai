import { useRef, useState } from 'react';
import { CASE } from './cases';
import { KLASSEN, areaM2, exportFile, importFile, type Klasse, type RefPolygon } from './reference';

interface Props {
  polys: RefPolygon[];
  setPolys: (f: (p: RefPolygon[]) => RefPolygon[]) => void;
  drawing: boolean;
  setDrawing: (v: boolean) => void;
  klasse: Klasse;
  setKlasse: (k: Klasse) => void;
  draftLen: number;
  onFinish: () => void;
  autor: string;
  setAutor: (s: string) => void;
  showRef: boolean;
  setShowRef: (v: boolean) => void;
  onZoom: (p: RefPolygon) => void;
}

const ha = (m2: number) => (m2 / 1e4).toLocaleString('de-CH', { maximumFractionDigits: 1, minimumFractionDigits: 1 });
const ANLEITUNG = 'https://github.com/linuselsener/alpinewatch-ai/blob/main/referenz/README.md';

export default function ReferencePanel(p: Props) {
  const fileRef = useRef<HTMLInputElement>(null);
  const [confirmClear, setConfirmClear] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  const total = (k: Klasse) => p.polys.filter((x) => x.klasse === k).reduce((s, x) => s + areaM2(x.ring), 0);

  const download = () => {
    const blob = new Blob([exportFile(p.polys, p.autor)], { type: 'application/geo+json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = CASE.ref.file;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  };

  const load = async (f: File) => {
    try {
      const polys = importFile(await f.text());
      if (!polys.length) throw new Error('Keine Flächen (Polygone) in der Datei gefunden.');
      p.setPolys((old) => [...old, ...polys]);
      setMsg(`${polys.length} Fläche(n) geladen.`);
    } catch (e) {
      setMsg(`Datei konnte nicht gelesen werden: ${(e as Error).message}`);
    }
  };

  return (
    <section className="refsec">
      <h2>Referenz-Umriss</h2>
      {!p.drawing ? (
        <>
          <p className="hint" style={{ marginTop: 0 }}>
            Zeichne ein, wo nach dem Ereignis ({CASE.ortho.post.label}) Ablagerung liegt. An dieser Referenz werden danach
            die Erkennungsmethoden gemessen. <a href={ANLEITUNG} target="_blank" rel="noopener">Kartieranleitung</a>
            {CASE.ref.draftNote && p.polys.length > 0 && (
              <>
                <br />
                {CASE.ref.draftNote}
              </>
            )}
          </p>
          <button className="btn primary" onClick={() => p.setDrawing(true)}>
            {p.polys.length ? 'Weiter zeichnen' : 'Referenz zeichnen'}
          </button>
        </>
      ) : (
        <div className="drawbox">
          <div className="seg two" role="radiogroup" aria-label="Klasse">
            {(Object.keys(KLASSEN) as Klasse[]).map((k) => (
              <button key={k} role="radio" aria-checked={p.klasse === k} className={p.klasse === k ? 'on' : ''} onClick={() => p.setKlasse(k)}>
                <span className="dot" style={{ background: KLASSEN[k].color }} /> {KLASSEN[k].label}
              </button>
            ))}
          </div>
          <p className="hint">{KLASSEN[p.klasse].hint}</p>
          <ul className="steps">
            <li><b>Klick</b> setzt einen Punkt.</li>
            <li><b>Doppelklick</b>, <kbd>Enter</kbd> oder Klick auf den gelben Startpunkt schliesst die Fläche.</li>
            <li><kbd>⌫</kbd> nimmt den letzten Punkt zurück, <kbd>Esc</kbd> bricht die Fläche ab.</li>
            <li>Punkte fertiger Flächen kannst du <b>ziehen</b>; <b>Rechtsklick</b> löscht einen Punkt.</li>
          </ul>
          <p className="hint note">
            Die Höhendifferenz ist beim Zeichnen ausgeblendet. So bleibt deine Referenz unabhängig von der DSM-Methode, die
            sie später bewerten soll.
          </p>
          <div className="row">
            {p.draftLen >= 3 && (
              <button className="btn" onClick={p.onFinish}>
                Fläche schliessen
              </button>
            )}
            <button className="btn primary" onClick={() => p.setDrawing(false)}>
              Fertig
            </button>
          </div>
        </div>
      )}

      {p.polys.length > 0 && (
        <>
          <ol className="reflist">
            {p.polys.map((x, i) => (
              <li key={x.id}>
                <button className="name" onClick={() => p.onZoom(x)} title="Hinzoomen">
                  <span className="dot" style={{ background: KLASSEN[x.klasse].color }} />
                  Fläche {i + 1} · {ha(areaM2(x.ring))} ha
                </button>
                <button
                  className="mini"
                  title="Klasse wechseln"
                  onClick={() =>
                    p.setPolys((ps) => ps.map((y) => (y.id === x.id ? { ...y, klasse: y.klasse === 'ablagerung' ? 'unsicher' : 'ablagerung' } : y)))
                  }
                >
                  {KLASSEN[x.klasse].label}
                </button>
                <button className="mini" title="Fläche löschen" aria-label={`Fläche ${i + 1} löschen`} onClick={() => p.setPolys((ps) => ps.filter((y) => y.id !== x.id))}>
                  ×
                </button>
              </li>
            ))}
          </ol>
          <p className="hint">
            Ablagerung {ha(total('ablagerung'))} ha
            {total('unsicher') > 0 && <> · unsicher {ha(total('unsicher'))} ha</>}
          </p>
          <label className="check" style={{ margin: '8px 0 0' }}>
            <input type="checkbox" checked={p.showRef} onChange={(e) => p.setShowRef(e.target.checked)} />
            <span>Referenz auf der Karte zeigen</span>
          </label>
        </>
      )}

      <label className="field">
        <span>Gezeichnet von</span>
        <input value={p.autor} onChange={(e) => p.setAutor(e.target.value)} placeholder="Name (kommt in die Datei)" />
      </label>
      <div className="row">
        <button className="btn" disabled={!p.polys.length} onClick={download}>
          GeoJSON herunterladen
        </button>
        <button className="btn" onClick={() => fileRef.current?.click()}>
          Datei laden
        </button>
        <input
          ref={fileRef}
          type="file"
          accept=".geojson,.json,application/geo+json,application/json"
          hidden
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) load(f);
            e.target.value = '';
          }}
        />
      </div>
      {p.polys.length > 0 &&
        (confirmClear ? (
          <div className="row">
            <span className="hint" style={{ margin: 0 }}>Alle Flächen löschen?</span>
            <button className="btn danger" onClick={() => { p.setPolys(() => []); setConfirmClear(false); }}>Ja, löschen</button>
            <button className="btn" onClick={() => setConfirmClear(false)}>Nein</button>
          </div>
        ) : (
          <button className="linkbtn" onClick={() => setConfirmClear(true)}>Alles löschen</button>
        ))}
      {msg && <p className="hint">{msg}</p>}
      <p className="hint">Wird automatisch in diesem Browser gespeichert. Für die Auswertung die Datei herunterladen.</p>
    </section>
  );
}
