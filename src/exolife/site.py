"""Export the enriched catalog as the website's data file."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from exolife import habitability as hab

# Column name in the data file -> (source column, decimal places or None for text/bool)
FIELDS = {
    "name": ("pl_name", None),
    "host": ("hostname", None),
    "dist_ly": ("sy_dist", 2),
    "year": ("disc_year", 0),
    "method": ("discoverymethod", None),
    "facility": ("disc_facility", None),
    "period_d": ("pl_orbper", 3),
    "a_au": ("a_au", 4),
    "radius": ("pl_rade", 2),
    "mass": ("mass", 2),
    "mass_est": ("mass_estimated", None),
    "insol": ("insolation", 4),
    "teq": ("teq_k", 0),
    "zone": ("hz_zone", None),
    "size": ("size_class", None),
    "esi": ("esi", 3),
    "tsm": ("tsm", 1),
    "jwst": ("jwst_ready", None),
    "habitable": ("potentially_habitable", None),
    "st_type": ("st_spectype", None),
    "st_teff": ("st_teff", 0),
    "st_rad": ("st_rad", 3),
}


def _column(series: pd.Series, decimals: int | None) -> list:
    if decimals is None:
        return [None if pd.isna(v) else (bool(v) if isinstance(v, (bool, np.bool_)) else v) for v in series]
    rounded = series.astype(float).round(decimals)
    return [None if np.isnan(v) else (int(v) if decimals == 0 else float(v)) for v in rounded]


def export(df: pd.DataFrame, out_dir: str | Path) -> Path:
    """Write ``planets.json``: columnar planet data plus habitable-zone curves for the charts."""
    df = df.assign(sy_dist=df["sy_dist"] * 3.2616)  # parsecs -> light-years
    columns = {key: _column(df[src], dec) for key, (src, dec) in FIELDS.items()}

    teff = np.arange(2600, 7201, 100)
    hz = {"teff": teff.tolist()}
    hz.update({b: np.round(hab.hz_flux(teff, b), 4).tolist() for b in hab.HZ_COEFFICIENTS})

    payload = {
        "generated": datetime.now(UTC).isoformat(timespec="seconds"),
        "source": "NASA Exoplanet Archive, Planetary Systems Composite Parameters (pscomppars)",
        "count": len(df),
        "columns": columns,
        "hz": hz,
    }
    out = Path(out_dir) / "planets.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, separators=(",", ":")))
    return out
