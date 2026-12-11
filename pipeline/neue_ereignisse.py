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
HELL = 0.5       # normalised L* before above this and not green = bright bare surface (debris, rock, gravel, roads)
FLAT = 10        # degrees
FI = {n: i for i, n in enumerate(T.FEATURES)}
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
    """Where the hits, misses and false alarms of one method lie (before-surface green, bright and bare, flat)."""
    px = T.RES ** 2 / 1e4
    green = X[..., FI['a_vorher']] < GREEN
    bare = ~green & (X[..., FI['L_vorher']] > HELL)
    flat = X[..., FI['neigung_vorher']] < FLAT
    ref, tp, fn, fp = y & em, m & y & em, ~m & y & em, m & ~y & em
    rec = lambda sel: float((m & ref & sel).sum() / max((ref & sel).sum(), 1))
    share = lambda a, sel: float((a & sel).sum() / max(a.sum(), 1))
    med = lambda sel: round(float(np.median(X[..., FI['farbaenderung']][sel])), 2) if sel.any() else None
    return {'referenz_vorher_gruen_anteil': share(ref, green),
            'recall_vorher_gruen': rec(green), 'recall_vorher_nicht_gruen': rec(~green),
            'treffer_vorher_hell_kahl_anteil': share(tp, bare),
            'fehlalarm_ha': float(fp.sum() * px),
            'fehlalarm_vorher_gruen_anteil': share(fp, green),
            'fehlalarm_vorher_hell_kahl_anteil': share(fp, bare),
            'fehlalarm_flach_anteil': share(fp, flat),
            'farbaenderung_median': {'treffer': med(tp), 'verpasst': med(fn), 'fehlalarm': med(fp)}}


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
        h, w = em[sl].shape
        H = 5.6 if w >= h else 7.0          # tall study areas (Val Roseg) get taller, narrower panels
        pw = float(np.clip(H * w / h, 3.0, 6.0))
        cm.figure(d['o1'][(slice(None),) + sl], y[sl], fig, em[sl], os.path.join(out, 'vergleich.png'),
                  'Untersuchungsgebiet', titel=f"{FAELLE[fall]['titel']}, ungesehenes Ereignis",
                  figsize=(pw * len(fig), H))
        write_case_md(out, meta, results)
        alle[fall] = {'titel': FAELLE[fall]['titel'], 'referenz_ha': meta['referenz_ha'],
                      'methoden': {k: v['scores'] for k, v in results.items()},
                      'diagnose': {k: v['diagnose'] for k, v in results.items()}}
        del d, X, masks, results
    mx = os.path.join(T.ROOT, 'results', 'misox', 'metrics.json')
    if os.path.exists(mx):                       # read only: the Misox test itself is drittes_ereignis.py
        dm = json.load(open(mx, encoding='utf-8'))
        alle['misox'] = {'titel': 'Misox 2024', 'referenz_ha': dm['meta']['referenz_ha'],
                         'methoden': {k: v['scores'] for k, v in dm['methoden'].items()},
                         'quelle': 'results/misox/metrics.json (drittes_ereignis.py)'}
    json.dump(alle, open(path_all, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
    write_summary_md(alle)
    log(f'fertig: {OUT_ALL}')


# What the tests show, written after the first run of this script (settings and code unchanged since,
# apart from the extra diagnostics and the figure size). The numbers are those of that run.
BEFUNDE = {
    'roseg': [
        'Das Modell findet den Teil der Ablagerung, der im Talboden auf Wiesen liegt (Recall 0.91 dort, wo es '
        'vorher grün war). Den Sturzschutt auf der Gletscherzunge und im Tschierva-Vorfeld verpasst es fast ganz '
        '(Recall 0.01).',
        'Dort liegt grauer Sturzschutt auf grauem Moränen- und Gletscherschutt. Die Farbe hat sich auf der '
        'verpassten Ablagerung weniger verändert (Median 0.77) als auf der Fläche ohne Ablagerung (1.68). Mit '
        'Farbmerkmalen allein ist dieser Teil kaum zu finden.',
        'Fehlalarm 170 ha, davon 96 % vorher grün. Alpweiden und Zwergsträucher sind im Bild 2022 grün und im '
        'Bild 2025 braun; das Bild 2025 wurde offenbar später im Jahr aufgenommen (auch die Schatten sind länger). '
        'Dazu kommen verschobene Rinnen und Kiesbänke im Flussbett. Die Farbmethode ohne Training hat dasselbe '
        'Problem (193 ha Fehlalarm).',
        'Das Modell nur aus Blatten ist hier etwas besser (IoU 0.15), das Modell nur aus Fontana findet fast '
        'nichts (0.00).',
    ],
    'lavizzara': [
        'Der beste der neuen Tests. Lavizzara lag im selben Unwetter wie Fontana (30.06.2024), die Ablagerung ist '
        'wie dort heller, frischer Murgangschutt (Median L_nachher 1.47, in Fontana 2.13). Das Modell nur aus '
        'Fontana ist gleich gut (IoU 0.48).',
        'Das Modell nur aus Blatten findet fast nichts (IoU 0.00). Die Ablagerung in Blatten war viel weniger '
        'hell (Median L_nachher 0.47).',
        'Verpasst wird vor allem Schutt, der sich weniger vom Boden vorher abhebt (Median der Farbänderung 1.07, '
        'bei den Treffern 2.01).',
        'Fehlalarm 12 ha in kleinen Flecken, der grösste 0.5 ha. Die Farbmethode ohne Training meldet 83 ha '
        'Fehlalarm.',
    ],
    'brienz': [
        'Das Modell findet 90 % der Ablagerung, meldet aber mehr Fehlalarm (27 ha) als richtig erkannte Fläche '
        '(19.5 ha), vor allem auf altem Schutt der Rutschung westlich der Ablagerung. 84 % dieser Fehlalarme waren '
        'schon 2022 hell und nicht grün, und ihre Farbe hat sich kaum verändert (Median 0.55, Fläche ohne '
        'Ablagerung 0.47).',
        'Auch die Treffer lagen zu 86 % auf Flächen, die schon vorher hell und nicht grün waren (Farbänderung im '
        'Median 0.70). Verpasst werden dagegen Stellen mit starker Farbänderung (Median 4.27), vor allem wo Wald '
        'und Wiese verschüttet wurden (Recall 0.55 dort, wo es vorher grün war). Das Modell erkennt hier hellen '
        'Schutt im Bild nachher, nicht die Veränderung: neuer und alter Schutt haben fast dieselbe Farbe.',
        'Von Auge trennt sie das Muster der Oberfläche. Auf altem Schutt ist das Muster von 2022 noch da, '
        'teils um einige Meter verschoben, auf neuem Schutt nicht. Dieses Merkmal hat das Modell nicht.',
        'Die Farbmethode ohne Training findet den unteren Teil, wo Wald, Wiese und Strasse verschüttet wurden '
        '(Recall 1.00 dort, wo es vorher grün war, sonst 0.14). Das Modell nur aus Blatten findet nichts '
        '(IoU 0.00): die Ablagerung in Brienz ist viel heller (Median L_nachher 2.51) als in Blatten (0.47).',
    ],
}


def write_case_md(out, meta, results):
    f = meta['fall']
    L = [f"# Test an einem ungesehenen Ereignis: {meta['titel']}\n",
         'Erkennt ein Modell, das an Blatten 2025 und Fontana 2024 gelernt hat, die Ablagerungen eines Ereignisses, '
         'das es nie gesehen hat? Alle ungesehenen Ereignisse im Vergleich: '
         '[neue_ereignisse/RESULTATE.md](../neue_ereignisse/RESULTATE.md).\n',
         f"- **Ereignis:** {meta['prozess']}. Vorher / nachher: {meta['bilder']}.",
         f"- **Bewertet:** Untersuchungsgebiet, {meta['bewertete_flaeche_km2']:.2f} km², Referenz "
         f"`referenz/{f}_referenz.geojson` ({meta['referenz_ha']:.1f} ha Ablagerung, "
         f"{meta['unsicher_ha']:.1f} ha „unsicher“ ausgelassen), {meta['raster_m']:g}-m-Raster.",
         '- **Lernen:** nur Blatten und Fontana, je 150 000 Pixel; Merkmale, Modell, Schwelle 0.5 und Bereinigung wie in '
         '`drittes_ereignis.py`, vor dem ersten Lauf festgelegt. Nichts von diesem Ereignis wird zum Lernen oder '
         'Einstellen verwendet.\n',
         '| Methode | IoU | Precision | Recall | F1 | erkannt (ha) | Referenz (ha) |', '|---|---|---|---|---|---|---|']
    for k, r in results.items():
        s = r['scores']
        L.append(f"| {LABELS[k]} | {s['iou']:.2f} | {s['precision']:.2f} | {s['recall']:.2f} | {s['f1']:.2f} | "
                 f"{s['area_det_m2']/1e4:.1f} | {s['area_ref_m2']/1e4:.1f} |")
    L += ['\n![Vergleich](vergleich.png)\n']
    if f in BEFUNDE:
        L += ['## Was der Test zeigt\n'] + [f'- {b}' for b in BEFUNDE[f]] + ['']
    L += ['## Wo Treffer und Fehlalarme liegen\n',
          '„Vorher grün“: normierter a*-Wert im Bild vorher unter −0.5 (Wiese, Wald, Gebüsch). '
          '„Vorher hell, nicht grün“: nicht grün und normierter L*-Wert vorher über 0.5 (meist Schutt, Fels, Kies; '
          'auch Strassen und Dächer).\n',
          '| Methode | Referenz vorher grün | Recall dort | Recall sonst | Treffer vorher hell, nicht grün | '
          'Fehlalarm (ha) | davon vorher grün | davon vorher hell, nicht grün | davon flach (< 10°) |',
          '|---|---|---|---|---|---|---|---|---|']
    for k, r in results.items():
        g = r['diagnose']
        L.append(f"| {LABELS[k]} | {g['referenz_vorher_gruen_anteil']:.0%} | {g['recall_vorher_gruen']:.2f} | "
                 f"{g['recall_vorher_nicht_gruen']:.2f} | {g['treffer_vorher_hell_kahl_anteil']:.0%} | "
                 f"{g['fehlalarm_ha']:.1f} | {g['fehlalarm_vorher_gruen_anteil']:.0%} | "
                 f"{g['fehlalarm_vorher_hell_kahl_anteil']:.0%} | {g['fehlalarm_flach_anteil']:.0%} |")
    md = meta['median_merkmale_ablagerung_rest']
    fm = results['ml_beide']['diagnose']['farbaenderung_median']
    L += ['', f"Median der Farbänderung beim Modell aus Blatten + Fontana: Treffer {fm['treffer']:.2f}, verpasst "
              f"{fm['verpasst']:.2f}, Fehlalarm {fm['fehlalarm']:.2f}; ganze Fläche ohne Ablagerung "
              f"{md[f]['farbaenderung'][1]:.2f}.",
          '\n## Merkmale\n', 'Median, Ablagerung / Rest (normierte Werte, Neigung in Grad):\n',
          f'| Merkmal | Blatten | Fontana | {meta["titel"]} |', '|---|---|---|---|']
    for n in ('L_vorher', 'a_vorher', 'L_nachher', 'dL', 'farbaenderung', 'textur_nachher', 'neigung_vorher'):
        L.append(f"| {n} | {md['blatten'][n][0]:.2f} / {md['blatten'][n][1]:.2f} | {md['fontana'][n][0]:.2f} / "
                 f"{md['fontana'][n][1]:.2f} | {md[f][n][0]:.2f} / {md[f][n][1]:.2f} |")
    L += ['', 'Daten: © swisstopo (SWISSIMAGE, swissSURFACE3D), OGD-Bedingungen.']
    open(os.path.join(out, 'RESULTATE.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')


REIHENFOLGE = ['misox', 'roseg', 'lavizzara', 'brienz']      # in the order the events were tested
PROZESS_KURZ = {'misox': 'Murgänge und Hochwasser', 'roseg': 'Fels-Eis-Lawine',
                'lavizzara': 'Murgänge und Hochwasser', 'brienz': 'Schuttstrom'}
FAZIT = [
    'Das Modell aus beiden Ereignissen ist an drei von vier ungesehenen Ereignissen besser als die Farbmethode '
    'ohne Training (IoU im Mittel 0.30 gegenüber 0.18). In Misox sind beide etwa gleich (0.20 und 0.21).',
    'Es funktioniert dort, wo das neue Ereignis einem gelernten gleicht. Lavizzara lag im selben Unwetter wie '
    'Fontana, mit ähnlich hellem Murgangschutt (IoU 0.48). Wo die Ablagerung anders aussieht, findet es sie '
    'nicht, etwa den grauen Sturzschutt auf grauem Gletscherschutt im Val Roseg.',
    'Jedes Lern-Ereignis deckt eine andere Art von Ablagerung ab. Das Modell nur aus Blatten findet Ablagerung auf '
    'vorher grünen Flächen (Val Roseg 0.15, Misox 0.10), aber keinen hellen Schutt (Lavizzara und Brienz 0.00). '
    'Das Modell nur aus Fontana ist umgekehrt (Lavizzara 0.48, Brienz 0.44, Val Roseg 0.00, Misox 0.04). Zusammen '
    'liegt das Modell nie mehr als 0.04 hinter dem besseren der beiden und ist in Misox klar besser als beide.',
    'Die meisten Fehlalarme sind Flächen, die sich ohne Ereignis verändert haben oder wie frischer Schutt aussehen: '
    'Alpweiden, die im Bild 2025 braun statt grün sind (Val Roseg), gemähte oder umgepflügte Felder (Misox), alter '
    'Schutt der Rutschung (Brienz). Ein Modell, das jedes Pixel nur nach seinen Farben beurteilt, kann sie nicht '
    'von einer Ablagerung trennen.',
    'Die Werte aus den Kreuzvalidierungen in Blatten (0.83) und Fontana (0.70) sagen wenig darüber, wie gut das '
    'Modell an einem neuen Ereignis ist. Dort liegt es zwischen 0.13 und 0.48.',
]


def write_summary_md(alle):
    ev = [f for f in REIHENFOLGE if f in alle]
    L = ['# Vier ungesehene Ereignisse: wie gut überträgt sich das Modell?\n',
         'Das Modell lernt an Blatten 2025 und Fontana 2024 und wird ohne weiteres Training auf Ereignisse angewendet, '
         'die es nie gesehen hat. Misox wurde zuerst getestet (`drittes_ereignis.py`), Val Roseg, Lavizzara und '
         'Brienz danach mit denselben, vorab festgelegten Einstellungen (`neue_ereignisse.py`). Die Referenzen wurden '
         'von Auge gezeichnet, bevor eine Methode auf dem Ereignis lief.\n',
         '**Lesehilfe:** IoU = Überlappung mit der Referenz geteilt durch die Vereinigung (1 = deckungsgleich). '
         'Precision = welcher Anteil der erkannten Fläche wirklich Ablagerung ist. Recall = welcher Anteil der '
         'Ablagerung gefunden wurde.\n',
         '## IoU je Ereignis und Methode\n',
         '| Ereignis | Prozess | Referenz (ha) | ' + ' | '.join(LABELS[k] for k in LABELS) + ' |',
         '|---|---|---|' + '---|' * len(LABELS)]
    for f in ev:
        a = alle[f]
        L.append(f"| [{a['titel']}](../{f}/RESULTATE.md) | {PROZESS_KURZ[f]} | {a['referenz_ha']:.1f} | "
                 + ' | '.join(f"{a['methoden'][k]['iou']:.2f}" for k in LABELS) + ' |')
    mean = {k: float(np.mean([alle[f]['methoden'][k]['iou'] for f in ev])) for k in LABELS}
    L.append(f'| **Mittel** | | | ' + ' | '.join(f'**{mean[k]:.2f}**' for k in LABELS) + ' |')
    L += ['\n## Modell aus Blatten + Fontana im Detail\n',
          '| Ereignis | IoU | Precision | Recall | erkannt (ha) | Referenz (ha) |', '|---|---|---|---|---|---|']
    for f in ev:
        s = alle[f]['methoden']['ml_beide']
        L.append(f"| {alle[f]['titel']} | {s['iou']:.2f} | {s['precision']:.2f} | {s['recall']:.2f} | "
                 f"{s['area_det_m2']/1e4:.1f} | {s['area_ref_m2']/1e4:.1f} |")
    L += ['\n## Was die Tests zeigen\n'] + [f'- {b}' for b in FAZIT]
    L += ['', 'Einzelheiten und Karten: '
          + ', '.join(f"[{alle[f]['titel']}](../{f}/RESULTATE.md)" for f in ev) + '.', '',
          'Daten: © swisstopo (SWISSIMAGE, swissSURFACE3D, Rapid Mapping), OGD-Bedingungen.']
    open(os.path.join(OUT_ALL, 'RESULTATE.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main()
