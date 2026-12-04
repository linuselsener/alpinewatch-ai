"""Turn the method comparison into map layers for the viewer.

Reads results/blatten/gesamt/detektion_<methode>.tif (from compare_methods.py --gebiet gesamt)
and the reference, and writes into web/public/data/:

  methoden.geojson   polygons per method and type: richtig (tp), fehlalarm (fp), verpasst (fn)
  methoden.json      key figures for both areas (talboden, gesamt)
  referenz.geojson   the reference outline

Usage:  python export_viewer_results.py
"""
import json, os
import numpy as np
import geopandas as gpd
import rasterio
from rasterio import features
from shapely.geometry import shape
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RES_DIR = os.path.join(ROOT, 'results', 'blatten')
REF = os.path.join(ROOT, 'referenz', 'blatten_referenz.geojson')
OUT = os.path.join(ROOT, 'web', 'public', 'data')
METHODS = ['dsm_diff', 'ortho_change', 'ml']
SIMPLIFY = 2.0  # m


def polys(mask, tf):
    geoms = [shape(g) for g, v in features.shapes(mask.astype(np.uint8), mask=mask, transform=tf) if v == 1]
    return unary_union(geoms).simplify(SIMPLIFY) if geoms else None


def main():
    ref = gpd.read_file(REF).to_crs(2056)
    dep = ref[ref.get('klasse', 'ablagerung') != 'unsicher'] if 'klasse' in ref else ref
    rows = []
    for m in METHODS:
        with rasterio.open(os.path.join(RES_DIR, 'gesamt', f'detektion_{m}.tif')) as src:
            det = src.read(1) == 1
            tf, shp = src.transform, src.shape
        r = features.rasterize(((g, 1) for g in dep.geometry), out_shape=shp, transform=tf, fill=0, dtype='uint8') == 1
        for typ, mask in [('richtig', det & r), ('fehlalarm', det & ~r), ('verpasst', ~det & r)]:
            g = polys(mask, tf)
            if g is not None and not g.is_empty:
                rows.append({'methode': m, 'typ': typ, 'geometry': g})
    gdf = gpd.GeoDataFrame(rows, crs=2056).to_crs(4326)
    path = os.path.join(OUT, 'methoden.geojson')
    gdf.to_file(path, driver='GeoJSON', COORDINATE_PRECISION=6)
    print(f'{path}: {os.path.getsize(path) / 1e6:.1f} MB')

    figures = {}
    for area in ('talboden', 'gesamt'):
        mj = json.load(open(os.path.join(RES_DIR, area, 'metrics.json'), encoding='utf-8'))
        figures[area] = {k: {'label': v['label'], **{s: v['scores'][s] for s in ('iou', 'precision', 'recall', 'area_det_m2', 'area_ref_m2')}}
                         for k, v in mj['methoden'].items()}
    json.dump(figures, open(os.path.join(OUT, 'methoden.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    dep.to_crs(4326)[['geometry']].to_file(os.path.join(OUT, 'referenz.geojson'), driver='GeoJSON')


if __name__ == '__main__':
    main()
