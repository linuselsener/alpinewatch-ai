"""Does a surface-pattern feature stop the model from flagging old bright debris as new deposit?

Background (results/neue_ereignisse/RESULTATE.md): in Brienz 84 % of the false alarms and 86 % of the hits of
the model from Blatten + Fontana lay on surfaces that were already bright and bare before the event. The model
recognises bright debris in the after-image, not the change. By eye, old and new debris differ in their pattern:
on old debris the pattern of the before-image is still there (sometimes shifted by a few metres), on new debris
it is gone. The existing features cannot see this: they compare the colour of each pixel, not the pattern around it.

New image-only features (fixed before the first run on any test event):
  muster_aehnlich     local pattern similarity before/after: normalised cross-correlation of the grey value
                      (mean of R, G, B) in a 9 x 9 m window on a 1 m grid, maximum over all shifts of the
                      after-image up to +/- 4 m (allows for co-registration errors between image years and slow
                      ground movement), then averaged to the 2 m grid. 1 = same pattern, ~0 = pattern gone.
  textur_vorher_fein  standard deviation of the grey value in the same 9 x 9 m window, before / after, each
  textur_nachher_fein divided by its median outside the evaluation area. Lets the model tell where the pattern
                      comparison means something (on smooth surfaces such as snow, water or fresh asphalt the
                      correlation is noise).
Everything else as in drittes_ereignis.py / neue_ereignisse.py: the 12 image-only features, gradient-boosted
trees, 150 000 learning pixels per event, threshold 0.5, clean-up, 2 m grid. The models with the new features
are fitted on exactly the same learning pixels as the models without them (same random generator, same order),
so the only difference is the three features. Learning: Blatten + Fontana only. Test events (never used for
learning or tuning): Misox, Val Roseg, Val Lavizzara, Brienz/Brinzauls.

Usage:  python muster_merkmal.py   (needs the caches of build_fontana_data.py, build_misox_data.py and
                                    build_weitere_faelle.py roseg|lavizzara|brienz)
Writes: results/muster_merkmal/ RESULTATE.md, metrics.json, vergleich_<fall>.png, detektion_<fall>_<methode>.geojson
Data: (c) swisstopo, OGD terms.
"""
import json, os, sys
import numpy as np
import rasterio
from rasterio.enums import Resampling
from scipy import ndimage

import compare_methods as cm
import transfer_fontana as T
import zwei_ereignisse as Z
import drittes_ereignis as D
import neue_ereignisse as N
from metrics import score

FINE = 1.0          # m, grid of the pattern comparison
WIN = 9             # px on the fine grid = 9 m window
SHIFT = 4           # px on the fine grid = +/- 4 m search for the best match
NEU = ['muster_aehnlich', 'textur_vorher_fein', 'textur_nachher_fein']
FEATURES = T.FEATURES + NEU
TESTS = ['misox', 'roseg', 'lavizzara', 'brienz']
TITEL = {'misox': 'Misox 2024', 'roseg': 'Val Roseg 2024', 'lavizzara': 'Val Lavizzara 2024',
         'brienz': 'Brienz/Brinzauls 2023'}
LABELS = {
    'ml_beide': 'ML aus Blatten + Fontana (bisher)',
    'ml_beide_muster': 'ML aus Blatten + Fontana, mit Mustervergleich',
    'ml_blatten': 'ML nur aus Blatten (bisher)',
    'ml_blatten_muster': 'ML nur aus Blatten, mit Mustervergleich',
    'ml_fontana': 'ML nur aus Fontana (bisher)',
    'ml_fontana_muster': 'ML nur aus Fontana, mit Mustervergleich',
    'ortho_change': 'Farbänderung (Otsu), ohne Training',
}
OUT = os.path.join(T.ROOT, 'results', 'muster_merkmal')
log = cm.log


def grey(o):
    return o.astype(np.float32).mean(0)


def pattern(g0, g1, valid):
    """Max over shifts of the local normalised cross-correlation of g0 and g1 (fine grid), and the local std."""
    U = lambda a: ndimage.uniform_filter(a, WIN, mode='reflect')
    eps = 1.0   # grey-value variance below ~1 (std < 1 of 255) counts as no pattern
    m0 = U(g0); s0 = np.maximum(U(g0 * g0) - m0 * m0, 0)
    m1 = U(g1); s1 = np.maximum(U(g1 * g1) - m1 * m1, 0)
    best = np.full(g0.shape, -1, np.float32)
    P = SHIFT
    g1p = np.pad(g1, P, mode='edge')
    for dy in range(-P, P + 1):
        for dx in range(-P, P + 1):
            g1s = g1p[P + dy:P + dy + g0.shape[0], P + dx:P + dx + g0.shape[1]]
            m1s = U(g1s); s1s = np.maximum(U(g1s * g1s) - m1s * m1s, 0)
            c = U(g0 * g1s) - m0 * m1s
            np.maximum(best, c / np.sqrt(s0 * s1s + eps), out=best)
    best[~valid] = 0
    return best, np.sqrt(s0), np.sqrt(s1)


