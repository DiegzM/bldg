"""The real ground around a building: bare-earth heights within 100 km, written to out/<id>/landscape.glb for the viewer.

Everything is in the model's own frame: x, y along the model's axes and z up from the model's origin, on the plane that
touches the Earth there. The Earth's curve is therefore part of the heights (785 m down at 100 km). The heights come from
open terrain models (PROVIDERS); `ground` in building.json shapes the ground at the building itself. docs/data-model.md,
"The ground around it", has the fields and docs/viewer-spec.md, "Landscape", the file and how it is drawn.

Needs numpy and Pillow; Italy, Mexico and the 30 m data also need rasterio (only this command does).
"""
import hashlib
import json
import math
import os
import struct
import urllib.request
import zlib
from pathlib import Path

from . import data
from .data import BldgError

try:
    import numpy as np
except ImportError:
    np = None

CELLS = 384       # cells across one square grid
CELL = 1.04       # meters, the finest grid's cell; each next grid doubles it
LEVELS = 10       # 384 x 1.04 x 2^9 / 2 = 102 km from the middle to the edge
APRON = 1         # one more point on every side, for slopes at the edge
FOOT_MAX = 0.6    # meters: how far a foot may hang above the ground before earth is no longer added by itself
FORMAT = 1        # of landscape.glb: the viewer refuses another
AGENT = {"User-Agent": "bldg-research/1.0"}

PROVIDERS = {
    "mapterhorn": {"what": "national lidar terrain, 0.5 to 5 m (USGS 3DEP, IGN France and others), as Mapterhorn tiles", "datum": "the national height system (US: NAVD88, France: NGF-IGN69)",
                   "credit": "Mapterhorn", "url": "https://mapterhorn.com/attribution"},
    "tinitaly": {"what": "TINITALY 1.1, 10 m terrain of Italy (INGV)", "datum": "Italian mean sea level (Genova 1942)", "credit": "TINITALY/01, INGV (CC BY 4.0)", "url": "https://tinitaly.pi.ingv.it/"},
    "inegi": {"what": "INEGI terrain of Mexico: lidar 1.5 m near the building, Continuo de Elevaciones 4.0 at 15 m beyond", "datum": "Mexican orthometric heights (NAVD88, geoid GGM10)", "credit": "INEGI",
              "url": "https://www.inegi.org.mx/app/geo2/elevacionesmex/"},
    "gedtm30": {"what": "GEDTM30, 30 m bare-earth terrain of the world (OpenGeoHub)", "datum": "EGM2008", "credit": "GEDTM30, OpenGeoHub (CC BY 4.0)", "url": "https://github.com/openlandmap/GEDTM30"},
    "glo30": {"what": "Copernicus GLO-30, 30 m surface with roofs and trees: only fills gaps", "datum": "EGM2008", "credit": "Copernicus GLO-30 (DLR, Airbus, ESA)",
              "url": "https://spacedata.copernicus.eu/collections/copernicus-digital-elevation-model"},
}
BY_COUNTRY = {"US": ["mapterhorn"], "FR": ["mapterhorn"], "IT": ["tinitaly"], "MX": ["inegi"]}  # everywhere else: 30 m; name better data in building.json
GEDTM = "https://s3.opengeohub.org/global/edtm/gedtm_rf_m_30m_s_20060101_20151231_go_epsg.4326.3855_v20250611.tif"
COPERNICUS = "https://copernicus-dem-30m.s3.amazonaws.com/{0}/{1}"


def need():
    if np is None:
        raise BldgError("this command needs numpy and Pillow", "pip install numpy pillow rasterio")


def _rasterio():
    for key in ("PROJ_LIB", "PROJ_DATA"):  # another program's map projections (Anaconda sets these) break rasterio's own
        os.environ.pop(key, None)
    os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
    os.environ.setdefault("GDAL_HTTP_USERAGENT", AGENT["User-Agent"])
    try:
        import rasterio
    except ImportError:
        raise BldgError("this height data needs rasterio", "pip install rasterio")
    return rasterio


# ---------- where a point of the model is on Earth ----------

A, F = 6378137.0, 1 / 298.257223563
E2 = F * (2 - F)


def _ecef(lat, lon, h):
    s, c = np.sin(lat), np.cos(lat)
    n = A / np.sqrt(1 - E2 * s * s)
    return (n + h) * c * np.cos(lon), (n + h) * c * np.sin(lon), (n * (1 - E2) + h) * s


def _geodetic(x, y, z):
    lon, p = np.arctan2(y, x), np.hypot(x, y)
    lat = np.arctan2(z, p * (1 - E2))
    for _ in range(4):
        s = np.sin(lat)
        n = A / np.sqrt(1 - E2 * s * s)
        lat = np.arctan2(z + E2 * n * s, p)
    return lat, lon, p * np.cos(lat) + z * np.sin(lat) - A * np.sqrt(1 - E2 * np.sin(lat) ** 2)


class Frame:
    """The model's frame on Earth: x, y along its axes, z up from the origin."""

    def __init__(self, location, height):
        self.lat, self.lon, self.height = location["lat"], location["lon"], height
        la, lo, b = (math.radians(v) for v in (self.lat, self.lon, location["bearing_deg"]))
        east = np.array([-math.sin(lo), math.cos(lo), 0])
        north = np.array([-math.sin(la) * math.cos(lo), -math.sin(la) * math.sin(lo), math.cos(la)])
        up = np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])
        self.axes = np.stack([east * math.cos(b) - north * math.sin(b), east * math.sin(b) + north * math.cos(b), up])
        self.origin = np.array(_ecef(la, lo, height))

    def to_earth(self, x, y, z):
        """lat, lon (degrees) and height of model points."""
        p = self.origin + np.stack([x, y, z], -1) @ self.axes
        lat, lon, h = _geodetic(p[..., 0], p[..., 1], p[..., 2])
        return np.degrees(lat), np.degrees(lon), h

    def to_model(self, lat, lon, h):
        p = np.stack(_ecef(np.radians(lat), np.radians(lon), np.asarray(h, float)), -1) - self.origin
        q = p @ self.axes.T
        return q[..., 0], q[..., 1], q[..., 2]

    def heights(self, x, y, read):
        """z of the ground at model x, y. `read(lat, lon)` gives heights above the sea; the sea's own surface is taken as
        parallel to the ellipsoid, which is a few meters off at 100 km."""
        z = np.zeros(np.shape(x))
        for _ in range(3):  # a high hill far away leans outwards: come back to the right x, y
            lat, lon, h = self.to_earth(x, y, z)
            sea = read(lat, lon)
            z = z + (sea - h)
        return z, lat, lon


