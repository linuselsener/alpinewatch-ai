"""Transfer test: does the deposit classifier learned at Blatten work on an event it never saw?

Train   Blatten 2025, whole common image extent (5 x 5 km), reference v2.
Test    Fontana (Val Bavona) 2024, evaluation area 0.85 km², reference referenz/fontana_referenz.geojson.

Fontana has no surface model after the event, so the model only gets what both events have:
colour of both images (Lab, normalised per date on the area outside the evaluation area),
colour change, texture of the after-image and slope of the *before* surface model.
No height difference, no absolute height, no position.

Everything is fixed before the first run on Fontana: features, model settings, threshold 0.5,
same clean-up as in compare_methods.py. Nothing is tuned on the Fontana reference.

For comparison:
  ortho_change   the unsupervised colour method, run on Fontana itself (Otsu threshold)
  ml_blatten_cv  the same image-only model, scored at Blatten with spatial block CV
                 (shows what is lost by dropping the height difference, before any transfer)

Usage:  python transfer_fontana.py        (needs build_fontana_data.py run once for the cache)
Writes: results/fontana/ RESULTATE.md, metrics.json, vergleich.png, detektion_<methode>.geojson/.tif
Data: (c) swisstopo, OGD terms.
"""
import json, os, sys
import numpy as np
import geopandas as gpd
import rasterio
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from scipy import ndimage

import compare_methods as cm
from metrics import score

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RES = 2.0
BLATTEN_BOUNDS = (2627000, 1137000, 2632000, 1142000)
BLATTEN_AOI = os.path.join(ROOT, 'web', 'public', 'data', 'aoi.geojson')
BLATTEN_REF = os.path.join(ROOT, 'referenz', 'blatten_referenz.geojson')
FONTANA_CACHE = os.path.join(HERE, '.cache', 'fontana')
FONTANA_AOI = os.path.join(ROOT, 'web', 'public', 'data', 'fontana', 'aoi.geojson')
FONTANA_REF = os.path.join(ROOT, 'referenz', 'fontana_referenz.geojson')
OUT = os.path.join(ROOT, 'results', 'fontana')
TRAIN_PX = 300_000
FEATURES = ['L_vorher', 'a_vorher', 'b_vorher', 'L_nachher', 'a_nachher', 'b_nachher', 'dL', 'da', 'db',
            'farbaenderung', 'textur_nachher', 'neigung_vorher']
LABELS = {
    'ml_transfer': 'ML aus Blatten (nur Bildmerkmale), auf Fontana angewendet',
    'ortho_change': 'Farbänderung (Otsu), direkt auf Fontana',
}
log = cm.log


def features(o_pre, o_post, dsm_pre, stats_region, eval_region):
    """Image-only features; normalisation and Otsu as in compare_methods.method_ortho_change."""
    m_ort, valid, mag, t, (n0, n1) = cm.method_ortho_change(o_pre, o_post, stats_region, eval_region)
    L1 = n1[..., 0]
    tex = np.sqrt(np.maximum(ndimage.uniform_filter(L1 ** 2, 5) - ndimage.uniform_filter(L1, 5) ** 2, 0))
    z = np.where(np.isfinite(dsm_pre), dsm_pre, np.nanmedian(dsm_pre))
    gy, gx = np.gradient(z, RES)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    f = [n0[..., c] for c in range(3)] + [n1[..., c] for c in range(3)] + [n1[..., c] - n0[..., c] for c in range(3)]
    f += [mag, tex, slope]
    valid = valid & np.isfinite(dsm_pre)
    return np.stack(f, -1).astype(np.float32), valid, m_ort, t


def read_resampled(path, bounds, bands):
    h, w = int((bounds[3] - bounds[1]) / RES), int((bounds[2] - bounds[0]) / RES)
    with rasterio.open(path) as s:
        win = rasterio.windows.from_bounds(*bounds, transform=s.transform)
        a = s.read(bands, window=win, out_shape=(len(bands), h, w), resampling=Resampling.average)
        nd = s.nodata
    return a, nd


