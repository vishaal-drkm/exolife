"""Add habitability and observability columns to the raw planet table."""

from __future__ import annotations

import numpy as np
import pandas as pd

from exolife import habitability as hab


def enrich(raw: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of ``raw`` with derived columns.

    Added columns:
      - ``a_au``: orbital distance, from Kepler's third law when not catalogued.
      - ``insolation``: stellar flux, Earth = 1.
      - ``teq_k``: equilibrium temperature at Earth-like albedo 0.3.
      - ``hz_zone``: too hot / optimistic / conservative / too cold.
      - ``size_class``: rocky / sub-Neptune / Neptune-like / gas giant.
      - ``esi``: Earth Similarity Index.
      - ``mass``, ``mass_estimated``: measured mass, or a mass-radius estimate.
      - ``tsm``, ``jwst_ready``: Transmission Spectroscopy Metric and whether it passes
        the Kempton et al. follow-up threshold.
      - ``potentially_habitable``: in the optimistic zone and small enough to have a surface.
    """
    df = raw.copy()
    luminosity = 10 ** df["st_lum"]

    df["a_au"] = df["pl_orbsmax"].fillna(pd.Series(hab.semi_major_axis(df["pl_orbper"], df["st_mass"]), df.index))
    df["insolation"] = df["pl_insol"].fillna(pd.Series(hab.insolation(luminosity, df["a_au"]), df.index))
    df["teq_k"] = hab.equilibrium_temperature(df["st_teff"], df["st_rad"], df["a_au"])
    df["hz_zone"] = hab.hz_zone(df["insolation"], df["st_teff"])
    df["size_class"] = hab.size_class(df["pl_rade"])
    df["esi"] = hab.earth_similarity_index(df["pl_rade"], df["insolation"])

    # The archive's "mass" column is sometimes M*sin(i), a lower limit from radial velocity.
    measured = df["pl_bmasse"].where(df["pl_bmassprov"] == "Mass")
    df["mass_estimated"] = measured.isna()
    df["mass"] = measured.fillna(pd.Series(hab.estimate_mass(df["pl_rade"]), df.index))

    transits = df["tran_flag"] == 1
    tsm = hab.transmission_spectroscopy_metric(
        df["pl_rade"], df["mass"], df["st_rad"], df["st_teff"], df["a_au"], df["sy_jmag"]
    )
    df["tsm"] = np.where(transits, tsm, np.nan)
    df["jwst_ready"] = df["tsm"] >= hab.tsm_threshold(df["pl_rade"])

    small_enough = (df["pl_rade"] <= hab.HABITABLE_RADIUS_LIMIT) | (df["pl_rade"].isna() & (df["pl_bmasse"] <= 10))
    df["potentially_habitable"] = df["hz_zone"].isin(["conservative", "optimistic"]) & small_enough
    return df


def potentially_habitable(df: pd.DataFrame, conservative: bool = False) -> pd.DataFrame:
    """Planets that could have liquid surface water, most Earth-like first."""
    keep = df["potentially_habitable"]
    if conservative:
        keep &= df["hz_zone"] == "conservative"
    return df[keep].sort_values("esi", ascending=False)


def atmosphere_targets(df: pd.DataFrame, rocky_only: bool = True, habitable_only: bool = False) -> pd.DataFrame:
    """Transiting planets ranked by how well JWST could read their atmosphere."""
    out = df[df["tsm"].notna()]
    if rocky_only:
        out = out[out["size_class"] == "rocky"]
    if habitable_only:
        out = out[out["potentially_habitable"]]
    return out.sort_values("tsm", ascending=False)


def find(df: pd.DataFrame, name: str) -> pd.DataFrame:
    """Case- and space-insensitive planet or host-star lookup."""

    def norm(s):
        return s.str.lower().str.replace(r"[\s\-_]", "", regex=True)

    key = name.lower().replace(" ", "").replace("-", "").replace("_", "")
    exact = df[norm(df["pl_name"]) == key]
    return exact if len(exact) else df[norm(df["hostname"]) == key]