# ---------- height data ----------

def _fetch(url, path, body=None):
    path = Path(path)
    if path.exists():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=AGENT), timeout=240) as r:
            raw = r.read(400_000_000)
    except OSError as e:
        if getattr(e, "code", None) == 404:
            return None
        raise BldgError(f"could not get height data: {e}", f"try again, or name another source in landscape.height_data ({url[:120]})")
    part = path.with_suffix(path.suffix + ".part")
    part.write_bytes(raw)
    part.replace(path)
    return path


def _sample(grid, col, row, edge=False):
    """Bilinear, in pixel centers; NaN next to a missing value and outside (`edge` repeats the last pixel instead)."""
    h, w = grid.shape
    if edge:
        col, row = np.clip(col, 0, w - 1.001), np.clip(row, 0, h - 1.001)
    c0, r0 = np.floor(col).astype(int), np.floor(row).astype(int)
    fc, fr = col - c0, row - r0
    inside = (c0 >= 0) & (r0 >= 0) & (c0 < w - 1) & (r0 < h - 1)
    c0, r0 = np.clip(c0, 0, w - 2), np.clip(r0, 0, h - 2)
    v = (grid[r0, c0] * (1 - fc) + grid[r0, c0 + 1] * fc) * (1 - fr) + (grid[r0 + 1, c0] * (1 - fc) + grid[r0 + 1, c0 + 1] * fc) * fr
    return np.where(inside, v, np.nan)


def _smooth(grid, sigma):
    """A soft low pass that keeps the holes."""
    from scipy.ndimage import gaussian_filter
    ok = np.isfinite(grid)
    if not ok.any():
        return grid
    v = gaussian_filter(np.where(ok, grid, 0), sigma, mode="nearest") / np.maximum(gaussian_filter(ok.astype(np.float32), sigma, mode="nearest"), 1e-6)
    return np.where(ok, v, np.nan)


def _raster(path, lat, lon, soft=0):
    """Heights from a GeoTIFF on disk at lat, lon. `soft`: smoothing in its pixels, where the wanted grid is finer than it."""
    rasterio = _rasterio()
    with rasterio.open(path) as src:
        grid = src.read(1).astype(np.float32)
        if src.nodata is not None:
            grid[grid == src.nodata] = np.nan
        grid[(grid < -600) | (grid > 9000)] = np.nan
        if soft:
            grid = _smooth(grid, soft)
        x, y = _project(lat, lon, src.crs)
        inv = ~src.transform
        return _sample(grid, inv.a * x + inv.b * y + inv.c - 0.5, inv.d * x + inv.e * y + inv.f - 0.5)


def _project(lat, lon, crs):
    if "4326" in str(crs) or getattr(crs, "is_geographic", False):
        return lon, lat
    from rasterio.warp import transform
    x, y = transform("EPSG:4326", crs, lon.ravel(), lat.ravel())
    return np.reshape(x, lon.shape), np.reshape(y, lat.shape)