def blatten():
    """Features + labels on the whole Blatten extent (same data as compare_methods --gebiet gesamt)."""
    cm.RES = RES
    b = BLATTEN_BOUNDS
    shp = (int((b[3] - b[1]) / RES), int((b[2] - b[0]) / RES))
    tf = from_origin(b[0], b[3], RES, RES)
    aoi = gpd.read_file(BLATTEN_AOI).to_crs(2056)
    aoi_mask = cm.rasterize(aoi, tf, shp)
    ref = cm.read_reference(BLATTEN_REF)
    ref_mask = cm.rasterize(ref[ref.klasse == 'ablagerung'], tf, shp)
    unsure = cm.rasterize(ref[ref.klasse == 'unsicher'], tf, shp)
    o19, o30 = cm.load('ortho19', b, bands=[1, 2, 3]), cm.load('ortho30', b, bands=[1, 2, 3])
    d19, d30 = cm.load('dsm19', b), cm.load('dsm30', b)
    df = cm.load('diff21', b).astype(np.float32)
    df[~np.isfinite(df) | (np.abs(df) > 200)] = np.nan
    # before surface: 19.05. DSM where it exists (without its 5 m rim), else swissSURFACE3D 2021 (= DSM 30.05. - diff)
    v19 = ndimage.binary_erosion(np.isfinite(d19), iterations=max(1, round(5 / RES)))
    pre = np.where(v19, d19, d30 - df)
    X, valid, _, _ = features(o19, o30, pre, ~aoi_mask, np.ones(shp, bool))
    return X, ref_mask, valid & ~unsure


def fontana():
    with rasterio.open(os.path.join(FONTANA_CACHE, 'ortho_vorher.tif')) as s:
        b = tuple(s.bounds)
    shp = (int(round((b[3] - b[1]) / RES)), int(round((b[2] - b[0]) / RES)))
    tf = from_origin(b[0], b[3], RES, RES)
    o0, _ = read_resampled(os.path.join(FONTANA_CACHE, 'ortho_vorher.tif'), b, [1, 2, 3])
    o1, _ = read_resampled(os.path.join(FONTANA_CACHE, 'ortho_nachher.tif'), b, [1, 2, 3])
    dsm, nd = read_resampled(os.path.join(FONTANA_CACHE, 'dsm_vorher.tif'), b, [1])
    dsm = dsm[0].astype(np.float32)
    dsm[(dsm == nd) | (dsm < 0) | (dsm > 5000)] = np.nan
    aoi = gpd.read_file(FONTANA_AOI).to_crs(2056)
    aoi_mask = cm.rasterize(aoi, tf, shp)
    ref = cm.read_reference(FONTANA_REF)
    ref_mask = cm.rasterize(ref[ref.klasse == 'ablagerung'], tf, shp)
    unsure = cm.rasterize(ref[ref.klasse == 'unsicher'], tf, shp)
    X, valid, m_ort, t = features(o0, o1, dsm, ~aoi_mask, aoi_mask)
    evalmask = aoi_mask & valid & ~unsure
    return X, ref_mask, evalmask, m_ort, t, o1, tf, ref


