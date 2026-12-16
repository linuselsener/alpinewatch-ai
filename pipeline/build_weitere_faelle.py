"""Build the web-map data for cases 4 to 7 (more unseen events for the ML test).

  roseg       Val Roseg GR: rock-ice avalanche from Piz Scerscen, 14 April 2024.
              before SWISSIMAGE 2022, after SWISSIMAGE 2025 (first snow-free image after the event).
              The swisstopo Rapid Mapping flight of 7 June 2024 (ortho + surface model) shows the deposit
              on snow and is not used in the viewer.
  lavizzara   Val Lavizzara TI (Val Peccia, Peccia - Prato-Sornico): debris flows of 29/30 June 2024
              (same storm as Fontana, different valley).
              before SWISSIMAGE 2021, after SWISSIMAGE 2024.
  brienz      Brienz/Brinzauls GR: debris stream (Schuttstrom) from the "Insel" of the Brienz landslide,
              night of 15/16 June 2023, about 1.2 million m3; it stopped a few metres before the old school house.
              before SWISSIMAGE 2022, after SWISSIMAGE 2025 (no Rapid Mapping flight for this event).
  illgraben   Illgraben VS (Leuk/Susten): several debris flows a year on the old debris of the channel and fan
              (WSL debris-flow observation station; events recorded 2020-2023). New debris on old debris.
              before SWISSIMAGE 2020, after SWISSIMAGE 2023.

For each case it writes web/public/data/<fall>/ortho_vorher.pmtiles, ortho_nachher.pmtiles and aoi.geojson
and caches the mosaics (plus the pre-event surface model swissSURFACE3D for the slope feature) as GeoTIFF in
pipeline/.cache/<fall>/.

Evaluation areas (AOI), fixed before any method was run on these cases:
  roseg       hand-placed corridor along the valley floor and the glacier forefield, from the Tschierva
              glacier tongue to the north end of the runout (polygon AOI_POLY below, LV95).
  lavizzara   the valley-floor corridor flown by swisstopo Rapid Mapping on 30.06.2024
              (ram-2024-06-30t17000000, footprint minus 30 m), cut to the box AOI_BOX: Val Peccia and the
              Maggia from Peccia to Prato-Sornico, without the Fusio branch.
  brienz      box LV95 2764250/1170950 - 2765700/1172300: the whole "Insel" and the debris stream down to the
              first houses, the old debris west and east of it and the forest on both sides.
  illgraben   debris-flow channel across the fan (centre line AOI_LINIE, +/- 80 m), fan apex to the Rhone.

Usage:  python build_weitere_faelle.py roseg|lavizzara|brienz|illgraben [--only dsm aoi ortho_vorher ortho_nachher]
Data: (c) swisstopo, OGD terms (attribution required).
"""
import argparse, json, os, urllib.request
import numpy as np
import rasterio
import rasterio.warp
from rasterio.merge import merge
from rasterio.enums import Resampling

import build_viewer_data as bvd

HERE = os.path.dirname(os.path.abspath(__file__))
STAC = 'https://data.geo.admin.ch/api/stac/v1/collections/'
RAM = 'https://data.geo.admin.ch/ch.swisstopo.spezialbefliegungen/{k}/{k}-{a}.tif'
ORTHO_RES = 0.5  # m; larger areas than Fontana/Misox, keeps the tile files small

