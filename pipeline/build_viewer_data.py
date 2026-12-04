"""Build the web-map data for the Blatten viewer.

Reads the swisstopo Rapid Mapping COGs (19.05.2025 and 30.05.2025) directly
over HTTP, and writes PMTiles archives + GeoJSON into web/public/data/:

  ortho_2025-05-19.pmtiles  Quick-Orthofoto 19.05.2025, WebP tiles z12-18
  ortho_2025-05-30.pmtiles  Orthofoto 30.05.2025, WebP tiles z12-18
  dh.pmtiles                DSM difference (Terrarium-encoded PNG, z12-17)
                            dh = DSM 30.05. - DSM 19.05. where the 19.05. DSM
                            exists, else swisstopo's dsm-diff (30.05. - swissSURFACE3D 2021)
  dh_source.geojson         Where each "before" model is used
  aoi.geojson               AOI valley floor from the step-1 data check

Usage:  python build_viewer_data.py [--aoi path/to/aoi_talboden.gpkg]
Data: (c) swisstopo, OGD terms (attribution required).
"""
import argparse, io, math, os, sys, json
import numpy as np
import rasterio, mercantile
from rasterio.windows import from_bounds
from rasterio.warp import reproject, Resampling, transform_bounds
from rasterio.transform import from_origin, from_bounds as tf_from_bounds
from rasterio import features
from scipy import ndimage
from PIL import Image
from pmtiles.writer import Writer
from pmtiles.tile import zxy_to_tileid, TileType, Compression

BASE = '/vsicurl/https://data.geo.admin.ch/ch.swisstopo.spezialbefliegungen/'
PRE, POST = 'ram-2025-05-19t12570000', 'ram-2025-05-30t08090000'
SRC = {
    'ortho19': f'{PRE}/{PRE}-qdop-rgb-mosaic.tif',
    'ortho30': f'{POST}/{POST}-rgb-mosaic.tif',
    'dsm19':   f'{PRE}/{PRE}-dsm-raster.tif',
    'dsm30':   f'{POST}/{POST}-dsm-raster.tif',
    'diff21':  f'{POST}/{POST}-dsm-diff.tif',
}
# Common extent of both orthophotos (LV95)
BOUNDS = (2627000, 1137000, 2632000, 1142000)
ORTHO_RES = 0.4   # m, enough for zoom 18 (~0.41 m/px at this latitude)
DEM_RES = 1.0     # m
OUT = os.path.join(os.path.dirname(__file__), '..', 'web', 'public', 'data')
os.environ.setdefault('GDAL_DISABLE_READDIR_ON_OPEN', 'EMPTY_DIR')
os.environ.setdefault('GDAL_HTTP_MULTIRANGE', 'YES')
os.environ.setdefault('VSI_CACHE', 'TRUE')

def log(*a): print(*a, flush=True)

def read_window(key, res, bands=None, resampling=Resampling.average, bounds=None):
    """Read `bounds` (default: BOUNDS) from a remote COG at resolution `res`.

    Uses the best matching overview level explicitly. (A boundless read would go
    through a VRT that ignores overviews and pulls the full-resolution data.)
    """
    bounds = bounds or BOUNDS
    minx, miny, maxx, maxy = bounds
    w, h = int(round((maxx - minx) / res)), int(round((maxy - miny) / res))
    with rasterio.open(BASE + SRC[key]) as s:
        factors = [1] + s.overviews(1)
        level = max(i for i, f in enumerate(factors) if s.res[0] * f <= res + 1e-9)
        nodata = s.nodata
        sb = s.bounds
    inside = sb.left <= minx and sb.bottom <= miny and sb.right >= maxx and sb.top >= maxy
    opts = {'OVERVIEW_LEVEL': level - 1} if level > 0 else {}
    with rasterio.open(BASE + SRC[key], **opts) as s:
        win = from_bounds(*bounds, transform=s.transform)
        shape = (len(bands), h, w) if bands else (h, w)
        fill = 0 if nodata is None else nodata
        if inside:
            a = s.read(bands or 1, window=win, out_shape=shape, resampling=resampling)
        else:
            # source smaller than BOUNDS: read the overlap, paste into a filled array
            a = np.full(shape, fill, dtype=s.dtypes[0])
            ix = (max(minx, sb.left), max(miny, sb.bottom), min(maxx, sb.right), min(maxy, sb.top))
            c0, r0 = int(round((ix[0] - minx) / res)), int(round((maxy - ix[3]) / res))
            c1, r1 = int(round((ix[2] - minx) / res)), int(round((maxy - ix[1]) / res))
            sub = s.read(bands or 1, window=from_bounds(*ix, transform=s.transform),
                         out_shape=(shape[:-2] + (r1 - r0, c1 - c0)), resampling=resampling)
            a[..., r0:r1, c0:c1] = sub
    log(f'  {key}: overview level {level} ({s.res[0]} m source)')
    return a, from_origin(minx, maxy, res, res), nodata

