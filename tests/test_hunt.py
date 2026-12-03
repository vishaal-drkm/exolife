import numpy as np
import pandas as pd
import pytest

pytest.importorskip("astropy")
from exolife import hunt  # noqa: E402


def synthetic_light_curve(period=3.0, depth=0.002, duration=0.1, secondary=0.0, odd_even=0.0, seed=1):
    rng = np.random.default_rng(seed)
    time = np.arange(0, 27, 10 / 1440)
    flux = 1 + rng.normal(0, 0.0005, time.size)
    phase = (time % period) / period
    in_transit = np.abs(time % period) < duration / 2
    epoch = np.floor(time / period).astype(int)
    flux[in_transit] -= depth * (1 + odd_even * (epoch[in_transit] % 2))
    flux[np.abs(phase - 0.5) < duration / period / 2] -= secondary
    return time, flux


def best_signal(time, flux):
    bls, power = hunt.bls_search(time, flux, min_period=0.5)
    i = int(np.argmax(power.power))
    stats = bls.compute_stats(power.period[i], power.duration[i], power.transit_time[i])
    return power, i, stats


def test_recovers_injected_planet():
    time, flux = synthetic_light_curve()
    power, i, stats = best_signal(time, flux)
    assert power.period[i] == pytest.approx(3.0, rel=0.002)
    assert power.depth_snr[i] > hunt.DETECTION_SNR
    assert all(c.passed for c in hunt.vet(stats, power.depth[i], stellar_radius=1.0))


def test_flags_eclipsing_binary_with_secondary_eclipse():
    time, flux = synthetic_light_curve(depth=0.01, secondary=0.004)
    power, i, stats = best_signal(time, flux)
    failed = {c.name for c in hunt.vet(stats, power.depth[i], stellar_radius=1.0) if not c.passed}
    assert "flat half an orbit later" in failed


def test_flags_alternating_depths():
    time, flux = synthetic_light_curve(depth=0.004, odd_even=0.5)
    power, i, stats = best_signal(time, flux)
    failed = {c.name for c in hunt.vet(stats, power.depth[i], stellar_radius=1.0) if not c.passed}
    assert "odd/even depths match" in failed


def test_match_prefers_exact_period_over_harmonic():
    known = pd.DataFrame({"toi": [270.01, 270.02], "pl_orbper": [5.66, 11.38], "tfopwg_disp": ["CP", "CP"]})
    assert hunt.match_known(11.379, known) == "TOI-270.02 (CP)"
    assert hunt.match_known(2.83, known) == "TOI-270.01 (CP) (at half its period)"
    assert hunt.match_known(7.0, known) is None
