# ExoLife 🔭

**Explore every known exoplanet, hunt for new ones in real NASA telescope data, and rank the worlds where we could find life.**

[**→ Open the explorer**](https://vishaal-drkm.github.io/exolife/) · [Learn the science](docs/) · [Contribute](CONTRIBUTING.md)

![The ExoLife explorer](docs/img/explorer.png)

ExoLife is a hobby project for learning how exoplanet science works today, using the same public data and methods as
professional astronomers:

- **Live data** from the [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/), refreshed weekly.
- **Habitability**: habitable-zone edges from climate models
  ([Kopparapu et al. 2014](https://iopscience.iop.org/article/10.1088/2041-8205/787/2/L29)), size classes, temperatures and
  the Earth Similarity Index.
- **Observability**: the Transmission Spectroscopy Metric
  ([Kempton et al. 2018](https://iopscience.iop.org/article/10.1088/1538-3873/aadf6f)), which predicts whether JWST could read a
  planet's atmosphere.
- **Planet hunting**: download TESS light curves, run a Box Least Squares search and vet the signal for eclipsing binaries
  and other impostors.

## Quick start

You need [uv](https://docs.astral.sh/uv/getting-started/installation/), the Python project manager.

```bash
git clone https://github.com/vishaal-drkm/exolife && cd exolife
uv sync --extra hunt        # installs Python 3.12+ and dependencies into .venv
```

### Find potentially habitable worlds

```console
$ uv run exolife habitable --conservative --top 5
48 of 6476 known planets are rocky-ish and in the conservative habitable zone.

       planet  light-years  radius (Earth=1)  sunlight (Earth=1)  temp (K) habitable zone  ESI  JWST TSM
    TOI-700 d       101.52              1.15                0.85    241.20   conservative 0.93      3.61
    GJ 3378 b        25.19              1.32                0.91    248.39   conservative 0.90         -
Kepler-1649 c       300.69              1.06                0.75    270.02   conservative 0.90      2.19
   LP 890-9 c       105.77              1.37                0.91    248.43   conservative 0.88      0.76
    GJ 1002 b        15.81              1.03                0.67    230.94   conservative 0.86         -
```

### Which could JWST check for an atmosphere?

```console
$ uv run exolife atmospheres --habitable-zone --top 5
       planet  light-years  radius (Earth=1)  sunlight (Earth=1)  temp (K) habitable zone  ESI  JWST TSM
    TOI-715 b       138.31              1.55                0.67    230.63   conservative 0.79     29.53
 TRAPPIST-1 d        40.54              0.79                1.11    261.84     optimistic 0.91     25.88
 TRAPPIST-1 e        40.54              0.92                0.65    228.48   conservative 0.85     20.15
 TRAPPIST-1 f        40.54              1.04                0.37    199.17   conservative 0.68     17.14
 TRAPPIST-1 g        40.54              1.13                0.25    180.57   conservative 0.58     15.42
```

### Look up a planet

```console
$ uv run exolife planet "TRAPPIST-1 e"
TRAPPIST-1 e
============
Distance        40.5 light-years
Discovered      2017 by Transit (Multiple Observatories)
Star            M8.0 V 2566 K, 0.12 solar radii
Orbit           6.10 days at 0.029 AU
Size            0.92 Earth radii -> rocky
Habitable zone  conservative (conservative zone for this star: 0.025-0.050 AU)
JWST TSM        20.1 -> worth JWST time
...
```

### Hunt for planets in TESS data

```console
$ uv run exolife hunt "TOI-270" --sectors 2 --plot toi270.png
Signal 1: period 5.65967 d, depth 3425 ppm, ~2.39 Earth radii, SNR 37.0
  [pass] multiple transits: 6 transits had data (want at least 3)
  [pass] odd/even depths match: odd 3520 ppm vs even 3376 ppm (0.7 sigma apart) ...
  Verdict: PLANET CANDIDATE
  Catalog: matches TOI-270.01 (CP)
Signal 2: period 11.37974 d ... matches TOI-270.02 (CP)
Signal 3: period 3.36052 d, depth 789 ppm, ~1.15 Earth radii ... matches TOI-270.03 (CP)
```

![Recovering the three planets of TOI-270](docs/img/toi270-hunt.png)

Good first targets: `"LHS 3844"` (an Earth-sized planet with an 11-hour year), `"TOI-270"` (three planets) and
`"Pi Mensae"`. Try a known false positive like `"TIC 284450803"` and watch the vetting catch it.

## Learn the science

1. [How planets are found](docs/01-finding-planets.md): transits, radial velocity, and why most signals are impostors.
2. [What makes a world habitable](docs/02-habitable-zones.md): habitable zones, the radius gap and red dwarfs.
3. [Searching for life](docs/03-searching-for-life.md): biosignatures, JWST, K2-18 b and the Habitable Worlds Observatory.

## How it fits together

```
NASA Exoplanet Archive ──TAP query──▶ archive.py ──▶ catalog.py (+ habitability.py) ──▶ cli.py   (your terminal)
                                                                    │
                                                                    └──▶ site.py ──▶ site/data/planets.json ──▶ site/ (GitHub Pages)
MAST (TESS light curves) ──lightkurve──▶ hunt.py: detrend → BLS search → vet → plot
```

| Path | What's there |
|---|---|
| `src/exolife/habitability.py` | The physics: habitable zone, temperature, ESI, TSM, mass-radius. Every formula is referenced. |
| `src/exolife/catalog.py` | Adds habitability columns to the catalog; ranking and lookup. |
| `src/exolife/hunt.py` | TESS transit search and vetting. |
| `site/` | Static website with no build step: plain HTML, CSS and SVG. |
| `.github/workflows/pages.yml` | Rebuilds the site weekly with the latest planets. |

Run the website locally:

```bash
uv run exolife export site/data
python3 -m http.server -d site 8000   # open http://localhost:8000
```

## Caveats

This is an educational tool, not a research pipeline. It uses the archive's *composite* table, which mixes values from
different papers. Habitable-zone edges are for Earth-mass planets, and radii for non-transiting planets are estimates. Being
"potentially habitable" here means "worth a closer look," not "has life."

## Credits

Data from the NASA Exoplanet Archive (operated by Caltech under contract with NASA) and the Mikulski Archive for Space
Telescopes (MAST). Light curves via [lightkurve](https://lightkurve.github.io/lightkurve/). If you use the archive in
published work, follow its [acknowledgement guidelines](https://exoplanetarchive.ipac.caltech.edu/docs/acknowledge.html).
