"""Compare deposit-detection methods for Blatten with a hand-drawn reference outline.

Methods (all on a common 1 m grid in LV95, evaluated inside the valley-floor AOI):

  dsm_diff      Surface rose by at least +2 m between 19.05. and 30.05.2025
                (DSM 30.05. minus DSM 19.05.). The 2 m threshold comes from the
                noise in stable areas (NMAD 1.0 m), not from the reference.
  ortho_change  Unsupervised colour change between the two orthophotos
                (change vector in Lab colour space, each date normalised on its
                own, Otsu threshold). Finds *any* change, not only deposit.

Both masks get the same clean-up: morphological opening (r = 2 m), then
patches and holes smaller than 500 m2 are removed.

The reference comes from the "Referenz zeichnen" tool in the viewer (GeoJSON,
WGS84). Features with property klasse = "unsicher" are left out of the scoring.

Usage:
  python compare_methods.py --referenz ../referenz/blatten_referenz.geojson

Writes into ../results/blatten/: metrics.json, RESULTATE.md, vergleich.png,
dsm_schwelle_sensitivitaet.csv, detektion_<methode>.geojson / .tif
Data: (c) swisstopo, OGD terms (attribution required).
"""
import argparse, csv, json, os, sys
import numpy as np
import geopandas as gpd
import rasterio
from rasterio import features
from rasterio.transform import from_origin
from scipy import ndimage
from shapely.geometry import shape, mapping
from shapely.ops import unary_union

from metrics import score

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
AOI_DEFAULT = os.path.join(ROOT, 'web', 'public', 'data', 'aoi.geojson')
REF_DEFAULT = os.path.join(ROOT, 'referenz', 'blatten_referenz.geojson')
OUT_DEFAULT = os.path.join(ROOT, 'results', 'blatten')
CACHE = os.path.join(HERE, '.cache')

RES = 1.0              # m
DSM_THRESHOLD = 2.0    # m, ~2 x NMAD of stable areas (data check, step 1)
OPEN_RADIUS = 2        # px
MIN_AREA = 500         # m2, smaller patches / holes are removed
SWEEP = [0.5, 1, 1.5, 2, 3, 4, 5, 6, 8, 10]

METHOD_LABELS = {
    'dsm_diff': 'DSM-Differenz ≥ +2 m',
    'ortho_change': 'Orthofoto-Farbänderung (Otsu)',
}


def log(*a): print(*a, flush=True)


# ---------------------------------------------------------------- grid & data

def grid_for(aoi_2056):
    minx, miny, maxx, maxy = aoi_2056.total_bounds
    pad = 50
    minx, miny = np.floor((minx - pad) / 10) * 10, np.floor((miny - pad) / 10) * 10
    maxx, maxy = np.ceil((maxx + pad) / 10) * 10, np.ceil((maxy + pad) / 10) * 10
    w, h = int((maxx - minx) / RES), int((maxy - miny) / RES)
    return (minx, miny, maxx, maxy), from_origin(minx, maxy, RES, RES), (h, w)


def load(key, bounds, bands=None):
    """Read a swisstopo COG window (cached as .npy so reruns are fast)."""
    os.makedirs(CACHE, exist_ok=True)
    tag = f'{key}_{"_".join(str(int(b)) for b in bounds)}_{RES}.npy'
    path = os.path.join(CACHE, tag)
    if os.path.exists(path):
        return np.load(path)
    from build_viewer_data import read_window, clean_dsm
    log(f'lade {key} von data.geo.admin.ch ...')
    a, _, nd = read_window(key, RES, bands=bands, bounds=bounds)
    if key.startswith('dsm'):
        a = clean_dsm(a, nd)
    np.save(path, a)
    return a


def rasterize(gdf, transform, shape_):
    if gdf.empty:
        return np.zeros(shape_, bool)
    return features.rasterize(((g, 1) for g in gdf.geometry), out_shape=shape_, transform=transform,
                              fill=0, dtype='uint8').astype(bool)


def read_reference(path):
    ref = gpd.read_file(path)
    if ref.crs is None:
        ref = ref.set_crs(4326)
    ref = ref.to_crs(2056)
    ref = ref[ref.geometry.notna() & ~ref.geometry.is_empty]
    ref = ref[ref.geom_type.isin(['Polygon', 'MultiPolygon'])].copy()
    if 'klasse' not in ref.columns:
        ref['klasse'] = 'ablagerung'
    ref['klasse'] = ref['klasse'].fillna('ablagerung').str.lower()
    unknown = set(ref['klasse']) - {'ablagerung', 'unsicher'}
    if unknown:
        sys.exit(f'Unbekannte Klasse(n) in der Referenz: {unknown}. Erlaubt: ablagerung, unsicher')
    ref['geometry'] = ref.geometry.buffer(0)
    return ref


