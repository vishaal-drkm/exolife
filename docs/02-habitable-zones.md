# 2. What makes a world habitable

Life as we know it needs liquid water. So the first filter for "could anything live there?" is whether a planet could keep
liquid water on its surface. That depends mostly on how much starlight it gets and what it's made of.

## The habitable zone

The **habitable zone** is the range of distances from a star where an Earth-like planet could keep surface oceans:

- **Inner edge (runaway greenhouse)**: more starlight evaporates more water. Water vapour traps heat, so warming
  feeds itself until the oceans boil off. This is probably what happened to Venus.
- **Outer edge (maximum greenhouse)**: farther out, a planet needs more CO₂ to stay warm. Past a point, extra CO₂
  scatters more sunlight than it traps, and the planet freezes.

ExoLife uses the climate-model fits from
[Kopparapu et al. 2014](https://iopscience.iop.org/article/10.1088/2041-8205/787/2/L29). They give the starlight at
each edge (Earth = 1) as a function of the star's temperature:

```
S_edge = S_sun + a·T + b·T² + c·T³ + d·T⁴      where T = star temperature − 5780 K
distance (AU) = √(star luminosity / S_edge)
```

| Zone | Edges | For the Sun |
|---|---|---|
| Conservative | runaway greenhouse → maximum greenhouse | 0.95 – 1.68 AU |
| Optimistic | "recent Venus" → "early Mars" | 0.75 – 1.77 AU |

The optimistic edges are empirical. Venus may have had water until about a billion years ago, and Mars had rivers
3.8 billion years ago. See `src/exolife/habitability.py` for the code and `tests/test_habitability.py` for checks
against the paper.

Cooler stars put their habitable zones closer in. For TRAPPIST-1 (2,566 K) the conservative zone runs from 0.025 to 0.05 AU,
so planets there orbit in under two weeks.

## Size matters: rocky or not?

Habitability needs a surface. Planets above about **1.6 Earth radii** are usually not rocky
([Rogers 2015](https://iopscience.iop.org/article/10.1088/0004-637X/801/1/41)). They hold onto thick hydrogen envelopes that
create crushing pressure and heat. Kepler revealed a **radius gap**
([Fulton et al. 2017](https://iopscience.iop.org/article/10.3847/1538-3881/aa80eb)): few planets are 1.5–2 Earth radii.
The leading explanation is that smaller planets lose their gas while bigger ones keep it.

ExoLife calls a planet *potentially habitable* if it is in the optimistic zone and at most 2.5 Earth radii. That's
generous on purpose: some 1.6–2.5 Earth-radius planets might be ocean worlds.

## Temperature

The **equilibrium temperature** is what a planet would be with no atmosphere to trap heat:

```
T_eq = T_star · √(R_star / 2a) · (1 − albedo)^¼
```

Earth's is 255 K (−18 °C), yet the real average is 288 K (15 °C) thanks to the greenhouse effect. Treat T_eq as a lower bound.

## The Earth Similarity Index (ESI)

```
ESI = 1 − √( ½ [ ((R − 1)/(R + 1))² + ((S − 1)/(S + 1))² ] )
```

R is radius and S is starlight, both relative to Earth. The ESI is 1.0 for Earth. **It measures resemblance, not
habitability.** Venus scores 0.78, and its surface could melt lead.

## The red dwarf question

Three out of four stars are red dwarfs. They're small, so transits are deep, and their planets orbit fast, so transits are
frequent. That's why most habitable-zone planets known today (Proxima Centauri b, TRAPPIST-1 e, TOI-700 d) orbit them.
But:

- **Tidal locking**: planets that close probably keep one face to the star, with permanent day and permanent night.
  Climate models suggest a thick atmosphere could still spread heat around.
- **Flares and youth**: red dwarfs flare violently and stay bright for hundreds of millions of years when young, which
  can drive off water and atmospheres.
- **Evidence so far**: JWST measurements of TRAPPIST-1 b and c, and Spitzer measurements of LHS 3844 b, are consistent
  with bare rock or thin atmospheres at most. Whether habitable-zone planets like TRAPPIST-1 e kept their air is one of
  the biggest open questions in the field.

## What the simple model leaves out

Plate tectonics (recycles carbon and stabilizes climate), magnetic fields, the star's age, water delivery, tidal heating,
orbital eccentricity, cloud feedback... A planet in the habitable zone is a place worth looking, not a place known to
be habitable.

**Try it:** `uv run exolife planet "TOI-700 d"` and `uv run exolife habitable --conservative`.