def to_coarse(a, shp):
    h, w = shp
    return a[:2 * h, :2 * w].reshape(h, 2, w, 2).mean((1, 3))


def new_features(o0f, o1f, shp, stats_region):
    """o0f, o1f: (3, 2h, 2w) uint8 on the 1 m grid; returns (h, w, 3) on the 2 m grid."""
    valid = (o0f.max(0) > 0) & (o1f.max(0) > 0)
    ncc, sd0, sd1 = pattern(grey(o0f), grey(o1f), valid)
    f = [to_coarse(ncc, shp)]
    vc = to_coarse(valid.astype(np.float32), shp) == 1
    for sd in (sd0, sd1):
        c = to_coarse(sd, shp)
        f.append(c / max(float(np.median(c[stats_region & vc])), 1e-3))
    return np.stack(f, -1).astype(np.float32)


def read_fine(path, b, shp):
    h, w = shp
    with rasterio.open(path) as s:
        win = rasterio.windows.from_bounds(*b, transform=s.transform)
        return s.read([1, 2, 3], window=win, out_shape=(3, 2 * h, 2 * w), resampling=Resampling.average)


def cache_bounds(fall):
    with rasterio.open(os.path.join(T.HERE, '.cache', fall, 'ortho_vorher.tif')) as s:
        return tuple(s.bounds)


def add_from_cache(fall, X, stats_region):
    C = os.path.join(T.HERE, '.cache', fall)
    b, shp = cache_bounds(fall), X.shape[:2]
    F = new_features(read_fine(os.path.join(C, 'ortho_vorher.tif'), b, shp),
                     read_fine(os.path.join(C, 'ortho_nachher.tif'), b, shp), shp, stats_region)
    return np.concatenate([X, F], -1)


def blatten():
    X, y, v = T.blatten()
    import geopandas as gpd
    from rasterio.transform import from_origin
    b = T.BLATTEN_BOUNDS
    shp = X.shape[:2]
    aoi = cm.rasterize(gpd.read_file(T.BLATTEN_AOI).to_crs(2056), from_origin(b[0], b[3], T.RES, T.RES), shp)
    cm.RES = FINE
    o0, o1 = cm.load('ortho19', b, bands=[1, 2, 3]), cm.load('ortho30', b, bands=[1, 2, 3])
    cm.RES = T.RES
    F = new_features(o0, o1, shp, ~aoi)
    return np.concatenate([X, F], -1), y, v


def fontana():
    X, y, e, *_ = T.fontana()
    import geopandas as gpd
    from rasterio.transform import from_origin
    b = cache_bounds('fontana'); shp = X.shape[:2]
    aoi = cm.rasterize(gpd.read_file(T.FONTANA_AOI).to_crs(2056), from_origin(b[0], b[3], T.RES, T.RES), shp)
    return add_from_cache('fontana', X, ~aoi), y, e


def test_case(fall):
    import geopandas as gpd
    from rasterio.transform import from_origin
    if fall == 'misox':
        X, y, em, m_ort, _, o1, tf, _ = D.misox()
        aoi_path = D.MISOX_AOI
    else:
        d = N.load_case(fall)
        X, y, em, m_ort, o1, tf = d['X'], d['y'], d['em'], d['m_ort'], d['o1'], d['tf']
        aoi_path = os.path.join(T.ROOT, 'web', 'public', 'data', fall, 'aoi.geojson')
    aoi = cm.rasterize(gpd.read_file(aoi_path).to_crs(2056), tf, X.shape[:2])
    return add_from_cache(fall, X, ~aoi), y, em, m_ort, o1, tf


def diagnose(m, X, y, em):
    g = N.diagnose(m, X, y, em)
    i = FEATURES.index('muster_aehnlich')
    med = lambda sel: round(float(np.median(X[..., i][sel])), 2) if sel.any() else None
    g['muster_median'] = {'treffer': med(m & y & em), 'verpasst': med(~m & y & em), 'fehlalarm': med(m & ~y & em)}
    return g


