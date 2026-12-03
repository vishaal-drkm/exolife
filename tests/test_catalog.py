import numpy as np
import pandas as pd

from exolife import catalog


def planet(name, **overrides):
    row = {
        "pl_name": name,
        "hostname": name.rsplit(" ", 1)[0],
        "sy_dist": 10.0,
        "disc_year": 2020,
        "discoverymethod": "Transit",
        "disc_facility": "TESS",
        "tran_flag": 1,
        "pl_orbper": 365.25,
        "pl_orbsmax": 1.0,
        "pl_rade": 1.0,
        "pl_bmasse": 1.0,
        "pl_bmassprov": "Mass",
        "pl_insol": 1.0,
        "st_spectype": "G2 V",
        "st_teff": 5780.0,
        "st_rad": 1.0,
        "st_mass": 1.0,
        "st_lum": 0.0,
        "sy_jmag": 5.0,
    }
    row.update(overrides)
    return row


def table(*rows):
    return catalog.enrich(pd.DataFrame(rows))


def test_earth_twin_is_potentially_habitable():
    df = table(planet("Twin b"))
    assert df.loc[0, "hz_zone"] == "conservative"
    assert df.loc[0, "potentially_habitable"]
    assert not df.loc[0, "mass_estimated"]


def test_hot_and_giant_planets_are_excluded():
    df = table(planet("Hot b", pl_insol=50.0), planet("Giant b", pl_rade=11.0))
    assert not df["potentially_habitable"].any()


def test_missing_values_are_derived():
    df = table(planet("Gap b", pl_orbsmax=np.nan, pl_insol=np.nan, pl_bmasse=np.nan, pl_bmassprov=np.nan))
    assert df.loc[0, "a_au"] == 1.0
    assert df.loc[0, "insolation"] == 1.0
    assert df.loc[0, "mass_estimated"]


def test_msini_is_not_treated_as_true_mass():
    df = table(planet("Wobble b", pl_bmassprov="Msini", pl_bmasse=5.0))
    assert df.loc[0, "mass_estimated"]


def test_non_transiting_planets_have_no_tsm():
    df = table(planet("Hidden b", tran_flag=0))
    assert np.isnan(df.loc[0, "tsm"])
    assert not df.loc[0, "jwst_ready"]


def test_find_ignores_case_spaces_and_dashes():
    df = table(planet("TRAPPIST-1 e"), planet("TRAPPIST-1 f"))
    assert list(catalog.find(df, "trappist1e")["pl_name"]) == ["TRAPPIST-1 e"]
    assert len(catalog.find(df, "Trappist-1")) == 2
