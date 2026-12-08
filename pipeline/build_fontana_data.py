"""Build the web-map data for case 2: Fontana (Val Bavona TI), debris flow of 30 June 2024.

Before / after are the regular swisstopo SWISSIMAGE orthophotos (10 cm tiles of 1 x 1 km,
found via the STAC API). There is no surface model after the event, so this case has
no DSM difference. The pre-event surface model swissSURFACE3D 2019/2020 is cached for the
methods (slope; tiles from 2019 or 2020), but not shown in the viewer.

  SWISSIMAGE 2021 -> web/public/data/fontana/ortho_vorher.pmtiles
  SWISSIMAGE 2024 -> web/public/data/fontana/ortho_nachher.pmtiles   (flown after the event:
                     the debris fan is in the image, and so is a new road across it)
  aoi.geojson        evaluation area (rectangle around fan and river bed, fixed before
                     any method was run on this case)

The mosaics are cached as GeoTIFF in pipeline/.cache/fontana/ for compare scripts.

Usage:  python build_fontana_data.py [--only ortho_vorher ortho_nachher dsm aoi]
Data: (c) swisstopo, OGD terms (attribution required).
"""
import argparse, json, os, subprocess, urllib.request
import numpy as np
import rasterio, rasterio.warp
from rasterio.merge import merge
from rasterio.enums import Resampling

import build_viewer_data as bvd

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, '.cache', 'fontana')
OUT = os.path.join(HERE, '..', 'web', 'public', 'data', 'fontana')
STAC = 'https://data.geo.admin.ch/api/stac/v0.9/collections/'
# viewer extent (LV95): fan, side valley and about 1.5 km of the Bavona bed downstream
BOUNDS = (2686000, 1133000, 2690000, 1136000)
# evaluation area (LV95): fan, lower side valley, river bed 800 m downstream, slopes around
AOI = (2687500, 1134350, 2688500, 1135200)
LAYERS = {
    'ortho_vorher': ('ch.swisstopo.swissimage-dop10', '2021', '_0.1_', 0.4, 'SWISSIMAGE 2021, vor dem Murgang'),
    'ortho_nachher': ('ch.swisstopo.swissimage-dop10', '2024', '_0.1_', 0.4, 'SWISSIMAGE 2024, nach dem Murgang vom 30.06.2024'),
    # one version per tile, flown 2019 or 2020 depending on the tile (both before the event)
    'dsm_vorher': ('ch.swisstopo.swisssurface3d-raster', ('2019', '2020'), '_0.5_', 1.0, 'swissSURFACE3D Raster 2019/2020'),
}
os.environ.setdefault('GDAL_DISABLE_READDIR_ON_OPEN', 'EMPTY_DIR')
os.environ.setdefault('CPL_VSIL_CURL_ALLOWED_EXTENSIONS', '.tif')


def stac_urls(coll, year, tag):
    lon0, lat0, lon1, lat1 = rasterio.warp.transform_bounds('EPSG:2056', 'EPSG:4326', *BOUNDS)
    url = f'{STAC}{coll}/items?bbox={lon0},{lat0},{lon1},{lat1}&limit=100'
    with urllib.request.urlopen(url) as r:
        d = json.load(r)
    out = []
    for f in d['features']:
        if f['id'].split('_')[1] not in ((year,) if isinstance(year, str) else year):
            continue
        out += [a['href'] for k, a in f['assets'].items() if k.endswith('.tif') and tag in k]
    return sorted(out)


def mosaic(key):
    """Mosaic all STAC tiles of one product/year over BOUNDS at the layer's resolution."""
    coll, year, tag, res, _ = LAYERS[key]
    path = os.path.join(CACHE, f'{key}.tif')
    if os.path.exists(path):
        return path
    urls = stac_urls(coll, year, tag)
    bvd.log(f'{key}: {len(urls)} tiles {coll} {year}')
    srcs = []
    for u in urls:
        s = rasterio.open('/vsicurl/' + u)
        b = s.bounds
        if b.right <= BOUNDS[0] or b.left >= BOUNDS[2] or b.top <= BOUNDS[1] or b.bottom >= BOUNDS[3]:
            s.close(); continue
        f = [1] + s.overviews(1)
        lvl = max(i for i, x in enumerate(f) if s.res[0] * x <= res + 1e-9)
        s.close()
        srcs.append(rasterio.open('/vsicurl/' + u, OVERVIEW_LEVEL=lvl - 1) if lvl > 0 else rasterio.open('/vsicurl/' + u))
    a, tf = merge(srcs, bounds=BOUNDS, res=res, resampling=Resampling.average)
    p = srcs[0].profile
    p.update(driver='GTiff', height=a.shape[1], width=a.shape[2], transform=tf, count=a.shape[0],
             compress='deflate', tiled=True, photometric='RGB' if a.shape[0] == 3 else 'MINISBLACK')
    for k in ('blockxsize', 'blockysize', 'interleave'):
        p.pop(k, None)
    os.makedirs(CACHE, exist_ok=True)
    with rasterio.open(path, 'w', **p) as o:
        o.write(a)
    bvd.log(f'  wrote {path} {a.shape}')
    return path


def write_aoi():
    from shapely.geometry import box, mapping
    from shapely.ops import transform
    from pyproj import Transformer
    T = Transformer.from_crs(2056, 4326, always_xy=True).transform
    g = transform(T, box(*AOI))
    fc = {'type': 'FeatureCollection', 'features': [{'type': 'Feature', 'properties': {
        'name': 'Untersuchungsgebiet Fontana', 'flaeche_km2': round((AOI[2] - AOI[0]) * (AOI[3] - AOI[1]) / 1e6, 2)},
        'geometry': mapping(g)}]}
    json.dump(fc, open(os.path.join(OUT, 'aoi.geojson'), 'w'))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', nargs='*', choices=['ortho_vorher', 'ortho_nachher', 'dsm', 'aoi'])
    a = ap.parse_args()
    only = a.only or ['dsm', 'aoi', 'ortho_vorher', 'ortho_nachher']
    os.makedirs(OUT, exist_ok=True)
    # reuse the Blatten tiler with this case's extent and local mosaics
    bvd.BOUNDS, bvd.OUT, bvd.BASE, bvd.ORTHO_RES = BOUNDS, OUT, '', 0.4
    if 'dsm' in only:
        mosaic('dsm_vorher')
    if 'aoi' in only:
        write_aoi()
    for key in ('ortho_vorher', 'ortho_nachher'):
        if key in only:
            bvd.SRC[key] = mosaic(key)
            bvd.build_ortho(key, f'{key}.pmtiles', LAYERS[key][4] + ' (© swisstopo)')