def main():
    for f in ['fontana'] + TESTS:
        if not os.path.exists(os.path.join(T.HERE, '.cache', f, 'ortho_vorher.tif')):
            sys.exit(f'Cache für {f} fehlt: zuerst die build_*.py-Skripte ausführen.')
    os.makedirs(OUT, exist_ok=True)
    cm.RES = T.RES
    log('Merkmale Blatten ...')
    Xb, yb, vb = blatten()
    log('Merkmale Fontana ...')
    Xf, yf, ef = fontana()
    k = len(T.FEATURES)
    plan = [('ml_beide', [(Xb, yb, vb), (Xf, yf, ef)]), ('ml_blatten', [(Xb, yb, vb)]), ('ml_fontana', [(Xf, yf, ef)])]
    models = {}
    rng = np.random.default_rng(0)            # as in drittes_ereignis.py: reproduces the models tested so far
    for name, parts in plan:
        log(f'{name}: lernen ...')
        models[name] = (Z.fit([(X[..., :k], y, m) for X, y, m in parts], rng), k)
    rng = np.random.default_rng(0)            # same learning pixels again, now with the new features
    for name, parts in plan:
        log(f'{name}_muster: lernen ...')
        models[name + '_muster'] = (Z.fit(parts, rng), len(FEATURES))
    med = lambda X, y, v: {n: [round(float(np.median(X[..., i][y & v])), 2), round(float(np.median(X[..., i][~y & v])), 2)]
                           for i, n in enumerate(FEATURES)}
    med_train = {'blatten': med(Xb, yb, vb), 'fontana': med(Xf, yf, ef)}
    del Xb, Xf

    alle = {}
    for fall in TESTS:
        log(f'Merkmale {fall} ...')
        X, y, em, m_ort, o1, tf = test_case(fall)
        masks = {name: Z.predict(clf, X[..., :n], em) for name, (clf, n) in models.items()}
        masks['ortho_change'] = m_ort
        res = {}
        for name in LABELS:
            m = masks[name]
            s = score(m, y, em, T.RES ** 2)
            res[name] = {'scores': s.as_dict(), 'diagnose': diagnose(m, X, y, em)}
            log(f"{fall:9s} {name:18s} IoU {s.iou:.3f}  P {s.precision:.3f}  R {s.recall:.3f}  "
                f"erkannt {s.area_det_m2/1e4:.1f} ha  Referenz {s.area_ref_m2/1e4:.1f} ha")
        for name in ('ml_beide', 'ml_beide_muster'):
            cm.to_geojson(masks[name] & em, tf, os.path.join(OUT, f'detektion_{fall}_{name}.geojson'),
                          {'methode': name, 'label': LABELS[name]})
        rows, cols = np.where(em)
        sl = (slice(rows.min(), rows.max() + 1), slice(cols.min(), cols.max() + 1))
        cm.METHOD_LABELS.update(LABELS)
        fig = {k2: {'mask': masks[k2][sl], 'scores': res[k2]['scores']} for k2 in ('ml_beide', 'ml_beide_muster')}
        h, w = em[sl].shape
        H = 5.6 if w >= h else 7.0
        pw = float(np.clip(H * w / h, 3.0, 6.0))
        cm.figure(o1[(slice(None),) + sl], y[sl], fig, em[sl], os.path.join(OUT, f'vergleich_{fall}.png'),
                  'Untersuchungsgebiet', titel=f'{TITEL[fall]}, ungesehenes Ereignis', figsize=(pw * 2, H))
        alle[fall] = {'titel': TITEL[fall], 'referenz_ha': float((y & em).sum() * T.RES ** 2 / 1e4),
                      'methoden': res, 'median_merkmale_ablagerung_rest': med(X, y, em)}
        del X, masks
    meta = {'raster_m': T.RES, 'muster_raster_m': FINE, 'fenster_m': WIN * FINE, 'verschiebung_m': SHIFT * FINE,
            'merkmale': FEATURES, 'neue_merkmale': NEU, 'schwelle': 0.5, 'pixel_pro_ereignis': Z.PER_EVENT_PX,
            'median_merkmale_lernen': med_train}
    json.dump({'meta': meta, 'ereignisse': alle}, open(os.path.join(OUT, 'metrics.json'), 'w', encoding='utf-8'),
              indent=2, ensure_ascii=False)
    log(f'fertig: {OUT}')


if __name__ == '__main__':
    main()