# -------------------------------------------------------------------- methods

def cleanup(mask):
    st = ndimage.generate_binary_structure(2, 1)
    m = ndimage.binary_opening(mask, structure=st, iterations=OPEN_RADIUS)
    min_px = int(MIN_AREA / RES ** 2)
    lab, n = ndimage.label(m)
    if n:
        sizes = ndimage.sum(m, lab, range(1, n + 1))
        m = np.isin(lab, np.flatnonzero(sizes >= min_px) + 1)
    holes = ~m
    lab, n = ndimage.label(holes)
    if n:
        sizes = ndimage.sum(holes, lab, range(1, n + 1))
        m |= np.isin(lab, np.flatnonzero(sizes < min_px) + 1)
    return m


def method_dsm_diff(d19, d30, threshold=DSM_THRESHOLD):
    dh = d30 - d19
    valid = np.isfinite(dh)
    return cleanup(valid & (np.nan_to_num(dh, nan=-999) >= threshold)), valid, dh


def otsu(values, bins=256):
    hist, edges = np.histogram(values, bins=bins)
    mids = (edges[:-1] + edges[1:]) / 2
    w0 = np.cumsum(hist); w1 = w0[-1] - w0
    m0 = np.cumsum(hist * mids) / np.maximum(w0, 1)
    m1 = (np.sum(hist * mids) - np.cumsum(hist * mids)) / np.maximum(w1, 1)
    return mids[np.argmax(w0 * w1 * (m0 - m1) ** 2)]


def method_ortho_change(o19, o30, region):
    from skimage.color import rgb2lab
    valid = (o19.max(axis=0) > 0) & (o30.max(axis=0) > 0)
    norm = []
    for o in (o19, o30):
        lab = rgb2lab(np.moveaxis(o, 0, -1).astype(np.float32) / 255)
        sel = valid & region
        n = np.empty_like(lab)
        for c in range(3):   # robust per-date normalisation: evens out light and exposure
            ch = lab[..., c]
            med = np.median(ch[sel]); nmad = 1.4826 * np.median(np.abs(ch[sel] - med))
            n[..., c] = ndimage.gaussian_filter((ch - med) / max(nmad, 1e-6), 2)
        norm.append(n)
    mag = np.sqrt(((norm[1] - norm[0]) ** 2).sum(-1))
    t = otsu(mag[valid & region])
    log(f'  ortho_change: Otsu-Schwelle {t:.2f} (Änderungsbetrag, normiert)')
    return cleanup(valid & (mag >= t)), valid, mag, float(t)


# -------------------------------------------------------------------- outputs

def to_geojson(mask, transform, path, props):
    geoms = [shape(g) for g, v in features.shapes(mask.astype(np.uint8), mask=mask, transform=transform) if v == 1]
    g = gpd.GeoDataFrame([props], geometry=[unary_union(geoms).simplify(1.0) if geoms else None], crs=2056)
    g.to_crs(4326).to_file(path, driver='GeoJSON')


def write_tif(mask, transform, path):
    with rasterio.open(path, 'w', driver='GTiff', height=mask.shape[0], width=mask.shape[1], count=1,
                       dtype='uint8', crs='EPSG:2056', transform=transform, nodata=255,
                       compress='deflate', nbits=1) as d:
        d.write(mask.astype(np.uint8), 1)


