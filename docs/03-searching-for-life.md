# 3. Searching for life

We can't visit these planets. Everything we learn has to come from light. The plan is to read a planet's
atmosphere and look for gases that life produces but geology alone struggles to make.

## Reading an atmosphere through a transit

During a transit, a sliver of starlight passes through the planet's atmosphere on its way to us. Each gas absorbs specific
colours, so the planet looks slightly bigger at those wavelengths. Splitting the light into a spectrum reveals which gases are there.
This is **transmission spectroscopy**, and JWST is the best instrument for it.

The signal is tiny: an Earth-like atmosphere around a Sun-like star changes the dip by about 1 ppm. The planet's
**scale height** (how puffy its atmosphere is) sets the strength:

```
scale height = k·T / (μ·g)       hotter, lighter gas and weaker gravity → bigger signal
```

### The Transmission Spectroscopy Metric (TSM)

[Kempton et al. 2018](https://iopscience.iop.org/article/10.1088/1538-3873/aadf6f) condensed this into one number that
predicts JWST's signal-to-noise for a 10-hour observation:

```
TSM = scale × (R_p³ · T_eq) / (M_p · R_star²) × 10^(−J/5)
```

J is the star's brightness in the near-infrared J band; smaller numbers mean brighter. They suggest prioritizing rocky
planets with TSM > 10 and larger planets with TSM > 90. Where mass hasn't been measured, ExoLife estimates it from radius
using [Chen & Kipping 2017](https://iopscience.iop.org/article/10.3847/1538-4357/834/1/17).

```
uv run exolife atmospheres --habitable-zone
```

The top of that list (TRAPPIST-1 d–g, TOI-715 b) closely matches the habitable-zone targets JWST observers are
actually pursuing.

## Biosignatures: what would count as a sign of life?

No single gas proves life, because each has non-living sources. Scientists look for combinations that are hard to
explain without it:

- **Oxygen (O₂) and ozone (O₃)**: Earth's oxygen comes from photosynthesis. But ultraviolet light can split water and
  build up oxygen abiotically, especially around red dwarfs.
- **Methane with carbon dioxide** (and little carbon monoxide): volcanoes and microbes both make methane, but large
  amounts alongside CO₂ are hard to sustain without biology. Chemists call this *disequilibrium*.
- **Nitrous oxide (N₂O)** and **dimethyl sulfide (DMS)**: on Earth, almost entirely biological.

### A live case: K2-18 b

K2-18 b is about 2.4–2.6 Earth radii (depending on the study), gets about Earth's sunlight, and orbits a red dwarf 124 light-years away. In 2023, JWST
detected methane and CO₂ in its atmosphere. The discovery team also reported tentative hints of DMS, then claimed
stronger evidence in 2025. Independent re-analyses found the DMS evidence weak or absent, and the
planet may not be a water world at all. It's a good example of how claims of life get tested: extraordinary claims
need multiple instruments, independent teams, and ruling out every non-biological explanation.

Look it up: `uv run exolife planet "K2-18 b"`.

### Do rocky red-dwarf planets even have air?

Before searching for biosignatures, we need atmospheres. STScI's 500-hour **Rocky Worlds** JWST program is testing
whether rocky planets around red dwarfs keep atmospheres at all. They measure how hot each planet's dayside is: a bare
rock is hottest directly under its star, while an atmosphere carries heat away.

## The next generation

- **Extremely large ground telescopes** (ESO's ELT, the Giant Magellan Telescope) may detect oxygen in the reflected
  light of the nearest planets, such as Proxima Centauri b.
- **NASA's Habitable Worlds Observatory**, recommended by the 2020 Astronomy Decadal Survey, is a planned space telescope
  designed to block starlight well enough to *photograph* Earth-like planets around ~25 nearby Sun-like stars and take
  their spectra. Unlike transits, this works for planets whose orbits don't line up with us. ExoLife's planet profiles
  point this out for non-transiting worlds.

## Projects to try

1. **Rank by a different rule.** Write a function in `catalog.py` that scores planets by distance, ESI and TSM, and
   argue for your weights. Is a nearby non-transiting planet more valuable than a distant transiting one?
2. **Estimate atmospheric signals.** Compute each planet's scale height and expected signal in ppm, assuming
   an N₂ or H₂ atmosphere. How does the ranking change?
3. **Find gaps.** Which habitable-zone planets have no measured mass? They're targets for radial-velocity follow-up.
4. **Check the habitable zone's edges.** Add the Kopparapu 2014 mass-dependent inner edges (0.1 and 5 Earth masses) and
   see which planets change zone.
