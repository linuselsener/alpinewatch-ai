"""Test on three more unseen events: Val Roseg 2024, Val Lavizzara 2024 and Brienz/Brinzauls 2023.

The same test as drittes_ereignis.py (Misox), with the settings that were fixed there before its first run:
the model learns from Blatten 2025 and Fontana 2024 together and is applied to each event without any
further training. Nothing about the test events is used for learning or tuning.

  features   image-only (Lab colour before/after, colour change, texture, slope of the before surface),
             normalised per image on the part of the image outside the evaluation area
  model      gradient-boosted trees, 150 000 learning pixels per event, threshold 0.5,
             clean-up as in compare_methods.py, 2 m grid; fitted in the same order and with the same
             random seed as in drittes_ereignis.py, so the models are the ones tested on Misox
  reference  referenz/<fall>_referenz.geojson, drawn by eye before any method ran on the event;
             'unsicher' is left out of the scoring

Methods scored on each event:
  ml_beide       learned from Blatten + Fontana (the model this test is about)
  ml_blatten     learned from Blatten only (for comparison)
  ml_fontana     learned from Fontana only (for comparison)
  ortho_change   unsupervised colour change (Otsu), run on the event itself, no learning

Before / after images are the ones the references were drawn on:
  roseg      SWISSIMAGE 2022 / SWISSIMAGE 2025 (first snow-free image after the avalanche of 14.04.2024)
  lavizzara  SWISSIMAGE 2021 / SWISSIMAGE 2024 (debris flows of 30.06.2024)
  brienz     SWISSIMAGE 2022 / SWISSIMAGE 2025 (debris stream of 15./16.06.2023)

Usage:  python neue_ereignisse.py [roseg lavizzara brienz]
        (needs build_weitere_faelle.py <fall> and the Fontana cache of build_fontana_data.py once)
Writes: results/<fall>/ RESULTATE.md, metrics.json, vergleich.png, detektion_<methode>.geojson/.tif
        results/neue_ereignisse/ RESULTATE.md, uebersicht.json (all unseen events, Misox included)
Data: (c) swisstopo, OGD terms.
"""
import json, os, sys
import numpy as np
import geopandas as gpd
import rasterio
from rasterio.transform import from_origin

import compare_methods as cm
import transfer_fontana as T
import zwei_ereignisse as Z
from metrics import score

FAELLE = {
    'roseg': {'titel': 'Val Roseg 2024', 'prozess': 'Fels-Eis-Lawine vom Piz Scerscen, 14.04.2024',
              'bilder': 'SWISSIMAGE 2022 / SWISSIMAGE 2025'},
    'lavizzara': {'titel': 'Val Lavizzara 2024', 'prozess': 'Murgänge und Hochwasser, 30.06.2024',
                  'bilder': 'SWISSIMAGE 2021 / SWISSIMAGE 2024'},
    'brienz': {'titel': 'Brienz/Brinzauls 2023', 'prozess': 'Schuttstrom aus der «Insel», 15./16.06.2023',
               'bilder': 'SWISSIMAGE 2022 / SWISSIMAGE 2025'},
}
LABELS = {
    'ml_beide': 'ML aus Blatten + Fontana',
    'ml_blatten': 'ML nur aus Blatten',
    'ml_fontana': 'ML nur aus Fontana',
    'ortho_change': 'Farbänderung (Otsu), ohne Training',
}
OUT_ALL = os.path.join(T.ROOT, 'results', 'neue_ereignisse')
GREEN = -0.5     # normalised a* before the event below this = green (same cut as in drittes_ereignis.py)
FLAT = 10        # degrees
log = cm.log


def load_case(fall):
    """Features, reference and evaluation mask of one test event on the 2 m grid of its cached images."""
    C = os.path.join(T.HERE, '.cache', fall)
    with rasterio.open(os.path.join(C, 'ortho_vorher.tif')) as s:
        b = tuple(s.bounds)
    RES = T.RES
    shp = (int(round((b[3] - b[1]) / RES)), int(round((b[2] - b[0]) / RES)))
    tf = from_origin(b[0], b[3], RES, RES)
    o0, _ = T.read_resampled(os.path.join(C, 'ortho_vorher.tif'), b, [1, 2, 3])
    o1, _ = T.read_resampled(os.path.join(C, 'ortho_nachher.tif'), b, [1, 2, 3])
    dsm, nd = T.read_resampled(os.path.join(C, 'dsm_vorher.tif'), b, [1])
    dsm = dsm[0].astype(np.float32)
    dsm[(dsm == nd) | (dsm < 0) | (dsm > 5000)] = np.nan
    aoi_mask = cm.rasterize(gpd.read_file(os.path.join(T.ROOT, 'web', 'public', 'data', fall, 'aoi.geojson')).to_crs(2056),
                            tf, shp)
    ref = cm.read_reference(os.path.join(T.ROOT, 'referenz', f'{fall}_referenz.geojson'))
    ref_mask = cm.rasterize(ref[ref.klasse == 'ablagerung'], tf, shp)
    unsure = cm.rasterize(ref[ref.klasse == 'unsicher'], tf, shp)
    X, valid, m_ort, t = T.features(o0, o1, dsm, ~aoi_mask, aoi_mask)
    evalmask = aoi_mask & valid & ~unsure
    return {'X': X, 'y': ref_mask, 'em': evalmask, 'm_ort': m_ort, 't_ort': float(t), 'o1': o1, 'tf': tf,
            'unsicher_ha': float((unsure & aoi_mask).sum() * RES ** 2 / 1e4)}


