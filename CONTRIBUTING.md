# Contributing

This is a learning project. Questions, half-finished ideas and "I don't get this formula" issues are all welcome.

## Setup

```bash
uv sync --extra hunt
uv run pytest            # tests run offline
uv run ruff check . && uv run ruff format .
```

## Ground rules

- **Cite your science.** New formulas get a reference (paper or textbook) in the docstring and a test against a value
  you can check by hand or from the paper.
- **Explain for a curious beginner.** Docstrings and site text should make sense to someone who has never taken an
  astronomy class.
- **No build step for the site.** `site/` stays plain HTML, CSS and JavaScript so anyone can open and edit it. Insert
  catalog text with `textContent`, never `innerHTML`.
- **Tests never hit the network.** Use synthetic data, as `tests/test_hunt.py` does with injected transits.

## Ideas to pick up

**Science**
- Use mass-dependent habitable-zone edges (Kopparapu 2014 gives inner edges for 0.1 and 5 Earth masses).
- Add the Emission Spectroscopy Metric (Kempton et al. 2018) for dayside-temperature targets like the Rocky Worlds program.
- Show uncertainties: the archive has error columns, so a planet "in" the habitable zone may only be there within its error bars.
- Flag habitable-zone giants whose moons could be habitable.

**Planet hunting**
- Re-detrend with known transits masked, so detrending doesn't shave depth off real transits.
- Add a centroid test using target pixel files to catch blended background binaries.
- Try [Transit Least Squares](https://github.com/hippke/tls), which fits a realistic transit shape instead of a box.
- Run `exolife hunt` on a list of stars and publish a "community candidates" table.

**Website**
- A 3D or top-down orbit view of a planetary system, with its habitable zone drawn in.
- Shareable URLs for planet profiles (`#planet=TRAPPIST-1 e`).
- A "pick the next JWST target" game that explains each trade-off.

**Machine learning**
- A vetting classifier on light curves (phase-folded views, as in Astronet/ExoMiner) with a split by star, so
  planets from the same system never appear in both training and test sets.
