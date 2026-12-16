import numpy as np
import pandas as pd
import pytest

from mellemfristet import gaps
from mellemfristet.gaps import HEADLINE, SERIES


def quarters(first: str, last: str) -> pd.PeriodIndex:
    return pd.period_range(first, last, freq="Q")


def test_spread_keeps_annual_averages_and_follows_indicator():
    index = quarters("2000Q1", "2003Q2")
    indicator = pd.Series(np.linspace(1, 3, len(index)), index)
    annual = pd.Series({2000: 10.0, 2001: 14.0, 2002: 15.0})
    result = gaps.spread_to_quarters(annual, indicator)
    average = result.groupby(result.index.year).mean()
    assert average.loc[2000:2002].to_numpy() == pytest.approx(annual.to_numpy())
    ratio = result / indicator
    assert ratio.loc["2002Q4":].to_numpy() == pytest.approx(ratio.loc["2002Q4"])


@pytest.fixture(scope="module")
def simulated():
    """Data with a known cycle and smooth trends."""
    random = np.random.default_rng(1)
    index = quarters("1990Q1", "2019Q3")
    n = len(index)
    cycle = np.zeros(n + 50)
    for t in range(2, n + 50):
        cycle[t] = 1.75 * cycle[t - 1] - 0.79 * cycle[t - 2] + random.normal(0, 0.3)
    now, lagged = cycle[50:], cycle[48:-2]
    time = np.arange(n)
    trends = {
        "output": 1200 + 0.45 * time,
        "employment": 800 + 0.15 * time,
        "hours": -100 - 0.05 * time,
        "unemployment": 8 - 0.04 * time,
    }
    noise = {name: random.normal(0, 0.2, n) for name in SERIES}
    data = pd.DataFrame(
        {
            "output": trends["output"] + now,
            "employment": trends["employment"] + 0.8 * lagged,
            "hours": trends["hours"],
            "unemployment": trends["unemployment"] - 0.5 * lagged,
            "capacity": 81 + 1.5 * now,
        },
        index,
    )
    data += pd.DataFrame(noise, index)
    data["core_share"] = 0.9
    flexibility = gaps.FLEXIBILITY[HEADLINE]
    params = gaps.estimate(data, flexibility)
    return data, trends, params, gaps.common_cycle(data, params, flexibility)


def test_model_recovers_a_known_cycle(simulated):
    data, trends, params, found = simulated
    for name, trend in trends.items():
        if name == "hours":
            continue
        true_gap = data[name] - trend
        estimated = (found[f"{name}.level"] - found[name]).loc[data.index]
        assert np.corrcoef(true_gap, estimated)[0, 1] > 0.85
    assert params["unemployment.now"] + params["unemployment.lag2"] < 0 < params["employment.lag2"]


def test_last_year_is_completed_by_the_model(simulated):
    data, _, _, found = simulated
    assert data.index[-1] == pd.Period("2019Q3")
    assert found.index[-1] == pd.Period("2019Q4")
    assert found.notna().all(axis=None)


def test_gap_outside_core_is_zero(simulated):
    data, _, _, found = simulated
    annual = gaps.annual_gaps(found, data)
    assert (annual["output"] / annual["output_core"]).to_numpy() == pytest.approx(0.9)


def test_real_data_are_complete():
    data = gaps.quarterly_data()
    assert data.loc["1991Q2":, SERIES].notna().all(axis=None)
    assert data["unemployment"].between(1, 13).all()
    assert data["capacity"].between(60, 95).all()
    # The chained tables must not leave a jump where one takes over from the next.
    # (The lockdown in the second quarter of 2020 was a real jump.)
    assert data["unemployment"].diff().drop(pd.Period("2020Q2")).abs().max() < 1
    # Output excluding two industries moves like total output while they were small.
    early = data.loc["1992":"2012", ["output", "total_output"]].diff()
    assert early.corr().iloc[0, 1] > 0.9


def test_methods_agree_on_the_big_picture():
    estimates = gaps.all_estimates()
    weighted = estimates["gaps"].xs("weighted", axis=1, level=1).dropna()
    assert weighted.corr()[HEADLINE].min() > 0.6