def _mapterhorn(lat, lon, cell, cache):
    """Terrain tiles of 512 pixels: height = red x 256 + green + blue / 256 - 32768. Zoom 12 and less exist everywhere, but
    outside the countries with open lidar they are a surface with roofs, so only places with zoom 14 count."""
    from PIL import Image
    x, y = (lon + 180) / 360, (1 - np.arcsinh(np.tan(np.radians(lat))) / math.pi) / 2
    size = 40075016.7 * math.cos(math.radians(float(np.mean(lat)))) / 512
    want = min(17, max(5, math.ceil(math.log2(size / cell) - 0.35)))
    out = np.full(lat.shape, np.nan)
    for zoom in range(want, 11, -1) if want > 11 else (want,):  # a tile that is not there: take the coarser one
        todo = np.isnan(out)
        if not todo.any():
            break
        n = 2 ** zoom
        px, py = x * n * 512 - 0.5, y * n * 512 - 0.5
        x0, x1, y0, y1 = (int(f(v[todo]) // 512) for v, f in ((px, np.min), (px + 1, np.max), (py, np.min), (py + 1, np.max)))
        grid = np.full(((y1 - y0 + 1) * 512, (x1 - x0 + 1) * 512), np.nan, np.float32)
        for ty in range(y0, y1 + 1):
            for tx in range(x0, x1 + 1):
                f = _fetch(f"https://tiles.mapterhorn.com/{zoom}/{tx}/{ty}.webp", cache / f"mh-{zoom}-{tx}-{ty}.webp")
                if f:
                    p = np.asarray(Image.open(f).convert("RGB"), np.float32)
                    grid[(ty - y0) * 512:(ty - y0 + 1) * 512, (tx - x0) * 512:(tx - x0 + 1) * 512] = p[..., 0] * 256 + p[..., 1] + p[..., 2] / 256 - 32768
        got = _sample(grid, px - x0 * 512, py - y0 * 512)
        out = np.where(todo, got, out)
    return out


HOUSES = 14.0  # meters: how much roofs lift the 30 m model in an old town


def _tinitaly(lat, lon, cell, cache):
    _rasterio()
    x, y = _project(lat, lon, "EPSG:32632")
    step = max(10, min(cell / 2, 200))
    x0, y0, x1, y1 = (math.floor(x.min() / 100) * 100 - 200, math.floor(y.min() / 100) * 100 - 200, math.ceil(x.max() / 100) * 100 + 200, math.ceil(y.max() / 100) * 100 + 200)
    w, h = round((x1 - x0) / step), round((y1 - y0) / step)
    f = _fetch("https://tinitaly.pi.ingv.it/TINItaly_1_1/wcs?service=WCS&version=1.0.0&request=GetCoverage&coverage=TINItaly_1_1:tinitaly_dem&crs=EPSG:32632"
               f"&bbox={x0},{y0},{x1},{y1}&width={w}&height={h}&format=GeoTIFF", cache / f"tin-{x0}-{y0}-{x1}-{y1}-{w}.tif")
    coarse = _raster(f, lat, lon, 1.2 if cell < 12 else 0)
    # In the cities it is a few wide triangles between far apart spot heights: hills and rivers are missing. The world's 30 m
    # model has those, but stands up to a city block's height too high. So: its shape, less the houses, never under the triangles.
    world = _gedtm(lat, lon, cell, cache)
    apart = np.nan_to_num(world - coarse)
    return np.where(np.isnan(coarse), np.nan, np.where(apart > 0, coarse + np.maximum(apart - HOUSES, 0), np.where(apart < -3, coarse + apart + 3, coarse)))


def _inegi(lat, lon, cell, cache):
    _rasterio()
    out = np.full(lat.shape, np.nan)
    if cell < 18:  # lidar sheets of 1:10,000, bare earth
        base = "https://www.inegi.org.mx/app/geo2/elevacionesmex/"
        index = json.loads(_fetch(base + "getFormato10k.do?res=1.5&mod=T", cache / "inegi-index.json").read_text())
        x, y = np.radians(lon) * A, np.arcsinh(np.tan(np.radians(lat))) * A
        for sheet in index:
            if abs(float(sheet["x"]) - x.mean()) < 3200 + np.ptp(x) / 2 and abs(float(sheet["y"]) - y.mean()) < 3800 + np.ptp(y) / 2:
                got = json.loads(_fetch(base + f"getF10KDescarga.do?res=1.5&mod=T&cve={sheet['cve']}", cache / f"inegi-{sheet['cve']}.json").read_text())
                f = _fetch(got[0]["url_descarga"] + "_t.zip", cache / f"inegi-{sheet['cve']}.zip")
                import zipfile
                tif = cache / f"inegi-{sheet['cve']}.tif"
                if not tif.exists():
                    with zipfile.ZipFile(f) as z:
                        tif.write_bytes(z.read(next(n for n in z.namelist() if n.lower().endswith((".tif", ".tiff")))))
                out = np.where(np.isnan(out), _raster(tif, lat, lon), out)
    return out  # their 15 m model of the whole country still has the houses in it (12 m too high in the capital): not used


def _cog(url, lat, lon, cell, native=30, scale=1.0, average=True, edge=False, bare=False):
    """A window of a big file on the web, read at about half the grid's cell."""
    rasterio = _rasterio()
    from rasterio.enums import Resampling
    from rasterio.windows import Window
    with rasterio.open("/vsicurl/" + url) as src:
        inv = ~src.transform
        col, row = inv.a * lon + inv.c, inv.e * lat + inv.f
        c0, c1, r0, r1 = max(0, int(col.min()) - 3), min(src.width, int(col.max()) + 4), max(0, int(row.min()) - 3), min(src.height, int(row.max()) + 4)
        if c1 - c0 < 2 or r1 - r0 < 2:
            return np.full(lat.shape, np.nan)
        k = max(1, int(cell / 2 / native))
        w, h = max(2, (c1 - c0) // k), max(2, (r1 - r0) // k)
        grid = src.read(1, window=Window(c0, r0, c1 - c0, r1 - r0), out_shape=(h, w), resampling=Resampling.average if average else Resampling.nearest).astype(np.float32)
        if src.nodata is not None:
            grid[np.abs(grid - src.nodata) < 1] = np.nan
        if bare and cell < 80:  # blocks of houses are still in a 30 m model: take off what is narrower than about 100 m, then round it
            from scipy.ndimage import grey_opening
            grid = _smooth(np.where(np.isfinite(grid), grey_opening(np.where(np.isfinite(grid), grid, 1e6), size=(3, 3)), np.nan), 1.0)
        return _sample(grid * scale, (col - c0) * w / (c1 - c0) - 0.5, (row - r0) * h / (r1 - r0) - 0.5, edge)


def _gedtm(lat, lon, cell, cache):
    return _cog(GEDTM, lat, lon, cell, 28, 0.1, bare=True)


def _copernicus(kind, lat, lon, cell):
    """GLO-30 heights ("DEM") or its water mask ("WBM": 1 sea, 2 lake, 3 river), over every one-degree tile touched."""
    rasterio = _rasterio()
    out = np.full(lat.shape, np.nan)
    for la in range(math.floor(lat.min()), math.floor(lat.max()) + 1):
        for lo in range(math.floor(lon.min()), math.floor(lon.max()) + 1):
            here = (lat >= la) & (lat < la + 1) & (lon >= lo) & (lon < lo + 1)
            if not here.any():
                continue
            name = f"Copernicus_DSM_COG_10_{'N' if la >= 0 else 'S'}{abs(la):02d}_00_{'E' if lo >= 0 else 'W'}{abs(lo):03d}_00_DEM"
            file = f"{name}.tif" if kind == "DEM" else f"AUXFILES/{name[:-3]}WBM.tif"
            try:
                got = _cog(COPERNICUS.format(name, file), np.clip(lat[here], la + .0004, la + .9996), np.clip(lon[here], lo + .0004, lo + .9996), cell, average=kind == "DEM", edge=True, bare=kind == "DEM")
            except rasterio.errors.RasterioIOError:  # no tile: open sea
                got = np.full(int(here.sum()), 0.0 if kind == "DEM" else 1.0)
            out[here] = np.where(np.isnan(got), 0.0 if kind == "DEM" else 1.0, got)
    return out


READ = {"mapterhorn": _mapterhorn, "tinitaly": _tinitaly, "inegi": _inegi, "gedtm30": _gedtm,
        "glo30": lambda lat, lon, cell, cache: _copernicus("DEM", lat, lon, cell)}


def recipe(building):
    """The height data for this building, best first: its own list, or its country's, always with the world's to fill gaps."""
    own = (building.get("landscape") or {}).get("height_data") or BY_COUNTRY.get((building.get("place") or {}).get("country"), [])
    return list(dict.fromkeys([*own, "gedtm30", "glo30"]))


SOFT = {"tinitaly": 30.0, "gedtm30": 20.0, "glo30": 20.0}  # meters: the coarse data's flat triangles and steps are rounded off
SOFT_LIDAR = 10.0  # meters: what is narrower than about three times this (kerbs, cuttings, trenches) goes near the building


def natural(frame, building, cache, say=lambda *_: None):
    """Every grid as nature (and the lidar) has it: [(z, water share)], finest first, and which data was used."""
    used, levels = [], []
    for k in range(LEVELS):
        cell = CELL * 2 ** k
        x, y = axes(k)

        def read(lat, lon):
            out = np.full(lat.shape, np.nan)
            for name in recipe(building):
                missing = np.isnan(out)
                if not missing.any():
                    break
                got = READ[name](lat, lon, cell, cache)
                if name not in used and (missing & ~np.isnan(got)).mean() > 0.001:
                    used.append(name)
                out = np.where(missing, got, out)
            sea = _copernicus("WBM", lat, lon, cell)
            read.water = sea
            return np.where(sea == 1, 0.0, out)
        z, _, _ = frame.heights(x, y, read)
        soft = max([SOFT_LIDAR] + [SOFT.get(n, 0) for n in recipe(building)[:1]])
        if cell < soft:  # streets, kerbs, cuttings and trenches go, the hills stay: this is the land without the city
            z = _smooth(z, soft / cell)
        levels.append((z, (np.nan_to_num(read.water) > 0).astype(np.float32)))
        say(f"grid {k + 1} of {LEVELS}: cell {cell:.1f} m, z {np.nanmin(z):.1f} to {np.nanmax(z):.1f}")
    return levels, used


def axes(k):
    """Model x, y of every point of grid k (apron included), rows from south to north."""
    v = (np.arange(-APRON, CELLS + APRON + 1) - CELLS / 2) * CELL * 2 ** k
    return np.meshgrid(v, v)


# ---------- the model's own foot ----------

FINE = 0.26  # meters: columns for the building's lowest surface


def columns(tris, x0, y0, nx, ny, cell, lowest=True, points=True):
    """The lowest (or highest) surface in every column of a plan grid. NaN where the model has none."""
    sign = 1.0 if lowest else -1.0
    out = np.full(nx * ny, np.inf)
    t = tris.copy(); t[..., 0] = (t[..., 0] - x0) / cell; t[..., 1] = (t[..., 1] - y0) / cell; t[..., 2] *= sign
    if points:
        p = t.reshape(-1, 3); i, j = np.floor(p[:, 0]).astype(int), np.floor(p[:, 1]).astype(int)
        ok = (i >= 0) & (i < nx) & (j >= 0) & (j < ny)
        np.minimum.at(out, j[ok] * nx + i[ok], p[ok, 2])
    a, b, c = t[:, 0], t[:, 1], t[:, 2]
    area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
    flat = np.abs(area) > 1e-6
    if points:  # a thin upright wall covers no middle of a column: walk along its edges
        up = np.abs(area) < 0.5 * (np.ptp(t[..., 0], 1) + np.ptp(t[..., 1], 1) + 1e-9)
        p, q = t[up].reshape(-1, 3), np.roll(t[up], -1, 1).reshape(-1, 3)
        n = np.ceil(np.hypot(*(q - p)[:, :2].T)).astype(int)
        for size in np.unique(np.ceil(np.log2(np.maximum(n[n > 1], 1))).astype(int)):
            k = 2 ** size
            ids = np.flatnonzero((n > k // 2) & (n <= k) & (n > 1))
            for first in range(0, len(ids), max(1, 2_000_000 // k)):
                m = ids[first:first + max(1, 2_000_000 // k)]
                w = p[m][:, None] + (q[m] - p[m])[:, None] * ((np.arange(k) + 0.5) / k)[None, :, None]
                w = w.reshape(-1, 3); i, j = np.floor(w[:, 0]).astype(int), np.floor(w[:, 1]).astype(int)
                ok = (i >= 0) & (i < nx) & (j >= 0) & (j < ny)
                np.minimum.at(out, j[ok] * nx + i[ok], w[ok, 2])
    a, b, c, area = a[flat], b[flat], c[flat], area[flat]
    lo = np.ceil(np.minimum(np.minimum(a, b), c)[:, :2] - 0.5).astype(int)
    hi = np.floor(np.maximum(np.maximum(a, b), c)[:, :2] - 0.5).astype(int)
    lo = np.maximum(lo, 0); hi = np.minimum(hi, [nx - 1, ny - 1])
    span = (hi - lo + 1); keep = (span > 0).all(1)
    a, b, c, area, lo, span = (v[keep] for v in (a, b, c, area, lo, span))
    size = np.ceil(np.log2(np.maximum(span.max(1), 1))).astype(int)
    for s in np.unique(size):
        k = 2 ** s; ids = np.flatnonzero(size == s); step = max(1, 2_000_000 // (k * k))
        gx, gy = np.meshgrid(np.arange(k), np.arange(k)); gx, gy = gx.ravel(), gy.ravel()
        for q in range(0, len(ids), step):
            n = ids[q:q + step]; i = lo[n, 0][:, None] + gx; j = lo[n, 1][:, None] + gy; px, py = i + 0.5, j + 0.5
            A, B, C, D = a[n], b[n], c[n], area[n][:, None]
            w1 = ((px - A[:, :1]) * (C[:, 1:2] - A[:, 1:2]) - (C[:, :1] - A[:, :1]) * (py - A[:, 1:2])) / D
            w2 = ((B[:, :1] - A[:, :1]) * (py - A[:, 1:2]) - (px - A[:, :1]) * (B[:, 1:2] - A[:, 1:2])) / D
            ok = (w1 >= -1e-9) & (w2 >= -1e-9) & (w1 + w2 <= 1 + 1e-9) & (i < nx) & (j < ny)
            z = A[:, 2:3] + w1 * (B[:, 2:3] - A[:, 2:3]) + w2 * (C[:, 2:3] - A[:, 2:3])
            np.minimum.at(out, (j[ok] * nx + i[ok]), z[ok])
    out[~np.isfinite(out)] = np.nan
    return (sign * out).reshape(ny, nx)


class Foot:
    """The lowest surface of the parts standing in a year, column by column over the model's plan."""

    def __init__(self, mesh, margin=30):
        self.mesh = mesh
        lo, hi = mesh.tris.reshape(-1, 3).min(0), mesh.tris.reshape(-1, 3).max(0)
        self.x0, self.y0 = lo[0] - margin, lo[1] - margin
        self.nx, self.ny = int((hi[0] - lo[0] + 2 * margin) / FINE) + 1, int((hi[1] - lo[1] + 2 * margin) / FINE) + 1
        self.cache = {}

    def lowest(self, year, until=None):
        """In one year, or of everything that stands at some time from `year` up to `until`."""
        last = year if until is None else until - 1
        key = tuple(np.flatnonzero([(e.get("valid_from", -10**9) <= last) and (e.get("valid_to") is None or year < e["valid_to"]) for _, e in self.mesh.parts]))
        if key not in self.cache:
            tris = self.mesh.tris[np.isin(self.mesh.part, key)]
            self.cache = {key: columns(tris, self.x0, self.y0, self.nx, self.ny, FINE)}  # one year at a time: they are big
        return self.cache[key]

    def xy(self):
        return np.meshgrid(self.x0 + (np.arange(self.nx) + 0.5) * FINE, self.y0 + (np.arange(self.ny) + 0.5) * FINE)

    def at(self, field, x, y, outside):
        """`field` (one value per column) at points x, y."""
        i, j = np.floor((x - self.x0) / FINE).astype(int), np.floor((y - self.y0) / FINE).astype(int)
        ok = (i >= 0) & (j >= 0) & (i < self.nx) & (j < self.ny)
        return np.where(ok, field[np.clip(j, 0, self.ny - 1), np.clip(i, 0, self.nx - 1)], outside)


def years_of(components, records=()):
    """Every year in which something changes, in the model or in the ground's own records; the first year of each state."""
    marks = {c["valid_from"] for c in components} | {c["valid_to"] for c in components if c.get("valid_to") is not None}
    marks |= {r[k] for r in records for k in ("valid_from", "valid_to") if r.get(k) is not None}
    return sorted(y for y in marks if any(data.alive(c, y) for c in components))


# ---------- shaping the ground at the building ----------

def _inside(x, y, outline):
    p = np.asarray(outline, float)
    q = np.roll(p, -1, 0)
    hit = np.zeros(x.shape, bool)
    for (ax, ay), (bx, by) in zip(p, q):
        if ay != by:
            hit ^= ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay) + ax)
    return hit


def _distance(x, y, outline, closed=True):
    p = np.asarray(outline, float)
    best = np.full(x.shape, np.inf)
    for (ax, ay), (bx, by) in zip(p, np.roll(p, -1, 0) if closed else p[1:]):
        dx, dy = bx - ax, by - ay
        t = np.clip(((x - ax) * dx + (y - ay) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
        best = np.minimum(best, np.hypot(x - ax - t * dx, y - ay - t * dy))
    return best


def _through(points, x, y):
    """A surface through spot heights, without creases between them; it levels out beyond the last ones."""
    from scipy.interpolate import RBFInterpolator
    p = np.asarray(points, float)
    if len(p) == 1:
        return np.full(np.shape(x), p[0, 2])
    at = np.column_stack([np.ravel(x), np.ravel(y)])
    return RBFInterpolator(p[:, :2], p[:, 2], kernel="linear", degree=0)(at).reshape(np.shape(x))


def _ease(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def shape(record, x, y, z, foot, sample):
    """One `ground` record applied to heights z at x, y. `sample(x, y)` is the ground before it (for keep_relief)."""
    if record["outline"] == "footprint":
        reach = foot.at(foot.reach, x, y, np.inf)  # meters from the footprint
    else:
        box = np.asarray(record["outline"], float)
        lo, hi, m = box.min(0), box.max(0), 400
        if x.min() > hi[0] + m or x.max() < lo[0] - m or y.min() > hi[1] + m or y.max() < lo[1] - m:
            return z
        reach = np.where(_inside(x, y, record["outline"]), 0, _distance(x, y, record["outline"]))
    if record.get("points"):
        p = np.asarray(record["points"], float)
        if record.get("keep_relief"):
            goal = z + _through(np.column_stack([p[:, :2], p[:, 2] - sample(p[:, 0], p[:, 1])]), x, y)
        else:
            goal = _through(p, x, y)
    else:
        goal = np.full(x.shape, float(record["z"]))
    blend = record.get("blend_m")
    if blend is None:  # gentle: six meters of slope for each meter of step, never under 5
        edge = reach < 3
        blend = max(5.0, 6 * float(np.percentile(np.abs(goal - z)[edge], 90))) if edge.any() else 5.0
    edge = (reach > 0) & (reach < blend)
    if edge.any() and np.percentile(np.abs(goal - z)[edge], 90) > max(5, blend / 4):  # a high bank is broken ground, not a ramp
        reach = reach * (1 + 0.5 * _rough(x, y))
    return z + (goal - z) * _ease(1 - reach / blend)


def _rough(x, y):
    """Quiet noise between -1 and 1, the same at every point whatever the grid."""
    out = np.zeros(np.shape(x))
    for size, much in ((31.0, 0.6), (11.0, 0.4)):
        i, j = np.floor(x / size), np.floor(y / size)
        u, v = _ease(x / size - i), _ease(y / size - j)
        n = lambda a, b: np.mod(np.sin(a * 127.1 + b * 311.7) * 43758.5453, 1)
        out += much * (2 * ((n(i, j) * (1 - u) + n(i + 1, j) * u) * (1 - v) + (n(i, j + 1) * (1 - u) + n(i + 1, j + 1) * u) * v) - 1)
    return out


def default_records():
    return [{"outline": "footprint", "z": 0.0}]


def fit(levels, records, foot, year, until=None):
    """The ground of one year: nature, then the records, then earth under feet that still hang a little. Returns
    (heights per grid, what was added and removed at the finest grid)."""
    now = [r for r in records if data.alive({"valid_from": -10**9, **{k: v for k, v in r.items() if v is not None or k == "valid_to"}}, year)]
    out = []
    from scipy.ndimage import distance_transform_edt
    low = foot.lowest(year, until)  # one ground for all these years, so nothing moves when a part comes or goes
    foot.reach = distance_transform_edt(~(low < 0.6)) * FINE - 1.0  # a meter of level ground round the walls
    foot.reach = np.maximum(foot.reach, 0)
    for k, (z, _) in enumerate(levels):
        x, y = axes(k)
        for r in now:
            z = shape(r, x, y, z, foot, lambda a, b: _nature(levels, a, b))
        out.append(z)
    fx, fy = foot.xy()
    ground = _finest(out, fx, fy)
    hang, foot_z = np.zeros(low.shape, bool), np.full(low.shape, -np.inf)
    for y in [year, *(v for v in foot.mesh.years() if year < v < (until or year + 1))]:  # in every one of them nothing may hang
        now_low = foot.lowest(y)
        here, _ = hanging(now_low, ground)
        foot_z[here] = np.maximum(foot_z[here], now_low[here])
        hang |= here
    if hang.any():
        far, near = distance_transform_edt(~hang, return_indices=True)
        for k in range(len(out)):
            x, y = axes(k)
            if CELL * 2 ** k > 5:
                break
            d = foot.at(far, x, y, np.inf) * FINE
            goal = foot.at(foot_z[tuple(near)], x, y, 0) + 0.02
            out[k] = np.where(d < 4, np.maximum(out[k], out[k] + (goal - out[k]) * _ease(1 - np.maximum(d - 1.2 * CELL, 0) / 2.5)), out[k])
    return out


def _nature(levels, x, y):
    """The height data at points, from the finest grid that has them."""
    return _finest([z for z, _ in levels], x, y)


def _finest(grids, x, y):
    """Heights at points, each from the finest grid that reaches it: a building may be longer than the first one."""
    out = np.full(np.shape(x), np.nan)
    for k, z in enumerate(grids):
        if not np.isnan(out).any():
            break
        out = np.where(np.isnan(out), _sample(z, *_cols(x, y, k)), out)
    return out


def _cols(x, y, k):
    cell = CELL * 2 ** k
    return x / cell + CELLS / 2 + APRON, y / cell + CELLS / 2 + APRON


def hanging(low, ground):
    """Columns at the building's outer edge whose lowest surface is a little above the ground with nothing standing near:
    (the ones earth may be added under, the ones too high for that)."""
    from scipy.ndimage import binary_erosion, distance_transform_edt, label
    has = np.isfinite(low)
    gap = np.where(has, low - ground, np.inf)
    stands = has & (gap <= 0.03)
    away = distance_transform_edt(~stands) * FINE if stands.any() else np.full(low.shape, np.inf)
    rim = has & ~binary_erosion(has, iterations=3)
    small = rim & (gap > 0.03) & (gap <= FOOT_MAX) & (away > 1.0)
    groups, n = label(has, np.ones((3, 3)))
    loose = np.zeros(low.shape, bool)
    if n:  # a piece of the plan that touches the ground nowhere
        lowest_gap = np.full(n + 1, np.inf)
        np.minimum.at(lowest_gap, groups[has], gap[has])
        loose = has & (lowest_gap[groups] > 0.05)
    return small, loose


# ---------- the file ----------

def _pack(values, step):
    """Whole steps, each stored as its difference from what its neighbors foretell, low bytes then high bytes, deflated."""
    q = np.round(values / step).astype(np.int32)
    p = np.zeros_like(q)
    p[1:, 1:] = q[1:, :-1] + q[:-1, 1:] - q[:-1, :-1]
    p[0, 1:], p[1:, 0] = q[0, :-1], q[:-1, 0]
    d = ((q - p + 32768) % 65536 - 32768)
    d = np.where(d < 0, -2 * d - 1, 2 * d).astype(np.uint16).ravel()  # small numbers for small differences, either way
    return zlib.compress((d & 255).astype(np.uint8).tobytes() + (d >> 8).astype(np.uint8).tobytes(), 9)


def step_of(k, highest=0.0):
    """The height step of grid k. A piece's first number is a whole height in 16 bits, so it may be 32767 steps at most: where the
    land lies further above or below the origin than that (`highest`, meters), the step is a little wider."""
    return max(0.01, CELL * 2 ** k * 0.002, highest / 32767)


def write(path, levels, epochs, info):
    """`epochs`: [(first year, [heights per grid])]. The first is stored whole, the others as the windows that differ."""
    chunks, views = [], []

    def put(raw):
        views.append({"buffer": 0, "byteOffset": sum(len(c) for c in chunks), "byteLength": len(raw)})
        chunks.append(raw + b"\0" * (-len(raw) % 4))
        return len(views) - 1
    first = epochs[0][1]
    steps = [step_of(k, max(float(np.abs(zs[k]).max()) for _, zs in epochs)) for k in range(len(first))]
    grids = [{"cell": CELL * 2 ** k, "step": steps[k], "z": put(_pack(z, steps[k])),
              "water": put(zlib.compress((levels[k][1] * 255).astype(np.uint8).tobytes(), 9)) if levels[k][1].any() else None} for k, z in enumerate(first)]
    states, last = [{"from": epochs[0][0], "windows": []}], first
    for year, zs in epochs[1:]:
        windows = []
        for k, z in enumerate(zs):
            rows, cols = np.nonzero(np.abs(z - first[k]) >= steps[k] / 2)
            if len(rows):
                a, b, c, d = int(rows.min()), int(rows.max()) + 1, int(cols.min()), int(cols.max()) + 1
                windows.append({"grid": k, "row": a, "col": c, "rows": b - a, "cols": d - c, "z": put(_pack(z[a:b, c:d], steps[k]))})
        states.append({"from": year, "windows": windows})
    body = b"".join(chunks)
    text = json.dumps({"asset": {"version": "2.0", "generator": "bldg landscape", "extras": {"format": FORMAT, "cells": CELLS, "apron": APRON, "grids": grids, "states": states, **info}},
                       "bufferViews": views, "buffers": [{"byteLength": len(body)}]}, separators=(",", ":"), ensure_ascii=False).encode()
    text += b" " * (-len(text) % 4)
    raw = struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(body)) + struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(body), b"BIN\0") + body
    part = Path(path).with_suffix(".part")
    part.write_bytes(raw)
    part.replace(path)
    return len(raw)


def read(path):
    """The heights back from the file: (info, {first year: [heights per grid]})."""
    from .overlaps import read_glb
    gltf, body = read_glb(path)
    info, n = gltf["asset"]["extras"], CELLS + 1 + 2 * APRON

    def grid(view, rows, cols, step):
        v = gltf["bufferViews"][view]
        raw = np.frombuffer(zlib.decompress(body[v["byteOffset"]:v["byteOffset"] + v["byteLength"]]), np.uint8).astype(np.int32)
        half = rows * cols
        d = (raw[:half] | raw[half:] << 8).reshape(rows, cols)
        d = np.where(d & 1, -(d + 1) // 2, d // 2)
        d[0, 1:] = np.cumsum(d[0, 1:]) + d[0, 0]
        d[1:, 0] = np.cumsum(d[1:, 0]) + d[0, 0]
        q = d.copy()  # undo the forecast: a double running sum of what is left
        e = d.copy()
        e[1:, 1:] = d[1:, 1:]
        e[0, :], e[:, 0] = 0, 0
        q[1:, 1:] = np.cumsum(np.cumsum(e, 0), 1)[1:, 1:] + q[:1, 1:] + q[1:, :1] - q[0, 0]
        return q * step
    first = [grid(g["z"], n, n, g["step"]) for g in info["grids"]]
    states = {}
    for s in info["states"]:
        zs = [z for z in first]
        for w in s["windows"]:
            z = zs[w["grid"]].copy()
            z[w["row"]:w["row"] + w["rows"], w["col"]:w["col"] + w["cols"]] = grid(w["z"], w["rows"], w["cols"], info["grids"][w["grid"]]["step"])
            zs[w["grid"]] = z
        states[s["from"]] = zs
    return info, states


# ---------- the commands ----------

def path_of(building_id):
    return data.out_dir(building_id) / "landscape.glb"


def frame_of(building):
    loc = building.get("location")
    if not loc:
        raise BldgError("the building has no location", "pin it first (docs/data-model.md, Pinning the origin)")
    if not loc.get("elevation"):
        raise BldgError("location.elevation is missing", "find the height above sea level of the model's z = 0 (docs/data-model.md, The ground around it)")
    return Frame(loc, loc["elevation"]["height_m"])


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()[:16]


def _place(b):
    loc = b.get("location") or {}
    return [FORMAT, CELLS, CELL, LEVELS, SOFT, SOFT_LIDAR, [loc.get(k) for k in ("lat", "lon", "bearing_deg")], (loc.get("elevation") or {}).get("height_m"), recipe(b)]


def key(d):
    """What a landscape was made from: another place, height, shape of the ground or part of the model makes it out of date."""
    b = d["building"]
    parts = [[c.get(k) for k in ("id", "generator", "params", "position", "rotation_deg", "valid_from", "valid_to")] for c in d["components"]]
    return _hash([_place(b), b.get("ground"), b.get("landscape"), parts])


def is_current(building_id, d=None):
    path = path_of(building_id)
    if not path.exists():
        return False
    from .overlaps import read_glb
    return read_glb(path)[0]["asset"]["extras"].get("key") == key(d or data.load(building_id))


def _nature_again(levels, works, frame):
    """Modern earthworks (a freeway's cutting, a railway bank, a dug-out basin) taken out: inside each listed strip or outline the
    land is stretched across from its edges, like a skin. A valley that a road crosses keeps its shape."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.linalg import spsolve
    lines = []
    for w in works:
        for line in w.get("along") or []:
            q = np.asarray(line, float)
            lines.append((np.column_stack(frame.to_model(q[:, 0], q[:, 1], np.full(len(q), frame.height))[:2]), w["width_m"] / 2))
        if w.get("outline"):
            q = np.asarray(w["outline"], float)
            lines.append((np.column_stack(frame.to_model(q[:, 0], q[:, 1], np.full(len(q), frame.height))[:2]), None))
    out, coarse = list(levels), None
    for k in range(LEVELS - 1, -1, -1):
        cell = CELL * 2 ** k
        if cell > 70 or not lines:  # wider cells do not show them
            continue
        (z, wet), (x, y) = levels[k], axes(k)
        mask = np.zeros(z.shape, bool)
        for q, half in lines:
            r = half or 0
            if x.min() > q[:, 0].max() + r or x.max() < q[:, 0].min() - r or y.min() > q[:, 1].max() + r or y.max() < q[:, 1].min() - r:
                continue
            mask |= _inside(x, y, q) if half is None else _distance(x, y, q, closed=False) < half
        z = z.copy()
        if mask.any():
            rim = np.zeros(z.shape, bool)
            rim[[0, -1]] = rim[:, [0, -1]] = True
            if coarse is not None:  # where a strip leaves the grid it goes on as the coarser one has it
                m = mask & rim
                z[m] = _sample(coarse, *_cols(x[m], y[m], k + 1), edge=True)
                mask &= ~rim
            at = np.full(z.shape, -1)
            at[mask] = np.arange(mask.sum())
            j, i = np.nonzero(mask)
            rows, cols, vals, right, count = [], [], [], np.zeros(len(j)), np.zeros(len(j))
            for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                a, b = j + dj, i + di
                ok = (a >= 0) & (b >= 0) & (a < z.shape[0]) & (b < z.shape[1])
                a, b, n = a[ok], b[ok], np.flatnonzero(ok)
                count[n] += 1
                free = at[a, b] >= 0
                rows.append(n[free]); cols.append(at[a, b][free]); vals.append(np.full(free.sum(), -1.0))
                np.add.at(right, n[~free], z[a[~free], b[~free]])
            n = np.arange(len(j))
            grid = coo_matrix((np.concatenate([*vals, count]), (np.concatenate([*rows, n]), np.concatenate([*cols, n])))).tocsc()
            z[mask] = spsolve(grid, right)
        out[k], coarse = (z, wet), z
    return out


def _shore(z, wet, cell):
    """The 30 m water mask, drawn again along the banks the heights show: wet is what lies near the mask and down at the water's own level."""
    from scipy.ndimage import distance_transform_edt, gaussian_filter, label
    mask = wet > 0.5
    if cell > 40 or not mask.any():
        return wet
    size = max(4, int(120 / cell))
    level = np.full([-(-n // size) for n in z.shape], np.nan)
    for j, i in np.ndindex(level.shape):
        part = (slice(j * size, (j + 1) * size), slice(i * size, (i + 1) * size))
        if mask[part].mean() > 0.05:
            level[j, i] = np.percentile(z[part][mask[part]], 20)
    if np.isnan(level).all():
        level[:] = np.percentile(z[mask], 20)
    level = level[tuple(distance_transform_edt(np.isnan(level), return_distances=False, return_indices=True))]
    rows, cols = ((np.arange(n) + 0.5) / size - 0.5 for n in z.shape)
    level = gaussian_filter(_sample(level, *np.meshgrid(cols, rows), edge=True), 40 / cell)
    near = distance_transform_edt(~mask) * cell < 30
    share = np.clip((level + 1.2 - z) / 0.6, 0, 1) * near
    pools, n = label(share > 0)
    small = np.bincount(pools.ravel(), minlength=n + 1) * cell ** 2 < 2000  # a cellar or an underpass, not a pond
    return np.where(small[pools], 0, share).astype(np.float32)


def _natural_kept(frame, b, cache, say):
    """The natural ground, kept in the scratch folder: a change to `ground` alone downloads nothing."""
    f = Path(cache) / f"natural-{_hash(_place(b))}.npz"
    if f.exists():
        with np.load(f) as kept:
            return [(kept[f"z{k}"].astype(float), kept[f"w{k}"]) for k in range(LEVELS)], list(kept["used"])
    levels, used = natural(frame, b, Path(cache), say)
    f.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(f, used=np.array(used), **{f"z{k}": z.astype(np.float32) for k, (z, _) in enumerate(levels)}, **{f"w{k}": w for k, (_, w) in enumerate(levels)})
    return levels, used


def make(building_id, cache, say=lambda *_: None):
    """Write out/<id>/landscape.glb. Returns a short report."""
    need()
    from .geometry import Mesh
    d = data.load(building_id)
    b = d["building"]
    frame = frame_of(b)
    glb = data.out_dir(building_id) / "timeline.glb"
    if not glb.exists():
        raise BldgError(f"{building_id} is not built yet", "bldg build --timeline")
    levels, used = _natural_kept(frame, b, cache, say)
    levels = _nature_again(levels, (b.get("landscape") or {}).get("earthworks") or [], frame)
    levels = [(z, _shore(z, wet, CELL * 2 ** k)) for k, (z, wet) in enumerate(levels)]
    records = b["ground"] if "ground" in b else default_records()
    foot = Foot(Mesh.load(glb))
    first = min(c["valid_from"] for c in d["components"])
    starts = sorted({first} | {r[k] for r in records for k in ("valid_from", "valid_to") if r.get(k) is not None and r[k] > first})
    epochs, moved = [], []
    for y, until in zip(starts, [*starts[1:], 10**9]):
        z = fit(levels, records, foot, y, until)
        change = z[0] - levels[0][0]
        moved.append({"from": y, "added_m": round(float(change.max()), 2), "removed_m": round(float(-change.min()), 2)})
        epochs.append((y, z))
    credits = [{"name": PROVIDERS[p]["credit"], "url": PROVIDERS[p]["url"]} for p in dict.fromkeys([*used, *(["gedtm30"] if "tinitaly" in used else []), "glo30"])]
    size = write(path_of(building_id), levels, epochs, {
        "building": building_id, "height_m": b["location"]["elevation"]["height_m"], "dry": (b.get("landscape") or {}).get("dry", 0.5), "credits": credits, "key": key(d)})
    low, (fx, fy) = foot.lowest(first), foot.xy()  # what nature has under the first building's walls, before any shaping
    under = _nature(levels, fx, fy)[low < FOOT_MAX]
    return {"file": str(path_of(building_id).relative_to(data.REPO)), "mb": round(size / 1e6, 2), "height_data": used,
            "natural_z_under_the_walls": {n: round(float(np.percentile(under, p)), 2) for n, p in (("lowest", 0), ("middle", 50), ("highest", 100))} if under.size else None, "ground_moved": moved}


def check(building_id):
    """Look at every year in which something changes: does a piece float, does a foot hang, does ground close over a pit?"""
    need()
    from scipy.ndimage import binary_erosion, binary_fill_holes, label
    from .geometry import Mesh
    d = data.load(building_id)
    path = path_of(building_id)
    if not path.exists():
        raise BldgError("there is no landscape yet", "bldg landscape")
    info, states = read(path)
    foot = Foot(Mesh.load(data.out_dir(building_id) / "timeline.glb"))
    fx, fy = foot.xy()
    found, deepest, years = [], [], years_of(d["components"], d["building"].get("ground") or [])

    def spots(mask, year, what, depth, least):
        groups, n = label(mask, np.ones((3, 3)))
        for g in range(1, n + 1):
            here = groups == g
            area = float(here.sum()) * FINE ** 2
            if area >= least:
                i = np.argmax(np.where(here, np.abs(np.nan_to_num(depth, posinf=0, neginf=0)), -1))
                found.append({"what": what, "at": [round(float(fx.flat[i]), 1), round(float(fy.flat[i]), 1), round(float(low.flat[i]), 2) if np.isfinite(low.flat[i]) else None],
                              "gap_m": round(float(depth.flat[i]), 2), "area_m2": round(area, 2), "year": year})
    for year in years:
        low = foot.lowest(year)
        ground = _finest(states[max((y for y in states if y <= year), default=min(states))], fx, fy)
        small, loose = hanging(low, ground)
        spots(loose, year, "floating: this piece touches neither the ground nor the rest", low - ground, 0.3)
        spots(small & ~loose, year, "hanging: a wall or post ends above the ground", low - ground, 0.5)
        cut = np.isfinite(low) & (low <= ground + 0.03)
        lid = binary_erosion(binary_fill_holes(cut & (low < ground - 0.3)) & ~cut, iterations=2)
        spots(lid & ~np.isfinite(low), year, "lid: sunken walls stand round a place with no floor, so it is filled to the ground's level", np.where(np.isfinite(low), low - ground, 0.0), 1.0)
        edge = np.isfinite(low) & ~binary_erosion(np.isfinite(low), iterations=3) & cut
        if edge.any():
            deepest.append((round(float((ground - low)[edge].max()), 2), year))
    merged = {}
    for f in found:  # the same place in several years is one finding
        k = (f["what"], round(f["at"][0]), round(f["at"][1]))
        merged.setdefault(k, {**f, "years": []})["years"].append(f["year"])
    for f in merged.values():
        f.pop("year")
    out = sorted(merged.values(), key=lambda f: (f["what"].startswith("lid"), -f["area_m2"]))
    return out, {"years": years, "deepest_wall_in_the_ground_m": max(deepest)[0] if deepest else None, "current": info.get("key") == key(d)}
