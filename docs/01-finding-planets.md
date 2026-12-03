# 1. How planets are found

Planets around other stars are faint and very close to something extremely bright. Astronomers rarely see them directly.
Instead, they watch what a planet does to its star.

## The transit method

When a planet passes between us and its star, it blocks a little starlight. The fraction blocked is the ratio of the two disks' areas:

```
depth = (planet radius / star radius)²
```

| Planet crossing the Sun | Dip in brightness |
|---|---|
| Jupiter | 1% (10,000 ppm) |
| Neptune | 0.13% (1,300 ppm) |
| Earth | 0.0084% (84 ppm) |

ppm = parts per million. An Earth-sized planet dims a Sun-like star by about as much as one bug crossing a car headlight.
The same planet around a red dwarf one-fifth the Sun's size makes a dip 25 times deeper. That's one reason so many small
planets are found around small stars.

Transits also only happen if the orbit is lined up edge-on from our point of view. For an Earth-Sun twin, the chance is
about 0.5%. Most planets never transit from where we sit.

**Missions:** NASA's Kepler stared at one patch of sky from 2009 to 2018 and found most of the planets known today.
TESS (Transiting Exoplanet Survey Satellite, launched 2018) scans nearly the whole sky, about 27 days per patch, and
targets bright, nearby stars that are easier to follow up. ESA's upcoming PLATO mission will hunt for Earth twins around
Sun-like stars.

### How a transit search works (what `exolife hunt` does)

1. **Download** the light curve (brightness over time) from MAST, the archive for NASA's space telescope data.
2. **Detrend**: stars flicker, spin and have spots, and spacecraft drift. Fit a smooth curve over a window longer than any
   transit and divide it out, so only short dips remain.
3. **Box Least Squares (BLS)**: for thousands of trial periods, fold the light curve at that period and fit a box-shaped dip.
   The period where the box fits best stands out as a spike in the *periodogram*. The trial periods are spaced so that
   a real transit never drifts by more than a third of its duration across the dataset.
4. **Detection threshold**: Kepler required a signal-to-noise ratio of 7.1. Below that, random noise across ~10¹² trial
   signals would produce too many false alarms.
5. **Mask and repeat**: hide the found transits and search again to find more planets in the same system.

Real pipelines (NASA's SPOC for TESS) add better detrending, a statistical model of noise, and dozens more tests.

![Hunting TOI-270 with exolife](img/toi270-hunt.png)

## Most signals aren't planets

Thousands of TESS signals turned out to be impostors. The usual suspects:

- **Eclipsing binaries**: two stars orbiting each other. If they differ in brightness, the dips alternate deep and
  shallow (the *odd/even test*), and the fainter star's eclipse shows up half an orbit later (the *secondary eclipse test*).
- **Blended binaries**: a faint eclipsing binary behind or beside the target star, diluted to look planet-sized.
  Checking whether the dip's light comes from the target's exact position (*centroid tests*) catches many of these.
- **Stellar variability**: pulsating or spotted stars produce smooth waves rather than flat-bottomed dips.
- **Instrument noise**: momentum dumps, scattered light and cosmic rays.

`exolife hunt` runs the odd/even, secondary eclipse, transit count and implied-size tests. In testing, the odd/even test
caught two known eclipsing binaries and the secondary test caught a pulsating star that had fooled the period search.

### From signal to confirmed planet

1. The pipeline flags a **TOI** (TESS Object of Interest).
2. **Follow-up**: ground telescopes check which star dims (TFOP, the TESS Follow-up Observing Program), and spectrographs
   look for a wobble that would reveal a star-sized companion.
3. **Confirmation**: measure the mass by radial velocity, or **statistically validate** by showing every false-positive
   scenario is very unlikely. NASA's ExoMiner neural network validated 301 Kepler planets this way in 2021.

## Other methods

- **Radial velocity**: a planet tugs its star in a small circle. Spectrographs measure the star's back-and-forth speed from
  Doppler shifts in its light. Jupiter moves the Sun by 12.5 m/s; Earth by only 9 cm/s, below what today's best
  instruments can reliably measure for Sun-like stars. This was how most planets were found before Kepler, starting with
  51 Pegasi b in 1995.
- **Direct imaging**: block the starlight with a coronagraph and photograph the planet itself. It works today for young,
  hot giant planets far from their stars. Doing it for Earth twins is the goal of the Habitable Worlds Observatory
  ([chapter 3](03-searching-for-life.md)).
- **Microlensing**: a passing star's gravity briefly magnifies a background star; a planet adds a blip. This finds planets far from
  their stars, and NASA's Roman Space Telescope is designed to find thousands this way.
- **Astrometry**: measure the star's wobble across the sky instead of toward us. The Gaia mission is expected to find
  many giant planets this way.

## A machine-learning pitfall

Many tutorials train a classifier on catalog columns to label signals as planet, candidate or false positive. Watch for
**leakage**:

- **Duplicate rows** split across training and test sets let the model memorize answers. Merging several archive
  tables without deduplicating can inflate scores dramatically. Run `df.duplicated().sum()` before training.
- **Answer-key features**: Kepler's `koi_fpflag_*` columns are outputs of the vetting process that assigns the label.
  A model using them reads the answer key.
- **Same star in train and test**: planets in one system share stellar properties. Split by star (`GroupKFold`).

Good practice today classifies the light curves themselves (as ExoMiner and Astronet do) and reports performance on
held-out stars.

**Try it:** `uv run exolife hunt "LHS 3844" --plot lhs3844.png` finds an Earth-sized planet with an 11-hour year in under a minute.