def tiles_for(zooms):
    lon0, lat0, lon1, lat1 = transform_bounds('EPSG:2056', 'EPSG:4326', *BOUNDS)
    return [t for z in zooms for t in mercantile.tiles(lon0, lat0, lon1, lat1, z)], (lon0, lat0, lon1, lat1)

def warp_tile(src, src_tf, t, resampling, dst_nodata, count, dtype):
    b = mercantile.xy_bounds(t)
    dst = np.full((count, 256, 256), dst_nodata, dtype=dtype)
    reproject(src, dst, src_transform=src_tf, src_crs='EPSG:2056', src_nodata=dst_nodata,
              dst_transform=tf_from_bounds(b.left, b.bottom, b.right, b.top, 256, 256),
              dst_crs='EPSG:3857', dst_nodata=dst_nodata, resampling=resampling)
    return dst

def write_pmtiles(path, tiles_data, tile_type, minz, maxz, bbox, name, desc):
    tiles_data.sort(key=lambda x: x[0])
    with open(path, 'wb') as f:
        w = Writer(f)
        for tid, data in tiles_data: w.write_tile(tid, data)
        lon0, lat0, lon1, lat1 = bbox
        w.finalize({
            'tile_type': tile_type, 'tile_compression': Compression.NONE,
            'min_zoom': minz, 'max_zoom': maxz,
            'min_lon_e7': int(lon0 * 1e7), 'min_lat_e7': int(lat0 * 1e7),
            'max_lon_e7': int(lon1 * 1e7), 'max_lat_e7': int(lat1 * 1e7),
            'center_zoom': 15, 'center_lon_e7': int((lon0 + lon1) / 2 * 1e7),
            'center_lat_e7': int((lat0 + lat1) / 2 * 1e7),
        }, {'name': name, 'description': desc, 'attribution': '© swisstopo'})
    log(f'  wrote {path}: {len(tiles_data)} tiles, {os.path.getsize(path)/1e6:.1f} MB')

def build_ortho(key, out_name, label, minz=12, maxz=18, quality=78):
    log(f'reading {key} at {ORTHO_RES} m ...')
    rgb, tf, _ = read_window(key, ORTHO_RES, bands=[1, 2, 3])
    log('  shape', rgb.shape)
    # Pixels that are 0 in all bands are gaps -> transparent. Use alpha band.
    alpha = (rgb.max(axis=0) > 0).astype(np.uint8) * 255
    src = np.concatenate([rgb, alpha[None]], axis=0)
    tl, bbox = tiles_for(range(minz, maxz + 1))
    out = []
    for i, t in enumerate(tl):
        rs = Resampling.cubic if t.z >= maxz else Resampling.average
        d = warp_tile(src, tf, t, rs, 0, 4, np.uint8)
        if d[3].max() == 0: continue
        d[3] = np.where(d[3] > 128, 255, 0)
        buf = io.BytesIO()
        Image.fromarray(np.moveaxis(d, 0, -1), 'RGBA').save(buf, 'WEBP', quality=quality, method=4)
        out.append((zxy_to_tileid(t.z, t.x, t.y), buf.getvalue()))
        if i % 500 == 0: log(f'  tile {i}/{len(tl)}')
    write_pmtiles(os.path.join(OUT, out_name), out, TileType.WEBP, minz, maxz, bbox, out_name, label)

def clean_dsm(a, nodata):
    a = a.astype(np.float32)
    bad = ~np.isfinite(a) | (a < 1000) | (a > 5000)
    if nodata is not None: bad |= a == nodata
    a[bad] = np.nan
    return a