def medians(X, y, v):
    return {n: [round(float(np.median(X[..., i][y & v])), 2), round(float(np.median(X[..., i][~y & v])), 2)]
            for i, n in enumerate(T.FEATURES)}


def diagnose(m, X, y, em):
    """Where the hits, misses and false alarms of one method lie (before-surface green or not, flat or not)."""
    px = T.RES ** 2 / 1e4
    green = X[..., 1] < GREEN
    flat = X[..., 11] < FLAT
    ref, fp = y & em, m & ~y & em
    rec = lambda sel: float((m & ref & sel).sum() / max((ref & sel).sum(), 1))
    return {'referenz_vorher_gruen_anteil': float((ref & green).sum() / max(ref.sum(), 1)),
            'recall_vorher_gruen': rec(green), 'recall_vorher_nicht_gruen': rec(~green),
            'fehlalarm_ha': float(fp.sum() * px),
            'fehlalarm_vorher_gruen_anteil': float((fp & green).sum() / max(fp.sum(), 1)),
            'fehlalarm_flach_anteil': float((fp & flat).sum() / max(fp.sum(), 1))}


def main():
    faelle = sys.argv[1:] or list(FAELLE)
    for f in faelle:
        if f not in FAELLE:
            sys.exit(f'unbekannter Fall {f}; möglich: {", ".join(FAELLE)}')
        if not os.path.exists(os.path.join(T.HERE, '.cache', f, 'ortho_vorher.tif')):
            sys.exit(f'Zuerst python build_weitere_faelle.py {f} ausführen (legt den Cache an).')
    if not os.path.exists(os.path.join(T.FONTANA_CACHE, 'ortho_vorher.tif')):
        sys.exit('Zuerst python build_fontana_data.py ausführen (legt den Cache an).')
    cm.RES = T.RES
    rng = np.random.default_rng(0)
    log('Merkmale Blatten ...')
    Xb, yb, vb = T.blatten()
    log('Merkmale Fontana ...')
    Xf, yf, ef, _, _, _, _, _ = T.fontana()
    models = {}
    # same order and random generator as drittes_ereignis.py -> the same three models as in the Misox test
    for name, parts in [('ml_beide', [(Xb, yb, vb), (Xf, yf, ef)]),
                        ('ml_blatten', [(Xb, yb, vb)]),
                        ('ml_fontana', [(Xf, yf, ef)])]:
        log(f'{name}: lernen ...')
        models[name] = Z.fit(parts, rng)
    med_train = {'blatten': medians(Xb, yb, vb), 'fontana': medians(Xf, yf, ef)}
    del Xb, Xf

    os.makedirs(OUT_ALL, exist_ok=True)
    path_all = os.path.join(OUT_ALL, 'uebersicht.json')
    alle = json.load(open(path_all, encoding='utf-8')) if os.path.exists(path_all) else {}
    for fall in faelle:
        log(f'Merkmale {fall} ...')
        d = load_case(fall)
        X, y, em = d['X'], d['y'], d['em']
        masks = {name: Z.predict(clf, X, em) for name, clf in models.items()}
        masks['ortho_change'] = d['m_ort']
        out = os.path.join(T.ROOT, 'results', fall)
        os.makedirs(out, exist_ok=True)
        results = {}
        for name, m in masks.items():
            s = score(m, y, em, T.RES ** 2)
            results[name] = {'mask': m, 'scores': s.as_dict(), 'diagnose': diagnose(m, X, y, em)}
            log(f"{fall:9s} {name:13s} IoU {s.iou:.3f}  P {s.precision:.3f}  R {s.recall:.3f}  "
                f"erkannt {s.area_det_m2/1e4:.1f} ha  Referenz {s.area_ref_m2/1e4:.1f} ha")
            cm.write_tif(m & em, d['tf'], os.path.join(out, f'detektion_{name}.tif'))
            cm.to_geojson(m & em, d['tf'], os.path.join(out, f'detektion_{name}.geojson'),
                          {'methode': name, 'label': LABELS[name]})
        meta = {'fall': fall, **FAELLE[fall], 'raster_m': T.RES,
                'bewertete_flaeche_km2': float(em.sum() * T.RES ** 2 / 1e6),
                'referenz_ha': float((y & em).sum() * T.RES ** 2 / 1e4), 'unsicher_ha': d['unsicher_ha'],
                'merkmale': T.FEATURES, 'schwelle': 0.5, 'pixel_pro_ereignis': Z.PER_EVENT_PX,
                'otsu_schwelle': round(d['t_ort'], 3),
                'median_merkmale_ablagerung_rest': {fall: medians(X, y, em), **med_train}}
        json.dump({'meta': meta, 'methoden': {k: {'label': LABELS[k], 'scores': v['scores'], 'diagnose': v['diagnose']}
                                              for k, v in results.items()}},
                  open(os.path.join(out, 'metrics.json'), 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
        rows, cols = np.where(em)
        sl = (slice(rows.min(), rows.max() + 1), slice(cols.min(), cols.max() + 1))
        cm.METHOD_LABELS.update(LABELS)
        fig = {k: {'mask': v['mask'][sl], 'scores': v['scores']} for k, v in results.items() if k != 'ml_fontana'}
        cm.figure(d['o1'][(slice(None),) + sl], y[sl], fig, em[sl], os.path.join(out, 'vergleich.png'),
                  'Untersuchungsgebiet', titel=f"{FAELLE[fall]['titel']}, ungesehenes Ereignis")
        write_case_md(out, meta, results)
        alle[fall] = {'titel': FAELLE[fall]['titel'], 'referenz_ha': meta['referenz_ha'],
                      'methoden': {k: v['scores'] for k, v in results.items()},
                      'diagnose': {k: v['diagnose'] for k, v in results.items()}}
        del d, X, masks, results
    json.dump(alle, open(path_all, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
    log(f'fertig: {OUT_ALL}')


def write_case_md(out, meta, results):
    L = [f"# Test an einem ungesehenen Ereignis: {meta['titel']}\n",
         f"- **Ereignis:** {meta['prozess']}. Vorher / nachher: {meta['bilder']}.",
         f"- **Bewertet:** Untersuchungsgebiet, {meta['bewertete_flaeche_km2']:.2f} km², Referenz "
         f"`referenz/{meta['fall']}_referenz.geojson` ({meta['referenz_ha']:.1f} ha Ablagerung, "
         f"{meta['unsicher_ha']:.1f} ha „unsicher“ ausgelassen), {meta['raster_m']:g}-m-Raster.",
         '- **Lernen:** nur Blatten und Fontana, je 150 000 Pixel; Merkmale, Modell, Schwelle 0.5 und Bereinigung wie in '
         '`drittes_ereignis.py`, vor dem ersten Lauf festgelegt. Nichts von diesem Ereignis wird zum Lernen oder '
         'Einstellen verwendet.\n',
         '| Methode | IoU | Precision | Recall | F1 | erkannt (ha) | Referenz (ha) |', '|---|---|---|---|---|---|---|']
    for k, r in results.items():
        s = r['scores']
        L.append(f"| {LABELS[k]} | {s['iou']:.2f} | {s['precision']:.2f} | {s['recall']:.2f} | {s['f1']:.2f} | "
                 f"{s['area_det_m2']/1e4:.1f} | {s['area_ref_m2']/1e4:.1f} |")
    L += ['\n![Vergleich](vergleich.png)\n', '## Wo Treffer und Fehlalarme liegen\n',
          '„Vorher grün“ heisst: normierter a*-Wert im Bild vorher unter −0.5 (Wiese, Wald, Gebüsch).\n',
          '| Methode | Referenz vorher grün | Recall dort | Recall sonst | Fehlalarm (ha) | davon vorher grün | davon flach (< 10°) |',
          '|---|---|---|---|---|---|---|']
    for k, r in results.items():
        g = r['diagnose']
        L.append(f"| {LABELS[k]} | {g['referenz_vorher_gruen_anteil']:.0%} | {g['recall_vorher_gruen']:.2f} | "
                 f"{g['recall_vorher_nicht_gruen']:.2f} | {g['fehlalarm_ha']:.1f} | {g['fehlalarm_vorher_gruen_anteil']:.0%} | "
                 f"{g['fehlalarm_flach_anteil']:.0%} |")
    md = meta['median_merkmale_ablagerung_rest']
    f = meta['fall']
    L += ['\n## Merkmale\n', 'Median, Ablagerung / Rest (normierte Werte, Neigung in Grad):\n',
          f'| Merkmal | Blatten | Fontana | {meta["titel"]} |', '|---|---|---|---|']
    for n in ('L_vorher', 'a_vorher', 'L_nachher', 'dL', 'farbaenderung', 'textur_nachher', 'neigung_vorher'):
        L.append(f"| {n} | {md['blatten'][n][0]:.2f} / {md['blatten'][n][1]:.2f} | {md['fontana'][n][0]:.2f} / "
                 f"{md['fontana'][n][1]:.2f} | {md[f][n][0]:.2f} / {md[f][n][1]:.2f} |")
    L += ['', 'Daten: © swisstopo (SWISSIMAGE, swissSURFACE3D), OGD-Bedingungen.']
    open(os.path.join(out, 'RESULTATE.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main()