FAELLE = {
    'roseg': {
        'name': 'Val Roseg',
        'bounds': (2784500, 1140300, 2789500, 1147300),
        'vorher': ('2022', 'SWISSIMAGE 2022, vor dem Felssturz'),
        'nachher': ('2025', 'SWISSIMAGE 2025, gut ein Jahr nach dem Felssturz'),
        'dsm_jahre': None,  # one swissSURFACE3D version per tile (2020 here)
        'aoi_poly': [
            (2786000, 1146500), (2785600, 1145500), (2785300, 1144500), (2785200, 1143500),
            (2785300, 1142800), (2786000, 1142000), (2786800, 1141300), (2787600, 1140900),
            (2788600, 1141300), (2788400, 1141900), (2787400, 1142500), (2786700, 1143200),
            (2786500, 1144000), (2786700, 1145000), (2787000, 1146000), (2786900, 1146500),
        ],
    },
    'lavizzara': {
        'name': 'Val Lavizzara',
        'bounds': (2688300, 1136500, 2695000, 1141700),
        'vorher': ('2021', 'SWISSIMAGE 2021, vor den Murgängen'),
        'nachher': ('2024', 'SWISSIMAGE 2024, nach den Murgängen'),
        'dsm_jahre': None,  # tiles are 2019 or 2020
        'aoi_ram': 'ram-2024-06-30t17000000',
        'aoi_box': (2688600, 1136800, 2694700, 1141300),
        'aoi_edge_m': 30,
    },
    'brienz': {
        'name': 'Brienz/Brinzauls',
        'bounds': (2763600, 1170000, 2766800, 1173200),
        'vorher': ('2022', 'SWISSIMAGE 2022, vor dem Schuttstrom'),
        'nachher': ('2025', 'SWISSIMAGE 2025, zwei Jahre nach dem Schuttstrom'),
        'dsm_jahre': None,  # swissSURFACE3D 2020 here
        # box from the old school house at the village edge up over the whole "Insel", with the unchanged
        # old debris west and east of it (false-alarm test) and the forest on both sides
        'aoi_poly': [(2764250, 1170950), (2765700, 1170950), (2765700, 1172300), (2764250, 1172300)],
    },
    'illgraben': {
        'name': 'Illgraben',
        'bounds': (2614000, 1125900, 2616000, 1129300),
        'vorher': ('2020', 'SWISSIMAGE 2020, vor den Murgängen 2020-2023'),
        'nachher': ('2023', 'SWISSIMAGE 2023, nach mehreren Murgängen'),
        'dsm_jahre': None,  # one swissSURFACE3D version per tile
        # debris-flow channel across the fan, from the fan apex below the catchment to just before the
        # Rhone (the Rhone bars change with the river, not with the debris flows): hand-placed centre line
        # read off SWISSIMAGE 2023 at 1 m/px with a 50 m grid (a first line from a 2 m overview was up to 150 m off
        # the channel and was replaced before any method ran), buffered 80 m to each side (bank and overbank deposits)
        'aoi_linie': [(2614840, 1126500), (2614835, 1126700), (2614835, 1126800), (2614850, 1126850),
                      (2614900, 1126880), (2614970, 1126910), (2615030, 1126960), (2615060, 1127020),
                      (2615070, 1127100), (2615095, 1127250), (2615090, 1127350), (2615070, 1127450),
                      (2615070, 1127600), (2615085, 1127700), (2615090, 1127750), (2615050, 1127900),
                      (2615050, 1128050), (2615030, 1128150), (2615005, 1128250), (2615010, 1128300),
                      (2615040, 1128350), (2615070, 1128400), (2615060, 1128450), (2615045, 1128500),
                      (2615030, 1128600), (2615010, 1128700), (2614990, 1128800)],
        'aoi_puffer_m': 80,
    },
}
os.environ.setdefault('GDAL_DISABLE_READDIR_ON_OPEN', 'EMPTY_DIR')
os.environ.setdefault('CPL_VSIL_CURL_ALLOWED_EXTENSIONS', '.tif')


def stac_urls(coll, year, tag, bounds):
    """All asset URLs of one STAC collection over bounds (follows paging), optionally only one year."""
    lon0, lat0, lon1, lat1 = rasterio.warp.transform_bounds('EPSG:2056', 'EPSG:4326', *bounds)
    url = f'{STAC}{coll}/items?bbox={lon0},{lat0},{lon1},{lat1}&limit=100'
    out = []
    while url:
        with urllib.request.urlopen(url) as r:
            d = json.load(r)
        for f in d['features']:
            if year and f['id'].split('_')[1] != year:
                continue
            out += [a['href'] for k, a in f['assets'].items() if k.endswith('.tif') and tag in k]
        nxt = [l['href'] for l in d['links'] if l['rel'] == 'next']
        url = nxt[0] if nxt else None
    return sorted(out)


def open_at(url, res):
    """Open a COG at the coarsest overview that is still at least as fine as res."""
    s = rasterio.open('/vsicurl/' + url)
    f = [1] + s.overviews(1)
    lvl = max(i for i, x in enumerate(f) if s.res[0] * x <= res + 1e-9)
    s.close()
    return rasterio.open('/vsicurl/' + url, OVERVIEW_LEVEL=lvl - 1) if lvl > 0 else rasterio.open('/vsicurl/' + url)


