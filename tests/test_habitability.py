import numpy as np
import pytest

from exolife import habitability as hab


def test_sun_habitable_zone_matches_kopparapu_2014():
    # Kopparapu et al. 2014 quote 0.95-1.67 AU (conservative) and 0.75-1.77 AU (optimistic) for the Sun.
    assert hab.hz_distance(1.0, 5780, "runaway_greenhouse") == pytest.approx(0.950, abs=0.005)
    assert hab.hz_distance(1.0, 5780, "maximum_greenhouse") == pytest.approx(1.676, abs=0.005)
    assert hab.hz_distance(1.0, 5780, "recent_venus") == pytest.approx(0.750, abs=0.005)
    assert hab.hz_distance(1.0, 5780, "early_mars") == pytest.approx(1.768, abs=0.005)


@pytest.mark.parametrize(
    ("flux", "zone"),
    [(1.0, "conservative"), (1.5, "optimistic"), (2.0, "too hot"), (0.33, "optimistic"), (0.1, "too cold")],
)
def test_solar_system_zones(flux, zone):
    assert hab.hz_zone(flux, 5780) == zone


def test_zone_unknown_when_data_missing():
    assert hab.hz_zone(np.nan, 5780) == "unknown"


def test_earth_is_earth():
    assert hab.earth_similarity_index(1.0, 1.0) == pytest.approx(1.0)
    assert hab.equilibrium_temperature(5780, 1.0, 1.0) == pytest.approx(255, abs=1)
    assert hab.size_class(1.0) == "rocky"


def test_esi_drops_away_from_earth():
    assert (
        hab.earth_similarity_index(1.1, 1.1) > hab.earth_similarity_index(2.0, 1.1) > hab.earth_similarity_index(10, 50)
    )


def test_kepler_third_law():
    assert hab.semi_major_axis(365.25, 1.0) == pytest.approx(1.0)


def test_mass_estimate_is_continuous_near_breakpoint():
    below, above = hab.estimate_mass(1.2299), hab.estimate_mass(1.2301)
    assert below == pytest.approx(above, rel=0.03)


def test_tsm_by_hand():
    # Earth twin around the Sun at J = 0: Teq(albedo 0) = 278.7 K, scale factor 0.190.
    tsm = hab.transmission_spectroscopy_metric(1.0, 1.0, 1.0, 5780, 1.0, 0.0)
    assert tsm == pytest.approx(0.190 * 278.7, rel=0.002)
    # Five magnitudes fainter means ten times less signal.
    assert hab.transmission_spectroscopy_metric(1.0, 1.0, 1.0, 5780, 1.0, 5.0) == pytest.approx(tsm / 10)
