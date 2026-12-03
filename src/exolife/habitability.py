"""Physics for judging whether a planet could host life, and whether we could tell.

Every function is vectorized: pass scalars or NumPy arrays / pandas Series.
Units follow the NASA Exoplanet Archive: Earth radii and masses, solar radii,
masses and luminosities, AU, days, kelvin.

References
----------
- Kopparapu et al. 2014, ApJL 787 L29 — habitable zone boundaries.
- Schulze-Makuch et al. 2011, Astrobiology 11 1041 — Earth Similarity Index.
- Kempton et al. 2018, PASP 130 114401 — Transmission Spectroscopy Metric.
- Chen & Kipping 2017, ApJ 834 17 — mass-radius relation.
- Rogers 2015, ApJ 801 41 — most planets above 1.6 Earth radii are not rocky.
"""

from __future__ import annotations

import numpy as np

SUN_TEFF = 5780.0
SOLAR_RADIUS_IN_AU = 0.00465047

# Stellar flux (Earth = 1) at each habitable-zone edge, as a quartic in
# (Teff - 5780 K). Columns: S_eff(Sun), a, b, c, d. Kopparapu et al. 2014, 1 Earth mass.
HZ_COEFFICIENTS = {
    "recent_venus": (1.776, 2.136e-4, 2.533e-8, -1.332e-11, -3.097e-15),
    "runaway_greenhouse": (1.107, 1.332e-4, 1.580e-8, -8.308e-12, -1.931e-15),
    "maximum_greenhouse": (0.356, 6.171e-5, 1.698e-9, -3.198e-12, -5.575e-16),
    "early_mars": (0.320, 5.547e-5, 1.526e-9, -2.874e-12, -5.011e-16),
}
HZ_TEFF_RANGE = (2600.0, 7200.0)

ROCKY_RADIUS_LIMIT = 1.6
HABITABLE_RADIUS_LIMIT = 2.5


def hz_flux(teff, boundary: str):
    """Stellar flux (Earth = 1) at a habitable-zone boundary for a star of temperature ``teff``.

    Boundaries, hot to cold: ``recent_venus`` and ``early_mars`` bound the optimistic
    zone; ``runaway_greenhouse`` and ``maximum_greenhouse`` bound the conservative zone.
    Temperatures outside 2600-7200 K are clamped to the fit's validity range.
    """
    s_sun, a, b, c, d = HZ_COEFFICIENTS[boundary]
    t = np.clip(teff, *HZ_TEFF_RANGE) - SUN_TEFF
    return s_sun + a * t + b * t**2 + c * t**3 + d * t**4


def hz_distance(luminosity, teff, boundary: str):
    """Orbital distance (AU) of a habitable-zone boundary. ``luminosity`` in solar units."""
    return np.sqrt(luminosity / hz_flux(teff, boundary))


def hz_zone(insolation, teff):
    """Classify orbits as ``too hot``, ``optimistic``, ``conservative`` or ``too cold``.

    The conservative zone is where a planet like Earth could keep surface water
    under the most cautious climate models. The optimistic zone extends it using
    the empirical evidence that Venus may have had water until ~1 Gyr ago and
    Mars ~3.8 Gyr ago.
    """
    insolation = np.asarray(insolation, dtype=float)
    teff = np.asarray(teff, dtype=float)
    inner_opt = hz_flux(teff, "recent_venus")
    inner_con = hz_flux(teff, "runaway_greenhouse")
    outer_con = hz_flux(teff, "maximum_greenhouse")
    outer_opt = hz_flux(teff, "early_mars")
    zone = np.select(
        [
            insolation > inner_opt,
            insolation > inner_con,
            insolation >= outer_con,
            insolation >= outer_opt,
            insolation < outer_opt,
        ],
        ["too hot", "optimistic", "conservative", "optimistic", "too cold"],
        default="unknown",
    )
    return np.where(np.isnan(insolation) | np.isnan(teff), "unknown", zone)


def semi_major_axis(period_days, stellar_mass):
    """Orbital distance (AU) from Kepler's third law."""
    return np.cbrt(stellar_mass * (np.asarray(period_days) / 365.25) ** 2)


def insolation(luminosity, semi_major_axis_au):
    """Stellar flux received by the planet, Earth = 1."""
    return luminosity / np.asarray(semi_major_axis_au) ** 2


def equilibrium_temperature(teff, stellar_radius, semi_major_axis_au, albedo=0.3):
    """Planet temperature (K) with no greenhouse effect and full heat redistribution.

    Earth comes out at ~255 K with albedo 0.3. Its real average is ~288 K
    thanks to greenhouse warming, so treat this as a floor, not a forecast.
    """
    ratio = np.asarray(stellar_radius) * SOLAR_RADIUS_IN_AU / np.asarray(semi_major_axis_au)
    return np.asarray(teff) * np.sqrt(ratio) * (0.25 * (1 - albedo)) ** 0.25


def earth_similarity_index(radius, insolation):
    """Earth Similarity Index from radius and stellar flux: 1 is Earth, 0 is nothing like it.

    This is the two-parameter form popularized by the Planetary Habitability
    Laboratory. It measures resemblance to Earth, not the odds of life.
    """
    r = np.asarray(radius, dtype=float)
    s = np.asarray(insolation, dtype=float)
    radius_term = ((r - 1) / (r + 1)) ** 2
    flux_term = ((s - 1) / (s + 1)) ** 2
    return 1 - np.sqrt(0.5 * (radius_term + flux_term))


def estimate_mass(radius):
    """Typical mass (Earth masses) for a given radius, after Chen & Kipping 2017.

    Masses are unmeasured for most transiting planets, so the TSM needs a guess.
    """
    r = np.asarray(radius, dtype=float)
    return np.where(r < 1.23, 0.9718 * r**3.58, 1.436 * r**1.70)


def size_class(radius):
    """Rough composition class from radius alone."""
    r = np.asarray(radius, dtype=float)
    return np.select(
        [np.isnan(r), r <= ROCKY_RADIUS_LIMIT, r <= 4, r <= 10],
        ["unknown", "rocky", "sub-Neptune", "Neptune-like"],
        default="gas giant",
    )


def transmission_spectroscopy_metric(radius, mass, stellar_radius, teff, semi_major_axis_au, jmag):
    """Kempton et al. 2018 TSM: expected JWST signal-to-noise for a 10-hour transmission spectrum.

    Large, hot, low-mass planets around small, bright stars score highest
    because their puffy atmospheres block more starlight. Kempton et al. suggest
    following up planets with TSM > 10 (radius < 1.5) or TSM > 90 (1.5-10).
    """
    r = np.asarray(radius, dtype=float)
    scale = np.select([r < 1.5, r < 2.75, r < 4.0, r < 10.0], [0.190, 1.26, 1.28, 1.15], default=np.nan)
    teq = equilibrium_temperature(teff, stellar_radius, semi_major_axis_au, albedo=0.0)
    return scale * r**3 * teq / (np.asarray(mass) * np.asarray(stellar_radius) ** 2) * 10 ** (-np.asarray(jmag) / 5)


def tsm_threshold(radius):
    """Kempton et al. 2018 follow-up threshold for a planet's size bin."""
    r = np.asarray(radius, dtype=float)
    return np.where(r < 1.5, 10.0, 90.0)
