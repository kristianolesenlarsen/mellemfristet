"""Structural employment to the horizon."""

import numpy as np
import pandas as pd
import pytest

from mellemfristet import labour_force as lf
from mellemfristet.config import load_config
from mellemfristet.pipeline import STEPS
from mellemfristet.runs import load_inputs
from mellemfristet.store import Store

NO_GAP = pd.Series(0.0, index=range(2000, 2040))
STILL = lf.Assumptions(pension=0.0, participation=0.0)


@pytest.fixture(scope="module")
def store():
    store = Store(load_inputs(), "planned", {})
    for step in STEPS:
        if step.name in ("potential", "labour_force"):
            store.begin_step(comparison=False)
            step.run(store, load_config())
    return store


def test_pension_age_follows_year_of_birth():
    ages = lf.pension_age(
        np.array([1940, 1954, 1955, 1956, 1962, 1963, 1966, 1967, 1970, 1971, 1990])
    )
    assert ages.tolist() == [65, 65.75, 66.75, 67, 67, 68, 68, 69, 69, 70, 70]


def test_age_groups_match_the_statistics():
    people, _ = lf.rates_by_group()
    assert set(people.index.get_level_values("group")) == set(lf.GROUP_STARTS.values())
    assert [lf.age_group(a) for a in (12, 16, 64, 65, 66, 67, 71)] == [
        *("-15", "16-19", "60-64", "65-66", "65-66", "67-", "67-")
    ]


def test_first_year_matches_observed_employment():
    """Both tables must give the same employment at the start of the projection."""
    people, rates = lf.rates_by_group()
    observed = (people * rates)[2025].sum() / 1000
    first = lf.employed(NO_GAP, STILL, 2026)
    assert first[2026] == pytest.approx(observed, rel=0.003)


def test_pension_age_only_matters_when_it_rises():
    still = lf.employed(NO_GAP, STILL, 2036)
    moved = lf.employed(NO_GAP, lf.Assumptions(participation=0.0), 2036)
    effect = moved - still
    assert effect[2026] == pytest.approx(0)
    assert (effect.diff().dropna() > 0).all()


def test_damping():
    assert lf.damped(0, 0.8) == 0
    assert lf.damped(2, 0.8) == pytest.approx(0.8 + 0.64)


def test_path_continues_history_and_effects_add_up(store):
    employment, history = store.get("labour.employment"), store.get("structural.employment")
    start = history.index[-1]
    assert employment.loc[:start].to_numpy() == pytest.approx(history.to_numpy())
    assert employment.index[-1] == load_config().horizon
    effects = sum(
        store.get(f"labour.effect.{name}") for name in ("population", "pension", "participation")
    )
    change = employment.loc[start:] - employment[start]
    assert effects.to_numpy() == pytest.approx(change.to_numpy())
    assert (store.get("labour.force") > employment).all()


def test_rising_participation_did_better_in_the_past(store):
    """The reason it is the main assumption. If this fails, look at the choice again."""
    size = {name: (store.get(f"labour.test.{name}") ** 2).mean() for name in ("constant", "trend")}
    assert size["trend"] < size["constant"]
