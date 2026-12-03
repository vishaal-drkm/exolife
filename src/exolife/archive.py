"""Download data from the NASA Exoplanet Archive's TAP service.

TAP (Table Access Protocol) lets you send SQL-like ADQL queries over HTTP.
Try it in a browser:
https://exoplanetarchive.ipac.caltech.edu/TAP/sync?format=csv&query=select+pl_name+from+ps+where+default_flag=1
"""

from __future__ import annotations

import os
import time
from pathlib import Path
from urllib.parse import urlencode

import pandas as pd

TAP_URL = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"

# `pscomppars` merges every published measurement into one row per planet,
# filling gaps from different papers. Great for exploring; for careful science,
# the `ps` table keeps each paper's self-consistent solution separate.
PLANET_COLUMNS = [
    "pl_name",
    "hostname",
    "sy_snum",
    "sy_pnum",
    "sy_dist",
    "ra",
    "dec",
    "disc_year",
    "discoverymethod",
    "disc_facility",
    "tran_flag",
    "pl_orbper",
    "pl_orbsmax",
    "pl_orbeccen",
    "pl_rade",
    "pl_bmasse",
    "pl_bmassprov",
    "pl_eqt",
    "pl_insol",
    "st_spectype",
    "st_teff",
    "st_rad",
    "st_mass",
    "st_lum",
    "st_age",
    "sy_vmag",
    "sy_jmag",
]


def query(adql: str) -> pd.DataFrame:
    """Run an ADQL query and return the result as a DataFrame."""
    url = f"{TAP_URL}?{urlencode({'query': adql, 'format': 'csv'})}"
    return pd.read_csv(url)


def cache_dir() -> Path:
    return Path(os.environ.get("EXOLIFE_CACHE", Path.home() / ".cache" / "exolife"))


def fetch_planets(refresh: bool = False, max_age_hours: float = 24) -> pd.DataFrame:
    """All confirmed exoplanets, one row each. Cached locally for ``max_age_hours``."""
    path = cache_dir() / "pscomppars.csv"
    fresh = path.exists() and time.time() - path.stat().st_mtime < max_age_hours * 3600
    if fresh and not refresh:
        return pd.read_csv(path)
    df = query(f"select {','.join(PLANET_COLUMNS)} from pscomppars")
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return df
