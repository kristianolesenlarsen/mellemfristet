"""The macro path to the horizon."""

import pandas as pd
import pytest

from mellemfristet import benchmarks, macro
from mellemfristet.config import load_config
from mellemfristet.pipeline import STEPS
from mellemfristet.runs import load_inputs
from mellemfristet.store import IndependenceError, Store

NEEDED = ("potential", "labour_force", "macro", "consensus")


@pytest.fixture(scope="module")
def store():
    store = Store(load_inputs(), "planned", {})
    for step in STEPS:
        if step.name in NEEDED and (benchmarks.available() or not step.comparison):
            store.begin_step(comparison=step.comparison)
            step.run(store, load_config())
    return store


@pytest.fixture(scope="module")
def base(store):
    return int(store.get("macro.base_year").index[0])


def test_every_series_reaches_the_horizon_without_holes(store):
    for name in (*macro.UNITS, "growth.gdp", "growth.wages", "growth.consumer_price", "rate.bond"):
        series = store.get(f"macro.{name}")
        assert series.index[-1] == load_config().horizon
        assert list(series.index) == list(range(series.index[0], series.index[-1] + 1))


def test_history_is_the_official_accounts(store, base):
    for ours, code in (
        ("gdp.nominal", "B1GQK.V_M"),
        ("gdp.real", "B1GQK.LAN_M"),
        ("consumption.nominal", "P31S1MD.V_M"),
    ):
        official = store.get(f"nan1.{code}").loc[2015 : base - 1]
        result = store.get(f"macro.{ours}").loc[official.index]
        assert result.to_numpy() == pytest.approx(official.to_numpy(), rel=0.002)


def test_history_of_gaps_is_unchanged(store, base):
    for gap in ("output", "employment", "unemployment", "weighted"):
        before = store.get(f"gap.{gap}").loc[2000:base]
        after = store.get(f"macro.gap.{gap}").loc[before.index]
        assert after.to_numpy() == pytest.approx(before.to_numpy(), abs=1e-6)


def test_gaps_close(store):
    for gap in ("output", "employment", "weighted"):
        assert abs(store.get(f"macro.gap.{gap}").iloc[-1]) < 0.15


def test_identities(store, base):
    gap = store.get("macro.gap.output")
    ratio = store.get("macro.gdp.nominal") / store.get("macro.gdp.structural")
    assert ratio.to_numpy() == pytest.approx((1 + gap.loc[ratio.index] / 100).to_numpy())
    # GDP grows like value added in current prices, and like its own volume and price
    value = sum(store.get(f"macro.value.{part}") for part in ("core", "pharma", "mining"))
    nominal = store.get("macro.gdp.nominal").pct_change().loc[base + 1 :]
    assert nominal.to_numpy() == pytest.approx(value.pct_change().loc[base + 1 :].to_numpy())
    product = (1 + store.get("macro.growth.gdp") / 100) * (
        1 + store.get("macro.growth.gdp_price") / 100
    )
    assert (product - 1).loc[nominal.index].to_numpy() == pytest.approx(nominal.to_numpy())


def test_prices_settle_near_two_per_cent(store):
    last = store.get("macro.growth.gdp_price").iloc[-1]
    assert last == pytest.approx(2.0, abs=0.4)
    assert store.get("macro.wage_share").iloc[-3:].between(60, 66).all()


def test_variants_move_output_the_expected_way(store):
    level = store.get("macro.gdp.real").iloc[-1]
    assert store.get("macro.gdp.real.low_productivity").iloc[-1] < level
    assert store.get("macro.gdp.real.high_productivity").iloc[-1] > level
    assert store.get("macro.gdp.real.low_pharma").iloc[-1] < level
    assert store.get("macro.gdp.real.low_participation").iloc[-1] < level


def test_converge():
    path = macro.converge(1.0, 2.0, 0.5, 3)
    assert path.tolist() == pytest.approx([1.5, 1.75, 1.875])


def test_consensus_takes_the_others_growth_but_our_gaps(store, base):
    ours, others = store.get("macro.growth.gdp"), store.get("consensus.growth.gdp")
    assert (others - ours).loc[base + 1 : base + 2].abs().min() > 0.01
    assert others.loc[base + 4 :].to_numpy() == pytest.approx(
        ours.loc[base + 4 :].to_numpy(), abs=0.05
    )
    # Anything built on other forecasters' figures is marked as a benchmark
    store.begin_step(comparison=False)
    with pytest.raises(IndependenceError):
        store.get("consensus.gdp.real")


def test_projection_does_not_read_benchmarks():
    """The headline must run when there are no benchmarks at all."""
    inputs = load_inputs()
    store = Store(inputs[inputs["label"] != "benchmark"], "planned", {})
    for step in STEPS:
        if step.name in NEEDED[:3]:
            store.begin_step(comparison=False)
            step.run(store, load_config())
    assert isinstance(store.get("macro.gdp.real"), pd.Series)
