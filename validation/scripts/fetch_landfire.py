#!/usr/bin/env python3
"""Fetch LANDFIRE layers of a chosen vintage for each fire and put them on
the fire's own 30 m grid.

Why: the six-fire pack ships LANDFIRE 2022 fuel and canopy layers (the
`230*` datasets), mapped after every one of its fires burned, and they
carry the burn scars (validation E50). This script pulls the same kind of
layers from an earlier LANDFIRE version through LANDFIRE's open Web
Coverage Service (no account or key), so scenarios can be built on fuels
as they were before the fire.

    validation/.venv/bin/python validation/scripts/fetch_landfire.py            # all six fires
    validation/.venv/bin/python validation/scripts/fetch_landfire.py Bear_2020  # one fire

Needs `rasterio` (and `h5py`, `numpy`) in the venv.

What it writes, under `validation/data/landfire/<fire>/` (gitignored):

- `raw/<coverage>.tif` — the service's reply, native projection (CONUS
  Albers, EPSG:5070), cached; delete to re-download.
- `lf2016.npz` — every layer resampled (nearest neighbour) to the fire
  grid: `FBFM40`, `CC`, `CH`, `CBH`, `CBD`, `EVT`, `FDist` from LANDFIRE
  2016 Remap (version 2.0.0), and `Dist15` ... `Dist20`, LANDFIRE's
  yearly disturbance maps for 2015-2020.
- `lf2016.json` — provenance: service URLs, retrieval date, the grid
  placement used and how well it was checked.

Grid placement. The pack's rasters cover each fire's *buffered* bounds
(`buffered_bounds_in_3310`, EPSG:3310, 30 m cells, row 0 = north). The
exact sub-cell anchoring the pack's authors used is not recorded, so it
is recovered here from terrain, never from the fire: LANDFIRE's own 2020
elevation is resampled to the grid at nine half-cell offsets and the
offset whose elevations match the pack's `ELEV2020` best is used for
every layer. The match (RMSE in metres, share of cells exactly equal) is
written to the provenance file.
"""
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

import h5py
import numpy as np
import rasterio
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject, transform_bounds

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = DATA / "landfire"
WCS = "https://edcintl.cr.usgs.gov/geoserver/landfire_wcs/{workspace}/wcs"
GRID_CRS = "EPSG:3310"
NATIVE_CRS = "EPSG:5070"
MARGIN_M = 1500.0

# npz key -> (WCS workspace, coverage)
LAYERS = {
    **{k: ("conus_2016", f"LF2016_{k}_CONUS") for k in ("FBFM40", "CC", "CH", "CBH", "CBD", "EVT", "FDist")},
    "Dist15": ("conus_other", "LF2016_Dist15_CONUS"),
    "Dist16": ("conus_other", "LF2016_Dist16_CONUS"),
    "Dist17": ("conus_other", "LF2020_Dist17_CONUS"),
    "Dist18": ("conus_other", "LF2020_Dist18_CONUS"),
    "Dist19": ("conus_other", "LF2020_Dist19_CONUS"),
    "Dist20": ("conus_other", "LF2020_Dist20_CONUS"),
}
ELEVATION = ("conus_topo", "LF2020_Elev_CONUS")


def coverage_url(workspace: str, coverage: str, bounds: tuple) -> str:
    left, bottom, right, top = bounds
    return (WCS.format(workspace=workspace)
            + "?service=WCS&version=2.0.1&request=GetCoverage"
            + f"&coverageId=landfire_wcs__{coverage}&format=image/tiff"
            + f"&subset=X({left},{right})&subset=Y({bottom},{top})")


def download(workspace: str, coverage: str, bounds: tuple, raw_dir: Path) -> Path:
    """Fetch one coverage subset (cached). Raises if the reply is not a GeoTIFF."""
    path = raw_dir / f"{coverage}.tif"
    if path.exists():
        return path
    tmp = path.with_suffix(".part")
    reply = subprocess.run(
        ["curl", "-sS", "-m", "600", "--retry", "3", "-o", str(tmp), "-w", "%{http_code} %{content_type}",
         coverage_url(workspace, coverage, bounds)],
        capture_output=True, text=True, check=True).stdout
    if not reply.startswith("200 image/tiff"):
        detail = tmp.read_bytes()[:300].decode(errors="replace") if tmp.exists() else ""
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"{coverage}: service replied {reply!r}: {detail}")
    tmp.rename(path)
    return path


