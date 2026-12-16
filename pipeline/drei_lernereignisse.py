"""Brienz as a third learning event: does the model learn "new debris on old debris"?

Background (results/muster_merkmal/RESULTATE.md): with the pattern features the model from Blatten + Fontana
stopped flagging old debris in Brienz, but also missed the new debris lying on old debris. That case hardly
occurs in Blatten (1 % of the reference) and Fontana (15 %); in Brienz it is 80 %. Here Brienz becomes a
learning event, and the model is tested on the three remaining events.

Fixed before the first run (nothing tuned on the test events):
  learning   Blatten + Fontana + Brienz, 150 000 pixels each (Brienz: evaluation area minus 'unsicher')
  models     ml_drei (the 12 image-only features), ml_drei_muster (plus the 3 pattern features of
             muster_merkmal.py); for comparison ml_beide / ml_beide_muster (Blatten + Fontana, the models of
             muster_merkmal.py, refitted with the same random generator, i.e. identical)
  rest       gradient-boosted trees, threshold 0.5, clean-up, 2 m grid, as in muster_merkmal.py
  test       Misox, Val Roseg, Val Lavizzara. These were already used as test events (neue_ereignisse.py and
             muster_merkmal.py) but never for learning or tuning.

Usage:  python drei_lernereignisse.py   (needs the same caches as muster_merkmal.py)
Writes: results/drei_lernereignisse/ RESULTATE.md (written by hand after the run), metrics.json, vergleich_<fall>.png
Data: (c) swisstopo, OGD terms.
"""
import json, os
import numpy as np

import compare_methods as cm
import transfer_fontana as T
import zwei_ereignisse as Z
import muster_merkmal as M
from metrics import score

TESTS = ['misox', 'roseg', 'lavizzara']
LABELS = {
    'ml_beide': 'ML aus Blatten + Fontana',
    'ml_beide_muster': 'ML aus Blatten + Fontana, mit Mustervergleich',
    'ml_drei': 'ML aus Blatten + Fontana + Brienz',
    'ml_drei_muster': 'ML aus Blatten + Fontana + Brienz, mit Mustervergleich',
}
OUT = os.path.join(T.ROOT, 'results', 'drei_lernereignisse')
log = cm.log


def main():
    os.makedirs(OUT, exist_ok=True)
    cm.RES = T.RES
    log('Merkmale Blatten ...'); Xb, yb, vb = M.blatten()
    log('Merkmale Fontana ...'); Xf, yf, ef = M.fontana()
    log('Merkmale Brienz ...'); Xz, yz, ez, *_ = M.test_case('brienz')
    k = len(T.FEATURES)
    models = {}
    rng = np.random.default_rng(0)       # identical to muster_merkmal.py
    parts = [(Xb, yb, vb), (Xf, yf, ef)]
    models['ml_beide'] = (Z.fit([(X[..., :k], y, m) for X, y, m in parts], rng), k)
    rng = np.random.default_rng(0)
    models['ml_beide_muster'] = (Z.fit(parts, rng), len(M.FEATURES))
    parts3 = parts + [(Xz, yz, ez)]
    rng = np.random.default_rng(0)
    models['ml_drei'] = (Z.fit([(X[..., :k], y, m) for X, y, m in parts3], rng), k)
    rng = np.random.default_rng(0)       # same learning pixels as ml_drei
    models['ml_drei_muster'] = (Z.fit(parts3, rng), len(M.FEATURES))
    del Xb, Xf, Xz
    alle = {}
    for fall in TESTS:
        log(f'Merkmale {fall} ...')
        X, y, em, m_ort, o1, tf = M.test_case(fall)
        masks = {name: Z.predict(clf, X[..., :n], em) for name, (clf, n) in models.items()}
        res = {}
        for name in LABELS:
            s = score(masks[name], y, em, T.RES ** 2)
            res[name] = {'scores': s.as_dict(), 'diagnose': M.diagnose(masks[name], X, y, em)}
            log(f"{fall:9s} {name:16s} IoU {s.iou:.3f}  P {s.precision:.3f}  R {s.recall:.3f}  "
                f"erkannt {s.area_det_m2/1e4:.1f} ha  Referenz {s.area_ref_m2/1e4:.1f} ha")
        rows, cols = np.where(em)
        sl = (slice(rows.min(), rows.max() + 1), slice(cols.min(), cols.max() + 1))
        cm.METHOD_LABELS.update(LABELS)
        fig = {n: {'mask': masks[n][sl], 'scores': res[n]['scores']} for n in ('ml_beide_muster', 'ml_drei_muster')}
        h, w = em[sl].shape
        H = 5.6 if w >= h else 7.0
        pw = float(np.clip(H * w / h, 3.0, 6.0))
        cm.figure(o1[(slice(None),) + sl], y[sl], fig, em[sl], os.path.join(OUT, f'vergleich_{fall}.png'),
                  'Untersuchungsgebiet', titel=f'{M.TITEL[fall]}, ungesehenes Ereignis', figsize=(pw * 2, H))
        alle[fall] = {'titel': M.TITEL[fall], 'referenz_ha': float((y & em).sum() * T.RES ** 2 / 1e4), 'methoden': res}
        del X, masks
    json.dump({'meta': {'lernen': ['blatten', 'fontana', 'brienz'], 'merkmale': M.FEATURES, 'schwelle': 0.5,
                        'pixel_pro_ereignis': Z.PER_EVENT_PX}, 'ereignisse': alle},
              open(os.path.join(OUT, 'metrics.json'), 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
    log(f'fertig: {OUT}')


if __name__ == '__main__':
    main()
