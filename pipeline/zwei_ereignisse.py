"""Two events, three experiments: does learning from more than one event help?

Same image-only features, model, threshold (0.5) and clean-up as transfer_fontana.py.
All settings fixed before the first run; nothing is tuned on either reference.

  1. Blatten -> Fontana   train on Blatten, test on Fontana (the transfer test, repeated here)
  2. Fontana -> Blatten   train on Fontana (evaluation area only, that is where its reference is),
                          test on the whole Blatten extent
  3. beide, Kreuzvalidierung
                          250 m blocks in both areas, 5 folds; every block is predicted by a model
                          trained on the other folds of *both* events, each event with the same number
                          of training pixels. Scored per event.
  4. nur Fontana, Kreuzvalidierung (same blocks as 3): does seeing Blatten as well help or hurt?

Experiment 3 tells whether one model *can* handle both kinds of debris when it has seen both.
It is not a test on an unseen event (neighbouring blocks are alike, so it is on the optimistic side).

Usage:  python zwei_ereignisse.py     (needs build_fontana_data.py once)
Writes: results/zwei_ereignisse/ RESULTATE.md, metrics.json, vergleich.png
"""
import json, os
import numpy as np

import compare_methods as cm
import transfer_fontana as T
from metrics import score

OUT = os.path.join(T.ROOT, 'results', 'zwei_ereignisse')
PER_EVENT_PX = 150_000
BLOCK, FOLDS = 250, 5
log = cm.log


def model(seed=0):
    from sklearn.ensemble import HistGradientBoostingClassifier
    return HistGradientBoostingClassifier(max_iter=200, learning_rate=0.1, max_leaf_nodes=31, random_state=seed)


def sample(mask, n, rng):
    idx = np.flatnonzero(mask.ravel())
    return idx if len(idx) <= n else rng.choice(idx, n, replace=False)


def fit(parts, rng):
    """parts: list of (X, y, trainmask); the same number of pixels from each."""
    Xs, ys = [], []
    for X, y, m in parts:
        i = sample(m, PER_EVENT_PX, rng)
        Xs.append(X.reshape(-1, X.shape[-1])[i]); ys.append(y.ravel()[i])
    clf = model()
    clf.fit(np.concatenate(Xs), np.concatenate(ys))
    return clf


def predict(clf, X, m):
    p = np.zeros(m.shape, np.float32)
    p[m] = clf.predict_proba(X[m])[:, 1]
    return cm.cleanup(m & (p >= 0.5))