def to_grid(path: Path, origin: tuple, shape: tuple, dtype) -> np.ndarray:
    """Resample a native-projection GeoTIFF to the fire grid, nearest neighbour."""
    dst = np.zeros(shape, dtype=dtype)
    with rasterio.open(path) as src:
        reproject(rasterio.band(src, 1), dst, dst_transform=from_origin(origin[0], origin[1], 30.0, 30.0),
                  dst_crs=GRID_CRS, resampling=Resampling.nearest)
    return dst


def place_grid(elev_path: Path, pack_elev: np.ndarray, west: float, north: float) -> dict:
    """Pick the half-cell offset at which LANDFIRE's elevation best matches the pack's."""
    best = None
    for dx in (-15.0, 0.0, 15.0):
        for dy in (-15.0, 0.0, 15.0):
            ours = to_grid(elev_path, (west + dx, north + dy), pack_elev.shape, np.float32)
            rmse = float(np.sqrt(np.mean((ours - pack_elev) ** 2)))
            exact = float(np.mean(ours == pack_elev))
            if best is None or rmse < best["elevation_rmse_m"]:
                best = {"offset_m": [dx, dy], "elevation_rmse_m": rmse, "elevation_exact_share": exact}
    return best


def fetch_fire(f: h5py.File, name: str) -> None:
    g = f[name]
    h, w = int(g.attrs["height"]), int(g.attrs["width"])
    west, south, east, north = (float(x) for x in g.attrs["buffered_bounds_in_3310"])
    left, bottom, right, top = transform_bounds(GRID_CRS, NATIVE_CRS, west, south, east, north, densify_pts=21)
    bounds = (left - MARGIN_M, bottom - MARGIN_M, right + MARGIN_M, top + MARGIN_M)
    raw = OUT / name / "raw"
    raw.mkdir(parents=True, exist_ok=True)

    elev_path = download(*ELEVATION, bounds, raw)
    placement = place_grid(elev_path, g["ELEV2020"][()].astype(np.float32), west, north)
    origin = (west + placement["offset_m"][0], north + placement["offset_m"][1])

    arrays, sources = {}, {}
    for key, (workspace, coverage) in LAYERS.items():
        arrays[key] = to_grid(download(workspace, coverage, bounds, raw), origin, (h, w), np.int16)
        sources[key] = {"coverage": coverage, "service": WCS.format(workspace=workspace)}
    np.savez_compressed(OUT / name / "lf2016.npz", **arrays)
    (OUT / name / "lf2016.json").write_text(json.dumps({
        "fire": name,
        "retrieved": dt.date.today().isoformat(),
        "landfire_version": "LF 2016 Remap (2.0.0); yearly disturbance from the LF 2016 and LF 2020 releases",
        "layers": sources,
        "grid": {"crs": GRID_CRS, "cell_size_m": 30.0, "width": w, "height": h,
                 "upper_left": list(origin), "resampling": "nearest neighbour"},
        "placement_check": {**placement, "against": "pack ELEV2020 vs " + ELEVATION[1],
                            "note": "offset chosen from terrain only; fire masks are never used"},
    }, indent=1))
    same = float(np.mean(arrays["FBFM40"] == g["230FBFM40"][()]))
    print(f"{name}: offset {placement['offset_m']} m, elevation RMSE {placement['elevation_rmse_m']:.1f} m "
          f"({100 * placement['elevation_exact_share']:.0f}% cells equal); "
          f"LF 2016 fuel code equals the pack's LF 2022 code on {100 * same:.0f}% of cells")


def main() -> None:
    with h5py.File(DATA / "dataset.hdf5", "r") as f:
        names = sys.argv[1:] or list(f.keys())
        for name in names:
            fetch_fire(f, name)


if __name__ == "__main__":
    main()
