import { useEffect, useState } from 'react';
import { METH_COLORS, geojsonUrl } from './style';

export type Method = 'none' | 'dsm_diff' | 'ortho_change' | 'ml';

interface Score {
  label: string;
  iou: number;
  precision: number;
  recall: number;
  area_det_m2: number;
  area_ref_m2: number;
}
type Figures = Record<'talboden' | 'gesamt', Record<string, Score>>;

const SHORT: Record<Exclude<Method, 'none'>, string> = { dsm_diff: 'Höhe', ortho_change: 'Farbe', ml: 'ML' };
const ABOUT: Record<Exclude<Method, 'none'>, string> = {
  dsm_diff: 'Die Oberfläche ist um mindestens 2 m höher geworden. Verpasst Schutt dort, wo vorher Häuser und Wald standen.',
  ortho_change:
    'Die Farbe hat sich zwischen den beiden Orthofotos stark verändert (Schwelle automatisch). Findet jede Veränderung, auch Schatten und Schnee.',
  ml: 'Ein Klassifikator (Gradient Boosting) lernt aus Farbe, Textur, Neigung und Höhendifferenz. Jedes Gebiet wurde von einem Modell bewertet, das es beim Lernen nie gesehen hat.',
};

const pct = (v: number) => `${Math.round(v * 100)} %`;
const ha = (m2: number) => Math.round(m2 / 1e4).toLocaleString('de-CH');

interface Props {
  method: Method;
  setMethod: (m: Method) => void;
  disabled: boolean;
}

export default function MethodsPanel({ method, setMethod, disabled }: Props) {
  const [fig, setFig] = useState<Figures | null>(null);
  useEffect(() => {
    fetch(geojsonUrl('methoden.json'))
      .then((r) => r.json())
      .then(setFig)
      .catch(() => setFig(null));
  }, []);

  return (
    <section>
      <h2>Methodenvergleich</h2>
      {disabled ? (
        <p className="hint" style={{ marginTop: 0 }}>
          Beim Zeichnen ausgeblendet, damit die Ergebnisse deine Referenz nicht beeinflussen.
        </p>
      ) : (
        <>
          <div className="seg four" role="radiogroup" aria-label="Methode">
            {(['none', 'dsm_diff', 'ortho_change', 'ml'] as Method[]).map((m) => (
              <button key={m} role="radio" aria-checked={method === m} className={method === m ? 'on' : ''} onClick={() => setMethod(m)}>
                {m === 'none' ? 'Aus' : SHORT[m]}
              </button>
            ))}
          </div>
          {method === 'none' ? (
            <p className="hint">
              Drei Methoden suchen die Ablagerung automatisch. Gemessen werden sie an Linus’ handgezeichneter Referenz.
            </p>
          ) : (
            <>
              <p className="hint">{ABOUT[method]}</p>
              <div className="meth-legend">
                <span><i style={{ background: METH_COLORS.richtig }} /> richtig erkannt</span>
                <span><i style={{ background: METH_COLORS.fehlalarm }} /> Fehlalarm</span>
                <span><i style={{ background: METH_COLORS.verpasst }} /> verpasst</span>
                <span><i className="dash" /> Referenz</span>
              </div>
              {fig && (
                <table className="scores">
                  <thead>
                    <tr>
                      <th />
                      <th title="Überlappung geteilt durch Vereinigung">IoU</th>
                      <th title="Anteil der erkannten Fläche, der stimmt">Präzision</th>
                      <th title="Anteil der Ablagerung, der gefunden wird">Trefferquote</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(['gesamt', 'talboden'] as const).map((a) => {
                      const s = fig[a][method];
                      return (
                        <tr key={a}>
                          <th>{a === 'gesamt' ? 'ganzes Gebiet' : 'Talboden'}</th>
                          <td>{s.iou.toFixed(2)}</td>
                          <td>{pct(s.precision)}</td>
                          <td>{pct(s.recall)}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              )}
              {fig && (
                <p className="hint">
                  Ganzes Gebiet: {ha(fig.gesamt[method].area_det_m2)} ha erkannt, Referenz {ha(fig.gesamt[method].area_ref_m2)} ha.
                </p>
              )}
              {method === 'ml' && (
                <p className="hint note">
                  Die Referenz wurde auf demselben Orthofoto gezeichnet, aus dem das Modell lernt. Es ahmt also vor allem
                  die Zeichnung nach. Ob es auch anderswo funktioniert, zeigt erst ein zweites Ereignis.
                </p>
              )}
            </>
          )}
        </>
      )}
    </section>
  );
}
