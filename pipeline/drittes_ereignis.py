"""Test on a third, unseen event: Sorte / Lostallo (Misox GR), 21 June 2024.

The model learns from Blatten 2025 and Fontana 2024 together and is then applied to Misox
without any further training. Nothing about Misox is used for learning or tuning.

Fixed before the first run on Misox (same as zwei_ereignisse.py):
  features   image-only (Lab colour before/after, colour change, texture, slope of the before surface),
             normalised per image on the area outside the evaluation area
  model      gradient-boosted trees, 150 000 learning pixels per event, threshold 0.5,
             clean-up as in compare_methods.py, 2 m grid

Methods scored on Misox:
  ml_beide       learned from Blatten + Fontana (the model this test is about)
  ml_blatten     learned from Blatten only (for comparison: does the second event help?)
  ml_fontana     learned from Fontana only
  ortho_change   unsupervised colour change (Otsu), run on Misox itself, no learning

Usage:  python drittes_ereignis.py   (needs build_fontana_data.py and build_misox_data.py once)
Writes: results/misox/ RESULTATE.md, metrics.json, vergleich.png, detektion_<methode>.geojson/.tif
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

MISOX_CACHE = os.path.join(T.HERE, '.cache', 'misox')
MISOX_AOI = os.path.join(T.ROOT, 'web', 'public', 'data', 'misox', 'aoi.geojson')
MISOX_REF = os.path.join(T.ROOT, 'referenz', 'misox_referenz.geojson')
OUT = os.path.join(T.ROOT, 'results', 'misox')
LABELS = {
    'ml_beide': 'ML aus Blatten + Fontana',
    'ml_blatten': 'ML nur aus Blatten',
    'ml_fontana': 'ML nur aus Fontana',
    'ortho_change': 'Farbänderung (Otsu), ohne Training',
}
log = cm.log


def misox():
    with rasterio.open(os.path.join(MISOX_CACHE, 'ortho_vorher.tif')) as s:
        b = tuple(s.bounds)
    RES = T.RES
    shp = (int(round((b[3] - b[1]) / RES)), int(round((b[2] - b[0]) / RES)))
    tf = from_origin(b[0], b[3], RES, RES)
    o0, _ = T.read_resampled(os.path.join(MISOX_CACHE, 'ortho_vorher.tif'), b, [1, 2, 3])
    o1, _ = T.read_resampled(os.path.join(MISOX_CACHE, 'ortho_nachher.tif'), b, [1, 2, 3])
    dsm, nd = T.read_resampled(os.path.join(MISOX_CACHE, 'dsm_vorher.tif'), b, [1])
    dsm = dsm[0].astype(np.float32)
    dsm[(dsm == nd) | (dsm < 0) | (dsm > 5000)] = np.nan
    aoi_mask = cm.rasterize(gpd.read_file(MISOX_AOI).to_crs(2056), tf, shp)
    ref = cm.read_reference(MISOX_REF)
    ref_mask = cm.rasterize(ref[ref.klasse == 'ablagerung'], tf, shp)
    unsure = cm.rasterize(ref[ref.klasse == 'unsicher'], tf, shp)
    # normalise on the part of the after-image outside the evaluation area (valley floor north and south)
    X, valid, m_ort, t = T.features(o0, o1, dsm, ~aoi_mask, aoi_mask)
    evalmask = aoi_mask & valid & ~unsure
    return X, ref_mask, evalmask, m_ort, t, o1, tf, float((unsure & aoi_mask).sum() * RES ** 2 / 1e4)


def main():
    for p in (os.path.join(T.FONTANA_CACHE, 'ortho_vorher.tif'), os.path.join(MISOX_CACHE, 'ortho_vorher.tif')):
        if not os.path.exists(p):
            sys.exit('Zuerst python build_fontana_data.py und python build_misox_data.py ausführen (legt den Cache an).')
    os.makedirs(OUT, exist_ok=True)
    cm.RES = T.RES
    rng = np.random.default_rng(0)
    log('Merkmale Blatten ...')
    Xb, yb, vb = T.blatten()
    log('Merkmale Fontana ...')
    Xf, yf, ef, _, _, _, _, _ = T.fontana()
    log('Merkmale Misox ...')
    Xm, ym, em, m_ort, t_ort, o1, tf, unsicher_ha = misox()

    masks = {}
    for name, parts in [('ml_beide', [(Xb, yb, vb), (Xf, yf, ef)]),
                        ('ml_blatten', [(Xb, yb, vb)]),
                        ('ml_fontana', [(Xf, yf, ef)])]:
        log(f'{name}: lernen und auf Misox anwenden ...')
        masks[name] = Z.predict(Z.fit(parts, rng), Xm, em)
    masks['ortho_change'] = m_ort

    results = {}
    for name, m in masks.items():
        s = score(m, ym, em, T.RES ** 2)
        results[name] = {'mask': m, 'scores': s.as_dict()}
        log(f"{name:13s} IoU {s.iou:.3f}  P {s.precision:.3f}  R {s.recall:.3f}  "
            f"erkannt {s.area_det_m2/1e4:.1f} ha  Referenz {s.area_ref_m2/1e4:.1f} ha")
        cm.write_tif(m & em, tf, os.path.join(OUT, f'detektion_{name}.tif'))
        cm.to_geojson(m & em, tf, os.path.join(OUT, f'detektion_{name}.geojson'), {'methode': name, 'label': LABELS[name]})

    med = lambda X, y, v: [(float(np.median(X[..., i][y & v])), float(np.median(X[..., i][~y & v]))) for i in range(len(T.FEATURES))]
    mb, mf, mm = med(Xb, yb, vb), med(Xf, yf, ef), med(Xm, ym, em)
    fp = masks['ml_beide'] & ~ym & em
    meta_fp = {'fehlalarm_ha': float(fp.sum() * T.RES ** 2 / 1e4),
               'anteil_vorher_gruen': float((fp & (Xm[..., 1] < -0.5)).sum() / max(fp.sum(), 1)),
               'anteil_flach_unter_10_grad': float((fp & (Xm[..., 11] < 10)).sum() / max(fp.sum(), 1))}
    meta = {'raster_m': T.RES, 'bewertete_flaeche_km2': float(em.sum() * T.RES ** 2 / 1e6),
            'referenz_ha': float((ym & em).sum() * T.RES ** 2 / 1e4), 'unsicher_ha': unsicher_ha,
            'merkmale': T.FEATURES, 'schwelle': 0.5, 'pixel_pro_ereignis': Z.PER_EVENT_PX,
            'otsu_schwelle_misox': round(t_ort, 3), 'fehlalarme_ml_beide': meta_fp,
            'median_merkmale': {n: {'blatten': [round(b[0], 2), round(b[1], 2)], 'fontana': [round(f[0], 2), round(f[1], 2)],
                                    'misox': [round(m[0], 2), round(m[1], 2)]} for n, b, f, m in zip(T.FEATURES, mb, mf, mm)}}
    json.dump({'meta': meta, 'methoden': {k: {'label': LABELS[k], 'scores': v['scores']} for k, v in results.items()}},
              open(os.path.join(OUT, 'metrics.json'), 'w', encoding='utf-8'), indent=2, ensure_ascii=False)

    rows, cols = np.where(em)
    sl = (slice(rows.min(), rows.max() + 1), slice(cols.min(), cols.max() + 1))
    cm.METHOD_LABELS.update(LABELS)
    fig = {k: {'mask': v['mask'][sl], 'scores': v['scores']} for k, v in results.items() if k != 'ml_fontana'}
    cm.figure(o1[(slice(None),) + sl], ym[sl], fig, em[sl], os.path.join(OUT, 'vergleich.png'), 'Untersuchungsgebiet',
              titel='Misox 2024, ungesehenes Ereignis')
    write_md(meta, results)
    log(f'fertig: {OUT}')


def write_md(meta, results):
    L = ['# Test an einem dritten, ungesehenen Ereignis: Misox 2024\n',
         'Erkennt ein Modell, das an Blatten 2025 und Fontana 2024 gelernt hat, die Ablagerungen eines Ereignisses, '
         'das es nie gesehen hat?\n',
         f"- **Test:** Unwetter Sorte / Lostallo (Misox GR), 21.06.2024. Vorher SWISSIMAGE 2022, nachher Rapid-Mapping-"
         f"Orthofoto vom 22.06.2024. Untersuchungsgebiet Talboden, {meta['bewertete_flaeche_km2']:.2f} km² bewertet, "
         f"Referenz `referenz/misox_referenz.geojson` ({meta['referenz_ha']:.1f} ha Ablagerung, "
         f"{meta['unsicher_ha']:.1f} ha „unsicher“ ausgelassen), {meta['raster_m']:g}-m-Raster.",
         '- **Lernen:** Blatten (ganzes Bildgebiet) und Fontana (Untersuchungsgebiet), je 150 000 Pixel. '
         'Nichts von Misox wird zum Lernen oder Einstellen verwendet.',
         '- **Vorab festgelegt:** Merkmale nur aus den Bildern (wie im Übertragungstest), Modell, Schwelle 0.5, '
         'Bereinigung. Alles gleich wie in `zwei_ereignisse.py`.\n',
         '| Methode | IoU | Precision | Recall | F1 | erkannt (ha) | Referenz (ha) |', '|---|---|---|---|---|---|---|']
    for k, r in results.items():
        s = r['scores']
        L.append(f"| {LABELS[k]} | {s['iou']:.2f} | {s['precision']:.2f} | {s['recall']:.2f} | {s['f1']:.2f} | "
                 f"{s['area_det_m2']/1e4:.1f} | {s['area_ref_m2']/1e4:.1f} |")
    fa = meta['fehlalarme_ml_beide']
    md = meta['median_merkmale']
    L += ['\n![Vergleich](vergleich.png)\n',
          '## Was der Test zeigt\n',
          '- Das Modell aus zwei Ereignissen ist am ungesehenen Ereignis doppelt so gut wie das Modell nur aus Blatten '
          f"(IoU {results['ml_beide']['scores']['iou']:.2f} statt {results['ml_blatten']['scores']['iou']:.2f}). "
          'Das zweite Ereignis hilft also.',
          '- Es ist aber nicht besser als die einfache Farbmethode ohne Training '
          f"(IoU {results['ortho_change']['scores']['iou']:.2f}). Beide finden etwa die Hälfte der Ablagerung und melden "
          'mehr Fehlalarm als richtige Fläche.',
          '- Die Werte in den beiden Kreuzvalidierungen (Blatten 0.83, Fontana 0.70) sagen also wenig darüber, '
          'wie gut das Modell bei einem neuen Ereignis ist.\n',
          '## Warum\n',
          'Median der Merkmale, Ablagerung / Rest (normierte Werte, Neigung in Grad):\n',
          '| Merkmal | Blatten | Fontana | Misox |', '|---|---|---|---|']
    for n in ('L_nachher', 'dL', 'farbaenderung', 'a_vorher', 'neigung_vorher'):
        L.append(f"| {n} | {md[n]['blatten'][0]:.2f} / {md[n]['blatten'][1]:.2f} | {md[n]['fontana'][0]:.2f} / "
                 f"{md[n]['fontana'][1]:.2f} | {md[n]['misox'][0]:.2f} / {md[n]['misox'][1]:.2f} |")
    L += ['',
          '- **Schwächere Farbänderung:** In Misox ist viel Ablagerung feiner Schlamm und Sand. Er ist kaum heller als '
          'der Boden vorher (dL 0.21 statt 1.0 bis 1.8), und die Farbänderung ist schwächer als bei Blatten und Fontana.',
          f"- **Fehlalarme auf Wiesen und Feldern:** Von {fa['fehlalarm_ha']:.0f} ha Fehlalarm des Modells aus zwei "
          f"Ereignissen waren {fa['anteil_vorher_gruen']:.0%} vorher grün und {fa['anteil_flach_unter_10_grad']:.0%} "
          'flach (unter 10°). Zwischen 2022 und Juni 2024 wurden viele Felder gemäht, umgepflügt oder anders bebaut. Das '
          'wertet das Modell als Ablagerung, weil es in Blatten gelernt hat: „vorher Wiese, jetzt anders = Ablagerung“.',
          '- **Flacher Talboden:** Die Ablagerungen in Misox liegen fast flach (Median 3°). In Blatten und Fontana '
          'lagen sie auf 28° bzw. 38° (gemessen am Oberflächenmodell vorher, mit Bäumen). '
          'Diese Kombination hat das Modell nie gesehen.',
          '- **Verpasst:** vor allem der graue Murgangschutt bei Sorte und der Seitenbach beim Hallenplatz.\n',

          'Daten: © swisstopo (SWISSIMAGE, swissSURFACE3D, Rapid Mapping), OGD-Bedingungen.']
    open(os.path.join(OUT, 'RESULTATE.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main()