def main():
    from sklearn.ensemble import HistGradientBoostingClassifier
    if not os.path.exists(os.path.join(FONTANA_CACHE, 'ortho_vorher.tif')):
        sys.exit('Zuerst python build_fontana_data.py ausführen (legt den Cache an).')
    os.makedirs(OUT, exist_ok=True)
    rng = np.random.default_rng(0)

    log('Blatten: Merkmale ...')
    Xb, yb, vb = blatten()
    log('Blatten: Kontrolle mit räumlicher Kreuzvalidierung (nur Bildmerkmale) ...')
    cm.RES = RES
    m_cv, _ = cm.method_ml(Xb, yb, vb)
    s_cv = score(m_cv, yb, vb, RES ** 2)
    log(f'  Blatten CV  IoU {s_cv.iou:.3f}  P {s_cv.precision:.3f}  R {s_cv.recall:.3f}')

    log('Blatten: Modell auf dem ganzen Gebiet trainieren ...')
    idx = np.flatnonzero(vb.ravel())
    if len(idx) > TRAIN_PX:
        idx = rng.choice(idx, TRAIN_PX, replace=False)
    clf = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.1, max_leaf_nodes=31, random_state=0)
    clf.fit(Xb.reshape(-1, Xb.shape[-1])[idx], yb.ravel()[idx])
    med_b = [(float(np.median(Xb[..., i][yb & vb])), float(np.median(Xb[..., i][~yb & vb]))) for i in range(len(FEATURES))]
    del Xb

    log('Fontana: Merkmale und Vorhersage ...')
    Xf, yf, ef, m_ort, t_ort, o1, tf, ref = fontana()
    prob = np.zeros(yf.shape, np.float32)
    prob[ef] = clf.predict_proba(Xf[ef])[:, 1]
    m_ml = cm.cleanup(ef & (prob >= 0.5))
    med_f = [(float(np.median(Xf[..., i][yf & ef])), float(np.median(Xf[..., i][~yf & ef]))) for i in range(len(FEATURES))]

    results = {}
    for name, m in [('ml_transfer', m_ml), ('ortho_change', m_ort)]:
        s = score(m, yf, ef, RES ** 2)
        results[name] = {'mask': m, 'scores': s.as_dict()}
        log(f"{name:13s} IoU {s.iou:.3f}  P {s.precision:.3f}  R {s.recall:.3f}  "
            f"erkannt {s.area_det_m2/1e4:.1f} ha  Referenz {s.area_ref_m2/1e4:.1f} ha")
        cm.write_tif(m & ef, tf, os.path.join(OUT, f'detektion_{name}.tif'))
        cm.to_geojson(m & ef, tf, os.path.join(OUT, f'detektion_{name}.geojson'), {'methode': name, 'label': LABELS[name]})

    meta = {
        'raster_m': RES, 'bewertete_flaeche_km2': float(ef.sum() * RES ** 2 / 1e6),
        'referenz_ha': float((yf & ef).sum() * RES ** 2 / 1e4),
        'merkmale': FEATURES, 'schwelle': 0.5, 'otsu_schwelle_fontana': round(t_ort, 3),
        'training': 'Blatten 2025, ganzes Bildgebiet 5 x 5 km, Referenz v2, 300 000 Pixel',
        'blatten_cv_nur_bild': s_cv.as_dict(),
        'wahrscheinlichkeit_mittel_in_referenz': float(prob[yf & ef].mean()),
        'wahrscheinlichkeit_mittel_ausserhalb': float(prob[~yf & ef].mean()),
        'median_merkmale': {n: {'blatten_ablagerung': round(b[0], 2), 'blatten_rest': round(b[1], 2),
                                'fontana_ablagerung': round(f[0], 2), 'fontana_rest': round(f[1], 2)}
                            for n, b, f in zip(FEATURES, med_b, med_f)},
    }
    json.dump({'meta': meta, 'methoden': {k: {'label': LABELS[k], 'scores': v['scores']} for k, v in results.items()}},
              open(os.path.join(OUT, 'metrics.json'), 'w', encoding='utf-8'), indent=2, ensure_ascii=False)

    # figure: crop to the evaluation area
    rows, cols = np.where(ef)
    r0, r1, c0, c1 = rows.min(), rows.max() + 1, cols.min(), cols.max() + 1
    crop = lambda a: a[..., r0:r1, c0:c1]
    cm.METHOD_LABELS.update(LABELS)
    fig_res = {k: {'mask': crop(v['mask']), 'scores': v['scores']} for k, v in results.items()}
    cm.figure(crop(o1), crop(yf), fig_res, crop(ef), os.path.join(OUT, 'vergleich.png'), 'Untersuchungsgebiet',
              titel='Fontana 2024 (Modell aus Blatten)')
    write_md(meta, results)
    log(f'fertig: {OUT}')