def mosaic(fall, key, coll, year, tag, res):
    cfg = FAELLE[fall]
    path = os.path.join(HERE, '.cache', fall, f'{key}.tif')
    if os.path.exists(path):
        return path
    B = cfg['bounds']
    urls = stac_urls(coll, year, tag, B)
    bvd.log(f'{fall} {key}: {len(urls)} Kacheln {coll} {year or ""}')
    srcs = []
    for u in urls:
        with rasterio.open('/vsicurl/' + u) as s:
            b = s.bounds
        if b.right <= B[0] or b.left >= B[2] or b.top <= B[1] or b.bottom >= B[3]:
            continue
        srcs.append(open_at(u, res))
    a, tf = merge(srcs, bounds=B, res=res, resampling=Resampling.average)
    p = srcs[0].profile
    p.update(driver='GTiff', height=a.shape[1], width=a.shape[2], transform=tf, count=a.shape[0],
             compress='deflate', tiled=True, photometric='RGB' if a.shape[0] == 3 else 'MINISBLACK')
    for k in ('blockxsize', 'blockysize', 'interleave'):
        p.pop(k, None)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with rasterio.open(path, 'w', **p) as o:
        o.write(a)
    bvd.log(f'  {path} {a.shape}')
    return path


def aoi_geometry(fall):
    from shapely.geometry import Polygon, box, shape
    from shapely.ops import unary_union
    cfg = FAELLE[fall]
    if 'aoi_poly' in cfg:
        return Polygon(cfg['aoi_poly'])
    if 'aoi_linie' in cfg:
        from shapely.geometry import LineString
        return LineString(cfg['aoi_linie']).buffer(cfg['aoi_puffer_m'], cap_style='flat').simplify(2)
    # Rapid Mapping footprint minus a margin, on a 2 m grid
    from rasterio import features
    from rasterio.transform import from_origin
    from rasterio.windows import from_bounds
    from scipy import ndimage
    res, b = 2.0, cfg['bounds']
    h, w = int((b[3] - b[1]) / res), int((b[2] - b[0]) / res)
    k = cfg['aoi_ram']
    with open_at(RAM.format(k=k, a='qdop-rgb-mosaic'), 8) as s:
        win = from_bounds(*b, transform=s.transform)
        a = s.read(window=win, out_shape=(s.count, h, w), resampling=Resampling.nearest, boundless=True, fill_value=0)
    valid = ndimage.binary_fill_holes(a[:3].max(axis=0) > 0)
    valid = ndimage.binary_erosion(valid, iterations=int(cfg['aoi_edge_m'] / res))
    tf = from_origin(b[0], b[3], res, res)
    polys = [shape(g) for g, v in features.shapes(valid.astype(np.uint8), mask=valid, transform=tf) if v == 1]
    g = unary_union(polys).intersection(box(*cfg['aoi_box']))
    if g.geom_type == 'MultiPolygon':
        g = max(g.geoms, key=lambda p: p.area)
    return g.simplify(5).buffer(0)


def write_aoi(fall, out):
    from shapely.geometry import mapping
    from shapely.ops import transform
    from pyproj import Transformer
    g = aoi_geometry(fall)
    km2 = g.area / 1e6
    T = Transformer.from_crs(2056, 4326, always_xy=True).transform
    fc = {'type': 'FeatureCollection', 'features': [{'type': 'Feature', 'properties': {
        'name': f'Untersuchungsgebiet {FAELLE[fall]["name"]}', 'flaeche_km2': round(km2, 2)},
        'geometry': mapping(transform(T, g))}]}
    json.dump(fc, open(os.path.join(out, 'aoi.geojson'), 'w'))
    bvd.log(f'{fall} aoi.geojson: {km2:.2f} km²')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('fall', choices=sorted(FAELLE))
    ap.add_argument('--only', nargs='*', choices=['ortho_vorher', 'ortho_nachher', 'dsm', 'aoi'])
    a = ap.parse_args()
    cfg = FAELLE[a.fall]
    only = a.only or ['dsm', 'aoi', 'ortho_vorher', 'ortho_nachher']
    out = os.path.join(HERE, '..', 'web', 'public', 'data', a.fall)
    os.makedirs(out, exist_ok=True)
    bvd.BOUNDS, bvd.OUT, bvd.BASE, bvd.ORTHO_RES = cfg['bounds'], out, '', ORTHO_RES
    if 'dsm' in only:
        mosaic(a.fall, 'dsm_vorher', 'ch.swisstopo.swisssurface3d-raster', cfg['dsm_jahre'], '_0.5_', 1.0)
    if 'aoi' in only:
        write_aoi(a.fall, out)
    for key in ('ortho_vorher', 'ortho_nachher'):
        if key in only:
            year, label = cfg[key.split('_')[1]]
            bvd.SRC[key] = mosaic(a.fall, key, 'ch.swisstopo.swissimage-dop10', year, '_0.1_', ORTHO_RES)
            bvd.build_ortho(key, f'{key}.pmtiles', label + ' (© swisstopo)')
