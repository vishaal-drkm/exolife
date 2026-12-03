"""Search a star's light curve for transiting planets.

This follows the same three steps as NASA's TESS pipeline, simplified:

1. **Detrend**: remove slow brightness changes from starspots and the spacecraft
   so only short dips remain.
2. **Search**: Box Least Squares (BLS) tries thousands of periods and durations
   and asks "does folding the data at this period line up a box-shaped dip?"
3. **Vet**: most strong signals are not planets. Eclipsing binary stars,
   blended neighbours and noise mimic transits, so run the standard checks.

Needs the ``hunt`` extra: ``uv sync --extra hunt``.
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass, field

import numpy as np

from exolife.archive import query

EARTH_RADII_PER_SOLAR_RADIUS = 109.1
DETECTION_SNR = 7.1  # Kepler's threshold: below this, noise alone produces too many false alarms.
DURATIONS_DAYS = np.array([0.02, 0.03, 0.05, 0.08, 0.12, 0.16, 0.2, 0.25, 0.33])


@dataclass
class Check:
    name: str
    passed: bool
    detail: str


@dataclass
class Signal:
    period: float
    transit_time: float
    duration: float
    depth: float
    snr: float
    n_transits: int
    radius_earth: float | None
    checks: list[Check] = field(default_factory=list)
    known_as: str | None = None

    @property
    def verdict(self) -> str:
        if all(c.passed for c in self.checks):
            return "planet candidate"
        return "likely false positive"


@dataclass
class HuntResult:
    target: str
    tic_id: int | None
    stellar_radius: float | None
    time: np.ndarray
    flux: np.ndarray
    signals: list[Signal]
    periodograms: list[tuple[np.ndarray, np.ndarray]]


def download(target: str, sectors: int | None = None, author: str = "SPOC"):
    """Download and stitch TESS 2-minute light curves for ``target``.

    ``target`` can be a star name ("LHS 3844"), "TIC 410153553" or coordinates.
    Data comes from MAST, the Mikulski Archive for Space Telescopes.
    """
    import lightkurve as lk

    results = lk.search_lightcurve(target, mission="TESS", author=author, exptime=120)
    if len(results) == 0:
        raise LookupError(f"No TESS {author} 2-minute light curves found for {target!r}")
    if sectors:
        results = results[:sectors]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        collection = results.download_all(quality_bitmask="default")
    # Stitching divides each sector by its median so they line up.
    return collection.stitch().remove_nans()


def detrend(lc, window_days: float = 1.0):
    """Flatten the light curve with a Savitzky-Golay filter and clip upward outliers (flares)."""
    cadence = np.nanmedian(np.diff(lc.time.value))
    window = int(window_days / cadence) | 1  # must be odd
    flat = lc.flatten(window_length=window)
    return flat.remove_outliers(sigma_upper=4, sigma_lower=np.inf)


def period_grid(baseline: float, min_period: float, max_period: float, min_duration: float):
    """Periods spaced so a transit never drifts more than a third of its duration across the baseline."""
    step = min_duration / (3 * baseline)
    n = int(np.log(max_period / min_period) / step)
    return np.exp(np.linspace(np.log(min_period), np.log(max_period), min(n, 200_000)))


def bls_search(time, flux, min_period=0.4, max_period=None):
    from astropy.timeseries import BoxLeastSquares

    baseline = time.max() - time.min()
    max_period = max_period or baseline / 2  # require at least two transits
    durations = DURATIONS_DAYS[DURATIONS_DAYS < 0.8 * min_period]
    periods = period_grid(baseline, min_period, max_period, durations.min())
    # Robust per-point noise (median absolute deviation) so BLS can report a real signal-to-noise.
    noise = 1.4826 * np.median(np.abs(flux - np.median(flux)))
    bls = BoxLeastSquares(time, flux, dy=np.full_like(flux, noise))
    power = bls.power(periods, durations, objective="snr")
    return bls, power


def vet(stats, depth, stellar_radius) -> list[Check]:
    """The basic false-positive tests every transit survey runs."""
    checks = []

    n = int(np.sum(stats["per_transit_count"] > 0))
    checks.append(Check("multiple transits", n >= 3, f"{n} transits had data (want at least 3)"))

    odd, odd_err = stats["depth_odd"]
    even, even_err = stats["depth_even"]
    sigma = abs(odd - even) / np.hypot(odd_err, even_err)
    checks.append(
        Check(
            "odd/even depths match",
            bool(sigma < 3),
            f"odd {odd * 1e6:.0f} ppm vs even {even * 1e6:.0f} ppm ({sigma:.1f} sigma apart). "
            "Two stars eclipsing each other often make alternating deep and shallow dips.",
        )
    )

    secondary, secondary_err = stats["depth_phased"]
    sigma = secondary / secondary_err
    if sigma <= -3:
        detail = (
            f"the star is {-secondary * 1e6:.0f} ppm brighter half an orbit later ({-sigma:.1f} sigma). "
            "A smooth wave like that is the star pulsating or rotating, not something passing in front of it."
        )
    else:
        detail = (
            f"brightness change half an orbit later: {-secondary * 1e6:+.0f} ppm ({abs(sigma):.1f} sigma). "
            "A planet's dark night side should produce almost none; a glowing companion star would."
        )
    checks.append(Check("flat half an orbit later", bool(abs(sigma) < 3), detail))

    if stellar_radius:
        radius = np.sqrt(max(depth, 0)) * stellar_radius * EARTH_RADII_PER_SOLAR_RADIUS
        checks.append(
            Check(
                "planet-sized",
                bool(radius < 25),
                f"implied radius {radius:.1f} Earth radii (Jupiter is 11; anything over ~25 is a star)",
            )
        )
    return checks


def known_planets(tic_id: int):
    """Catalogued TOIs (TESS Objects of Interest) for this star, to compare against."""
    return query(f"select toi, pl_orbper, tfopwg_disp from toi where tid = {int(tic_id)}")


def match_known(period: float, known) -> str | None:
    # Exact matches first: a planet at 11.38 d is a better match than another's 5.66 d harmonic.
    for ratio, note in [(1, ""), (2, " (at twice its period)"), (0.5, " (at half its period)")]:
        for row in known.itertuples():
            if abs(period / (row.pl_orbper * ratio) - 1) < 0.005:
                return f"TOI-{row.toi} ({row.tfopwg_disp}){note}"
    return None


def hunt(
    target: str,
    max_signals: int = 3,
    sectors: int | None = None,
    min_period: float = 0.4,
    max_period: float | None = None,
) -> HuntResult:
    """Download a TESS light curve and search it for up to ``max_signals`` transiting planets.

    After each detection, the transits are masked out and the search repeats,
    which is how multi-planet systems like TRAPPIST-1 get untangled.
    """
    lc = download(target, sectors)
    tic_id = lc.meta.get("TICID")
    stellar_radius = lc.meta.get("RADIUS")
    flat = detrend(lc).bin(time_bin_size=10 / 1440)  # 10-minute bins make BLS ~5x faster
    flat = flat.remove_nans()

    time = np.asarray(flat.time.value, dtype=float)
    flux = np.asarray(flat.flux.value, dtype=float)
    try:
        known = known_planets(tic_id) if tic_id else None
    except Exception:  # the comparison is a bonus; never fail the hunt over it
        known = None

    signals, periodograms = [], []
    mask = np.zeros(len(time), dtype=bool)
    for _ in range(max_signals):
        bls, power = bls_search(time[~mask], flux[~mask], min_period, max_period)
        best = int(np.argmax(power.power))
        period, t0, duration = power.period[best], power.transit_time[best], power.duration[best]
        snr = float(power.depth_snr[best])
        periodograms.append((np.asarray(power.period), np.asarray(power.power)))
        if snr < DETECTION_SNR:
            break
        stats = bls.compute_stats(period, duration, t0)
        depth = float(power.depth[best])
        signal = Signal(
            period=float(period),
            transit_time=float(t0),
            duration=float(duration),
            depth=depth,
            snr=snr,
            n_transits=int(np.sum(stats["per_transit_count"] > 0)),
            radius_earth=float(np.sqrt(depth) * stellar_radius * EARTH_RADII_PER_SOLAR_RADIUS)
            if stellar_radius and depth > 0
            else None,
            checks=vet(stats, depth, stellar_radius),
            known_as=match_known(period, known) if known is not None else None,
        )
        signals.append(signal)
        mask |= bls.transit_mask(time, period, 1.5 * duration, t0)

    return HuntResult(target, tic_id, stellar_radius, time, flux, signals, periodograms)


def plot(result: HuntResult, path: str):
    """Save a summary figure: light curve, periodogram and folded transit for each signal."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    n = max(len(result.signals), 1)
    fig = plt.figure(figsize=(11, 3 + 2.6 * n), layout="constrained")
    grid = fig.add_gridspec(1 + n, 2)

    ax = fig.add_subplot(grid[0, :])
    ax.plot(result.time, result.flux, ".", ms=1.5, color="#555")
    ax.set(
        xlabel="Time (BTJD days)", ylabel="Relative brightness", title=f"{result.target}: detrended TESS light curve"
    )

    colors = ["#2a78d6", "#d9622b", "#1f9e73", "#9b59b6"]
    for i, s in enumerate(result.signals):
        color = colors[i % len(colors)]
        periods, power = result.periodograms[i]
        ax = fig.add_subplot(grid[1 + i, 0])
        ax.plot(periods, power, lw=0.6, color="#555")
        ax.axvline(s.period, color=color, lw=1.5, alpha=0.6)
        ax.set(
            xscale="log",
            xlabel="Period (days)",
            ylabel="BLS signal-to-noise",
            title=f"Search {i + 1}: strongest period {s.period:.4f} d",
        )

        ax = fig.add_subplot(grid[1 + i, 1])
        phase = ((result.time - s.transit_time + 0.5 * s.period) % s.period - 0.5 * s.period) * 24
        window = np.abs(phase) < 3 * s.duration * 24
        ax.plot(phase[window], result.flux[window], ".", ms=2, color="#bbb")
        edges = np.linspace(-3 * s.duration * 24, 3 * s.duration * 24, 61)
        which = np.digitize(phase[window], edges)
        binned = [
            np.median(result.flux[window][which == k]) if np.any(which == k) else np.nan for k in range(1, len(edges))
        ]
        ax.plot(0.5 * (edges[1:] + edges[:-1]), binned, "-", color=color, lw=2)
        size = f", ~{s.radius_earth:.1f} Earth radii" if s.radius_earth else ""
        ax.set(
            xlabel="Hours from mid-transit",
            ylabel="Relative brightness",
            title=f"Folded: {s.depth * 1e6:.0f} ppm deep{size}\n{s.verdict}",
        )
    fig.savefig(path, dpi=130)
    plt.close(fig)