def build_dh(aoi_path, minz=12, maxz=17):
    log('reading DSMs at 1 m ...')
    d19, tf, nd = read_window('dsm19', DEM_RES); d19 = clean_dsm(d19, nd)
    d30, _, nd = read_window('dsm30', DEM_RES); d30 = clean_dsm(d30, nd)
    df, _, nd = read_window('diff21', DEM_RES)
    df = df.astype(np.float32); df[~np.isfinite(df) | (np.abs(df) > 200)] = np.nan
    # 19.05. DSM: drop a 5 m rim (edge artefacts of the diamond-shaped footprint)
    v19 = ndimage.binary_erosion(np.isfinite(d19), iterations=5) & np.isfinite(d30)
    v21 = ~v19 & np.isfinite(df) & np.isfinite(d30)
    dh = np.full(d30.shape, np.nan, np.float32)
    dh[v19] = (d30 - d19)[v19]
    dh[v21] = df[v21]
    dh[np.abs(dh) > 200] = np.nan
    log(f'  dh valid: {np.isfinite(dh).mean():.2f}, from 19.05.: {v19.mean():.2f}, from 2021: {v21.mean():.2f}')
    np.save(os.path.join(SCRATCH, 'dh.npy'), dh)

    # source polygons
    src = np.where(v19, 1, np.where(v21, 2, 0)).astype(np.uint8)
    src = ndimage.median_filter(src, 9)
    feats = []
    from shapely.geometry import shape, mapping
    from shapely.ops import unary_union
    from shapely import transform as _st
    shp_tf = lambda f, g: _st(g, lambda xy: np.column_stack(f(xy[:, 0], xy[:, 1])))
    from pyproj import Transformer
    T = Transformer.from_crs(2056, 4326, always_xy=True).transform
    for val, name, label in [(1, 'dsm_2025_05_19', 'Vorher-DSM 19.05.2025'), (2, 'swisssurface3d_2021', 'Vorher-DSM swissSURFACE3D 2021')]:
        g = unary_union([shape(geom) for geom, v in features.shapes(src, mask=src == val, transform=tf) if v == val])
        g = g.simplify(5).buffer(0)
        g = g if g.geom_type == 'MultiPolygon' else g
        feats.append({'type': 'Feature', 'properties': {'source': name, 'label': label, 'area_km2': round(g.area / 1e6, 2)},
                      'geometry': mapping(shp_tf(T, g))})
    json.dump({'type': 'FeatureCollection', 'features': feats}, open(os.path.join(OUT, 'dh_source.geojson'), 'w'))

    # AOI
    if aoi_path and os.path.exists(aoi_path):
        import geopandas as gpd
        aoi = gpd.read_file(aoi_path).to_crs(4326)
        aoi.to_file(os.path.join(OUT, 'aoi.geojson'), driver='GeoJSON')

    # Terrarium encoding, nodata -> -32768 (decodes to the very bottom of the range)
    NODATA = -32768.0
    src_a = np.where(np.isfinite(dh), dh, NODATA).astype(np.float32)[None]
    tl, bbox = tiles_for(range(minz, maxz + 1))
    out = []
    for t in tl:
        d = warp_tile(src_a, tf, t, Resampling.bilinear if t.z >= maxz else Resampling.average, NODATA, 1, np.float32)[0]
        if (d <= NODATA + 1).all(): continue
        v = np.clip(d, -32768, 32767) + 32768.0
        v = np.round(v * 4) / 4  # 0.25 m steps: far below the ~1 m noise, compresses much better
        r = np.floor(v / 256); g = np.floor(v - r * 256); b = np.floor((v - np.floor(v)) * 256)
        img = np.stack([r, g, b], -1).astype(np.uint8)
        buf = io.BytesIO(); Image.fromarray(img, 'RGB').save(buf, 'PNG', optimize=True)
        out.append((zxy_to_tileid(t.z, t.x, t.y), buf.getvalue()))
    write_pmtiles(os.path.join(OUT, 'dh.pmtiles'), out, TileType.PNG, minz, maxz, bbox, 'dh',
                  'DSM 30.05.2025 minus DSM 19.05.2025 (or swissSURFACE3D 2021 where 19.05. is missing), Terrarium-encoded metres')

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--aoi', default=None)
    ap.add_argument('--only', choices=['ortho19', 'ortho30', 'dh'], nargs='*')
    ap.add_argument('--scratch', default='/tmp')
    a = ap.parse_args()
    SCRATCH = a.scratch
    os.makedirs(OUT, exist_ok=True)
    only = a.only or ['dh', 'ortho19', 'ortho30']
    if 'dh' in only: build_dh(a.aoi)
    if 'ortho19' in only: build_ortho('ortho19', 'ortho_2025-05-19.pmtiles', 'Quick-Orthofoto 19.05.2025 (swisstopo Rapid Mapping)')
    if 'ortho30' in only: build_ortho('ortho30', 'ortho_2025-05-30.pmtiles', 'Orthofoto 30.05.2025 (swisstopo Rapid Mapping)')