def write_md(meta, results):
    cv = meta['blatten_cv_nur_bild']
    L = ['# Übertragungstest Fontana 2024\n',
         'Kann das Modell, das an Blatten 2025 gelernt hat, Ablagerungen bei einem anderen Ereignis erkennen, '
         'das es nie gesehen hat?\n',
         f"- **Training:** {meta['training']}.",
         f"- **Test:** Murgang Fontana (Val Bavona TI), 30.06.2024, SWISSIMAGE 2021 / 2024, "
         f"Untersuchungsgebiet {meta['bewertete_flaeche_km2']:.2f} km² bewertet, Referenz `referenz/fontana_referenz.geojson` "
         f"({meta['referenz_ha']:.1f} ha), {meta['raster_m']:g}-m-Raster.",
         '- **Merkmale:** nur was beide Ereignisse haben: Farbe vorher und nachher (Lab, je Bild ausserhalb des '
         'Untersuchungsgebiets normiert), Farbänderung, Textur nachher, Neigung des Vorher-Oberflächenmodells. '
         'Keine Höhendifferenz (für Fontana gibt es nach dem Ereignis kein Höhenmodell), keine absolute Höhe, keine Lage.',
         '- **Vorab festgelegt:** Merkmale, Modell, Schwelle 0.5, Bereinigung wie im Blatten-Vergleich. '
         'Nichts wurde an der Fontana-Referenz eingestellt.\n',
         '| Methode | IoU | Precision | Recall | F1 | erkannt (ha) | Referenz (ha) |', '|---|---|---|---|---|---|---|']
    for k, r in results.items():
        s = r['scores']
        L.append(f"| {LABELS[k]} | {s['iou']:.2f} | {s['precision']:.2f} | {s['recall']:.2f} | {s['f1']:.2f} | "
                 f"{s['area_det_m2']/1e4:.1f} | {s['area_ref_m2']/1e4:.1f} |")
    L.append(f"| *Zum Vergleich: dasselbe Modell in Blatten, räumliche Kreuzvalidierung* | {cv['iou']:.2f} | "
             f"{cv['precision']:.2f} | {cv['recall']:.2f} | {cv['f1']:.2f} | {cv['area_det_m2']/1e4:.0f} | {cv['area_ref_m2']/1e4:.0f} |")
    L.append(f"\nMittlere Wahrscheinlichkeit „Ablagerung“, die das Modell in Fontana vergibt: "
             f"{meta['wahrscheinlichkeit_mittel_in_referenz']:.3f} innerhalb der Referenz, "
             f"{meta['wahrscheinlichkeit_mittel_ausserhalb']:.3f} ausserhalb.\n")
    L.append('\n![Vergleich](vergleich.png)\n')
    L.append('## Warum das Modell scheitert\n')
    L.append('Median der Merkmale (normierte Werte, Neigung in Grad). Die Ablagerung sieht in Fontana anders aus '
             'als in Blatten:\n')
    L.append('| Merkmal | Blatten Ablagerung | Blatten Rest | Fontana Ablagerung | Fontana Rest |')
    L.append('|---|---|---|---|---|')
    for n, v in meta['median_merkmale'].items():
        L.append(f"| {n} | {v['blatten_ablagerung']:.2f} | {v['blatten_rest']:.2f} | {v['fontana_ablagerung']:.2f} | {v['fontana_rest']:.2f} |")
    L.append('''
- **Helligkeit nachher (L_nachher):** In Blatten ist der Schutt mittelgrau, in Fontana fast weiss (heller
  Gesteinsschutt). So helle Werte wie in Fontana (über 1.5) kommen in Blatten gar nicht vor. Die hellsten Flächen
  in Blatten (über 1.0, vor allem Schnee) waren zu 99 % *keine* Ablagerung. Das Modell hat gelernt:
  „sehr hell = nicht Ablagerung“.
- **Vorher-Farbe (a_vorher, b_vorher):** In Blatten lag der Schutt fast überall auf grünen Wiesen. In Fontana lag er
  auf Wald, Wiese und im Schatten des Bildes 2021. Das Modell hat gelernt: „war vorher Wiese“.
- **Neigung:** Das Vorher-Oberflächenmodell enthält Bäume. Unter dem Fontana-Kegel stand viel Wald, deshalb wirkt
  die Fläche steiler (38° statt 28° in Blatten), also wie Hang statt Talboden.

Das Modell aus Blatten hat also die Merkmale *dieses einen* Ereignisses gelernt, nicht „Ablagerung“ allgemein.
Genau das sollte der Test prüfen. Die einfache Farbmethode braucht kein Training und findet in Fontana den grössten
Teil der Ablagerung (hoher Recall), meldet aber auch viele Fehlalarme (z. B. Schatten, Bachbett oberhalb).
''')
    L.append('Daten: © swisstopo (SWISSIMAGE, swissSURFACE3D, Rapid Mapping Blatten 2025), OGD-Bedingungen.')
    open(os.path.join(OUT, 'RESULTATE.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main()
