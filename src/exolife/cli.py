"""Command-line interface: ``exolife --help``."""

from __future__ import annotations

import argparse
import sys
import warnings

import numpy as np
import pandas as pd

from exolife import archive, catalog
from exolife import habitability as hab

TABLE_COLUMNS = {
    "pl_name": "planet",
    "sy_dist": "light-years",
    "pl_rade": "radius (Earth=1)",
    "insolation": "sunlight (Earth=1)",
    "teq_k": "temp (K)",
    "hz_zone": "habitable zone",
    "esi": "ESI",
    "tsm": "JWST TSM",
}
PARSEC_IN_LIGHT_YEARS = 3.2616


def load(args) -> pd.DataFrame:
    return catalog.enrich(archive.fetch_planets(refresh=args.refresh))


def show(df: pd.DataFrame, top: int):
    out = df.head(top)[list(TABLE_COLUMNS)].rename(columns=TABLE_COLUMNS)
    out["light-years"] = out["light-years"] * PARSEC_IN_LIGHT_YEARS
    print(out.to_string(index=False, float_format=lambda x: f"{x:.2f}", na_rep="-"))


def cmd_habitable(args):
    df = load(args)
    found = catalog.potentially_habitable(df, conservative=args.conservative)
    zone = "conservative" if args.conservative else "optimistic or conservative"
    print(f"{len(found)} of {len(df)} known planets are rocky-ish and in the {zone} habitable zone.\n")
    show(found, args.top)


def cmd_atmospheres(args):
    df = load(args)
    found = catalog.atmosphere_targets(df, rocky_only=not args.all_sizes, habitable_only=args.habitable_zone)
    print("Transiting planets ranked by Transmission Spectroscopy Metric (how well JWST could read the air).")
    print("Kempton et al. 2018 suggest TSM > 10 for rocky planets, > 90 for larger ones.\n")
    show(found, args.top)


def cmd_planet(args):
    df = load(args)
    rows = catalog.find(df, args.name)
    if rows.empty:
        sys.exit(f"No planet or star named {args.name!r}. Try the archive's spelling, e.g. 'TRAPPIST-1 e'.")
    for _, p in rows.iterrows():
        print(describe(p))
        print()


def describe(p: pd.Series) -> str:
    def fmt(value, spec=".2f", unit=""):
        return "unknown" if pd.isna(value) else f"{value:{spec}}{unit}"

    lum = 10 ** p["st_lum"] if pd.notna(p["st_lum"]) else np.nan
    hz = [hab.hz_distance(lum, p["st_teff"], b) for b in ("runaway_greenhouse", "maximum_greenhouse")]
    mass_note = " (estimated from radius)" if p["mass_estimated"] else ""
    lines = [
        f"{p['pl_name']}",
        "=" * len(p["pl_name"]),
        f"Distance        {fmt(p['sy_dist'] * PARSEC_IN_LIGHT_YEARS, '.1f', ' light-years')}",
        f"Discovered      {fmt(p['disc_year'], '.0f')} by {p['discoverymethod']} ({p['disc_facility']})",
        f"Star            {p['st_spectype'] if pd.notna(p['st_spectype']) else ''} "
        f"{fmt(p['st_teff'], '.0f', ' K')}, {fmt(p['st_rad'], '.2f', ' solar radii')}",
        f"Orbit           {fmt(p['pl_orbper'], '.2f', ' days')} at {fmt(p['a_au'], '.3f', ' AU')}",
        f"Size            {fmt(p['pl_rade'], '.2f', ' Earth radii')} -> {p['size_class']}",
        f"Mass            {fmt(p['mass'], '.2f', ' Earth masses')}{mass_note}",
        f"Sunlight        {fmt(p['insolation'], '.2f', 'x Earth')}",
        f"Temperature     {fmt(p['teq_k'], '.0f', ' K')} before any greenhouse effect (Earth: 255 K)",
        f"Habitable zone  {p['hz_zone']} (conservative zone for this star: {fmt(hz[0], '.3f')}-{fmt(hz[1], '.3f')} AU)",
        f"Earth similarity {fmt(p['esi'], '.2f')} (Earth = 1.00)",
    ]
    if pd.notna(p["tsm"]):
        verdict = "worth JWST time" if p["jwst_ready"] else "below the follow-up threshold"
        lines.append(f"JWST TSM        {p['tsm']:.1f} -> {verdict}")
    else:
        lines.append("JWST TSM        n/a (does not transit, so transmission spectroscopy is impossible)")
    return "\n".join(lines)


