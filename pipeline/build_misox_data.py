"""Build the web-map data for case 3: Sorte / Lostallo (Misox GR), debris flows and flood of 21 June 2024.

This is the "unseen" third event for the ML test: the model trained on Blatten and Fontana
is applied here without any further training.

  before  SWISSIMAGE 2022 (10 cm tiles via STAC)           -> web/public/data/misox/ortho_vorher.pmtiles
  after   swisstopo Rapid Mapping quick orthophoto          -> web/public/data/misox/ortho_nachher.pmtiles
          ram-2024-06-22t09000000, one day after the event (covers the valley floor only)
  aoi.geojson   evaluation area: rectangle on the valley floor, cut to where the after-image has
                data (30 m inside its edge). Fixed before any method was run on this case.

There is no surface model after the event. The pre-event surface model swissSURFACE3D 2020 is
cached for the slope feature of the methods, but not shown in the viewer.
The mosaics are cached as GeoTIFF in pipeline/.cache/misox/.

Usage:  python build_misox_data.py [--only ortho_vorher ortho_nachher dsm aoi]
Data: (c) swisstopo, OGD terms (attribution required).
"""
import argparse, json, os
import numpy as np
import rasterio
from rasterio.merge import merge
from rasterio.enums import Resampling

import build_viewer_data as bvd
import build_fontana_data as bfd

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, '.cache', 'misox')
OUT = os.path.join(HERE, '..', 'web', 'public', 'data', 'misox')
RM_URL = ('https://data.geo.admin.ch/ch.swisstopo.spezialbefliegungen/ram-2024-06-22t09000000/'
          'ram-2024-06-22t09000000-qdop-rgb-mosaic.tif')
# viewer extent (LV95): valley floor from Cabbiolo to north of Sorte
BOUNDS = (2733300, 1128500, 2737300, 1133000)
# evaluation area: this rectangle, cut to the after-image footprint (see write_aoi)
AOI_BOX = (2733700, 1128700, 2736700, 1132000)
AOI_EDGE_M = 30
LAYERS = {
    'ortho_vorher': ('ch.swisstopo.swissimage-dop10', '2022', '_0.1_', 0.4, 'SWISSIMAGE 2022, vor dem Unwetter'),
    'ortho_nachher': (None, None, None, 0.4, 'Rapid Mapping 22.06.2024, einen Tag nach dem Unwetter'),
    'dsm_vorher': ('ch.swisstopo.swisssurface3d-raster', '2020', '_0.5_', 1.0, 'swissSURFACE3D Raster 2020'),
}
os.environ.setdefault('GDAL_DISABLE_READDIR_ON_OPEN', 'EMPTY_DIR')
os.environ.setdefault('CPL_VSIL_CURL_ALLOWED_EXTENSIONS', '.tif')


def open_at(url, res):
    """Open a COG at the coarsest overview that is still at least as fine as res."""
    s = rasterio.open('/vsicurl/' + url)
    f = [1] + s.overviews(1)
    lvl = max(i for i, x in enumerate(f) if s.res[0] * x <= res + 1e-9)
    s.close()
    return rasterio.open('/vsicurl/' + url, OVERVIEW_LEVEL=lvl - 1) if lvl > 0 else rasterio.open('/vsicurl/' + url)


def mosaic(key):
    coll, year, tag, res, _ = LAYERS[key]
    path = os.path.join(CACHE, f'{key}.tif')
    if os.path.exists(path):
        return path
    if coll is None:
        urls = [RM_URL]
    else:
        bfd.BOUNDS = BOUNDS
        urls = bfd.stac_urls(coll, year, tag)
    bvd.log(f'{key}: {len(urls)} Kacheln')
    srcs = []
    for u in urls:
        s = rasterio.open('/vsicurl/' + u)
        b = s.bounds
        s.close()
        if b.right <= BOUNDS[0] or b.left >= BOUNDS[2] or b.top <= BOUNDS[1] or b.bottom >= BOUNDS[3]:
            continue
        srcs.append(open_at(u, res))
    a, tf = merge(srcs, bounds=BOUNDS, res=res, resampling=Resampling.average)
    p = srcs[0].profile
    p.update(driver='GTiff', height=a.shape[1], width=a.shape[2], transform=tf, count=a.shape[0],
             compress='deflate', tiled=True, photometric='RGB' if a.shape[0] == 3 else 'MINISBLACK')
    for k in ('blockxsize', 'blockysize', 'interleave'):
        p.pop(k, None)
    os.makedirs(CACHE, exist_ok=True)
    with rasterio.open(path, 'w', **p) as o:
        o.write(a)
    bvd.log(f'  {path} {a.shape}')
    return path


def write_aoi():
    """Rectangle AOI_BOX, cut to the after-image footprint minus AOI_EDGE_M (computed on a 2 m grid)."""
    from rasterio import features
    from rasterio.transform import from_origin
    from scipy import ndimage
    from shapely.geometry import box, shape, mapping
    from shapely.ops import transform, unary_union
    from pyproj import Transformer
    res = 2.0
    b = BOUNDS
    h, w = int((b[3] - b[1]) / res), int((b[2] - b[0]) / res)
    with rasterio.open(mosaic('ortho_nachher')) as s:
        a = s.read(out_shape=(3, h, w), resampling=Resampling.nearest)
    valid = a.max(axis=0) > 0
    valid = ndimage.binary_fill_holes(valid)
    valid = ndimage.binary_erosion(valid, iterations=int(AOI_EDGE_M / res))
    tf = from_origin(b[0], b[3], res, res)
    polys = [shape(g) for g, v in features.shapes(valid.astype(np.uint8), mask=valid, transform=tf) if v == 1]
    g = unary_union(polys).intersection(box(*AOI_BOX))
    if g.geom_type == 'MultiPolygon':
        g = max(g.geoms, key=lambda p: p.area)
    g = g.simplify(5).buffer(0)
    km2 = g.area / 1e6
    T = Transformer.from_crs(2056, 4326, always_xy=True).transform
    fc = {'type': 'FeatureCollection', 'features': [{'type': 'Feature', 'properties': {
        'name': 'Untersuchungsgebiet Misox', 'flaeche_km2': round(km2, 2)}, 'geometry': mapping(transform(T, g))}]}
    os.makedirs(OUT, exist_ok=True)
    json.dump(fc, open(os.path.join(OUT, 'aoi.geojson'), 'w'))
    bvd.log(f'aoi.geojson: {km2:.2f} km²')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', nargs='*', choices=['ortho_vorher', 'ortho_nachher', 'dsm', 'aoi'])
    a = ap.parse_args()
    only = a.only or ['dsm', 'aoi', 'ortho_vorher', 'ortho_nachher']
    os.makedirs(OUT, exist_ok=True)
    bvd.BOUNDS, bvd.OUT, bvd.BASE, bvd.ORTHO_RES = BOUNDS, OUT, '', 0.4
    if 'dsm' in only:
        mosaic('dsm_vorher')
    if 'aoi' in only:
        write_aoi()
    for key in ('ortho_vorher', 'ortho_nachher'):
        if key in only:
            bvd.SRC[key] = mosaic(key)
            bvd.build_ortho(key, f'{key}.pmtiles', LAYERS[key][4] + ' (© swisstopo)')