def figure(o30, ref_mask, results, evalmask, path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    grey = np.moveaxis(o30, 0, -1).mean(-1) / 255
    n = len(results)
    fig, axes = plt.subplots(1, n, figsize=(7 * n, 6.2), constrained_layout=True)
    axes = np.atleast_1d(axes)
    for ax, (name, r) in zip(axes, results.items()):
        d = r['mask'] & evalmask; rf = ref_mask & evalmask
        rgb = np.stack([grey] * 3, -1) * 0.75
        rgb[d & rf] = (0.10, 0.70, 0.30)     # richtig erkannt
        rgb[d & ~rf] = (1.00, 0.55, 0.00)    # Fehlalarm
        rgb[~d & rf] = (0.85, 0.10, 0.65)    # verpasst
        rgb[~evalmask] *= 0.45
        ax.imshow(rgb, interpolation='nearest')
        ax.contour(ref_mask, levels=[0.5], colors='white', linewidths=0.8)
        s = r['scores']
        ax.set_title(f"{METHOD_LABELS[name]}\nIoU {s['iou']:.2f} · Precision {s['precision']:.2f} · Recall {s['recall']:.2f}",
                     fontsize=11)
        ax.set_axis_off()
    from matplotlib.patches import Patch
    fig.legend(handles=[Patch(color=(0.10, 0.70, 0.30), label='richtig erkannt'),
                        Patch(color=(1.00, 0.55, 0.00), label='Fehlalarm'),
                        Patch(color=(0.85, 0.10, 0.65), label='verpasst'),
                        Patch(facecolor='none', edgecolor='k', label='weiss: Referenz-Umriss')],
               loc='lower center', ncol=4, frameon=False, bbox_to_anchor=(0.5, -0.06))
    fig.suptitle('Blatten 2025: Methoden gegen Referenz (Talboden-AOI). Daten © swisstopo', fontsize=12, y=1.06)
    fig.savefig(path, dpi=130, bbox_inches='tight')
    plt.close(fig)


def write_markdown(path, meta, results, sweep):
    L = []
    L.append('# Methodenvergleich Blatten 2025\n')
    L.append(f"Referenz: `{meta['referenz']}` ({meta['referenz_info']}). Ausgewertet im Talboden-AOI "
             f"({meta['aoi_km2']:.2f} km²) auf einem 1-m-Raster.\n")
    L.append(f"- Referenzfläche (Ablagerung) im AOI: **{meta['ref_in_aoi_ha']:.1f} ha**")
    if meta['ref_outside_aoi_ha'] > 0.05:
        L.append(f"- Referenzfläche ausserhalb des AOI (nicht bewertet): {meta['ref_outside_aoi_ha']:.1f} ha")
    if meta['unsicher_ha'] > 0:
        L.append(f"- Als „unsicher“ markiert und ausgelassen: {meta['unsicher_ha']:.1f} ha")
    L.append('\n| Methode | IoU | Precision | Recall | F1 | erkannt (ha) | Referenz (ha) |')
    L.append('|---|---|---|---|---|---|---|')
    for name, r in results.items():
        s = r['scores']
        L.append(f"| {METHOD_LABELS[name]} | {s['iou']:.2f} | {s['precision']:.2f} | {s['recall']:.2f} | {s['f1']:.2f} | "
                 f"{s['area_det_m2']/1e4:.1f} | {s['area_ref_m2']/1e4:.1f} |")
    L.append('\n**Lesehilfe:** Precision = welcher Anteil der erkannten Fläche wirklich Ablagerung ist. '
             'Recall = welcher Anteil der Ablagerung gefunden wurde. IoU = Überlappung geteilt durch Vereinigung.\n')
    L.append('## Empfindlichkeit der DSM-Schwelle\n')
    L.append('Nur zur Einordnung. Die Schwelle von 2 m ist vorab aus dem Rauschen festgelegt und wird '
             '**nicht** an der Referenz optimiert, sonst wäre der Vergleich geschönt.\n')
    L.append('| Schwelle (m) | IoU | Precision | Recall |')
    L.append('|---|---|---|---|')
    for row in sweep:
        L.append(f"| {row['schwelle_m']:g} | {row['iou']:.2f} | {row['precision']:.2f} | {row['recall']:.2f} |")
    L.append('\n![Vergleich](vergleich.png)\n')
    L.append('Daten: © swisstopo (Rapid Mapping Blatten 2025), OGD-Bedingungen.')
    open(path, 'w', encoding='utf-8').write('\n'.join(L) + '\n')


# ----------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--referenz', default=REF_DEFAULT, help='GeoJSON/GPKG aus dem Viewer (Standard: referenz/blatten_referenz.geojson)')
    ap.add_argument('--aoi', default=AOI_DEFAULT)
    ap.add_argument('--out', default=OUT_DEFAULT)
    a = ap.parse_args()

    if not os.path.exists(a.referenz):
        sys.exit(f'Keine Referenz gefunden: {a.referenz}\n'
                 'Zeichne sie im Viewer unter "Referenz zeichnen", lade sie herunter und lege sie dort ab '
                 '(Anleitung: referenz/README.md).')
    os.makedirs(a.out, exist_ok=True)

    aoi = gpd.read_file(a.aoi).to_crs(2056)
    bounds, tf, shp = grid_for(aoi)
    aoi_mask = rasterize(aoi, tf, shp)

    ref = read_reference(a.referenz)
    dep = ref[ref['klasse'] == 'ablagerung']
    uns = ref[ref['klasse'] == 'unsicher']
    ref_mask = rasterize(dep, tf, shp)
    unsure = rasterize(uns, tf, shp)
    dep_union = unary_union(list(dep.geometry)) if len(dep) else None
    aoi_union = unary_union(list(aoi.geometry))
    if dep_union is None or dep_union.is_empty:
        sys.exit('Die Referenz enthält keine Fläche der Klasse "ablagerung".')

    d19, d30 = load('dsm19', bounds), load('dsm30', bounds)
    o19, o30 = load('ortho19', bounds, bands=[1, 2, 3]), load('ortho30', bounds, bands=[1, 2, 3])

    if not (ref_mask & aoi_mask).any():
        sys.exit('Die Referenz liegt ganz ausserhalb des Untersuchungsgebiets (gelbe Linie im Viewer). '
                 'Bewertet wird nur innerhalb davon.')

    results = {}
    m_dsm, v_dsm, dh = method_dsm_diff(d19, d30)
    m_ort, v_ort, mag, t_ort = method_ortho_change(o19, o30, aoi_mask)
    # one common evaluation area so all methods are scored on the same pixels
    evalmask = aoi_mask & v_dsm & v_ort & ~unsure
    params = {'dsm_diff': {'schwelle_m': DSM_THRESHOLD}, 'ortho_change': {'otsu_schwelle': round(t_ort, 3)}}
    for name, m in [('dsm_diff', m_dsm), ('ortho_change', m_ort)]:
        s = score(m, ref_mask, evalmask, RES ** 2)
        results[name] = {'mask': m, 'scores': s.as_dict(), 'parameter': params[name]}
        log(f"{name:13s} IoU {s.iou:.3f}  P {s.precision:.3f}  R {s.recall:.3f}  "
            f"erkannt {s.area_det_m2/1e4:.1f} ha  Referenz {s.area_ref_m2/1e4:.1f} ha")
        write_tif(m & aoi_mask, tf, os.path.join(a.out, f'detektion_{name}.tif'))
        to_geojson(m & aoi_mask, tf, os.path.join(a.out, f'detektion_{name}.geojson'),
                   {'methode': name, 'label': METHOD_LABELS[name]})

    sweep = []
    for t in SWEEP:
        m, _, _ = method_dsm_diff(d19, d30, t)
        s = score(m, ref_mask, evalmask, RES ** 2)
        sweep.append({'schwelle_m': t, 'iou': s.iou, 'precision': s.precision, 'recall': s.recall})
    with open(os.path.join(a.out, 'dsm_schwelle_sensitivitaet.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(sweep[0]))
        w.writeheader()
        for row in sweep: w.writerow({k: round(v, 4) for k, v in row.items()})

    info = []
    for k in ('autor', 'erstellt'):
        if k in ref.columns and ref[k].notna().any():
            info.append(f"{k}: {ref[k].dropna().iloc[0]}")
    meta = {
        'referenz': os.path.relpath(a.referenz, ROOT) if a.referenz.startswith(ROOT) else os.path.basename(a.referenz),
        'referenz_info': ', '.join(info) or f'{len(ref)} Flächen',
        'aoi_km2': aoi.area.sum() / 1e6,
        'ref_in_aoi_ha': dep_union.intersection(aoi_union).area / 1e4,
        'ref_outside_aoi_ha': dep_union.difference(aoi_union).area / 1e4,
        'unsicher_ha': unary_union(list(uns.geometry)).intersection(aoi_union).area / 1e4 if len(uns) else 0.0,
        'raster_m': RES, 'bewertete_flaeche_km2': evalmask.sum() * RES ** 2 / 1e6,
    }
    json.dump({'meta': meta,
               'methoden': {k: {'label': METHOD_LABELS[k], 'parameter': v['parameter'], 'scores': v['scores']}
                            for k, v in results.items()},
               'dsm_schwelle_sensitivitaet': sweep},
              open(os.path.join(a.out, 'metrics.json'), 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
    write_markdown(os.path.join(a.out, 'RESULTATE.md'), meta, results, sweep)
    figure(o30, ref_mask, results, evalmask, os.path.join(a.out, 'vergleich.png'))
    log(f'fertig: {a.out}')


if __name__ == '__main__':
    main()