def cmd_hunt(args):
    # lightkurve and astropy are chatty about optional extras and FITS headers; keep the output readable.
    warnings.filterwarnings("ignore")
    try:
        import lightkurve  # noqa: F401
    except ImportError:
        sys.exit("Planet hunting needs lightkurve: run `uv sync --extra hunt`.")
    from exolife import hunt

    print(f"Downloading TESS light curves for {args.target} from MAST...")
    result = hunt.hunt(
        args.target,
        max_signals=args.signals,
        sectors=args.sectors,
        min_period=args.min_period,
        max_period=args.max_period,
    )
    days = result.time.max() - result.time.min()
    print(f"TIC {result.tic_id}: {len(result.time)} points over {days:.0f} days.\n")
    if not result.signals:
        print(f"No signal above signal-to-noise {hunt.DETECTION_SNR}. Try more sectors with --sectors.")
    for i, s in enumerate(result.signals, 1):
        size = f", ~{s.radius_earth:.2f} Earth radii" if s.radius_earth else ""
        print(f"Signal {i}: period {s.period:.5f} d, depth {s.depth * 1e6:.0f} ppm{size}, SNR {s.snr:.1f}")
        for c in s.checks:
            print(f"  [{'pass' if c.passed else 'FAIL'}] {c.name}: {c.detail}")
        print(f"  Verdict: {s.verdict.upper()}")
        print(f"  Catalog: {'matches ' + s.known_as if s.known_as else 'no known TOI at this period'}\n")
    if args.plot:
        hunt.plot(result, args.plot)
        print(f"Saved figure to {args.plot}")


def cmd_export(args):
    from exolife.site import export

    path = export(load(args), args.out)
    print(f"Wrote {path}")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="exolife", description="Explore exoplanets and hunt for habitable worlds.")
    parser.add_argument(
        "--refresh", action="store_true", help="re-download the NASA catalog (otherwise cached for a day)"
    )
    sub = parser.add_subparsers(required=True, metavar="command")

    p = sub.add_parser("habitable", help="planets that could have liquid water")
    p.add_argument("--conservative", action="store_true", help="only the conservative habitable zone")
    p.add_argument("--top", type=int, default=20)
    p.set_defaults(func=cmd_habitable)

    p = sub.add_parser("atmospheres", help="best targets for JWST atmosphere studies")
    p.add_argument("--all-sizes", action="store_true", help="include sub-Neptunes and giants")
    p.add_argument("--habitable-zone", action="store_true", help="only potentially habitable planets")
    p.add_argument("--top", type=int, default=20)
    p.set_defaults(func=cmd_atmospheres)

    p = sub.add_parser("planet", help="describe a planet or every planet around a star")
    p.add_argument("name", help="e.g. 'TRAPPIST-1 e' or 'TRAPPIST-1'")
    p.set_defaults(func=cmd_planet)

    p = sub.add_parser("hunt", help="search TESS data for transiting planets")
    p.add_argument("target", help="star name or 'TIC <id>', e.g. 'LHS 3844'")
    p.add_argument("--sectors", type=int, help="limit how many ~27-day TESS sectors to download")
    p.add_argument("--signals", type=int, default=3, help="maximum number of planets to look for")
    p.add_argument("--min-period", type=float, default=0.4)
    p.add_argument("--max-period", type=float)
    p.add_argument("--plot", metavar="PNG", help="save a diagnostic figure")
    p.set_defaults(func=cmd_hunt)

    p = sub.add_parser("export", help="write the website's data file")
    p.add_argument("out", nargs="?", default="site/data")
    p.set_defaults(func=cmd_export)

    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