def folds(shape, rng):
    bpx = int(BLOCK / T.RES)
    by, bx = np.indices(shape) // bpx
    block = by * (shape[1] // bpx + 1) + bx
    return (rng.permutation(block.max() + 1) % FOLDS)[block]


def main():
    os.makedirs(OUT, exist_ok=True)
    cm.RES = T.RES
    rng = np.random.default_rng(0)
    log('Merkmale Blatten ...')
    Xb, yb, vb = T.blatten()
    log('Merkmale Fontana ...')
    Xf, yf, ef, _, _, o1, _, _ = T.fontana()

    res = {}
    log('1. Blatten -> Fontana')
    m = predict(fit([(Xb, yb, vb)], rng), Xf, ef)
    res['blatten_zu_fontana'] = {'fontana': score(m, yf, ef, T.RES ** 2).as_dict()}
    masks = {'1_fontana': m}

    log('2. Fontana -> Blatten')
    m = predict(fit([(Xf, yf, ef)], rng), Xb, vb)
    res['fontana_zu_blatten'] = {'blatten': score(m, yb, vb, T.RES ** 2).as_dict()}
    masks['2_blatten'] = m

    log('3. beide, räumliche Kreuzvalidierung')
    fb, ff = folds(yb.shape, rng), folds(yf.shape, rng)
    pb, pf = np.zeros(yb.shape, bool), np.zeros(yf.shape, bool)
    for k in range(FOLDS):
        clf = fit([(Xb, yb, vb & (fb != k)), (Xf, yf, ef & (ff != k))], rng)
        pb |= predict(clf, Xb, vb & (fb == k))
        pf |= predict(clf, Xf, ef & (ff == k))
        log(f'  Fold {k + 1}/{FOLDS} fertig')
    res['beide_kv'] = {'blatten': score(pb, yb, vb, T.RES ** 2).as_dict(),
                       'fontana': score(pf, yf, ef, T.RES ** 2).as_dict()}
    masks['3_fontana'] = pf

    log('4. nur Fontana, räumliche Kreuzvalidierung (Vergleich zu 3)')
    pf4 = np.zeros(yf.shape, bool)
    for k in range(FOLDS):
        clf = fit([(Xf, yf, ef & (ff != k))], rng)
        pf4 |= predict(clf, Xf, ef & (ff == k))
    res['nur_fontana_kv'] = {'fontana': score(pf4, yf, ef, T.RES ** 2).as_dict()}

    for k, v in res.items():
        for ev, s in v.items():
            log(f"{k:20s} {ev:8s} IoU {s['iou']:.3f}  P {s['precision']:.3f}  R {s['recall']:.3f}")
    json.dump({'einstellungen': {'merkmale': T.FEATURES, 'schwelle': 0.5, 'raster_m': T.RES,
                                 'pixel_pro_ereignis': PER_EVENT_PX, 'block_m': BLOCK, 'folds': FOLDS},
               'ergebnisse': res}, open(os.path.join(OUT, 'metrics.json'), 'w', encoding='utf-8'), indent=2, ensure_ascii=False)

    # figure: Fontana, experiment 1 vs 3 (cropped to the evaluation area)
    rows, cols = np.where(ef)
    sl = (slice(rows.min(), rows.max() + 1), slice(cols.min(), cols.max() + 1))
    cm.METHOD_LABELS.update({'e1': 'nur an Blatten gelernt', 'e3': 'an beiden gelernt (Kreuzvalidierung)'})
    fig = {'e1': {'mask': masks['1_fontana'][sl], 'scores': res['blatten_zu_fontana']['fontana']},
           'e3': {'mask': masks['3_fontana'][sl], 'scores': res['beide_kv']['fontana']}}
    cm.figure(o1[(slice(None),) + sl], yf[sl], fig, ef[sl], os.path.join(OUT, 'vergleich.png'),
              'Untersuchungsgebiet', titel='Fontana 2024, ML nur mit Bildmerkmalen')
    write_md(res)
    log(f'fertig: {OUT}')


def write_md(res):
    row = lambda name, s: f"| {name} | {s['iou']:.2f} | {s['precision']:.2f} | {s['recall']:.2f} |"
    L = ['# Zwei Ereignisse: hilft es, an mehr als einem Ereignis zu lernen?\n',
         'ML-Modell mit nur Bildmerkmalen (wie im Übertragungstest), 2-m-Raster, Schwelle 0.5. '
         'Alles vorab festgelegt, nichts an einer Referenz eingestellt.\n',
         '| Versuch | IoU | Precision | Recall |', '|---|---|---|---|',
         row('1. an Blatten gelernt, an **Fontana** getestet', res['blatten_zu_fontana']['fontana']),
         row('2. an Fontana gelernt, an **Blatten** getestet', res['fontana_zu_blatten']['blatten']),
         row('3. an beiden gelernt, **Blatten** (Kreuzvalidierung)', res['beide_kv']['blatten']),
         row('3. an beiden gelernt, **Fontana** (Kreuzvalidierung)', res['beide_kv']['fontana']),
         row('4. nur an Fontana gelernt, **Fontana** (Kreuzvalidierung, zum Vergleich mit 3)', res['nur_fontana_kv']['fontana']),
         '\n**Wie lesen:** Versuche 1 und 2 sind echte Tests auf einem Ereignis, das das Modell nie gesehen hat. '
         'Versuch 3 zeigt, ob *ein* Modell beide Arten von Schutt lernen kann, wenn es beide gesehen hat. '
         'Getestet wird dort auf Blöcken, die beim Lernen fehlten, aber im selben Gebiet liegen. Das ist kein Test '
         'auf einem neuen Ereignis und eher etwas optimistisch, in Fontana besonders: Das Gebiet ist klein, die '
         '250-m-Blöcke liegen alle am selben Kegel.\n',
         'Jedes Ereignis trägt gleich viele Lernpixel bei (150 000), damit Blatten mit seiner viel grösseren Fläche '
         'Fontana nicht überdeckt. Fontana liefert Lernpixel nur aus dem Untersuchungsgebiet (0.84 km²), '
         'weil nur dort eine Referenz existiert.\n',
         '![Vergleich](vergleich.png)\n',
         'Daten: © swisstopo (SWISSIMAGE, swissSURFACE3D, Rapid Mapping Blatten 2025), OGD-Bedingungen.']
    open(os.path.join(OUT, 'RESULTATE.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main()
